"""
schema.py - Defines the tables in the database

Only table definitions live here. Reading and writing rows is done in
users.py, records.py and chat_history.py.
"""


class Schema:
    """Creates the database tables using one open connection."""

    USERS = """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user',
            totp_secret   TEXT
        )
    """

    CHAT_HISTORY = """
        CREATE TABLE IF NOT EXISTS chat_history (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT NOT NULL COLLATE NOCASE,
            role       TEXT NOT NULL,
            message    TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """

    # Every table the app needs. A new table is added here, and create_all() builds it.
    TABLES = (USERS, CHAT_HISTORY)

    def __init__(self, conn):
        """Keep the connection that the tables will be created on."""
        self.conn = conn

    def create_all(self):
        """Create every table that does not exist yet (safe to call on every run)."""
        for statement in self.TABLES:
            self.conn.execute(statement)
        self._add_missing_columns()
        self.conn.commit()

    def _add_missing_columns(self):
        """Add the 2FA column to a users table that was created before 2FA existed."""
        columns = [row[1] for row in self.conn.execute("PRAGMA table_info(users)")]
        if "totp_secret" not in columns:
            self.conn.execute("ALTER TABLE users ADD COLUMN totp_secret TEXT")