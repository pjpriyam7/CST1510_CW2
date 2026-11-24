from pathlib import Path
import bcrypt

# Locate the users file inside DATA
USERS_FILE = Path(__file__).parent / "DATA" / "users.txt"


def generate_hash(password):
    """Convert a password into a bcrypt hash."""
    #Converting the password into bytes
    byte_password = password.encode("utf-8")
    #Generating a random salt
    salt = bcrypt.gensalt()
    #Hashing the password using the salt
    hashed = bcrypt.hashpw(byte_password, salt)

    #returning the hash as text
    return hashed.decode("utf-8")


def is_valid_hash(password, hashed):
    """Check whether a password matches its stored hash."""
    #Compare the password with the stored hash
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed.encode("utf-8")
    )

def user_exists(username, path=USERS_FILE):
    """Check whether a username is already registered."""
    # Check if the users file exists
    if not path.exists():
        return False
    # Search through the registered users
    with open(path, "r") as file:
        for line in file:
            stored_name, _ = line.strip().split(",", 1)
            # Compare usernames without case sensitivity
            if stored_name.lower() == username.lower():
                return True
    return False

def register_user(username, password, path=USERS_FILE):
    """Register a user and return a status and message."""
    #Remove unnecessary spaces from the username
    username = username.strip()

    #Validate the username
    if username == "" or "," in username:
        return False, "Username cannot be empty or contain a comma."

    # Require at least 8 characters
    if len(password) < 8:
        return False, "Password must be at least 8 characters."

    #Prevent duplicate usernames
    if user_exists(username, path):
        return False, "That username is already taken."

    #Create the DATA folder if needed
    path.parent.mkdir(parents=True, exist_ok=True)

    #Save the username and hashed password
    with open(path, "a") as file:
        file.write(f"{username},{generate_hash(password)}\n")

    return True, "Registered. You can log in now."


def login_user(username, password, path=USERS_FILE):
    """Check a user's login details."""
    # Check if the users file exists
    if path.exists():
        with open(path, "r") as file:
            for line in file:
                stored_name, stored_hash = line.strip().split(",", 1)

                #Find matching username
                if stored_name.lower() == username.strip().lower():

                    # Verify the password against its hash
                    if is_valid_hash(password, stored_hash):
                        return True, "Welcome back!"
                    break
    #output message for login failure
    return False, "Wrong username or password."


def main():
    """Display the registration and login menu."""
    # Keep displaying the menu until the user exits
    while True:
        print("\n1. Register\n2. Log in\n3. Exit")
        choice = input("> ")

        #Exit program
        if choice == "3":
            print("Goodbye!")
            break

        #Handle registration or login
        if choice in ("1", "2"):
            name = input("Username: ")
            password = input("Password: ")
            if choice == "1":
                ok, message = register_user(name, password)
            else:
                ok, message = login_user(name, password)

            #Display result
            print(("OK: " if ok else "NO: ") + message)


# Run the menu only when this file is executed directly
if __name__ == "__main__":
    main()

