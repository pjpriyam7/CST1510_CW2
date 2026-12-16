"""
session.py - Week 11: remember who is logged in.

Streamlit re-runs the whole script on every click, so normal variables are forgotten.
st.session_state is a dictionary that survives reruns (one per browser tab),
so the login is stored there.
"""

import streamlit as st

# The values of a logged-out visitor, kept in one place so all three functions agree
_LOGGED_OUT = {"logged_in": False, "username": "", "role": ""}


def init_session():
    """Create the login values the first time only; existing values are left alone."""
    for key, value in _LOGGED_OUT.items():
        st.session_state.setdefault(key, value)


def log_in(username, role):
    """Mark the user as logged in (called after login_user succeeds)."""
    st.session_state.update(logged_in=True, username=username, role=role)


def log_out():
    """Forget the user and anything private that belongs to them."""
    st.session_state.update(_LOGGED_OUT)
    for key in ("chat", "setup_secret", "awaiting_code", "code_attempts"):
        st.session_state.pop(key, None)


def require_login():
    """
    Put this at the top of every protected page.
    A logged-out visitor sees a warning and the page stops before any data is shown.
    """
    init_session()
    # .get(..., False) is safe even if the key does not exist yet (a first visit would raise KeyError with [])
    if not st.session_state.get("logged_in", False):
        st.warning("Please log in first: go to the Home page and log in.")
        st.stop()      # nothing below this line runs for a logged-out user
    st.sidebar.write(f"Logged in as **{st.session_state['username']}**")

def require_admin():
    """Protect an admin-only page: log-in check first, then stop unless the role is admin."""
    require_login()
    if st.session_state.get("role") != "admin":
        st.error("This page is for administrators only.")
        st.stop()