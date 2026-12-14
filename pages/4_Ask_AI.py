"""pages/4_Ask_AI.py - Week 12: chat with an AI about the repository data."""

import os
from contextlib import closing

import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.chat_history import ChatHistory
from app_model.db import database
from app_model.loaders import load_repos
from app_model.session import require_login

st.set_page_config(page_title="Ask AI", layout="wide")
require_login()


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


st.title("Ask AI about the repositories")
st.caption(f"Provider: {AI_PROVIDER}")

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

for message in st.session_state["chat"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask a question about the repositories")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, df, api_key, st.session_state["chat"])
    with st.chat_message("assistant"):
        st.write(answer)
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