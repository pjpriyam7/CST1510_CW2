"""Security and input checks for registering and logging in."""

import pytest

from app_model.chat_history import ChatHistory
from app_model.db import Database
from app_model.schema import Schema
from app_model.users import (
    add_user, admin_delete_user, change_password, get_user, login_user, register_user,
)
from app_model.validators import PasswordPolicy

GOOD_PASSWORD = "Secret123!"


@pytest.fixture
def conn(tmp_path):
    """A temporary database with the real tables."""
    conn = Database(tmp_path / "test.db").connect_database()
    Schema(conn).create_all()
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


@pytest.mark.parametrize(
    "password",
    ["", "sh1A!", "alllowercase1!", "NoNumberHere!", "NoSpecial123"],
)
def test_weak_passwords_are_refused(conn, password):
    """Passwords that break a rule are rejected, including the special character rule."""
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
    long_password = "Aa1!" + "x" * 100
    assert register_user(conn, "alex", long_password) == (False, "Password is too long.")
    assert login_user(conn, "moon", long_password)[0] is False


def test_sql_injection_cannot_log_in(conn):
    """SQL-like input is treated as plain text."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert login_user(conn, "' OR '1'='1", "anything")[0] is False


def test_login_does_not_reveal_which_part_was_wrong(conn):
    """An unknown user and a wrong password give the same message."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert login_user(conn, "nobody", GOOD_PASSWORD) == login_user(conn, "moon", "Wrong1234!")


def test_deleting_a_user_also_deletes_their_chats(conn):
    """A new account with the same name must not see old chats."""
    add_user(conn, "boss", "unused-hash", "admin")
    register_user(conn, "moon", GOOD_PASSWORD)
    ChatHistory(conn).add("moon", "user", "private question")
    assert admin_delete_user(conn, "boss", "moon")[0]
    assert ChatHistory(conn).load("moon") == []


@pytest.mark.parametrize(
    "password, label",
    [("abc", "Weak"), ("Secret123!", "Good"), ("Secret123!abcd", "Strong")],
)
def test_strength_rating(password, label):
    """The strength meter rates short, normal and long passwords differently."""
    assert PasswordPolicy().strength(password)[0] == label


def test_password_can_be_changed(conn):
    """After a change, the new password logs in and the old one does not."""
    register_user(conn, "moon", GOOD_PASSWORD)
    assert change_password(conn, "moon", GOOD_PASSWORD, "Brand9New!") == (True, "Password changed.")
    assert login_user(conn, "moon", "Brand9New!")[0] is True
    assert login_user(conn, "moon", GOOD_PASSWORD)[0] is False


def test_change_needs_the_right_current_password(conn):
    """A wrong current password changes nothing."""
    register_user(conn, "moon", GOOD_PASSWORD)
    ok, _ = change_password(conn, "moon", "Wrong1234!", "Brand9New!")
    assert not ok
    assert login_user(conn, "moon", GOOD_PASSWORD)[0] is True


@pytest.mark.parametrize("new_password", ["short1!", "NoSpecial123", "Aa1!" + "x" * 100])
def test_new_password_must_follow_the_rules(conn, new_password):
    """Edge cases: weak, no special character, or too long for bcrypt."""
    register_user(conn, "moon", GOOD_PASSWORD)
    ok, _ = change_password(conn, "moon", GOOD_PASSWORD, new_password)
    assert not ok
    assert login_user(conn, "moon", GOOD_PASSWORD)[0] is True


def test_new_password_must_be_different(conn):
    """Using the same password again is refused."""
    register_user(conn, "moon", GOOD_PASSWORD)
    ok, _ = change_password(conn, "moon", GOOD_PASSWORD, GOOD_PASSWORD)
    assert not ok