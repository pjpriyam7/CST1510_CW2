"""
db.py - Week 10: the one place that knows where the database file is.

Every other module calls connect_database() instead of opening the file itself,
so if the location ever changes, only this file needs editing.
"""

import sqlite3
from pathlib import Path

#DATA/app.db, found relative to this file so it works from any terminal folder
# __file__ is app_model/db.py, so .parent.parent is the project root.
DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"


def connect_database(path=DB_PATH):
    """Open the database (creating the file if needed) and return the connection."""
    #Create the DATA folder if it does not exist
    # parents=True also creates any missing parent folders
    # exist_ok avoids an error if DATA exists
    path.parent.mkdir(parents=True, exist_ok=True)

    #Connect to the SQLite database
    return sqlite3.connect(path)