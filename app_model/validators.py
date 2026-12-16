"""
Rules for checking new usernames and passwords.
Kept separate so both the UI and backend can use the exact checks.
"""
import re
import string

#Usernames must be 3-20 characters(letters,numbers,dots or underscores)
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,20}$")
MAX_PASSWORD_BYTES = 72 #bcrypt's limit


def check_username(username):
    """Check if the username is valid. Returns an error message or None if it is good"""
    if not USERNAME_PATTERN.fullmatch(username):
        return "Username must be 3-20 characters: letters, numbers, . _ or -"
    return None


class PasswordPolicy:
    """handles password rules and rates how strong the password is"""

    def __init__(self, min_length=8):
        """Set the minimum required length for a password."""
        self.min_length = min_length

    def checks(self, password):
        """check each password rule and return a list of (rule description, True/False)"""
        return [
            (f"At least {self.min_length} characters", len(password) >= self.min_length),
            ("An uppercase letter", any(c.isupper() for c in password)),
            ("A lowercase letter", any(c.islower() for c in password)),
            ("A number", any(c.isdigit() for c in password)),
                        ("A special character (! @ # $ % ...)", any(c in string.punctuation for c in password)),
        ]

    def is_valid(self, password):
        """Return True if the password passes all required rules"""
        return self.first_problem(password) is None

    def first_problem(self, password):
        """Return a message for the first problem, or None if valid"""
        if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
            return "Password is too long."
        for rule, passed in self.checks(password):
            if not passed:
                return f"Password needs: {rule.lower()}."
        return None

    def strength(self, password):
        """Rate the password as Weak, Good or Strong, with a score out of 6."""
        points = sum(passed for _, passed in self.checks(password))   # up to 5, one per rule
        points += len(password) >= 12                                 # a sixth point for length
        label = "Weak" if points < 4 else "Strong" if points == 6 else "Good"
        return label, points / 6