"""User classes for TherapyLink: the admin, patients and mental health and
wellbeing practitioners (MHWPs)."""


class User:
    """A person who can log in to TherapyLink."""

    role = "user"

    def __init__(self, username, password, first_name, last_name, email,
                 disabled=False):
        """Store the details shared by every kind of user."""
        self.username = username
        self.password = password
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.disabled = disabled

    def full_name(self):
        """Return the user's first and last name."""
        return f"{self.first_name} {self.last_name}"

    def check_password(self, password):
        """Return True if the given password matches this user's password."""
        return self.password == password

    def to_dict(self):
        """Return the user as a dictionary that can be saved as JSON."""
        return {
            "username": self.username,
            "password": self.password,
            "role": self.role,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "disabled": self.disabled,
        }

    @classmethod
    def from_dict(cls, data):
        """Build the right kind of user (Admin, Patient or MHWP) from a saved
        dictionary."""
        role = data.get("role")
        if role not in USER_CLASSES:
            raise ValueError(f"Unknown role for user "
                             f"{data.get('username')!r}: {role!r}")
        try:
            return USER_CLASSES[role]._from_dict(data)
        except KeyError as e:
            raise ValueError(f"User {data.get('username')!r} is missing the "
                             f"field {e}")

    @classmethod
    def _from_dict(cls, data):
        """Build a user of this class from the shared fields."""
        return cls(data["username"], data["password"], data["first_name"],
                   data["last_name"], data["email"],
                   data.get("disabled", False))

    def __str__(self):
        """Return the name, username and role, e.g. 'Amelia Hughes
        (patient1, patient)'."""
        return f"{self.full_name()} ({self.username}, {self.role})"


class Admin(User):
    """The administrator, who manages patients and MHWPs."""

    role = "admin"


class MHWP(User):
    """A mental health and wellbeing practitioner."""

    role = "mhwp"


class Patient(User):
    """A patient, who may be allocated to one MHWP."""

    role = "patient"

    def __init__(self, username, password, first_name, last_name, email,
                 emergency_email, mhwp=None, disabled=False):
        """Store the shared details plus the emergency contact and the
        allocated MHWP's username."""
        super().__init__(username, password, first_name, last_name, email,
                         disabled)
        self.emergency_email = emergency_email
        self.mhwp = mhwp

    def to_dict(self):
        """Return the patient as a dictionary, including the emergency contact
        and MHWP."""
        data = super().to_dict()
        data["emergency_email"] = self.emergency_email
        data["mhwp"] = self.mhwp
        return data

    @classmethod
    def _from_dict(cls, data):
        """Build a patient from a saved dictionary."""
        return cls(data["username"], data["password"], data["first_name"],
                   data["last_name"], data["email"], data["emergency_email"],
                   data.get("mhwp"),
                   data.get("disabled", False))


# Maps each saved role to its class; each role string is written only once,
# in its class
USER_CLASSES = {cls.role: cls for cls in (Admin, MHWP, Patient)}
