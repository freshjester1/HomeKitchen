"""Versioned additive database migrations for existing kitchens."""

SCHEMA_VERSION = 9


def migrate_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
    if conn.execute('SELECT 1 FROM schema_migrations WHERE version=?',(SCHEMA_VERSION,)).fetchone():
        return
    conn.execute('CREATE INDEX IF NOT EXISTS purchase_events_seed ON purchase_events(seed)')
    conn.execute('CREATE INDEX IF NOT EXISTS purchase_events_name_created ON purchase_events(name,created)')
    conn.execute('CREATE INDEX IF NOT EXISTS reminder_sent_day ON reminder_sent(day)')
    conn.execute('CREATE TABLE IF NOT EXISTS spontaneous_batch (id INTEGER PRIMARY KEY, request_id TEXT NOT NULL, recipe TEXT NOT NULL, portions INTEGER NOT NULL, UNIQUE(request_id,recipe))')
    conn.execute('CREATE TABLE IF NOT EXISTS cooking_timers (user_id INTEGER NOT NULL, seed INTEGER NOT NULL, task TEXT NOT NULL, deadline REAL NOT NULL, PRIMARY KEY(user_id,seed,task))')
    conn.execute('CREATE TABLE IF NOT EXISTS stock_minimum (name TEXT PRIMARY KEY, quantity REAL NOT NULL, unit TEXT NOT NULL, store TEXT NOT NULL DEFAULT \'\')')
    conn.execute('CREATE TABLE IF NOT EXISTS inventory_undo (name TEXT PRIMARY KEY, unit TEXT NOT NULL, before TEXT NOT NULL, after TEXT NOT NULL)')
    conn.execute('INSERT INTO schema_migrations(version) VALUES(?)',(SCHEMA_VERSION,))
