from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid


class SqliteRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._bootstrap()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _bootstrap(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS queries (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    rewritten_query TEXT,
                    answer_text TEXT,
                    citations_json TEXT,
                    verification_json TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    query_id TEXT NOT NULL,
                    rating INTEGER NOT NULL,
                    comment TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS metrics (
                    id TEXT PRIMARY KEY,
                    query_id TEXT,
                    metric_name TEXT NOT NULL,
                    metric_value_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    tags TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )

    def seed_documents(self, documents: list[dict]) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM documents")
            for document in documents:
                conn.execute(
                    """
                    INSERT INTO documents (id, source, title, chunk_index, tags, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document["id"],
                        document["source"],
                        document["title"],
                        document["chunk_index"],
                        ",".join(document.get("tags", [])),
                        _utcnow(),
                    ),
                )

    def create_user(self, email: str, name: str, password_hash: str, role: str) -> str:
        user_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, name, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, email, name, password_hash, role, _utcnow()),
            )
        return user_id

    def get_user_by_email(self, email: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None

    def create_conversation(self, user_id: str, title: str) -> str:
        conversation_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, user_id, title, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (conversation_id, user_id, title, _utcnow()),
            )
        return conversation_id

    def insert_query(
        self,
        conversation_id: str,
        user_id: str,
        query_text: str,
        rewritten_query: str,
        answer_text: str,
        citations: list[dict],
        verification: dict,
    ) -> str:
        query_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO queries (
                    id, conversation_id, user_id, query_text, rewritten_query,
                    answer_text, citations_json, verification_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    query_id,
                    conversation_id,
                    user_id,
                    query_text,
                    rewritten_query,
                    answer_text,
                    json.dumps(citations),
                    json.dumps(verification),
                    _utcnow(),
                ),
            )
        return query_id

    def insert_feedback(self, query_id: str, rating: int, comment: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO feedback (id, query_id, rating, comment, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), query_id, rating, comment, _utcnow()),
            )

    def insert_metric(self, query_id: str | None, metric_name: str, metric_value: dict) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO metrics (id, query_id, metric_name, metric_value_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    query_id,
                    metric_name,
                    json.dumps(metric_value),
                    _utcnow(),
                ),
            )

    def list_metrics(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM metrics ORDER BY created_at DESC").fetchall()
        return [self._deserialize_metric(dict(row)) for row in rows]

    def list_feedback(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM feedback ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]

    def count_rows(self, table_name: str) -> int:
        with self._connect() as conn:
            row = conn.execute(f"SELECT COUNT(*) AS count FROM {table_name}").fetchone()
        return int(row["count"])

    @staticmethod
    def _deserialize_metric(row: dict) -> dict:
        row["metric_value"] = json.loads(row.pop("metric_value_json"))
        return row


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()