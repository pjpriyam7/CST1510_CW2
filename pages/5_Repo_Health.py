"""pages/6_Repo_Health.py - A health score for every repository: popularity, engagement and issue load."""

import streamlit as st

from app_model.loaders import load_repos
from app_model.repo_health import RepoHealth
from app_model.session import require_login

st.set_page_config(page_title="Repo Health", layout="wide")
require_login()

st.title("Repository health score")
st.write(
    "Each repository gets a score from 0 to 100, compared with all the others: "
    "**popularity** (stars), **engagement** (forks) and **maintenance** "
    "(fewer open issues per star is better). Change the importance of each part in the sidebar."
)

try:
    df = load_repos()
except Exception:
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()
if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

# ---- sidebar: how much each part matters ----
st.sidebar.header("Importance")
popularity = st.sidebar.slider("Popularity (stars)", 0, 10, 4)
engagement = st.sidebar.slider("Engagement (forks)", 0, 10, 3)
maintenance = st.sidebar.slider("Maintenance (issues)", 0, 10, 3)

try:
    scored = RepoHealth(popularity, engagement, maintenance).score(df)
except ValueError as error:
    st.warning(str(error))
    st.stop()

scored["language"] = scored["language"].fillna("Unknown")
languages = sorted(scored["language"].unique())
chosen = st.sidebar.multiselect("Languages", languages, default=languages)
shown = scored[scored["language"].isin(chosen)]      # scores stay the same; only the view is filtered
if shown.empty:
    st.warning("No repositories match this filter.")
    st.stop()

# ---- headline numbers ----
c1, c2, c3 = st.columns(3)
c1.metric("Average health score", f"{shown['health_score'].mean():.1f}")
c2.metric("Healthy", int((shown["health_label"] == "Healthy").sum()))
c3.metric("Need attention", int((shown["health_label"] == "Needs attention").sum()))

columns = ["name", "language", "health_score", "health_label"]
left, right = st.columns(2)
left.subheader("Healthiest repositories")
left.dataframe(shown.nlargest(10, "health_score")[columns], hide_index=True)
right.subheader("Needing most attention")
right.dataframe(shown.nsmallest(10, "health_score")[columns], hide_index=True)

# ---- one repository in detail ----
st.subheader("Look at one repository")
name = st.selectbox("Repository", shown["name"])
row = shown[shown["name"] == name].iloc[0]
st.write(f"**{name}** scores **{row['health_score']}** ({row['health_label']}).")
st.bar_chart(row[["popularity", "engagement", "maintenance"]].astype(float))
st.caption(
    f"Stars: {int(row['stargazers_count']):,} | Forks: {int(row['forks_count']):,} | "
    f"Open issues: {int(row['open_issues_count']):,}"
)