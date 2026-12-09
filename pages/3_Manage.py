"""
pages/3_Manage.py - Week 11: add, edit and delete repositories.

Reading uses the cached table. Every change goes through add_record /
update_record / delete_record (? placeholders, WHERE rowid = ?), and then
the cache is cleared so the Data and Dashboard pages show the new data.
"""

from contextlib import closing

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.loaders import load_repos
from app_model.records import add_record, delete_record, update_record
from app_model.session import require_login

st.set_page_config(page_title="Manage", layout="wide")
require_login()

st.title("Manage the data")


def write(action, *args):
    """Run ONE database change, then drop the cached table so every page sees it."""
    with closing(connect_database()) as conn:        # opened only when there is a change to save
        result = action(conn, *args)                 # action is add_record, update_record or delete_record
    load_repos.clear()                               # the next load_repos() call reads the fresh table
    return result


def value_input(label, series, key):
    """Show the right input box for a column: whole number, decimal, or text."""
    if pd.api.types.is_integer_dtype(series):
        return st.number_input(label, value=0, step=1, key=key)
    if pd.api.types.is_float_dtype(series):
        return st.number_input(label, value=0.0, key=key)
    return st.text_input(label, key=key)


def show_row(df, row_id):
    """Show the row with this row_id so the user can see what they are about to change."""
    row = df[df["row_id"] == row_id]
    if row.empty:
        st.warning("No row has that id.")
        return False
    st.dataframe(row, hide_index=True)
    return True


# ---- load (cached) ----
try:
    df = load_repos()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

columns = [c for c in df.columns if c != "row_id"]    # the real table columns, no database call needed
add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

# ---- CREATE ----
with add_tab:
    with st.form("add_form"):                          # nothing runs until the button is pressed
        # one input box per column, chosen from the data's own types; key= keeps every widget unique
        values = {c: value_input(c, df[c], key=f"add_{c}") for c in columns}
        add_clicked = st.form_submit_button("Add row")
    if add_clicked:
        try:
            write(add_record, values)
            st.success("Row added.")
        except ValueError as error:                    # e.g. an unknown column name
            st.error(str(error))

# ---- UPDATE ----
with edit_tab:
    edit_id = int(st.number_input("row_id (shown on the Data page)", min_value=1, step=1, key="edit_id"))
    if show_row(df, edit_id):
        column = st.selectbox("Column to change", columns, key="edit_col")
        # the key includes the column name, so the box resets when another column is chosen
        new_value = value_input("New value", df[column], key=f"edit_value_{column}")
        if st.button("Save change"):
            if write(update_record, edit_id, column, new_value):    # returns rows changed: 0 counts as False
                st.success("Updated.")
            else:
                st.error("No row has that id.")

# ---- DELETE ----
with delete_tab:
    delete_id = int(st.number_input("row_id of the row to delete", min_value=1, step=1, key="delete_id"))
    if show_row(df, delete_id):
        sure = st.checkbox("Yes, delete it for good")
        if st.button("Delete row", disabled=not sure):     # stays greyed out until the box is ticked
            if write(delete_record, delete_id):
                st.success("Deleted.")
            else:
                st.error("No row has that id.")