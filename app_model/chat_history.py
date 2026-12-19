"""chat_history.py - Week 12: saves each user's questions and the AI's answers in SQLite."""


class ChatHistory:
    """Reads and writes the chat_history table for one open connection."""

    def __init__(self, conn):
        """Keep the connection the queries will run on."""
        self.conn = conn

    def add(self, username, role, message):
        """Save one message. role is "user" (the prompt) or "assistant" (the answer)."""
        self.conn.execute(
            "INSERT INTO chat_history (username, role, message) VALUES (?, ?, ?)",
            (username, role, message),
        )
        self.conn.commit()

    def load(self, username, limit=50):
        """Return this user's latest messages, oldest first, as {"role", "content"} dictionaries."""
        rows = self.conn.execute(
            "SELECT role, message FROM chat_history WHERE username = ? ORDER BY id DESC LIMIT ?",
            (username, limit),
        ).fetchall()
        return [{"role": role, "content": message} for role, message in reversed(rows)]

    def clear(self, username):
        """Delete one user's saved messages. Returns how many were removed."""
        cur = self.conn.execute("DELETE FROM chat_history WHERE username = ?", (username,))
        self.conn.commit()
        return cur.rowcount
    def recent_questions(self, username, limit=5):
        """Return this user's latest different questions, newest first."""
        rows = self.conn.execute(
            "SELECT message FROM chat_history WHERE username = ? AND role = 'user' "
            "GROUP BY message ORDER BY MAX(id) DESC LIMIT ?",
            (username, limit),
        ).fetchall()
        return [row[0] for row in rows]