"""Tests for the Database class. Each test uses a temporary folder."""

from app_model.db import Database


def test_creates_missing_folder_and_file(tmp_path):
    """Connecting creates the folder and the database file."""
    path = tmp_path / "DATA" / "test.db"
    conn = Database(path).connect_database()
    conn.close()
    assert path.exists()


def test_data_is_still_there_after_reconnecting(tmp_path):
    """Saved data survives closing and reopening the database."""
    db = Database(tmp_path / "test.db")
    conn = db.connect_database()
    conn.execute("CREATE TABLE notes (text TEXT)")
    conn.execute("INSERT INTO notes VALUES (?)", ("hello",))
    conn.commit()
    conn.close()

    conn = db.connect_database()
    rows = conn.execute("SELECT text FROM notes").fetchall()
    conn.close()
    assert rows == [("hello",)]