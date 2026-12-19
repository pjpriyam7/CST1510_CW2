"""
pages/2_Dashboard.py - Week 11: headline numbers and charts about the repositories.

Questions this page answers:
  - Which languages are most common, and which get the most stars/forks/issues?
  - Which repositories are the biggest?
  - When were the repositories created, and is anything needing attention?

cpython has about 78,000 stars, far more than any other repository, so the mean is
misleading. The page defaults to the median so the outlier does not dominate.
"""

import pandas as pd
import streamlit as st

from app_model.loaders import load_repos
from app_model.session import require_login

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
require_login()

st.title("📊 Dashboard")

MIN_REPOS = 3        # languages with fewer repositories than this are grouped as "Other"
MEASURES = ["stargazers_count", "forks_count", "open_issues_count", "size"]

# ---- load (cached) ----
try:
    df = load_repos()        # st.cache_data hands back a copy, so changes below never touch the cache
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

measures = [m for m in MEASURES if m in df.columns]     # only offer measures that exist

# ---- derived columns (vectorised: one operation on the whole column) ----
df["language"] = df["language"].fillna("Unknown")
# created_at looks like 2017-02-10T19:23:51Z; errors="coerce" turns bad values into NaT, not a crash
df["created_year"] = pd.to_datetime(df["created_at"], errors="coerce", utc=True).dt.year

# ---- sidebar controls ----
st.sidebar.header("Filters")
languages = sorted(df["language"].unique())
chosen_languages = st.sidebar.multiselect("Languages", languages, default=languages)
mask = df["language"].isin(chosen_languages)

# Year bounds come from the whole table, so the slider stays put when other filters change
years = df["created_year"].dropna().astype(int)
if not years.empty and years.min() < years.max():
    year_range = st.sidebar.slider("Created between", int(years.min()), int(years.max()),
                                   (int(years.min()), int(years.max())))
    mask &= df["created_year"].between(*year_range)

st.sidebar.header("Charts")
measure = st.sidebar.selectbox("Measure", measures)
statistic = st.sidebar.radio("Summarise with", ["median", "mean", "sum"])   # median ignores the outlier
top_n = st.sidebar.slider("Top repositories to show", 3, 20, 10)

st.sidebar.header("Attention")
issue_limit = st.sidebar.number_input("Flag repos with more open issues than", min_value=0, value=100, step=10)

df = df[mask].copy()         # filter once; .copy() lets us add columns without a pandas warning
if df.empty:
    st.warning("No repositories match these filters.")
    st.stop()

# ---- headline numbers ----
top_repo = df.loc[df["stargazers_count"].idxmax(), "name"]       # the row with the most stars
c1, c2, c3, c4 = st.columns(4)
c1.metric("Repositories", len(df))
c2.metric("Total stars", f"{df['stargazers_count'].sum():,}")
c3.metric("Median stars", f"{df['stargazers_count'].median():,.0f}")
c4.metric("Most starred", top_repo)

# ---- status message: colour tells the story at a glance ----
flagged = df[df["open_issues_count"] > issue_limit].sort_values("open_issues_count", ascending=False)
if flagged.empty:
    st.success(f"No repository has more than {issue_limit} open issues.")
else:
    st.warning(f"{len(flagged)} repositories have more than {issue_limit} open issues.")
    with st.expander("Show them"):
        st.table(flagged[["name", "language", "open_issues_count"]].head(10))   # static table, top 10 only

# ---- group rare languages so the charts stay readable ----
# map() looks up how many repos each row's language has; where() keeps the name only if that is >= MIN_REPOS
counts = df["language"].value_counts()
df["language_group"] = df["language"].where(df["language"].map(counts) >= MIN_REPOS, "Other")

# ---- charts in tabs ----
languages_tab, top_tab, time_tab = st.tabs(["Languages", "Top repositories", "Over time"])

with languages_tab:
    left, right = st.columns(2)
    left.subheader("Repositories per language")
    left.bar_chart(df["language_group"].value_counts())
    right.subheader(f"{statistic.capitalize()} {measure} per language")
    right.bar_chart(df.groupby("language_group")[measure].agg(statistic))

with top_tab:
    st.subheader(f"Top {top_n} repositories by {measure}")
    st.bar_chart(df.nlargest(top_n, measure).set_index("name")[measure])

with time_tab:
    dated = df.dropna(subset=["created_year"])
    if dated.empty:
        st.info("No valid creation dates to chart.")
    else:
        per_year = dated["created_year"].astype(int).value_counts().sort_index()
        # reindex fills years with no repositories with 0, so gaps are visible instead of skipped
        per_year = per_year.reindex(range(per_year.index.min(), per_year.index.max() + 1), fill_value=0)
        left, right = st.columns(2)
        left.subheader("Repositories created per year")
        left.bar_chart(per_year)
        right.subheader("Total repositories over time")
        right.line_chart(per_year.cumsum())        # cumsum() adds up year by year

st.caption("Stars are very uneven: one repository holds most of them, so the median is usually the fairer summary.")