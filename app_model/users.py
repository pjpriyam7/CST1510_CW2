"""
users.py - Week 10: everything about users, stored in the database.

Layout of this file:
  1. password hashing (Week 9, unchanged)
  2. SQL jobs: create, read, update, delete
  3. register and login (return (True/False, message) so Streamlit can show the message)

Rule used throughout: values go into SQL with ? placeholders, never f-strings,
so a typed value can never be run as SQL (this stops SQL injection).
"""

import sqlite3
import bcrypt
from app_model.validators import MAX_PASSWORD_BYTES, PasswordPolicy, check_username
from app_model.chat_history import ChatHistory

policy = PasswordPolicy()
ROLES = ("user", "admin")


# ---- 1. passwords (Week 9) --------------------------------------------------

def generate_hash(password):
    """Turn a password into a salted bcrypt hash, returned as text."""
    # bcrypt works on bytes, so the text password is encoded first
    # gensalt() makes a new random salt each time, so the same password gives different hashes
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")        # back to text so it can be stored in the database


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash."""
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(encoded, hashed.encode("utf-8"))


# ---- 2. SQL: create, read, update, delete -------------------------------------

def _write(conn, sql, params):
    """Run one INSERT/UPDATE/DELETE, save it, and return how many rows it changed."""
    cur = conn.execute(sql, params)      # params fill the ? marks safely
    conn.commit()                        # without commit the change is lost when the connection closes
    return cur.rowcount


def add_user(conn, username, password_hash, role="user"):
    """INSERT one user. Raises sqlite3.IntegrityError if the username is taken."""
    _write(
        conn,
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )


def get_user(conn, username):
    """SELECT one user as (id, username, password_hash, role), or None if not found."""
    # Columns are named so the tuple order never depends on how the table was created
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def get_all_users(conn):
    """SELECT every user, as a list of (id, username, password_hash, role)."""
    return conn.execute("SELECT id, username, password_hash, role FROM users").fetchall()


def update_role(conn, username, new_role):
    """UPDATE one user's role. Returns rows changed (0 if no such user)."""
    # WHERE limits the change to this user; without it every user would be changed
    return _write(conn, "UPDATE users SET role = ? WHERE username = ?", (new_role, username))


def delete_user(conn, username):
    """DELETE one user. Returns rows deleted (0 if no such user)."""
    # WHERE limits the delete to this user; without it the whole table would be emptied
    return _write(conn, "DELETE FROM users WHERE username = ?", (username,))

def get_totp_secret(conn, username):
    """Return the user's 2FA secret, or None when 2FA is off."""
    row = conn.execute("SELECT totp_secret FROM users WHERE username = ?", (username,)).fetchone()
    return row[0] if row else None


def set_totp_secret(conn, username, secret):
    """Save a 2FA secret (or None to turn 2FA off). Returns rows changed."""
    return _write(conn, "UPDATE users SET totp_secret = ? WHERE username = ?", (secret, username))

# ---- 3. register and log in -----------------------------------------------------

def register_user(conn, username, password):
    """Validate and add a new user. Returns (True/False, message)."""
    username = username.strip()
    problem = check_username(username) or policy.first_problem(password)
    if problem:
        return False, problem
    try:
        # The UNIQUE rule on username makes the database refuse duplicates
        add_user(conn, username, generate_hash(password))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, "Registered. You can log in now."

def register_admins(conn, accounts):
    """Register {username: password} accounts as administrators. Returns how many were created.

    Only a brand-new account is promoted, so this can never turn an existing user into an admin.
    """
    created = 0
    for name, password in accounts.items():
        name = name.strip()
        ok, _ = register_user(conn, name, password)
        if ok:
            update_role(conn, name, "admin")
            created += 1
    return created

def register_many(conn, accounts):
    """Register several accounts from a {username: password} dictionary. Returns how many were new."""
    created = 0
    for name, password in accounts.items():
        ok, _ = register_user(conn, name, password)     # an existing or invalid account is skipped
        created += ok
    return created

def login_user(conn, username, password):
    """Check a username and password. Returns (True/False, message)."""
    user = get_user(conn, username.strip())
    # user[2] is the stored hash. Short-circuit "and": if user is None, checkpw is never called.
    if user is not None and is_valid_hash(password, user[2]):
        return True, "Welcome back!"
    # One message for both problems, so an attacker cannot tell which usernames exist
    return False, "Wrong username or password."


def migrate_users_file(conn, path):
    """Copy users from the Week 9 users.txt into the database. Returns how many were added."""
    if not path.exists():                # nothing to move on a fresh install
        return 0
    added = 0
    with open(path, "r") as file:
        for line in file:
            line = line.strip()
            if not line:                 # skip blank lines instead of crashing on them
                continue
            name, password_hash = line.split(",", 1)    # split on the first comma only
            if get_user(conn, name) is None:            # skip users already migrated
                add_user(conn, name, password_hash)
                added += 1
    return added


def change_password(conn, username, current_password, new_password):
    """Change a user's password after checking the current one. Returns (True/False, message)."""
    user = get_user(conn, username)
    # The current password is checked first, so a stranger at an open browser cannot change it
    if user is None or not is_valid_hash(current_password, user[2]):
        return False, "Your current password is wrong."
    problem = policy.first_problem(new_password)       # same rules as registering
    if problem:
        return False, problem
    if new_password == current_password:
        return False, "The new password must be different from the current one."
    _write(
        conn,
        "UPDATE users SET password_hash = ? WHERE username = ?",
        (generate_hash(new_password), user[1]),        # a new hash with a new random salt
    )
    return True, "Password changed."

# ---- administration -------------------------------------------------------------

def is_admin(conn, username):
    """True if this user is an administrator according to the database."""
    user = get_user(conn, username)
    return user is not None and user[3] == "admin"


def admin_set_role(conn, actor, target, new_role):
    """Change a user's role if the actor is an administrator. Returns (True/False, message)."""
    # The role is read from the database, not from the page, so a stale session cannot bypass it
    if not is_admin(conn, actor):
        return False, "Only administrators can change roles."
    if new_role not in ROLES:
        return False, "Unknown role."
    if actor.lower() == target.lower():
        return False, "You cannot change your own role."
    if update_role(conn, target, new_role) == 0:
        return False, "No such user."
    return True, f"{target} is now {new_role}."


def admin_delete_user(conn, actor, target):
    """Delete a user if the actor is an administrator. Returns (True/False, message)."""
    if not is_admin(conn, actor):
        return False, "Only administrators can delete users."
    if actor.lower() == target.lower():
        return False, "You cannot delete your own account."
    if delete_user(conn, target) == 0:
        return False, "No such user."
    ChatHistory(conn).clear(target)   # remove the deleted user's chats too
    return True, f"{target} was deleted."