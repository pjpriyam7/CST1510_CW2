"""pages/5_Repo_Health.py - A colour-coded health score for every repository."""

import altair as alt
import pandas as pd
import streamlit as st

from app_model.loaders import load_repos
from app_model.repo_health import RepoHealth
from app_model.session import require_login

st.set_page_config(page_title="Repo Health", page_icon="🩺", layout="wide")
require_login()

# One colour per level, used in the tables and in the charts so they always agree
LABEL_COLOURS = {"Healthy": "#2e7d32", "Watch": "#e08a00", "Needs attention": "#c62828"}
LABEL_ICONS = {"Healthy": "🟢", "Watch": "🟡", "Needs attention": "🔴"}
LEVELS = list(LABEL_COLOURS)
COLOUR_SCALE = alt.Scale(domain=LEVELS, range=list(LABEL_COLOURS.values()))


def show_table(table):
    """A table with a coloured circle in front of each level and the score drawn as a bar from 0 to 100."""
    table = table.copy()
    table["health_label"] = table["health_label"].map(lambda level: f"{LABEL_ICONS[level]} {level}")
    st.dataframe(
        table,
        hide_index=True,
        column_config={
            "health_score": st.column_config.ProgressColumn("Health score", min_value=0, max_value=100, format="%.1f"),
        },
    )


st.title("🩺 Repository health score")
st.write(
    "Each repository gets a score from 0 to 100, compared with all the others: "
    "**popularity** (stars), **engagement** (forks) and **maintenance** "
    "(fewer open issues per star is better). Change the importance of each part in the sidebar."
)
st.caption(f"{LABEL_ICONS['Healthy']} Healthy: 70 or more   {LABEL_ICONS['Watch']} Watch: 40 to 69   "
           f"{LABEL_ICONS['Needs attention']} Needs attention: below 40")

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
c1, c2, c3, c4 = st.columns(4)
c1.metric("Average health score", f"{shown['health_score'].mean():.1f}")
for column, level in zip((c2, c3, c4), LEVELS):
    column.metric(f"{LABEL_ICONS[level]} {level}", int((shown["health_label"] == level).sum()))

# ---- how many repositories are at each level ----
counts = shown["health_label"].value_counts().reindex(LEVELS, fill_value=0)
counts = counts.rename_axis("level").reset_index(name="repositories")
st.subheader("Repositories at each level")
st.altair_chart(
    alt.Chart(counts).mark_bar().encode(
        x=alt.X("level:N", sort=LEVELS, title=None),
        y=alt.Y("repositories:Q", title="Repositories"),
        color=alt.Color("level:N", scale=COLOUR_SCALE, legend=None),
        tooltip=["level", "repositories"],
    )
)

# ---- best and worst ----
columns = ["name", "language", "health_score", "health_label"]
left, right = st.columns(2)
left.subheader("Healthiest repositories")
with left:
    show_table(shown.nlargest(10, "health_score")[columns])
right.subheader("Needing most attention")
with right:
    show_table(shown.nsmallest(10, "health_score")[columns])

# ---- one repository in detail ----
st.subheader("Look at one repository")
name = st.selectbox("Repository", shown["name"])
row = shown[shown["name"] == name].iloc[0]
st.write(f"{LABEL_ICONS[row['health_label']]} **{name}** scores **{row['health_score']}** ({row['health_label']}).")

parts = pd.DataFrame(
    {
        "part": ["Popularity", "Engagement", "Maintenance"],
        "score": [row["popularity"], row["engagement"], row["maintenance"]],
    }
)
parts["level"] = parts["score"].map(RepoHealth.label_for)     # each part is coloured by its own level
st.altair_chart(
    alt.Chart(parts).mark_bar().encode(
        x=alt.X("part:N", sort=None, title=None),
        y=alt.Y("score:Q", scale=alt.Scale(domain=[0, 100]), title="Score (0-100)"),
        color=alt.Color("level:N", scale=COLOUR_SCALE, legend=alt.Legend(title="Level")),
        tooltip=["part", alt.Tooltip("score:Q", format=".1f"), "level"],
    )
)
st.caption(
    f"Stars: {int(row['stargazers_count']):,} | Forks: {int(row['forks_count']):,} | "
    f"Open issues: {int(row['open_issues_count']):,}"
)