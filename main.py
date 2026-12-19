"""main.py - RepoInsight home page: register and log in (with optional 2FA)."""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.loaders import init_database
from app_model.session import init_session, log_in, log_out
from app_model.two_factor import two_factor
from app_model.users import get_totp_secret, get_user, login_user, register_user
from app_model.validators import PasswordPolicy, check_username

MAX_CODE_TRIES = 5      # wrong 2FA codes allowed before the person must log in again

# One colour per strength level: red is weak, orange is good, green is strong
STRENGTH_COLOURS = {"Weak": "red", "Good": "orange", "Strong": "green"}    # names Streamlit understands

st.set_page_config(page_title="RepoInsight", page_icon="🔎", layout="wide")
init_database()
init_session()

policy = PasswordPolicy()


def show_banner():
    """The title at the top of the front page, in colour."""
    st.title(":blue[📊 RepoInsight]")
    st.caption("Explore GitHub repositories: data, charts, health scores and an AI analyst.")


def strength_bar(label, fraction):
    """A bar for how strong the password is, with the level written in its colour."""
    st.progress(fraction)
    st.markdown(f"Password strength: :{STRENGTH_COLOURS[label]}[**{label}**]")


def show_rules(password):
    """The password rules: grey before typing, then green when met and red when not."""
    for rule, passed in policy.checks(password):
        rule = rule.replace("$", "\\$")        # a dollar sign would start a formula in Markdown
        if not password:
            st.markdown(f"⬜ {rule}")
        elif passed:
            st.markdown(f":green[✅ {rule}]")
        else:
            st.markdown(f":red[❌ {rule}]")


def code_step():
    """Second login step: the password was right, now ask for the authenticator code."""
    name = st.session_state["awaiting_code"]
    st.subheader("Two-factor authentication")
    st.write(f"Enter the 6-digit code from Google Authenticator for **{name}**.")

    with st.form("code_form"):
        code = st.text_input("Code", max_chars=6)
        submitted = st.form_submit_button("Verify")
    if st.button("Back to login"):
        st.session_state.pop("awaiting_code", None)
        st.rerun()

    if submitted:
        with closing(database.connect_database()) as conn:
            secret = get_totp_secret(conn, name)
            user = get_user(conn, name)
        if two_factor.verify(secret, code):
            # Only now is the person logged in: the password AND the code were right
            st.session_state.pop("awaiting_code", None)
            st.session_state.pop("code_attempts", None)
            log_in(user[1], user[3])
            st.rerun()
        tries = st.session_state.get("code_attempts", 0) + 1
        st.session_state["code_attempts"] = tries
        if tries >= MAX_CODE_TRIES:
            st.session_state.pop("awaiting_code", None)
            st.session_state.pop("code_attempts", None)
            st.session_state["login_notice"] = "Too many wrong codes. Please log in again."
            st.rerun()
        st.error(f"That code is not correct. {MAX_CODE_TRIES - tries} tries left.")


show_banner()

if st.session_state["logged_in"]:
    st.success(f"Welcome back, {st.session_state['username']}!")
    st.write("Use the menu on the left: **Data**, **Dashboard**, **Manage**, **Ask AI** and **Profile**.")
    if st.button("Log out"):
        log_out()
        st.rerun()

else:
    st.write("")
    f1, f2, f3 = st.columns(3)
    f1.info("📊 **Dashboard**  \nCharts and filters for every repository")
    f2.success("🤖 **Ask AI**  \nAsk questions and get charts back")
    f3.warning("🩺 **Repo Health**  \nA colour-coded score for each repository")

    # side columns push the forms into the middle of the page
    _, centre, _ = st.columns([1, 2, 1])

    with centre:
        if st.session_state.get("awaiting_code"):
            code_step()
            st.stop()

        notice = st.session_state.pop("login_notice", None)
        if notice:
            st.warning(notice)

        login_tab, register_tab = st.tabs(["Log in", "Register"])

        with login_tab:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Your username")
                password = st.text_input("Password", type="password", placeholder="Your password")
                submitted = st.form_submit_button("Log in")

            if submitted:
                with st.spinner("Checking your details..."):
                    with closing(database.connect_database()) as conn:
                        ok, message = login_user(conn, username, password)
                        user = get_user(conn, username.strip()) if ok else None
                        secret = get_totp_secret(conn, user[1]) if ok else None
                if ok and secret:
                    # Password is right but 2FA is on: ask for the code before logging in
                    st.session_state["awaiting_code"] = user[1]
                    st.rerun()
                elif ok:
                    log_in(user[1], user[3])
                    st.rerun()
                else:
                    st.error(message)

        with register_tab:
            new_name = st.text_input("Choose a username", placeholder="3-20 letters or numbers", key="reg_name")
            new_password = st.text_input("Choose a password", type="password", key="reg_password", max_chars=72)
            confirm = st.text_input("Confirm password", type="password", key="reg_confirm", max_chars=72)

            label, fraction = policy.strength(new_password)
            strength_bar(label, fraction)
            show_rules(new_password)

            matches = new_password == confirm
            if confirm and not matches:
                st.markdown(":red[The two passwords do not match yet.]")
            elif confirm and matches:
                st.markdown(":green[The passwords match.]")
            if new_name and check_username(new_name):
                st.markdown(f":red[{check_username(new_name)}]")

            # The button stays greyed out until every rule is met
            ready = policy.is_valid(new_password) and matches and check_username(new_name) is None
            if st.button("Create account", disabled=not ready, type="primary"):
                with st.spinner("Creating your account..."):
                    with closing(database.connect_database()) as conn:
                        ok, message = register_user(conn, new_name, new_password)
                (st.success if ok else st.error)(message)