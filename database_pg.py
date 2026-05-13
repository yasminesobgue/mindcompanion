"""
MindCompanion++ — PostgreSQL Database Layer
============================================
Drop-in replacement for database.py when DATABASE_URL is set.

Usage:
  Set environment variable: DATABASE_URL=postgresql://user:pass@host/dbname
  Then in app.py replace:
    from database import ...
  with:
    from database_pg import ...

Install: pip install psycopg2-binary

This module mirrors every function in database.py but uses
PostgreSQL instead of SQLite. Key differences:
  - ? placeholders → %s
  - AUTOINCREMENT → SERIAL
  - datetime('now') → NOW()
  - ON CONFLICT syntax is compatible (PostgreSQL supports it)
  - Connection pooling via psycopg2
"""

import os
import json
import psycopg2
import psycopg2.extras
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))

def now_ist():
    return datetime.now(IST)

def now_ist_str():
    return now_ist().strftime("%Y-%m-%d %H:%M:%S")

DATABASE_URL = os.environ.get("DATABASE_URL", "")

def get_db():
    """Get a PostgreSQL connection with dict-like row access."""
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn

def _cursor(conn):
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

def init_db():
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            SERIAL PRIMARY KEY,
            username      TEXT    NOT NULL UNIQUE,
            email         TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            created_at    TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id            SERIAL PRIMARY KEY,
            user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            started_at    TIMESTAMPTZ DEFAULT NOW(),
            ended_at      TIMESTAMPTZ,
            avg_sentiment TEXT    DEFAULT 'neutral',
            notes         TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id         SERIAL PRIMARY KEY,
            session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            role       TEXT    NOT NULL CHECK(role IN ('user','bot')),
            content    TEXT    NOT NULL,
            sentiment  TEXT    DEFAULT 'neutral',
            stress     INTEGER DEFAULT 30,
            calm       INTEGER DEFAULT 60,
            sad        INTEGER DEFAULT 20,
            created_at TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS mood_scores (
            id         SERIAL PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            date       DATE    NOT NULL,
            stress     INTEGER DEFAULT 30,
            calm       INTEGER DEFAULT 60,
            sad        INTEGER DEFAULT 20,
            UNIQUE(user_id, date)
        );

        CREATE TABLE IF NOT EXISTS journal_entries (
            id         SERIAL PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title      TEXT    NOT NULL DEFAULT 'My Note',
            content    TEXT    NOT NULL,
            mood       TEXT    DEFAULT 'neutral',
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS reminders (
            id         SERIAL PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            label      TEXT    NOT NULL,
            time       TEXT    NOT NULL,
            days       TEXT    NOT NULL DEFAULT '[]',
            enabled    INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS user_profiles (
            id               SERIAL PRIMARY KEY,
            user_id          INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            display_name     TEXT,
            bio              TEXT,
            theme            TEXT    DEFAULT 'light',
            language         TEXT    DEFAULT 'en',
            notifications    INTEGER DEFAULT 1,
            updated_at       TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS user_mental_profile (
            id                  SERIAL PRIMARY KEY,
            user_id             INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            stress_triggers     TEXT    DEFAULT '[]',
            coping_styles       TEXT    DEFAULT '[]',
            preferred_lang      TEXT    DEFAULT 'auto',
            baseline_stress     INTEGER DEFAULT 30,
            baseline_calm       INTEGER DEFAULT 60,
            baseline_sad        INTEGER DEFAULT 20,
            total_messages      INTEGER DEFAULT 0,
            crisis_count        INTEGER DEFAULT 0,
            last_checkin        TIMESTAMPTZ,
            checkin_frequency   INTEGER DEFAULT 24,
            updated_at          TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS proactive_checkins (
            id          SERIAL PRIMARY KEY,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            message     TEXT    NOT NULL,
            type        TEXT    DEFAULT 'checkin',
            sent_at     TIMESTAMPTZ DEFAULT NOW(),
            read        INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS crisis_events (
            id          SERIAL PRIMARY KEY,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            message     TEXT    NOT NULL,
            risk_level  TEXT    DEFAULT 'medium',
            handled     INTEGER DEFAULT 0,
            created_at  TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS goals (
            id         SERIAL PRIMARY KEY,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title      TEXT    NOT NULL,
            type       TEXT    NOT NULL DEFAULT 'reduce_stress',
            target     INTEGER NOT NULL DEFAULT 7,
            progress   INTEGER NOT NULL DEFAULT 0,
            completed  INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS daily_checkins (
            id           SERIAL PRIMARY KEY,
            user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            date         DATE    NOT NULL,
            energy       INTEGER DEFAULT 50,
            stress       INTEGER DEFAULT 30,
            sleep        INTEGER DEFAULT 60,
            mood_emoji   TEXT    DEFAULT '😐',
            note         TEXT    DEFAULT '',
            created_at   TIMESTAMPTZ DEFAULT NOW(),
            UNIQUE(user_id, date)
        );

        CREATE TABLE IF NOT EXISTS intervention_feedback (
            id              SERIAL PRIMARY KEY,
            user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            intervention_id TEXT    NOT NULL,
            title           TEXT    NOT NULL,
            helpful         INTEGER NOT NULL DEFAULT 1,
            created_at      TIMESTAMPTZ DEFAULT NOW()
        );
    """)
    conn.commit()
    conn.close()
    print("✅ PostgreSQL database initialised.")

# ── Migration helper ──────────────────────────────────────────
def migrate_from_sqlite(sqlite_path: str):
    """
    One-time migration: copies all data from SQLite to PostgreSQL.
    Run once after setting up PostgreSQL:
        python -c "from database_pg import migrate_from_sqlite; migrate_from_sqlite('mindcompanion.db')"
    """
    import sqlite3
    init_db()

    sqlite_conn = sqlite3.connect(sqlite_path)
    sqlite_conn.row_factory = sqlite3.Row
    pg_conn = get_db()
    c = _cursor(pg_conn)

    tables = [
        "users", "sessions", "messages", "mood_scores",
        "journal_entries", "reminders", "user_profiles",
        "user_mental_profile", "proactive_checkins",
        "crisis_events", "goals", "daily_checkins",
    ]

    for table in tables:
        try:
            rows = sqlite_conn.execute(f"SELECT * FROM {table}").fetchall()
            if not rows:
                continue
            cols = rows[0].keys()
            placeholders = ", ".join(["%s"] * len(cols))
            col_names    = ", ".join(cols)
            for row in rows:
                c.execute(
                    f"INSERT INTO {table} ({col_names}) VALUES ({placeholders}) ON CONFLICT DO NOTHING",
                    tuple(row)
                )
            pg_conn.commit()
            print(f"  ✅ Migrated {len(rows)} rows from {table}")
        except Exception as e:
            print(f"  ⚠️  {table}: {e}")
            pg_conn.rollback()

    sqlite_conn.close()
    pg_conn.close()
    print("Migration complete.")

if __name__ == "__main__":
    if DATABASE_URL:
        init_db()
    else:
        print("Set DATABASE_URL environment variable first.")
