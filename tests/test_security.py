"""Security and input checks for registering and logging in."""

import pytest

from app_model.db import Database
from app_model.chat_history import ChatHistory
from app_model.schema import Schema
from app_model.users import (
    add_user, admin_delete_user, get_user, login_user, register_user,
)

GOOD_PASSWORD = "Secret123"


@pytest.fixture
def conn(tmp_path):
    """A temporary database with an empty users table."""
    conn = Database(tmp_path / "test.db").connect_database()
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY, "
        "username TEXT UNIQUE, password_hash TEXT, role TEXT)"
    )
    yield conn
    conn.close()


def test_password_is_not_stored_as_plain_text(conn):
    """Only the bcrypt hash is saved."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert get_user(conn, "moon")[2] != GOOD_PASSWORD


@pytest.mark.parametrize("username", ["ab", "a" * 21, "bad name", "<script>"])
def test_bad_usernames_are_refused(conn, username):
    """Too short, too long or unusual characters are rejected."""
    ok, _ = register_user(conn, username, GOOD_PASSWORD)
    assert not ok


@pytest.mark.parametrize("password", ["", "short1A", "alllowercase1", "NoNumberHere"])
def test_weak_passwords_are_refused(conn, password):
    """Passwords that break a rule are rejected."""
    ok, _ = register_user(conn, "moon", password)
    assert not ok


def test_duplicate_username_is_refused(conn):
    """The same username cannot be registered twice."""
    register_user(conn, "moon", GOOD_PASSWORD)
    ok, _ = register_user(conn, "moon", GOOD_PASSWORD)
    assert not ok


def test_very_long_password_does_not_crash(conn):
    """Edge case: bcrypt accepts at most 72 bytes."""
    register_user(conn, "moon", GOOD_PASSWORD)
    long_password = "Aa1" + "x" * 100
    assert register_user(conn, "alex", long_password) == (False, "Password is too long.")
    assert login_user(conn, "moon", long_password)[0] is False


def test_sql_injection_cannot_log_in(conn):
    """SQL-like input is treated as plain text."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert login_user(conn, "' OR '1'='1", "anything")[0] is False


def test_login_does_not_reveal_which_part_was_wrong(conn):
    """An unknown user and a wrong password give the same message."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert login_user(conn, "nobody", GOOD_PASSWORD) == login_user(conn, "moon", "Wrong1234")

def test_deleting_a_user_also_deletes_their_chats(conn):
    """A new account with the same name must not see old chats."""
    Schema(conn).create_all()
    add_user(conn, "boss", "unused-hash", "admin")
    register_user(conn, "moon", GOOD_PASSWORD)
    ChatHistory(conn).add("moon", "user", "private question")
    assert admin_delete_user(conn, "boss", "moon")[0]
    assert ChatHistory(conn).load("moon") == []