"""Input helpers shared by the whole app, and its one input error."""

from display import MOOD_STYLES, heading, style

MOODS = {
    6: "Dark green (Very good)",
    5: "Light green (Good)",
    4: "Yellow (Okay)",
    3: "Orange (Low)",
    2: "Red (Bad)",
    1: "Dark red (Very bad)"
}


class ValidationError(ValueError):
    """Raised when input is not valid; TherapyLink's one shared error for
    bad input."""


def ask_text(prompt):
    """Ask until the text is not empty; return it, or None for 0."""
    while True:
        text = input(prompt).strip()
        if text == "0":
            return None
        elif text == "":
            print("The text field cannot be empty. Please try again.")
        else:
            return text


def ask_name(prompt, allow_empty=False):
    """Ask until the name is valid; return it, or None for 0."""
    while True:
        name = input(prompt).strip()
        formatted_name = (name.replace("-", "").replace(" ", "")
                          .replace("'", ""))
        if name == "0":
            return None
        elif name == "" and allow_empty:
            return ""
        elif name == "" and not allow_empty:
            print("The text field cannot be empty. Please try again.")
        elif len(name) < 2 or len(name) > 30:
            print("Your name must be between 2 and 30 characters. "
                  "Please try again.")
        elif formatted_name.isalpha():
            return name
        else:
            print("Your name can only include letters, spaces, hyphens, "
                  "and apostrophes. Please try again.")


def ask_email(prompt, allow_empty=False):
    """Ask until the email is valid; return it, or None for 0."""
    while True:
        email = input(prompt).strip()
        if email == "0":
            return None
        elif email == "" and allow_empty:
            return ""
        elif email == "" and not allow_empty:
            print("The text field cannot be empty. Please try again.")
        elif email.count("@") != 1:
            print("Your email must have exactly one '@'.")
        elif " " in email or "\t" in email:
            print("Your email cannot contain spaces. Please try again.")
        else:
            email_name, email_domain = email.split("@")
            if email_name == "" or email_domain == "":
                print("Invalid email. Please try again.")
            elif "." not in email_domain or "" in email_domain.split("."):
                print("Invalid domain. Please try again.")
            else:
                return email


def check_username(username, taken):
    """Return the username in lower case if a new account can use it, or
    raise ValidationError; taken holds the usernames already in use."""
    username = username.strip().lower()
    if len(username) < 3 or len(username) > 20:
        raise ValidationError("Your username must be between 3 and 20 "
                              "characters. Please try again.")
    if not (username.isascii() and username.isalnum()
            and username[0].isalpha()):
        raise ValidationError("Your username must start with a letter and "
                              "use only letters and numbers. Please try "
                              "again.")
    if username in taken:
        raise ValidationError("That username is already taken. Please "
                              "choose another.")
    return username


def ask_username(prompt, taken):
    """Keep asking until the username can be used for a new account and
    return it; or None for 0."""
    while True:
        username = input(prompt).strip()
        if username == "0":
            return None
        try:
            return check_username(username, taken)
        except ValidationError as e:
            print(e)


def check_new_password(password):
    """Raise ValidationError unless the password is long enough for a new
    account."""
    if len(password) < 4:
        raise ValidationError("Your password must be at least 4 characters. "
                              "Please try again.")


def ask_new_password():
    """Ask for a new password twice until it is valid and both match, and
    return it; or None for 0."""
    while True:
        password = input("Password (at least 4 characters): ")
        if password == "0":
            return None
        try:
            check_new_password(password)
        except ValidationError as e:
            print(e)
            continue
        if input("Type the password again: ") == password:
            return password
        print("The passwords do not match. Please try again.")


def menu_error(highest):
    """The one message every menu shows for a choice that is not on it."""
    if highest == 0:
        return "Please enter 0."
    return f"Please enter a number from 0 to {highest}."


def ask_menu(options, title=None, back_label="Back", rule_width=None):
    """Print a numbered menu and return the number chosen, asking again
    until it is valid; 0 is back_label. rule_width sets the length of the
    line under the title."""
    if title:
        print(heading(title, rule_width))
    for number, option in enumerate(options, start=1):
        print(f"{number}. {option}")
    print(f"0. {back_label}\n")
    while True:
        choice = input("Choose an option: ")
        try:
            choice = int(choice)
        except ValueError:
            print(style(menu_error(len(options)), "yellow"))
            continue
        if choice < 0 or choice > len(options):
            print(style(menu_error(len(options)), "yellow"))
            continue
        return choice


def ask_mood():
    """Show the six moods in colour; return the score, or None for 0."""
    print(heading("How are you feeling today?"))
    for number, option in MOODS.items():
        print(style(f"{number}. {option}", MOOD_STYLES[number]))
    print("0. Back\n")

    while True:
        mood = input("Choose an option: ")
        try:
            mood = int(mood)
        except ValueError:
            print(style(menu_error(len(MOODS)), "yellow"))
            continue
        if mood not in MOODS and mood != 0:
            print(style(menu_error(len(MOODS)), "yellow"))
            continue
        return mood if mood != 0 else None
