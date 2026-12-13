"""
main.py - Week 11: the home page, where users register and log in.

Run it:  streamlit run main.py     (from inside the CST1510_CW2 folder)

This page contains no bcrypt and no SQL. It calls register_user and login_user
from app_model.users and shows the message they return.
"""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.loaders import init_database
from app_model.session import init_session, log_in, log_out
from app_model.users import get_user, login_user, register_user

# set_page_config must be the first Streamlit command on the page
st.set_page_config(page_title="GitHub Repo Explorer", layout="wide")
init_database()          # make sure the users table exists (runs once per server run)
init_session()           # make sure the login values exist in st.session_state

st.title("GitHub Repo Explorer")

if st.session_state["logged_in"]:
    # ---- logged-in view ----
    st.success(f"You are logged in as {st.session_state['username']}.")
    st.write("Use the menu on the left: **Data**, **Dashboard** and **Manage**.")
    if st.button("Log out"):
        log_out()
        st.rerun()       # rerun straight away so the forms come back

else:
    # ---- logged-out view: two tabs ----
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        # A form waits for the button, so nothing runs while the user is still typing
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")   # type="password" hides the typing
            submitted = st.form_submit_button("Log in")

        if submitted:
            # The connection is opened only now, and closed again as soon as the block ends
            with closing(database.connect_database()) as conn:
                ok, message = login_user(conn, username, password)
                user = get_user(conn, username.strip()) if ok else None   # (id, username, hash, role)
            if ok:
                log_in(user[1], user[3])      # keep the name and role exactly as stored in the database
                st.rerun()
            else:
                st.error(message)

    with register_tab:
        with st.form("register_form"):
            new_name = st.text_input("Choose a username")
            new_password = st.text_input("Choose a password (8+ characters)", type="password")
            confirm = st.text_input("Confirm password", type="password")
            registered = st.form_submit_button("Register")

        if registered:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                with closing(database.connect_database()) as conn:
                    ok, message = register_user(conn, new_name, new_password)
                (st.success if ok else st.error)(message)    # pick the green or red box