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


# ---- 1. passwords (Week 9) --------------------------------------------------

def generate_hash(password):
    """Turn a password into a salted bcrypt hash, returned as text."""
    # bcrypt works on bytes, so the text password is encoded first
    # gensalt() makes a new random salt each time, so the same password gives different hashes
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")        # back to text so it can be stored in the database


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash (password first, hash second)."""
    # checkpw re-hashes the password using the salt stored inside the hash and compares
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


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


# ---- 3. register and log in -----------------------------------------------------

def register_user(conn, username, password):
    """Validate and add a new user. Returns (True/False, message)."""
    username = username.strip()          # remove accidental spaces
    if username == "":
        return False, "Username cannot be empty."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    try:
        # Only the hash is stored. The UNIQUE rule on username makes the database
        # refuse duplicates, which is safer than checking first and then inserting.
        add_user(conn, username, generate_hash(password))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, "Registered. You can log in now."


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