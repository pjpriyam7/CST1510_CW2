"""administrators only: view users, change roles, delete users."""

from contextlib import closing

import pandas as pd
import streamlit as st

from app_model.db import database
from app_model.session import require_admin
from app_model.users import ROLES, admin_delete_user, admin_set_role, get_all_users

st.set_page_config(page_title="Admin", page_icon="🛡️", layout="wide")
require_admin()

st.title("🛡️ Administration")
me = st.session_state["username"]


def load_users(conn):
    """All users as a table, without the password hashes."""
    rows = get_all_users(conn)
    table = pd.DataFrame(rows, columns=["id", "username", "password_hash", "role"])
    return table.drop(columns="password_hash")


with closing(database.connect_database()) as conn:
    others = [name for name in load_users(conn)["username"] if name.lower() != me.lower()]
    role_tab, delete_tab = st.tabs(["Change a role", "Delete a user"])

    with role_tab:
        if not others:
            st.info("There are no other users yet.")
        else:
            target = st.selectbox("User", others, key="role_user")
            new_role = st.selectbox("New role", ROLES, key="role_value")
            if st.button("Change role"):
                ok, message = admin_set_role(conn, me, target, new_role)
                (st.success if ok else st.error)(message)

    with delete_tab:
        if not others:
            st.info("There are no other users yet.")
        else:
            doomed = st.selectbox("User to delete", others, key="delete_user")
            sure = st.checkbox("Yes, delete this account for good")
            if st.button("Delete user", disabled=not sure):
                ok, message = admin_delete_user(conn, me, doomed)
                (st.success if ok else st.error)(message)

    users = load_users(conn)    # read again so the table shows any change made above

c1, c2 = st.columns(2)
c1.metric("Users", len(users))
c2.metric("Administrators", int((users["role"] == "admin").sum()))
st.dataframe(users, hide_index=True)