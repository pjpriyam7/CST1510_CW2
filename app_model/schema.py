"""
schema.py - Defines the tables in the database

Only table definitions live here. Reading and writing rows is done in
users.py and records.py.
"""


class Schema:
    """Sets up the database tables using an active database connection"""

    USERS = """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user'
        )
    """

    #List of all tables the app needs
    TABLES = (USERS,)

    def __init__(self, conn):
        """Keep the connection that the tables will be created on."""
        self.conn = conn

    def create_all(self):
        """Create any missing tables in the database and save the changes"""
        for statement in self.TABLES:
            self.conn.execute(statement)
        self.conn.commit() 