"""Каждый цикл обновляет статистику по защитам, завершённым сегодня по UTC."""
from .db import database
from .runtime import run_worker


def tick():
    with database() as conn:
        conn.execute("""
            INSERT INTO worker_status (id, updated_at, completed_today, avg_wait_seconds)
            SELECT 1, clock_timestamp(), count(*),
                   COALESCE(avg(EXTRACT(EPOCH FROM called_at - created_at))::int, 0)
            FROM tickets WHERE finished_at >= CURRENT_DATE
            ON CONFLICT (id) DO UPDATE SET
                updated_at = EXCLUDED.updated_at,
                completed_today = EXCLUDED.completed_today,
                avg_wait_seconds = EXCLUDED.avg_wait_seconds
        """)


if __name__ == "__main__":
    run_worker(tick)
