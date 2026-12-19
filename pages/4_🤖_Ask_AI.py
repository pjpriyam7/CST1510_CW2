"""pages/4_Ask_AI.py - Chat with an AI about the repository data. It can draw charts too."""

import os
from contextlib import closing

import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.charts import draw_chart, make_chart, split_answer
from app_model.chat_history import ChatHistory
from app_model.db import database
from app_model.loaders import load_repos
from app_model.session import require_login

st.set_page_config(page_title="Ask AI", page_icon="🤖", layout="wide")
require_login()

# Questions that work well with this dataset (the last ones ask for charts)
STARTER_QUESTIONS = [
    "Which repository has the most stars?",
    "Which language has the most open issues?",
    "Show a pie chart of repositories per language",
    "Chart the top 10 repositories by forks",
    "Show repositories created per year as a line chart",
]


def find_api_key():
    """Look in an environment variable first, then in .streamlit/secrets.toml."""
    key = os.environ.get("AI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["AI_API_KEY"]
    except Exception:          # no secrets file, or no such key
        return None


def save_exchange(username, question, answer):
    """Store the prompt and the answer in the database."""
    with closing(database.connect_database()) as conn:
        history = ChatHistory(conn)
        history.add(username, "user", question)
        history.add(username, "assistant", answer)


def show_message(message, df):
    """Show one chat message. If the answer has a chart request, draw the chart under the text."""
    with st.chat_message(message["role"]):
        text, raw_chart = split_answer(message["content"])
        st.write(text)
        if raw_chart is not None:
            try:
                spec, data = make_chart(raw_chart, df)      # checked against the real columns
                draw_chart(spec, data)
            except ValueError as error:
                st.caption(f"The chart could not be drawn: {error}.")


def ask_this(text):
    """Remember a clicked question; it is asked after the page reruns."""
    st.session_state["pending_question"] = text


st.title("Ask AI about the repositories")
st.caption(f"Provider: {AI_PROVIDER}. Ask for a chart, for example: 'pie chart of repositories per language'.")

api_key = find_api_key()
if not api_key:
    st.info(
        "This page needs an API key.\n\n"
        "1. Get a free key at console.groq.com.\n"
        "2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.\n"
        "3. Paste your key in it, then restart the app."
    )
    st.stop()

df = load_repos()
if df.empty:
    st.info("The database is empty. Run `python load_data.py` first.")
    st.stop()

me = st.session_state["username"]

# Load this user's saved conversation the first time the page opens in a session
if "chat" not in st.session_state:
    with closing(database.connect_database()) as conn:
        st.session_state["chat"] = ChatHistory(conn).load(me)

# ---- suggestions: clicking one asks it straight away ----
with st.sidebar:
    st.subheader("Your recent questions")
    with closing(database.connect_database()) as conn:
        recent = ChatHistory(conn).recent_questions(me)
    if not recent:
        st.caption("Questions you ask will appear here.")
    for i, text in enumerate(recent):
        st.button(text[:60], key=f"recent_{i}", on_click=ask_this, args=(text,))

with st.expander("Suggested questions", expanded=not st.session_state["chat"]):
    for i, text in enumerate(STARTER_QUESTIONS):
        st.button(text, key=f"starter_{i}", on_click=ask_this, args=(text,))

for message in st.session_state["chat"]:
    show_message(message, df)

# A clicked suggestion is used if nothing was typed
question = st.chat_input("Ask a question about the repositories") or st.session_state.pop("pending_question", None)
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, df, api_key, st.session_state["chat"])
    show_message({"role": "assistant", "content": answer}, df)
    st.session_state["chat"] += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    save_exchange(me, question, answer)

if st.session_state["chat"] and st.button("Clear chat history"):
    with closing(database.connect_database()) as conn:
        ChatHistory(conn).clear(me)
    st.session_state["chat"] = []
    st.rerun()