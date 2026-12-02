"""
schema.py - Week 10: the structure (tables) of the database.

Only table definitions live here-->Reading and writing rows done in
users.py and records.py.
"""


def create_user_table(conn):
    """Create the users table if it does not exist yet (safe to call every run)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,   -- unique number given by SQLite
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE, -- 'Anna' and 'anna' count as the same
            password_hash TEXT NOT NULL,                       -- the bcrypt hash, never the password
            role          TEXT DEFAULT 'user'                  -- 'user' unless set otherwise
        )
    """)
    conn.commit()