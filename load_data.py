"""
load_data.py - Week 10: fill the database from the files made earlier.

Order of work:
  1. create the users table
  2. copy DATA/raw.csv into the records table
  3. move any Week 9 users from DATA/users.txt into the users table

Safe to run again: the records table is rebuilt and users already moved are skipped.
Note: re-running it also removes any rows you added or edited in the database.

Run it:  python load_data.py
"""

from pathlib import Path
from app_model.db import connect_database
from app_model.records import count_records, load_csv
from app_model.schema import create_user_table
from app_model.users import migrate_users_file

DATA_FOLDER = Path(__file__).parent / "DATA"


def main():
    """Build the database."""
    conn = connect_database()
    try:
        create_user_table(conn)

        csv_file = DATA_FOLDER / "raw.csv"
        if csv_file.exists():
            load_csv(conn, csv_file)
            print(f"Loaded {count_records(conn)} rows into the records table.")
        else:
            print("DATA/raw.csv not found - run fetch_data.py first.")

        moved = migrate_users_file(conn, DATA_FOLDER / "users.txt")
        print(f"Moved {moved} user(s) from users.txt into the users table.")
    finally:
        conn.close()          # always close the connection, even if something above failed


if __name__ == "__main__":
    main()