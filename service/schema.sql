CREATE TABLE IF NOT EXISTS tickets (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alias text NOT NULL,
    lab integer NOT NULL CHECK (lab BETWEEN 1 AND 20),
    state text NOT NULL DEFAULT 'waiting' CHECK (state IN ('waiting','called','done')),
    created_at timestamptz NOT NULL DEFAULT now(),
    called_at timestamptz,
    finished_at timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS one_called ON tickets (state) WHERE state = 'called';
CREATE UNIQUE INDEX IF NOT EXISTS one_entry ON tickets (lower(alias)) WHERE state <> 'done';
CREATE TABLE IF NOT EXISTS worker_status (
    id integer PRIMARY KEY CHECK (id = 1),
    updated_at timestamptz NOT NULL,
    completed_today integer NOT NULL,
    avg_wait_seconds integer NOT NULL
);
