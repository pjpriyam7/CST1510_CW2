"""
loaders.py -Speeds up the Streamlit app by saving(caching) database results.
"""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.records import get_all_records
from app_model.schema import Schema


@st.cache_resource
def init_database():
    """Set up the database tables one time when the app first launches"""
    with closing(database.connect_database()) as conn:
        Schema(conn).create_all()
    return True


# ttl=300: the cached table expires after 5 minutes
@st.cache_data(ttl=300)
def load_repos():
    """Return the whole records table as a DataFrame (with a row_id column)."""
    with closing(database.connect_database()) as conn:
        return get_all_records(conn)