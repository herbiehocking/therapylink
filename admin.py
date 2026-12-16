"""Admin features: allocate, edit, delete, disable and summarise users."""

from storage import save
from validation import ask_menu
from wellbeing import edit_details, remove_wellbeing_for
from datetime import date, timedelta
from appointments import (bookings_for, cancel_bookings_for,
                          remove_appointments_for)
from records import remove_record_for
from screening import remove_screenings_for
from alerts import remove_alerts_for
from display import heading


def is_admin(user):
    """Return True if the logged-in user is the admin; otherwise say so and
    return False."""
    if user.role != "admin":
        print("Permission Denied: Admin Access Required")
        return False
    return True


def change_user_status(admin_user, users):
    """Let the admin disable or enable a patient or MHWP."""
    if not is_admin(admin_user):
        return

    # Excludes Admin
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]

    # Nothing to show if every patient and MHWP has been deleted
    if not eligible:
        print("\nThere are no patients or MHWPs to disable or enable.")
        return

    # Swaps the status of the user from enabled to disabled and vice versa
    options = [
        f"{'Enable' if user.disabled else 'Disable'} "
        f"{user}"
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
    print(f"\n{user.full_name()} is now {status}.")


def edit_user_details(admin_user, users):
    """Let the admin edit a patient's or MHWP's name and emails."""
    if not is_admin(admin_user):
        return

    # Yet again, excludes Admin
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]

    if not eligible:
        print("\nThere are no patients or MHWPs to edit.")
        return

    # choose who to edit
    choice = ask_menu([
        f"{user}"
        for user in eligible
    ], title="Choose a user to edit")
    if choice == 0:
        return

    # choose what to edit
    user = eligible[choice - 1]
    fields = ["first_name", "last_name", "email"]

    if user.role == "patient":
        fields.append("emergency_email")

    edit_details(user, fields)


def show_admin_summary(admin_user, users):
    """Print the patients, MHWPs, allocations and this week's bookings."""
    if not is_admin(admin_user):
        return

    # Split the users into patients and MHWPs
    patients = [user for user in users.values() if user.role == "patient"]
    mhwps = [user for user in users.values() if user.role == "mhwp"]

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)

    # Gives number of patients, MHWPs and allocations for the week
    print(heading("Summary"))
    print(f"Patients: {len(patients)}")
    print(f"MHWPs: {len(mhwps)}")
    print(f"\nAllocations ({len([p for p in patients if p.mhwp])}):")

    for patient in patients:
        assigned_mhwp = users.get(patient.mhwp) if patient.mhwp else None
        allocation = (
            f"{assigned_mhwp.full_name()} ({assigned_mhwp.username})"
            if assigned_mhwp else "Unallocated"
        )
        print(f"  {patient.full_name()} ({patient.username}) -> {allocation}")

    print(f"\nConfirmed bookings per MHWP "
          f"({monday:%a %d %b %Y} to {sunday:%a %d %b %Y}):")
    for mhwp in mhwps:
        bookings = bookings_for(
            mhwp.username,
            status="confirmed",
            week_of=monday,
        )
        print(f"  {mhwp.full_name()} ({mhwp.username}): {len(bookings)}")


def delete_user(admin_user, users):
    """Let the admin delete a patient or MHWP after confirming."""
    if not is_admin(admin_user):
        return

    # Excludes Admin; nothing to show if every patient and MHWP has been
    # deleted
    eligible = [
        user for user in users.values()
        if user.role in {"patient", "mhwp"}
    ]

    if not eligible:
        print("\nThere are no patients or MHWPs to delete.")
        return

    choice = ask_menu([
        f"{user}"
        for user in eligible
    ], title="Choose a user to delete")
    if choice == 0:
        return

    # Confirm deletion
    user = eligible[choice - 1]
    confirm = ask_menu([
        f"Yes, delete {user.full_name()}",
    ], title=f"Delete {user}? This cannot be undone")
    if confirm != 1:
        return

    # Cancels bookings for the deleted account
    cancel_bookings_for(user.username, "Account deleted by admin")

    if user.role == "mhwp":
        for patient in users.values():
            if patient.role == "patient" and patient.mhwp == user.username:
                patient.mhwp = None
    else:
        remove_wellbeing_for(user.username)
        remove_screenings_for(user.username)
        remove_alerts_for(user.username)
        remove_record_for(user.username)

    remove_appointments_for(user.username)
    del users[user.username]

    save(
        "users",
        {username: item.to_dict() for username, item in users.items()},
    )
    print(f"\n{user.full_name()} was deleted.")


def allocate_patient(admin_user, users):
    """Let the admin allocate a patient to an enabled MHWP."""
    if not is_admin(admin_user):
        return

    # Split the users into patients and MHWPs
    patients = [user for user in users.values() if user.role == "patient"]
    # Only enabled MHWPs are offered, as a disabled MHWP cannot log in or
    # take bookings
    mhwps = [user for user in users.values()
             if user.role == "mhwp" and not user.disabled]

    if not patients:
        print("\nThere are no patients to allocate.")
        return
    if not mhwps:
        print("\nThere are no enabled MHWPs to allocate patients to.")
        return

    # Gives list of patients and MHWPs to choose from, and allocates the
    # patient to the chosen MHWP
    patient_choice = ask_menu([
        f"{patient.full_name()} ({patient.username})"
        for patient in patients
    ], title="Choose a patient to allocate")
    if patient_choice == 0:
        return
    patient = patients[patient_choice - 1]

    mhwp_choice = ask_menu([
        f"{mhwp.full_name()} ({mhwp.username})"
        for mhwp in mhwps
    ], title=f"Choose an MHWP for {patient.full_name()}")
    if mhwp_choice == 0:
        return
    new_mhwp = mhwps[mhwp_choice - 1]

    if patient.mhwp == new_mhwp.username:
        print(f"\n{patient.full_name()} is already allocated to "
              f"{new_mhwp.full_name()}.")
        return

    # Cancels their bookings with the old MHWP (appointments.py)
    if patient.mhwp is not None:
        cancel_bookings_for(
            patient.username,
            "Patient reallocated to another MHWP",
        )

    # Persistance of the allocation
    patient.mhwp = new_mhwp.username
    save(
        "users",
        {username: user.to_dict() for username, user in users.items()},
    )
    print(f"\n{patient.full_name()} is allocated to {new_mhwp.full_name()}.")
