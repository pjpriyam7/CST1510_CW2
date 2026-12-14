"""Tests for the ChatHistory class. Each test gets a fresh database."""

import pytest

from app_model.chat_history import ChatHistory
from app_model.db import Database


@pytest.fixture
def history(tmp_path):
    """Give a test an empty chat history in a temporary database."""
    conn = Database(tmp_path / "test.db").connect_database()
    conn.execute(
        "CREATE TABLE chat_history ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "username TEXT, role TEXT, message TEXT)"
    )
    yield ChatHistory(conn)
    conn.close()


def test_saved_messages_load_oldest_first(history):
    """A question and its answer come back in the order they were saved."""
    history.add("moon", "user", "Hi")
    history.add("moon", "assistant", "Hello")
    assert history.load("moon") == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ]


def test_new_user_has_empty_history(history):
    """Edge case: nothing saved gives an empty list."""
    assert history.load("moon") == []


def test_limit_keeps_the_latest_messages(history):
    """Edge case: with three messages and a limit of two, the oldest is left out."""
    for text in ("one", "two", "three"):
        history.add("moon", "user", text)
    assert [m["content"] for m in history.load("moon", limit=2)] == ["two", "three"]


def test_clear_only_removes_that_users_messages(history):
    """Clearing one user leaves other users' chats alone."""
    history.add("moon", "user", "mine")
    history.add("alex", "user", "theirs")
    assert history.clear("moon") == 1
    assert history.load("moon") == []
    assert len(history.load("alex")) == 1


def test_sql_text_is_stored_as_plain_text(history):
    """Input check: SQL-like text is saved as typed and does not run."""
    text = "'; DROP TABLE chat_history; --"
    history.add("moon", "user", text)
    assert history.load("moon")[0]["content"] == text