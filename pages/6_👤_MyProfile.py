"""pages/5_Profile.py - your account details, change password and two-factor authentication (2FA)."""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.session import require_login
from app_model.two_factor import two_factor
from app_model.users import change_password, get_totp_secret, set_totp_secret

st.set_page_config(page_title="Profile", page_icon="👤", layout="wide")
require_login()

st.title("👤 Profile")
me = st.session_state["username"]
st.write(f"**Username:** {me}")
st.write(f"**Role:** {st.session_state['role']}")

# ---- change password ----
st.subheader("Change password")
with st.form("password_form", clear_on_submit=True):
    current = st.text_input("Current password", type="password", max_chars=72, key="cp_current")
    new = st.text_input("New password", type="password", max_chars=72, key="cp_new")
    again = st.text_input("Confirm new password", type="password", max_chars=72, key="cp_confirm")
    change_clicked = st.form_submit_button("Change password")

if change_clicked:
    if new != again:
        st.error("The two new passwords do not match.")
    else:
        with st.spinner("Updating your password..."):
            with closing(database.connect_database()) as conn:
                ok, message = change_password(conn, me, current, new)
        (st.success if ok else st.error)(message)

# ---- two-factor authentication ----
st.subheader("Two-factor authentication (2FA)")
with closing(database.connect_database()) as conn:
    secret = get_totp_secret(conn, me)

if secret:
    st.success("2FA is ON. You need a code from Google Authenticator each time you log in.")
    off_code = st.text_input("Enter a current code to turn 2FA off", max_chars=6, key="off_code")
    if st.button("Turn off 2FA"):
        if two_factor.verify(secret, off_code):
            with closing(database.connect_database()) as conn:
                set_totp_secret(conn, me, None)
            st.rerun()
        else:
            st.error("That code is not correct.")

elif "setup_secret" not in st.session_state:
    st.info("2FA is OFF. Turn it on to protect your account with a code from your phone.")
    if st.button("Set up 2FA"):
        # The new secret stays in the session until the user proves the app works
        st.session_state["setup_secret"] = two_factor.new_secret()
        st.rerun()

else:
    pending = st.session_state["setup_secret"]
    st.write("1. Install **Google Authenticator** on your phone.")
    st.write("2. In the app, tap **+** and choose **Scan a QR code**.")
    st.image(two_factor.qr_png(two_factor.uri(pending, me)), width=250)
    with st.expander("Cannot scan? Type this key into the app instead"):
        st.code(pending)
    st.write("3. Enter the 6-digit code the app shows to finish.")
    on_code = st.text_input("Code", max_chars=6, key="on_code")
    if st.button("Confirm and turn on 2FA"):
        if two_factor.verify(pending, on_code):
            with closing(database.connect_database()) as conn:
                set_totp_secret(conn, me, pending)
            st.session_state.pop("setup_secret")
            st.rerun()
        else:
            st.error("That code is not correct. Check the code and try again.")
    if st.button("Cancel"):
        st.session_state.pop("setup_secret")
        st.rerun()