"""
loaders.py - Week 11: shared, cached access to the database for the Streamlit pages.

Streamlit re-runs a page's script on every click. Without caching, each rerun would
reopen the database and re-read every row. Two cache types are used here:

  st.cache_resource - keep ONE shared object / run something ONCE per server run
  st.cache_data     - remember a function's RETURN VALUE (a DataFrame here)
"""
from contextlib import closing

import streamlit as st

#sharing utilities  in modules--> DRY principle
from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.schema import create_user_table


@st.cache_resource
def init_database():
    """Create the users table once per server run (not on every click)."""
    with closing(connect_database()) as conn:      # closing() always calls conn.close()
        create_user_table(conn)
    return True        # the return value is cached, so the body above does not run again


# ttl=300 means the cached table expires after 5 minutes. That is a safety net, for example
# if load_data.py is run in a terminal while the app is open.
@st.cache_data(ttl=300)
def load_repos():
    """Return the whole records table as a DataFrame (with a row_id column).

    Failures are not cached, so if the table does not exist yet, the pages can catch the
    error, and loading works as soon as load_data.py has been run.
    """
    with closing(connect_database()) as conn:
        return get_all_records(conn)