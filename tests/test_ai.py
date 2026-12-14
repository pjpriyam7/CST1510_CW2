"""Tests for the AI assistant. No key or internet is needed."""

from unittest.mock import MagicMock

import pandas as pd
import pytest
from openai import OpenAIError

from app_model.ai import MAX_HISTORY_MESSAGES, ask_ai, build_data_summary


class FakeClient:
    """Stands in for the real client and remembers what it was sent."""

    def __init__(self):
        self.sent = None
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        """Save the messages and return a fixed reply."""
        self.sent = kwargs["messages"]
        message = type("Message", (), {"content": "fake answer"})()
        return type("Response", (), {"choices": [type("Choice", (), {"message": message})()]})()


@pytest.fixture
def df():
    """A small made-up set of repositories."""
    return pd.DataFrame(
        {
            "row_id": [1, 2],
            "name": ["alpha", "athena"],
            "language": ["Python", "C"],
            "stars": [10, 20],
        }
    )


def test_returns_reply_and_sends_question_last(df):
    """The fake reply is returned and the question is the final message."""
    client = FakeClient()
    assert ask_ai("Which has most stars?", df, client=client) == "fake answer"
    assert client.sent[-1] == {"role": "user", "content": "Which has most stars?"}


def test_only_latest_history_is_sent(df):
    """Edge case: older messages are left out of the request."""
    history = [{"role": "user", "content": str(i)} for i in range(MAX_HISTORY_MESSAGES + 1)]
    client = FakeClient()
    ask_ai("next", df, history=history, client=client)

    earlier = client.sent[2:-1]  # skip the two system messages and the new question
    assert earlier == history[1:]


def test_missing_key_gives_a_message(df):
    """With no key and no client, a helpful message is returned."""
    assert ask_ai("Hi", df).startswith("No API key found")


def test_service_error_does_not_crash_the_app(df):
    """An AI service error comes back as text."""
    client = MagicMock()
    client.chat.completions.create.side_effect = OpenAIError("service down")
    assert "service down" in ask_ai("Hi", df, client=client)


def test_summary_describes_the_data(df):
    """The summary has the row count and top repository, but no row_id statistics."""
    summary = build_data_summary(df)
    assert "2 rows" in summary
    assert "Highest stars: athena" in summary
    assert "Highest row_id" not in summary