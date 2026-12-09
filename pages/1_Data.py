"""
pages/1_Data.py - Week 11: look at the repositories, search, filter and sort them.

The table comes from the cached load_repos(), so filtering and sorting never touch
the database. Only the search box does, through search_records (SQL LIKE with a ? placeholder).
"""

from contextlib import closing

import streamlit as st

from app_model.db import connect_database
from app_model.loaders import load_repos
from app_model.records import search_records
from app_model.session import require_login

st.set_page_config(page_title="Data", layout="wide")   # must be the first Streamlit command
require_login()                                         # logged-out visitors stop here

st.title("Data")

STARS = "stargazers_count"      # the number column used for the slider and the default sort
ISSUES = "open_issues_count"

# ---- load the full table (cached) ----
try:
    full = load_repos()
except Exception:               # the records table does not exist yet
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

# ---- search (main area) ----
# row_id is added by our query, so it is not a real column and is left out of the search choices
search_columns = [c for c in full.columns if c != "row_id"]
left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", search_columns)
search_text = right.text_input("Contains")

if search_text:
    # The database is opened only when the user actually searches
    with closing(connect_database()) as conn:
        df = search_records(conn, search_column, search_text)
else:
    df = full                   # no search: reuse the cached table, no database call

# ---- filters (sidebar) ----
st.sidebar.header("Filters")

# Options are built from the data itself, not typed by hand
languages = sorted(full["language"].dropna().unique())
chosen_languages = st.sidebar.multiselect("Languages", languages, default=languages)

# Start with the language condition; each extra filter below is combined with &=
mask = df["language"].isin(chosen_languages)

# Slider bounds come from the full table so the slider does not jump while searching
low, high = int(full[STARS].min()), int(full[STARS].max())
if low < high:                  # a slider needs two different ends
    chosen_stars = st.sidebar.slider("Stars", low, high, (low, high))
    mask &= df[STARS].between(*chosen_stars)

only_with_issues = st.sidebar.checkbox("Only repositories with open issues")
if only_with_issues:
    mask &= df[ISSUES] > 0

df = df[mask]                   # filter ONCE with the combined mask

# Always handle the empty case: a table of nothing is confusing
if df.empty:
    st.warning("No repositories match these filters.")
    st.stop()

# ---- sort ----
sort_column = st.selectbox("Sort by", df.columns, index=list(df.columns).index(STARS))
largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)

# ---- show ----
c1, c2 = st.columns(2)
c1.metric("Rows matched", len(df))
c2.metric("Out of", len(full))

st.dataframe(df, hide_index=True)     # interactive: click a header to sort

# Offer the filtered table as a CSV file (encode turns the text into bytes for the download)
st.download_button(
    "Download this table as CSV",
    df.to_csv(index=False).encode("utf-8"),
    file_name="github_repos.csv",
    mime="text/csv",
)

with st.expander("What do the columns mean?"):
    st.write(
        "- **row_id**: the number used on the Manage page\n"
        "- **stargazers_count**: how many people starred the repository\n"
        "- **forks_count**: how many copies were made\n"
        "- **open_issues_count**: unresolved issues and pull requests\n"
        "- **size**: repository size in kilobytes\n"
        "- **created_at**: when the repository was created"
    )