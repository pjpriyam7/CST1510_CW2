"""
Data Explorer page: view, search, filter and sort saved repositories
Uses cached data for fast filtering and sorting
"""

from contextlib import closing

import streamlit as st

from app_model.db import database
from app_model.loaders import load_repos
from app_model.records import search_records
from app_model.session import require_login

st.set_page_config(page_title="Data", page_icon="📋", layout="wide")
require_login()                                         

st.title("📋 Data")

STARS = "stargazers_count"      
ISSUES = "open_issues_count"

# ---- load the full cached dataset ----
try:
    full = load_repos()
except Exception:               
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
full["language"] = full["language"].fillna("Unknown")
# ---- search (main area) ----
search_columns = [c for c in full.columns if c != "row_id"]
left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", search_columns)
search_text = right.text_input("Contains")

if search_text:
    with closing(database.connect_database()) as conn:
        df = search_records(conn, search_column, search_text)
else:
    df = full                   

df["language"] = df["language"].fillna("Unknown")
# ---- sidebars filters ----
st.sidebar.header("Filters")

languages = sorted(full["language"].dropna().unique())
chosen_languages = st.sidebar.multiselect("Languages", languages, default=languages)

mask = df["language"].isin(chosen_languages)

low, high = int(full[STARS].min()), int(full[STARS].max())
if low < high:                  # a slider needs two different ends
    chosen_stars = st.sidebar.slider("Stars", low, high, (low, high))
    mask &= df[STARS].between(*chosen_stars)

only_with_issues = st.sidebar.checkbox("Only repositories with open issues")
if only_with_issues:
    mask &= df[ISSUES] > 0

df = df[mask]             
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