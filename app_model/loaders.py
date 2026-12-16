"""
loaders.py - Sets up the database and caches results to speed up the app.
"""

from contextlib import closing
from pathlib import Path

import streamlit as st

from app_model.db import database
from app_model.records import get_all_records, load_csv
from app_model.schema import Schema
from app_model.users import register_user, update_role

CSV_PATH = Path(__file__).parent.parent / "DATA" / "raw.csv"


def create_admin(conn):
    """Create the admin account named in secrets, if it does not exist yet."""
    try:
        name, password = st.secrets["ADMIN_USERNAME"], st.secrets["ADMIN_PASSWORD"]
    except Exception:      # no admin set in secrets
        return
    created, _ = register_user(conn, name, password)
    if created:
        update_role(conn, name, "admin")


@st.cache_resource
def init_database():
    """Create the tables, load the data and create the admin when the app starts."""
    with closing(database.connect_database()) as conn:
        Schema(conn).create_all()
        found = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'records'").fetchone()
        if not found:
            load_csv(conn, CSV_PATH)
        create_admin(conn)
    return True


# ttl=300: the cached table expires after 5 minutes
@st.cache_data(ttl=300)
def load_repos():
    """Return the whole records table as a DataFrame (with a row_id column)."""
    with closing(database.connect_database()) as conn:
        return get_all_records(conn)