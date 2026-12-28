from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import db
from .runtime import create_api


class Registration(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    alias: str = Field(min_length=2, max_length=40)
    lab: int = Field(ge=1, le=20, strict=True)


def gauges(conn):
    return conn.execute("""
        SELECT count(*) FILTER (WHERE state = 'waiting') AS queue_waiting,
            COALESCE(EXTRACT(EPOCH FROM now() - min(created_at)
                FILTER (WHERE state = 'waiting'))::int, 0) AS queue_oldest_wait_seconds,
            (SELECT COALESCE(max(completed_today),0) FROM worker_status) AS queue_completed_today
        FROM tickets
    """).fetchone()


app = create_api("Очередь на защиту", gauges)


@app.get("/api/state")
def state():
    with db.database() as conn:
        active = conn.execute("SELECT * FROM tickets WHERE state <> 'done' ORDER BY id").fetchall()
        history = conn.execute("""
            SELECT * FROM tickets WHERE state = 'done' ORDER BY finished_at DESC LIMIT 10
        """).fetchall()
        stats = conn.execute("SELECT * FROM worker_status WHERE id = 1").fetchone()
        return {"active": active, "history": history, "stats": stats, "worker_age": db.age(conn)}


@app.post("/api/tickets", status_code=201)
def register(item: Registration):
    with db.database() as conn:
        row = conn.execute("""
            INSERT INTO tickets (alias, lab) VALUES (%s, %s)
            ON CONFLICT DO NOTHING RETURNING *
        """, (item.alias, item.lab)).fetchone()
        if not row:
            raise HTTPException(409, "С таким псевдонимом уже есть активный талон.")
        return row


@app.post("/api/call")
def call_next():
    with db.database() as conn:
        # Два одновременных нажатия не должны вызвать двух студентов.
        conn.execute("SELECT pg_advisory_xact_lock(647121)")
        if conn.execute("SELECT 1 FROM tickets WHERE state = 'called'").fetchone():
            raise HTTPException(409, "Сначала завершите текущую защиту.")
        ticket = conn.execute("""
            UPDATE tickets SET state = 'called', called_at = clock_timestamp()
            WHERE id = (SELECT min(id) FROM tickets WHERE state = 'waiting')
            RETURNING *
        """).fetchone()
        if not ticket:
            raise HTTPException(409, "Нет ожидающих студентов.")
        return ticket


@app.post("/api/tickets/{ticket_id}/complete")
def complete(ticket_id: int):
    with db.database() as conn:
        row = conn.execute("""
            UPDATE tickets SET state = 'done', finished_at = clock_timestamp()
            WHERE id = %s AND state = 'called' RETURNING *
        """, (ticket_id,)).fetchone()
        if not row:
            raise HTTPException(409, "Нужен номер талона, который сейчас на защите.")
        return row
