"""
records.py - Week 10: the GitHub repository data, stored in the 'records' table.

The table is created straight from raw.csv, so its columns are whatever the CSV has.
Each row is identified by its row_id (SQLite's built-in rowid).

A ? placeholder can protect a VALUE but not a column or table NAME, so names are
checked against the table's real column list (see _check_columns) before use.
"""

import pandas as pd

TABLE = "records"      # a constant we wrote ourselves, never typed by a user, so safe in an f-string


def load_csv(conn, csv_path):
    """Replace the records table with the contents of a CSV. Returns the number of rows."""
    df = pd.read_csv(csv_path)
    # if_exists="replace" drops and recreates the table, so running load_data.py again is safe
    df.to_sql(TABLE, conn, if_exists="replace", index=False)
    return len(df)


def get_columns(conn):
    """The column names of the records table, in order."""
    # LIMIT 0 returns no rows, but cursor.description still lists the columns
    cur = conn.execute(f"SELECT * FROM {TABLE} LIMIT 0")
    return [column[0] for column in cur.description]


def get_all_records(conn):
    """Every row as a DataFrame, with a row_id column added at the front."""
    return pd.read_sql(f"SELECT rowid AS row_id, * FROM {TABLE}", conn)


def count_records(conn):
    """How many rows the records table holds."""
    return conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]


def _check_columns(conn, names):
    """Raise ValueError if any name is not a real column (stops injection through column names)."""
    unknown = set(names) - set(get_columns(conn))      # one lookup for all the names
    if unknown:
        raise ValueError(f"Unknown column: {', '.join(sorted(unknown))}")


def search_records(conn, column, text):
    """Rows where the chosen column contains the text (case-insensitive for English letters)."""
    _check_columns(conn, [column])                     # the column name cannot use a ?
    sql = f"SELECT rowid AS row_id, * FROM {TABLE} WHERE {column} LIKE ?"
    return pd.read_sql(sql, conn, params=(f"%{text}%",))    # the search text DOES use a ?


def add_record(conn, values):
    """INSERT one row. 'values' is a dictionary {column: value}."""
    if not values:
        raise ValueError("No values given.")
    _check_columns(conn, values)                       # checks every key in a single lookup
    names = ", ".join(values)                          # "name, language, ..."
    marks = ", ".join("?" * len(values))               # "?, ?, ..." one mark per value
    cur = conn.execute(
        f"INSERT INTO {TABLE} ({names}) VALUES ({marks})",
        tuple(values.values()),
    )
    conn.commit()
    return cur.rowcount


def update_record(conn, row_id, column, value):
    """UPDATE one value in one row. Returns rows changed (0 if the row_id does not exist)."""
    _check_columns(conn, [column])
    # WHERE rowid = ? targets exactly one row; without it every row would be changed
    cur = conn.execute(f"UPDATE {TABLE} SET {column} = ? WHERE rowid = ?", (value, row_id))
    conn.commit()
    return cur.rowcount


def delete_record(conn, row_id):
    """DELETE one row. Returns rows deleted (0 if the row_id does not exist)."""
    # WHERE rowid = ? targets exactly one row; without it the table would be emptied
    cur = conn.execute(f"DELETE FROM {TABLE} WHERE rowid = ?", (row_id,))
    conn.commit()
    return cur.rowcount