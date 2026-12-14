"""main.py - RepoInsight home page: register and log in."""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.loaders import init_database
from app_model.session import init_session, log_in, log_out
from app_model.users import get_user, login_user, register_user
from app_model.validators import PasswordPolicy, check_username

st.set_page_config(page_title="RepoInsight", layout="wide")
init_database()
init_session()

policy = PasswordPolicy()

st.title("RepoInsight")

if st.session_state["logged_in"]:
    st.success(f"Welcome back, {st.session_state['username']}!")
    st.write("Use the menu on the left: **Data**, **Dashboard** and **Manage**.")
    if st.button("Log out"):
        log_out()
        st.rerun()

else:
    # side columns push the forms into the middle of the page
    _, centre, _ = st.columns([1, 2, 1])

    with centre:
        login_tab, register_tab = st.tabs(["Log in", "Register"])

        with login_tab:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Your username")
                password = st.text_input("Password", type="password", placeholder="Your password", max_chars=72)
                submitted = st.form_submit_button("Log in")

            if submitted:
                with st.spinner("Checking your details..."):
                    with closing(database.connect_database()) as conn:
                        ok, message = login_user(conn, username, password)
                        user = get_user(conn, username.strip()) if ok else None
                if ok:
                    log_in(user[1], user[3])
                    st.rerun()
                else:
                    st.error(message)

        with register_tab:
            new_name = st.text_input("Choose a username", placeholder="3-20 letters or numbers", key="reg_name")
            new_password = st.text_input("Choose a password", type="password", key="reg_password", max_chars=72)
            confirm = st.text_input("Confirm password", type="password", key="reg_confirm", max_chars=72)

            label, fraction = policy.strength(new_password)
            st.progress(fraction, text=f"Password strength: {label}")
            for rule, passed in policy.checks(new_password):
                st.write(("✅ " if passed else "⬜ ") + rule)

            matches = new_password == confirm
            if confirm and not matches:
                st.caption("The two passwords do not match yet.")
            if new_name and check_username(new_name):
                st.caption(check_username(new_name))

            # The button stays greyed out until every rule is met
            ready = policy.is_valid(new_password) and matches and check_username(new_name) is None
            if st.button("Create account", disabled=not ready, type="primary"):
                with st.spinner("Creating your account..."):
                    with closing(database.connect_database()) as conn:
                        ok, message = register_user(conn, new_name, new_password)
                (st.success if ok else st.error)(message)