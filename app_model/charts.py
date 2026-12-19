"""
charts.py - Lets the AI ask for a chart, safely.

The AI never runs code. It writes a small "chart request" (JSON). This file
checks the request against the real data, builds the numbers and draws the chart.
"""

import json
import re

import altair as alt
import pandas as pd
import streamlit as st

CHART_TYPES = ("bar", "pie", "line")
AGGREGATIONS = ("sum", "mean", "median", "max", "count")
MIN_TOP_N, MAX_TOP_N = 3, 20

# Finds a ```chart { ... } ``` block in the AI's answer (the label may also be json)
CHART_BLOCK = re.compile(r"```(?:chart|json)?\s*(\{.*?\})\s*```", re.DOTALL)


def split_answer(answer):
    """Split an AI answer into (text to show, chart request text or None)."""
    match = CHART_BLOCK.search(answer)
    if match is None:
        return answer, None
    text = (answer[:match.start()] + answer[match.end():]).strip()
    return text, match.group(1)


def prepare(df):
    """A copy of the data with the columns the charts rely on (Unknown language, created_year)."""
    data = df.copy()
    if "language" in data.columns:
        data["language"] = data["language"].fillna("Unknown")
    if "created_at" in data.columns:
        data["created_year"] = pd.to_datetime(data["created_at"], errors="coerce", utc=True).dt.year
    return data


def check_spec(spec, df):
    """Check a chart request against the data. Returns a clean request, or raises ValueError."""
    if not isinstance(spec, dict):
        raise ValueError("the chart request was not understood")
    data = prepare(df)
    columns = [c for c in data.columns if c != "row_id"]
    numbers = [c for c in data.select_dtypes("number").columns if c != "row_id"]

    chart_type = spec.get("chart_type")
    if chart_type not in CHART_TYPES:
        raise ValueError(f"unknown chart type '{chart_type}'")
    x = spec.get("x")
    if x not in columns:
        raise ValueError(f"unknown column '{x}'")
    agg = spec.get("agg", "count")
    if agg not in AGGREGATIONS:
        raise ValueError(f"unknown calculation '{agg}'")
    y = spec.get("y", "count")
    if agg != "count" and y not in numbers:
        raise ValueError(f"'{y}' is not a number column")
    try:
        top_n = int(spec.get("top_n", 10))
    except (TypeError, ValueError):
        raise ValueError("top_n must be a whole number")

    return {
        "chart_type": chart_type,
        "x": x,
        "y": y,
        "agg": agg,
        "top_n": max(MIN_TOP_N, min(top_n, MAX_TOP_N)),     # keep the chart readable
        "title": str(spec.get("title") or "")[:80],
    }


def chart_data(spec, df):
    """Turn a checked request into the numbers to draw (a pandas Series)."""
    groups = prepare(df).groupby(spec["x"])
    if spec["agg"] == "count":
        data = groups.size()
        data.name = "count"
    else:
        data = groups[spec["y"]].agg(spec["agg"])
    if spec["chart_type"] == "line":
        return data.sort_index()                            # a line follows the order of x
    return data.sort_values(ascending=False).head(spec["top_n"])


def make_chart(raw_request, df):
    """From the AI's request text to (checked request, numbers). Raises ValueError if it cannot be drawn."""
    try:
        spec = json.loads(raw_request)
    except json.JSONDecodeError:
        raise ValueError("the chart request was not valid")
    spec = check_spec(spec, df)
    return spec, chart_data(spec, df)


def draw_chart(spec, data):
    """Show the chart in Streamlit."""
    if spec["title"]:
        st.subheader(spec["title"])
    if spec["chart_type"] == "pie":
        table = data.rename("value").rename_axis("label").reset_index()
        table["label"] = table["label"].astype(str)
        st.altair_chart(
            alt.Chart(table).mark_arc().encode(
                theta="value:Q", color="label:N", tooltip=["label", "value"]
            )
        )
    elif spec["chart_type"] == "line":
        st.line_chart(data)
    else:
        st.bar_chart(data)