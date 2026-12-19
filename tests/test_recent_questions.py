"""Tests for the 'recent questions' list on the Ask AI page."""

import pytest

from app_model.chat_history import ChatHistory
from app_model.db import Database
from app_model.schema import Schema


@pytest.fixture
def history(tmp_path):
    """An empty chat history in a temporary database."""
    conn = Database(tmp_path / "test.db").connect_database()
    Schema(conn).create_all()
    yield ChatHistory(conn)
    conn.close()


def test_recent_questions_are_newest_first_and_without_repeats(history):
    """A question asked twice appears once, in its latest position."""
    for text in ("one", "two", "one", "three"):
        history.add("moon", "user", text)
        history.add("moon", "assistant", "answer")
    assert history.recent_questions("moon") == ["three", "one", "two"]


def test_recent_questions_ignore_answers_and_other_users(history):
    """Only this user's own questions are listed."""
    history.add("moon", "user", "mine")
    history.add("moon", "assistant", "an answer")
    history.add("alex", "user", "theirs")
    assert history.recent_questions("moon") == ["mine"]


def test_recent_questions_respect_the_limit(history):
    """Edge case: only the latest few are returned."""
    for i in range(8):
        history.add("moon", "user", f"question {i}")
    assert len(history.recent_questions("moon", limit=5)) == 5