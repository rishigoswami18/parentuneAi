from __future__ import annotations

from datetime import datetime, timezone
import json
import uuid

import mysql.connector
from mysql.connector import Error

from parenting_ai.config import AppConfig


class MySQLRepository:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._bootstrap()

    def _connect(self, database: str | None = None):
        return mysql.connector.connect(
            host=self.config.mysql_host,
            port=self.config.mysql_port,
            user=self.config.mysql_user,
            password=self.config.mysql_password,
            database=database or self.config.mysql_database,
        )

    def _bootstrap(self) -> None:
        with self._connect(database=None) as conn:
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{self.config.mysql_database}`")
            conn.commit()

        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id VARCHAR(36) PRIMARY KEY,
                    email VARCHAR(255) NOT NULL UNIQUE,
                    name VARCHAR(120) NOT NULL,
                    password_hash TEXT NOT NULL,
                    role VARCHAR(30) NOT NULL DEFAULT 'user',
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id VARCHAR(36) NOT NULL,
                    title VARCHAR(255),
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS queries (
                    id VARCHAR(36) PRIMARY KEY,
                    conversation_id VARCHAR(36) NOT NULL,
                    user_id VARCHAR(36) NOT NULL,
                    query_text TEXT NOT NULL,
                    rewritten_query TEXT,
                    answer_text MEDIUMTEXT,
                    citations_json JSON,
                    verification_json JSON,
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS feedback (
                    id VARCHAR(36) PRIMARY KEY,
                    query_id VARCHAR(36) NOT NULL,
                    rating INT NOT NULL,
                    comment TEXT,
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS metrics (
                    id VARCHAR(36) PRIMARY KEY,
                    query_id VARCHAR(36),
                    metric_name VARCHAR(120) NOT NULL,
                    metric_value_json JSON NOT NULL,
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id VARCHAR(36) PRIMARY KEY,
                    source VARCHAR(255) NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    chunk_index INT NOT NULL,
                    tags TEXT,
                    created_at VARCHAR(40) NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    query TEXT,
                    response MEDIUMTEXT,
                    created_at DATETIME NOT NULL
                )
                """
            )
            conn.commit()

    def seed_documents(self, documents: list[dict]) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM documents")
            for document in documents:
                cursor.execute(
                    """
                    INSERT INTO documents (id, source, title, chunk_index, tags, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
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
            conn.commit()

    def create_user(self, email: str, name: str, password_hash: str, role: str) -> str:
        user_id = str(uuid.uuid4())
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO users (id, email, name, password_hash, role, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (user_id, email, name, password_hash, role, _utcnow()),
            )
            conn.commit()
        return user_id

    def get_user_by_email(self, email: str) -> dict | None:
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            return cursor.fetchone()

    def create_conversation(self, user_id: str, title: str) -> str:
        conversation_id = str(uuid.uuid4())
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO conversations (id, user_id, title, created_at)
                VALUES (%s, %s, %s, %s)
                """,
                (conversation_id, user_id, title, _utcnow()),
            )
            conn.commit()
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
        created_at = _utcnow()
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO queries (
                    id, conversation_id, user_id, query_text, rewritten_query,
                    answer_text, citations_json, verification_json, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                    created_at,
                ),
            )
            cursor.execute(
                "INSERT INTO logs (query, response, created_at) VALUES (%s, %s, %s)",
                (query_text, answer_text, datetime.now(timezone.utc).replace(tzinfo=None)),
            )
            conn.commit()
        return query_id

    def insert_feedback(self, query_id: str, rating: int, comment: str) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO feedback (id, query_id, rating, comment, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (str(uuid.uuid4()), query_id, rating, comment, _utcnow()),
            )
            conn.commit()

    def insert_metric(self, query_id: str | None, metric_name: str, metric_value: dict) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO metrics (id, query_id, metric_name, metric_value_json, created_at)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    str(uuid.uuid4()),
                    query_id,
                    metric_name,
                    json.dumps(metric_value),
                    _utcnow(),
                ),
            )
            conn.commit()

    def list_metrics(self) -> list[dict]:
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM metrics ORDER BY created_at DESC")
            rows = cursor.fetchall()
        return [self._deserialize_metric(row) for row in rows]

    def list_feedback(self) -> list[dict]:
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM feedback ORDER BY created_at DESC")
            return cursor.fetchall()

    def count_rows(self, table_name: str) -> int:
        allowed_tables = {"users", "conversations", "queries", "feedback", "metrics", "documents", "logs"}
        if table_name not in allowed_tables:
            raise ValueError(f"Unsupported table: {table_name}")
        with self._connect() as conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(f"SELECT COUNT(*) AS count FROM {table_name}")
            row = cursor.fetchone()
        return int(row["count"])

    @staticmethod
    def _deserialize_metric(row: dict) -> dict:
        row["metric_value"] = json.loads(row.pop("metric_value_json"))
        return row


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()