"""Local, anonymous survey storage for dashboard feedback."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from .config import settings

SURVEY_DB_PATH = settings.index_dir.parent / "survey.sqlite3"


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    SURVEY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(SURVEY_DB_PATH)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS survey_responses (
                id INTEGER PRIMARY KEY,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                helpful INTEGER NOT NULL CHECK (helpful IN (0, 1)),
                topic TEXT NOT NULL
            )
            """
        )
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def save_response(rating: int, helpful: bool, topic: str) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO survey_responses (rating, helpful, topic) VALUES (?, ?, ?)",
            (rating, int(helpful), topic),
        )


def get_summary() -> dict:
    with _connect() as connection:
        total, average, helpful = connection.execute(
            """
            SELECT COUNT(*), AVG(rating), SUM(helpful)
            FROM survey_responses
            """
        ).fetchone()
        topics = connection.execute(
            """
            SELECT topic, COUNT(*) AS votes
            FROM survey_responses
            GROUP BY topic
            ORDER BY votes DESC, topic
            """
        ).fetchall()
    return {
        "responses": total,
        "average_rating": round(average, 1) if average is not None else None,
        "helpful_responses": helpful or 0,
        "topics": [{"topic": topic, "votes": votes} for topic, votes in topics],
    }
