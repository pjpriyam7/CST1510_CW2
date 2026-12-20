"""
loaders.py - Sets up the database and caches results to speed up the app.
"""

from contextlib import closing
from pathlib import Path

import streamlit as st

from app_model.db import database
from app_model.records import get_all_records, load_csv
from app_model.schema import Schema
from app_model.users import register_admins, register_many

CSV_PATH = Path(__file__).parent.parent / "DATA" / "raw.csv"


def create_admins(conn):
    """Create the administrator accounts listed under [ADMINS] in secrets, if they do not exist yet."""
    try:
        accounts = dict(st.secrets["ADMINS"])
    except Exception:      # no admins in secrets
        return
    register_admins(conn, accounts)


def create_demo_users(conn):
    """Create the sample users listed under [DEMO_USERS] in secrets, so the Admin page has users to manage."""
    try:
        accounts = dict(st.secrets["DEMO_USERS"])
    except Exception:      # no demo users in secrets
        return
    register_many(conn, accounts)


@st.cache_resource
def init_database():
    """Create the tables, load the data, and create the admins and sample users when the app starts."""
    with closing(database.connect_database()) as conn:
        Schema(conn).create_all()
        found = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'records'").fetchone()
        if not found:
            load_csv(conn, CSV_PATH)
        create_admins(conn)
        create_demo_users(conn)
    return True


# ttl=300: the cached table expires after 5 minutes
@st.cache_data(ttl=300)
def load_repos():
    """Return the whole records table as a DataFrame (with a row_id column)."""
    with closing(database.connect_database()) as conn:
        return get_all_records(conn)