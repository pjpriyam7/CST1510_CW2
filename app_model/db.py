"""
db.py - It stores the location of the database file.

Other files use the shared 'database' object below instead of opening the file directly.
That way, if the file ever moves, the path is only updated here.
"""

import sqlite3
from pathlib import Path

# Build the path to DATA/app.db starting from this file's project folder
DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"


class Database:
    """Manages connections to the SQLite database file"""

    def __init__(self, path=DB_PATH):
        """Save the file path"""
        self.path = Path(path)

    def connect_database(self):
        """Create the DATA folder if it does not exist,then open and return the database"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.path)


# One shared object, created once and imported by the rest of the project
database = Database()