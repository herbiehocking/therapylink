# Generative AI acknowledgement:
# The majority of this code was written by the student author.
# ChatGPT (GPT-6.2, OpenAI, https://chatgpt.com/) was used
# primarily for guidance, hints, explanations of Python
# concepts, code review and debugging, as well as suggestions
# for individual code snippets during development.
# This acknowledgement was drafted by ChatGPT based on
# its conversations with the student author during the
# development of this project.

MOODS = {
    6: "Dark green (Very good)",
    5: "Light green (Good)",
    4: "Yellow (Okay)",
    3: "Orange (Low)",
    2: "Red (Bad)",
    1: "Dark red (Very bad)"
}

class ValidationError (Exception):
    pass


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text == "0":
            return None
        elif text == "":
            print ("The text field cannot be empty. Please try again.")
        else:
            return text

def ask_name(prompt, allow_empty=False):
    while True:
        name = input(prompt).strip()
        formatted_name = name.replace("-", "").replace(" ", "").replace("'", "")
        if name == "0":
            return None
        elif name == "" and allow_empty == True:
            return ""
        elif name == "" and allow_empty == False:
            print ("The text field cannot be empty. Please try again.")
        elif len(name) < 2 or len(name) > 30:
            print ("Your name must be between 2 and 30 characters. Please try again.")
        elif formatted_name.isalpha():
            return name
        else:
            print ("Your name can only include letters, spaces, hyphens, and apostrophes. Please try again.")

def ask_email(prompt, allow_empty=False):
    while True:
        email = input(prompt).strip()
        if email == "0":
            return None
        elif email == "" and allow_empty == True:
            return ""
        elif email == "" and allow_empty == False:
            print ("The text field cannot be empty. Please try again.")
        elif email.count("@") != 1:
            print ("Your email must have exactly one '@'.")
        elif " " in email or "\t" in email:
            print ("Your email cannot contain spaces. Please try again.")
        else:
            email_name, email_domain = email.split("@")
            if email_name == "" or email_domain == "":
                print ("Invalid email. Please try again.")
            elif "." not in email_domain or "" in email_domain.split("."):
                print("Invalid domain. Please try again.")
            else:
                return email

def ask_menu(options):
    for number, option in enumerate(options, start=1):
        print(number, option)
    print("0 Back")
    while True:
        choice = input("Select an option by typing its number: ")
        try:
            choice = int(choice)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if choice < 0 or choice > len(options):
            print("Please enter a valid number.")
            continue
        return choice


def ask_mood():
    colours = {
        6: "\u001b[32m",
        5: "\u001b[92m",
        4: "\u001b[93m",
        3: "\u001b[33m",
        2: "\u001b[91m",
        1: "\u001b[31m"
    }

    for number, option in MOODS.items():
        print(colours[number], number, option, "\u001b[0m")
    print ("0 Back")

    while True:
        mood = input("Select your mood by typing its number: ")
        try:
            mood = int(mood)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if mood == 0:
            return None
        elif mood not in MOODS:
            print("Please enter a valid number.")
            continue
        else:
            return mood