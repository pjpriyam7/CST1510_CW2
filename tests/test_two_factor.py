"""Test for 2FA without needing a real phone"""

import time
import pyotp
import pytest

from app_model.db import Database
from app_model.schema import Schema
from app_model.two_factor import TwoFactor
from app_model.users import get_totp_secret, register_user, set_totp_secret


@pytest.fixture
def conn(tmp_path):
    """Create a temporary database with all tables for testing"""
    conn = Database(tmp_path / "test.db").connect_database()  #connect to a temporary database file and build the tables
    Schema(conn).create_all()
    #Give the database connection to the test the close ut afterward
    yield conn
    conn.close()


def test_current_code_is_accepted():
    """check that a valid 6-digit code generated right now is accepted"""
    tf = TwoFactor()
    secret = tf.new_secret()
    assert tf.verify(secret, pyotp.TOTP(secret).now())  # generate the current code  using the secret and verify it passes


def test_wrong_code_is_refused():
    """A code for a different secret fails."""
    tf = TwoFactor()
    other = pyotp.TOTP(tf.new_secret()).now()
    assert not tf.verify(tf.new_secret(), other)


def test_old_code_is_refused():
    """Check that an expired code from 2 minutes ago is rejected(edge case)"""
    tf = TwoFactor()
    secret = tf.new_secret()
    old_code = pyotp.TOTP(secret).at(int(time.time()) - 120)   #generate a code as if it were created 2 mins(120s) in the past
    assert not tf.verify(secret, old_code)


@pytest.mark.parametrize("bad", ["", "12345", "1234567", "abcdef", None])
def test_badly_formed_codes_are_refused(bad):
    """check that invalid inputs(wrong length, letters or empty) are rejected"""
    tf = TwoFactor()
    assert not tf.verify(tf.new_secret(), bad)


def test_no_secret_means_nothing_passes():
    """check that verification fails if 2FA is turned off (no secret saved)"""
    assert not TwoFactor().verify(None, "123456")


def test_spaces_in_the_code_are_ignored():
    """check that codes with a space in the middle(like 123 456) still work"""
    tf = TwoFactor()
    secret = tf.new_secret()
    code = pyotp.TOTP(secret).now()
    assert tf.verify(secret, f"{code[:3]} {code[3:]}")   #Split the 6-digit code with a space to mimic how authenticator apps display it


def test_qr_code_is_a_png_image():
    """Checks that the generated QR code returns valid PNG image data"""
    tf = TwoFactor()

    #Create the setup link for the authenticator app and check its format
    uri = tf.uri(tf.new_secret(), "moon")
    assert uri.startswith("otpauth://totp/")

    #Check that the QR code image starts the standard png file header
    assert tf.qr_png(uri).startswith(b"\x89PNG")


def test_secret_is_saved_and_can_be_removed(conn):
    """check that enabling 2FA saves the user's secret and disabling it deletes it"""

    #Create a new user and verify they do not have a 2FA secret yet
    register_user(conn, "moon", "Secret123!")
    assert get_totp_secret(conn, "moon") is None

    #Turn on 2FA by saving a secret then check that it was stored
    set_totp_secret(conn, "moon", "ABCDEF")
    assert get_totp_secret(conn, "moon") == "ABCDEF"

    #turn off 2FA by seting the secret to None then verify it was removed
    set_totp_secret(conn, "moon", None)
    assert get_totp_secret(conn, "moon") is None


def test_old_users_table_gets_the_new_column(tmp_path):
    """Check that an older database safely adds the 2FA column without deleting existing users"""
    conn = Database(tmp_path / "old.db").connect_database()

    #Create an old version of the users table(without the 2FA column) and add a user
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "username TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT DEFAULT 'user')"
    )
    conn.execute("INSERT INTO users (username, password_hash) VALUES ('moon', 'x')")

    #run database upgrade & verify existing user now has an empty 2FA column
    Schema(conn).create_all()
    assert get_totp_secret(conn, "moon") is None
    conn.close()