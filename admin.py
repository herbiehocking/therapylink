from storage import save
from validation import ask_menu
from wellbeing import edit_details, remove_wellbeing_for
from datetime import date, timedelta
from appointments import bookings_for, cancel_bookings_for, remove_appointments_for
from records import remove_record_for

def change_user_status(users):
    
    #Excludes Admin
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]
    
    #Works as a catch for misinputs
    if not eligible:
        print("There are no patients or MHWPs of that name.")
        return
    
    #Swaps the status of the user from enabled to disabled and vice versa
    options = [
        f"{'Enable' if user.disabled else 'Disable'} "
        f"{user.username} ({user.role})"
        for user in eligible
    ]

    choice = ask_menu(options, title="Choose a user to disable or enable")
    if choice == 0:
        return

    user = eligible[choice - 1]
    user.disabled = not user.disabled

    save(
        "users",
        {username: item.to_dict() for username, item in users.items()},
    )

    status = "disabled" if user.disabled else "enabled"
    print(f"{user.username} is now {status}.")


def edit_user_details(users):

    #Yet again, excludes Admin
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]

    if not eligible:
        print("There are no patients or MHWPs of that name to edit.")
        return

    #choose who to edit
    choice = ask_menu([
        f"{user.username} ({user.role})"
        for user in eligible
    ], title="Choose a user to edit")
    if choice == 0:
        return

    #choose what to edit
    user = eligible[choice - 1]
    fields = ["first_name", "last_name", "email"]

    if user.role == "patient":
        fields.append("emergency_email")

    edit_details(user, fields)


def show_admin_summary(users):

    #Split the users into patients and MHWPs
    patients = [user for user in users.values() if user.role == "patient"]
    mhwps = [user for user in users.values() if user.role == "mhwp"]

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)

    #Gives number of patients, MHWPs and allocations for the week
    print(f"Patients: {len(patients)}")
    print(f"MHWPs: {len(mhwps)}")
    print(f"Allocations ({len([p for p in patients if p.mhwp])}):")

    for patient in patients:
        assigned_mhwp = users.get(patient.mhwp) if patient.mhwp else None
        allocation = assigned_mhwp.username if assigned_mhwp else "Unallocated"
        print(f"  {patient.username} -> {allocation}")

    print(
    f"Confirmed bookings per MHWP "
    f"({monday:%a %d %b %Y} to {sunday:%a %d %b %Y}):")
    for mhwp in mhwps:
        bookings = bookings_for(
            mhwp.username,
            status="confirmed",
            week_of=monday,
        )
        print(f"  {mhwp.username}: {len(bookings)}")


def delete_user(users):

    #Excludes Admin & catches misinputs
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]

    if not eligible:
        print("There are no patients or MHWPs of that name to delete.")
        return

    choice = ask_menu([
        f"{user.username} ({user.role})"
        for user in eligible
    ], title="Choose a user to delete")
    if choice == 0:
        return

    #Confirm deletion
    user = eligible[choice - 1]
    confirm = ask_menu([
        f"Yes, delete {user.username}",
    ], title=f"Delete {user.username}? This cannot be undone")
    if confirm != 1:
        return

    #Cancels bookings for the deleted account
    cancel_bookings_for(user.username, "Account deleted by admin")

    if user.role == "mhwp":
        for patient in users.values():
            if patient.role == "patient" and patient.mhwp == user.username:
                patient.mhwp = None
    else:
        remove_wellbeing_for(user.username)
        remove_record_for(user.username)

    remove_appointments_for(user.username)
    del users[user.username]

    save(
        "users",
        {username: item.to_dict() for username, item in users.items()},
    )
    print(f"{user.username} was deleted.")


def allocate_patient(users):

    #Split the users into patients and MHWPs
    patients = [user for user in users.values() if user.role == "patient"]
    mhwps = [user for user in users.values() if user.role == "mhwp"]

    if not patients:
        print("There are no patients to allocate.")
        return
    if not mhwps:
        print("There are no MHWPs to allocate patients to.")
        return

    #Gives list of patients and MHWPs to choose from, and allocates the patient to the chosen MHWP
    patient_choice = ask_menu([
        f"{patient.username} ({patient.first_name} {patient.last_name})"
        for patient in patients
    ], title="Choose a patient to allocate")
    if patient_choice == 0:
        return
    patient = patients[patient_choice - 1]

    mhwp_choice = ask_menu([
        f"{mhwp.username} ({mhwp.first_name} {mhwp.last_name})"
        for mhwp in mhwps
    ], title=f"Choose an MHWP for {patient.username}")
    if mhwp_choice == 0:
        return
    new_mhwp = mhwps[mhwp_choice - 1]

    if patient.mhwp == new_mhwp.username:
        print(f"{patient.username} is allocated to {new_mhwp.username}.")
        return


    #Cancels the booking using Yuhan's function
    if patient.mhwp is not None:
        cancel_bookings_for(
            patient.username,
            "Patient reallocated to another MHWP",
        )

    #Persistance of the allocation
    patient.mhwp = new_mhwp.username
    save(
        "users",
        {username: user.to_dict() for username, user in users.items()},
    )
    print(f"{patient.username} is allocated to {new_mhwp.username}.")