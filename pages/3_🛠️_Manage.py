"""
Manage repositories: add, edit and delete records
Reads from the cached table. Any changes update the database directly
and clear the cache so other pages show the latest data.
"""

from contextlib import closing

import pandas as pd
import streamlit as st

from app_model.db import database
from app_model.loaders import load_repos
from app_model.records import add_record, delete_record, update_record
from app_model.session import require_login

st.set_page_config(page_title="Manage", page_icon="🛠️", layout="wide")
require_login()

st.title("🛠️ Manage the data")
st.info("💡 Tip: you can find a row's **row_id** on the Data page.")


def write(action, *args):
    """Run a database change and clear the cache so other pages update"""
    with closing(database.connect_database()) as conn:        
        result = action(conn, *args)                
    load_repos.clear()                               
    return result


def value_input(label, series, key):
    """Show the right input box for a column: whole number, decimal, or text."""
    if pd.api.types.is_integer_dtype(series):
        return st.number_input(label, value=0, step=1, key=key)
    if pd.api.types.is_float_dtype(series):
        return st.number_input(label, value=0.0, key=key)
    return st.text_input(label, key=key)


def show_row(df, row_id):
    """show the right input box based on the column's data type"""
    row = df[df["row_id"] == row_id]
    if row.empty:
        st.warning("No row has that id.")
        return False
    st.dataframe(row, hide_index=True)
    return True


# ---- load the cached repository table ----
try:
    df = load_repos()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

columns = [c for c in df.columns if c != "row_id"]    
add_tab, edit_tab, delete_tab = st.tabs(["➕ Add a row", "✏️ Edit a value", "🗑️ Delete a row"])

# ---- CREATE ----
with add_tab:
    with st.form("add_form"):                          
        values = {c: value_input(c, df[c], key=f"add_{c}") for c in columns}
        add_clicked = st.form_submit_button("Add row")
    if add_clicked:
        try:
            write(add_record, values)
            st.success("Done! Your new row has been added. ✅")
        except ValueError as error:                    
            st.error(str(error))

# ---- UPDATE ----
with edit_tab:
    edit_id = int(st.number_input("row_id (shown on the Data page)", min_value=1, step=1, key="edit_id"))
    if show_row(df, edit_id):
        column = st.selectbox("Column to change", columns, key="edit_col")
        new_value = value_input("New value", df[column], key=f"edit_value_{column}")
        if st.button("Save change"):
            if write(update_record, edit_id, column, new_value):    
                st.success("All set! The value has been updated. ✅")
            else:
                st.error("Can't find a row with that id. Check the Data page and try again.")

# ---- DELETE ----
with delete_tab:
    delete_id = int(st.number_input("row_id of the row to delete", min_value=1, step=1, key="delete_id"))
    if show_row(df, delete_id):
        sure = st.checkbox("Yes, I'm sure. Delete it for good")
        if st.button("Delete row", disabled=not sure):     
            if write(delete_record, delete_id):
                st.success("Deleted.")
            else:
                st.error("No row has that id.")