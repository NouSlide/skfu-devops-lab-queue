"""Все соединения короткие. Одна операция — одна транзакция PostgreSQL."""
import os
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

import psycopg
from psycopg.rows import dict_row

_schema_ready = False
_lock = Lock()


@contextmanager
def database():
    global _schema_ready
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise psycopg.OperationalError("Не задан POSTGRES_PASSWORD")
    with psycopg.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "skfu"),
        user=os.getenv("POSTGRES_USER", "skfu"),
        password=password,
        connect_timeout=int(os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "3")),
        options=(
            f"-c statement_timeout={int(os.getenv('DB_STATEMENT_TIMEOUT_MS', '5000'))} "
            "-c timezone=UTC"
        ),
        row_factory=dict_row,
    ) as conn:
        # При недоступной БД следующая операция попробует снова.
        if not _schema_ready:
            with _lock:
                if not _schema_ready:
                    # Сериализуем первый запуск API и worker в одной БД.
                    with conn.transaction():
                        conn.execute("SELECT pg_advisory_xact_lock(647120)")
                        conn.execute(Path(__file__).with_name("schema.sql").read_text("utf-8"))
                    _schema_ready = True
        yield conn


def age(conn):
    row = conn.execute("""
        SELECT COALESCE(EXTRACT(EPOCH FROM clock_timestamp() - updated_at)::int, -1) AS age
        FROM worker_status WHERE id = 1
    """).fetchone()
    return row["age"] if row else -1
