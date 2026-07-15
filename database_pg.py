"""
MindCompanion++ — PostgreSQL Database Layer (Complete)
======================================================
Drop-in replacement for database.py when DATABASE_URL is set.
Mirrors ALL functions from database.py using PostgreSQL syntax.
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

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
def get_db():
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn

def _cursor(conn):
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

def _q(conn):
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


# ── Users ─────────────────────────────────────────────────────
def create_user(username, email, password_hash):
    conn = get_db()
    c = _cursor(conn)
    try:
        c.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s,%s,%s)",
            (username, email, password_hash)
        )
        conn.commit()
        return True, "Account created successfully."
    except psycopg2.errors.UniqueViolation as e:
        conn.rollback()
        if "username" in str(e):
            return False, "Username already taken."
        return False, "Email already in use."
    finally:
        conn.close()

def get_user_by_email(email):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM users WHERE email=%s", (email,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_id(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM users WHERE id=%s", (user_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


# ── Sessions ──────────────────────────────────────────────────
def create_session(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("INSERT INTO sessions (user_id) VALUES (%s) RETURNING id", (user_id,))
    sid = c.fetchone()["id"]
    conn.commit()
    conn.close()
    return sid

def close_session(session_id, avg_sentiment="neutral"):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "UPDATE sessions SET ended_at=NOW(), avg_sentiment=%s WHERE id=%s",
        (avg_sentiment, session_id)
    )
    conn.commit()
    conn.close()

def get_user_sessions(user_id, limit=20):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM sessions WHERE user_id=%s ORDER BY started_at DESC LIMIT %s",
        (user_id, limit)
    )
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Messages ──────────────────────────────────────────────────
def save_message(session_id, role, content, sentiment="neutral", stress=30, calm=60, sad=20):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO messages (session_id,role,content,sentiment,stress,calm,sad) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (session_id, role, content, sentiment, stress, calm, sad)
    )
    conn.commit()
    conn.close()

def get_session_messages(session_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM messages WHERE session_id=%s ORDER BY created_at ASC", (session_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Mood scores ───────────────────────────────────────────────
def upsert_mood_score(user_id, stress, calm, sad):
    today = now_ist().strftime("%Y-%m-%d")
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        INSERT INTO mood_scores (user_id, date, stress, calm, sad)
        VALUES (%s,%s,%s,%s,%s)
        ON CONFLICT(user_id, date) DO UPDATE SET
            stress = (mood_scores.stress + EXCLUDED.stress) / 2,
            calm   = (mood_scores.calm   + EXCLUDED.calm)   / 2,
            sad    = (mood_scores.sad    + EXCLUDED.sad)     / 2
    """, (user_id, today, stress, calm, sad))
    conn.commit()
    conn.close()

def get_mood_history(user_id, days=14):
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        SELECT date, stress, calm, sad FROM mood_scores
        WHERE user_id=%s
        ORDER BY date DESC LIMIT %s
    """, (user_id, days))
    rows = c.fetchall()
    conn.close()
    result = []
    for r in reversed(rows):
        d = dict(r)
        d["date"] = str(d["date"])
        result.append(d)
    return result


# ── Journal ───────────────────────────────────────────────────
def create_journal_entry(user_id, title, content, mood="neutral"):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO journal_entries (user_id, title, content, mood) VALUES (%s,%s,%s,%s) RETURNING id",
        (user_id, title, content, mood)
    )
    entry_id = c.fetchone()["id"]
    conn.commit()
    conn.close()
    return entry_id

def update_journal_entry(entry_id, user_id, title, content, mood):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "UPDATE journal_entries SET title=%s, content=%s, mood=%s, updated_at=NOW() WHERE id=%s AND user_id=%s",
        (title, content, mood, entry_id, user_id)
    )
    conn.commit()
    conn.close()

def delete_journal_entry(entry_id, user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("DELETE FROM journal_entries WHERE id=%s AND user_id=%s", (entry_id, user_id))
    conn.commit()
    conn.close()

def get_journal_entries(user_id, limit=50):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM journal_entries WHERE user_id=%s ORDER BY created_at DESC LIMIT %s",
        (user_id, limit)
    )
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_journal_entry(entry_id, user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM journal_entries WHERE id=%s AND user_id=%s", (entry_id, user_id))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


# ── Reminders ─────────────────────────────────────────────────
def create_reminder(user_id, label, time, days):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO reminders (user_id, label, time, days) VALUES (%s,%s,%s,%s) RETURNING id",
        (user_id, label, time, json.dumps(days))
    )
    rid = c.fetchone()["id"]
    conn.commit()
    conn.close()
    return rid

def update_reminder(reminder_id, user_id, label, time, days, enabled):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "UPDATE reminders SET label=%s, time=%s, days=%s, enabled=%s WHERE id=%s AND user_id=%s",
        (label, time, json.dumps(days), 1 if enabled else 0, reminder_id, user_id)
    )
    conn.commit()
    conn.close()

def delete_reminder(reminder_id, user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("DELETE FROM reminders WHERE id=%s AND user_id=%s", (reminder_id, user_id))
    conn.commit()
    conn.close()

def get_reminders(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM reminders WHERE user_id=%s ORDER BY time ASC", (user_id,))
    rows = c.fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        try:
            d["days"] = json.loads(d["days"])
        except Exception:
            d["days"] = []
        result.append(d)
    return result


# ── User Profile ──────────────────────────────────────────────
def get_profile(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM user_profiles WHERE user_id=%s", (user_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def upsert_profile(user_id, display_name, bio, theme, language, notifications):
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        INSERT INTO user_profiles (user_id, display_name, bio, theme, language, notifications)
        VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT(user_id) DO UPDATE SET
            display_name  = EXCLUDED.display_name,
            bio           = EXCLUDED.bio,
            theme         = EXCLUDED.theme,
            language      = EXCLUDED.language,
            notifications = EXCLUDED.notifications,
            updated_at    = NOW()
    """, (user_id, display_name, bio, theme, language, 1 if notifications else 0))
    conn.commit()
    conn.close()


# ── Mental Profile ────────────────────────────────────────────
def get_mental_profile(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM user_mental_profile WHERE user_id=%s", (user_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    for field in ("stress_triggers", "coping_styles"):
        try:
            d[field] = json.loads(d[field])
        except Exception:
            d[field] = []
    return d

def upsert_mental_profile(user_id, **kwargs):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT id FROM user_mental_profile WHERE user_id=%s", (user_id,))
    existing = c.fetchone()
    if not existing:
        c.execute("INSERT INTO user_mental_profile (user_id) VALUES (%s)", (user_id,))
        conn.commit()
    sets, vals = [], []
    for k, v in kwargs.items():
        if k in ("stress_triggers", "coping_styles") and isinstance(v, list):
            v = json.dumps(v)
        sets.append(f"{k}=%s")
        vals.append(v)
    if sets:
        vals += [now_ist_str(), user_id]
        c.execute(
            f"UPDATE user_mental_profile SET {', '.join(sets)}, updated_at=%s WHERE user_id=%s",
            vals
        )
        conn.commit()
    conn.close()

def increment_message_count(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        INSERT INTO user_mental_profile (user_id, total_messages)
        VALUES (%s, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            total_messages = user_mental_profile.total_messages + 1,
            updated_at = NOW()
    """, (user_id,))
    conn.commit()
    conn.close()

def reset_mental_profile(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        UPDATE user_mental_profile SET
            stress_triggers='[]', coping_styles='[]',
            baseline_stress=30, baseline_calm=60, baseline_sad=20,
            updated_at=NOW()
        WHERE user_id=%s
    """, (user_id,))
    conn.commit()
    conn.close()


# ── Proactive Check-ins ───────────────────────────────────────
def create_checkin(user_id, message, checkin_type="checkin"):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO proactive_checkins (user_id, message, type) VALUES (%s,%s,%s)",
        (user_id, message, checkin_type)
    )
    c.execute(
        "UPDATE user_mental_profile SET last_checkin=NOW() WHERE user_id=%s",
        (user_id,)
    )
    conn.commit()
    conn.close()

def get_pending_checkins(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM proactive_checkins WHERE user_id=%s AND read=0 ORDER BY sent_at DESC LIMIT 3",
        (user_id,)
    )
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_checkins_read(user_id):
    conn = get_db()
    c = _cursor(conn)
    c.execute("UPDATE proactive_checkins SET read=1 WHERE user_id=%s", (user_id,))
    conn.commit()
    conn.close()


# ── Crisis Events ─────────────────────────────────────────────
def log_crisis_event(user_id, message, risk_level="medium"):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO crisis_events (user_id, message, risk_level) VALUES (%s,%s,%s)",
        (user_id, message, risk_level)
    )
    c.execute("""
        INSERT INTO user_mental_profile (user_id, crisis_count)
        VALUES (%s, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            crisis_count = user_mental_profile.crisis_count + 1,
            updated_at = NOW()
    """, (user_id,))
    conn.commit()
    conn.close()


# ── Streak ────────────────────────────────────────────────────
def get_streak(user_id: int) -> int:
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT date FROM mood_scores WHERE user_id=%s ORDER BY date DESC LIMIT 365",
        (user_id,)
    )
    rows = c.fetchall()
    conn.close()
    if not rows:
        return 0
    dates = sorted([str(r["date"]) for r in rows], reverse=True)
    today = now_ist().strftime("%Y-%m-%d")
    streak = 0
    expected = today
    for d in dates:
        if d == expected:
            streak += 1
            dt = datetime.strptime(expected, "%Y-%m-%d") - timedelta(days=1)
            expected = dt.strftime("%Y-%m-%d")
        else:
            break
    return streak

def upsert_streak(user_id: int):
    pass  # Streak computed from mood_scores, no separate table needed


# ── Goals ─────────────────────────────────────────────────────
def create_goal(user_id: int, title: str, goal_type: str, target: int) -> int:
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO goals (user_id, title, type, target) VALUES (%s,%s,%s,%s) RETURNING id",
        (user_id, title, goal_type, target)
    )
    gid = c.fetchone()["id"]
    conn.commit()
    conn.close()
    return gid

def get_goals(user_id: int) -> list:
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM goals WHERE user_id=%s ORDER BY created_at DESC LIMIT 20",
        (user_id,)
    )
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_goal_progress(user_id: int):
    conn = get_db()
    c = _cursor(conn)
    c.execute("SELECT * FROM goals WHERE user_id=%s AND completed=0", (user_id,))
    goals = c.fetchall()
    for g in goals:
        g = dict(g)
        created_date = str(g["created_at"])[:10]
        c.execute(
            "SELECT COUNT(*) as cnt FROM mood_scores WHERE user_id=%s AND date >= %s",
            (user_id, created_date)
        )
        count = c.fetchone()["cnt"]
        new_progress = min(count, g["target"])
        completed = 1 if new_progress >= g["target"] else 0
        c.execute(
            "UPDATE goals SET progress=%s, completed=%s, updated_at=NOW() WHERE id=%s",
            (new_progress, completed, g["id"])
        )
    conn.commit()
    conn.close()


# ── Daily Check-ins ───────────────────────────────────────────
def save_daily_checkin(user_id: int, energy: int, stress: int, sleep: int,
                        mood_emoji: str, note: str) -> bool:
    today = now_ist().strftime("%Y-%m-%d")
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        INSERT INTO daily_checkins (user_id, date, energy, stress, sleep, mood_emoji, note)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT(user_id, date) DO UPDATE SET
            energy=EXCLUDED.energy, stress=EXCLUDED.stress,
            sleep=EXCLUDED.sleep, mood_emoji=EXCLUDED.mood_emoji, note=EXCLUDED.note
    """, (user_id, today, energy, stress, sleep, mood_emoji, note))
    conn.commit()
    conn.close()
    return True

def get_daily_checkins(user_id: int, days: int = 14) -> list:
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM daily_checkins WHERE user_id=%s ORDER BY date DESC LIMIT %s",
        (user_id, days)
    )
    rows = c.fetchall()
    conn.close()
    result = []
    for r in reversed(rows):
        d = dict(r)
        d["date"] = str(d["date"])
        result.append(d)
    return result

def get_todays_checkin(user_id: int) -> dict:
    today = now_ist().strftime("%Y-%m-%d")
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "SELECT * FROM daily_checkins WHERE user_id=%s AND date=%s",
        (user_id, today)
    )
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


# ── Badges ────────────────────────────────────────────────────
BADGE_DEFINITIONS = [
    {"id": "first_chat",    "title": "First Step",       "emoji": "🌱", "desc": "Sent your first message",              "threshold": 1,   "metric": "total_messages"},
    {"id": "chat_10",       "title": "Opening Up",       "emoji": "💬", "desc": "Sent 10 messages",                    "threshold": 10,  "metric": "total_messages"},
    {"id": "chat_50",       "title": "Regular",          "emoji": "🗣️", "desc": "Sent 50 messages",                    "threshold": 50,  "metric": "total_messages"},
    {"id": "chat_100",      "title": "Committed",        "emoji": "💪", "desc": "Sent 100 messages",                   "threshold": 100, "metric": "total_messages"},
    {"id": "streak_3",      "title": "3-Day Streak",     "emoji": "🔥", "desc": "Used MindCompanion++ 3 days in a row","threshold": 3,   "metric": "streak"},
    {"id": "streak_7",      "title": "Week Warrior",     "emoji": "⚡", "desc": "7-day streak",                        "threshold": 7,   "metric": "streak"},
    {"id": "streak_30",     "title": "Monthly Champion", "emoji": "🏆", "desc": "30-day streak",                       "threshold": 30,  "metric": "streak"},
    {"id": "journal_1",     "title": "First Entry",      "emoji": "📓", "desc": "Wrote your first journal entry",      "threshold": 1,   "metric": "journal_count"},
    {"id": "journal_10",    "title": "Reflective",       "emoji": "✍️", "desc": "Wrote 10 journal entries",            "threshold": 10,  "metric": "journal_count"},
    {"id": "goal_1",        "title": "Goal Setter",      "emoji": "🎯", "desc": "Created your first wellness goal",    "threshold": 1,   "metric": "goals_created"},
    {"id": "goal_complete", "title": "Goal Achiever",    "emoji": "✅", "desc": "Completed a wellness goal",           "threshold": 1,   "metric": "goals_completed"},
    {"id": "no_crisis_7",   "title": "Safe Week",        "emoji": "💙", "desc": "7 days without a crisis event",       "threshold": 7,   "metric": "days_since_crisis"},
]

def compute_badges(user_id: int) -> list:
    conn = get_db()
    c = _cursor(conn)

    c.execute("SELECT total_messages FROM user_mental_profile WHERE user_id=%s", (user_id,))
    mental = c.fetchone()
    total_messages = mental["total_messages"] if mental else 0

    streak = get_streak(user_id)

    c.execute("SELECT COUNT(*) as cnt FROM journal_entries WHERE user_id=%s", (user_id,))
    journal_count = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM goals WHERE user_id=%s", (user_id,))
    goals_created = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM goals WHERE user_id=%s AND completed=1", (user_id,))
    goals_completed = c.fetchone()["cnt"]

    c.execute(
        "SELECT created_at FROM crisis_events WHERE user_id=%s ORDER BY created_at DESC LIMIT 1",
        (user_id,)
    )
    last_crisis = c.fetchone()
    if last_crisis:
        try:
            lc_dt = last_crisis["created_at"].replace(tzinfo=None)
            days_since_crisis = (datetime.utcnow() - lc_dt).days
        except Exception:
            days_since_crisis = 999
    else:
        days_since_crisis = 999

    conn.close()

    metrics = {
        "total_messages":    total_messages,
        "streak":            streak,
        "journal_count":     journal_count,
        "goals_created":     goals_created,
        "goals_completed":   goals_completed,
        "days_since_crisis": days_since_crisis,
    }

    earned = []
    for badge in BADGE_DEFINITIONS:
        metric_val = metrics.get(badge["metric"], 0)
        if metric_val >= badge["threshold"]:
            earned.append({"id": badge["id"], "title": badge["title"], "emoji": badge["emoji"], "desc": badge["desc"], "earned": True})
        else:
            earned.append({"id": badge["id"], "title": badge["title"], "emoji": badge["emoji"], "desc": badge["desc"], "earned": False, "progress": metric_val, "target": badge["threshold"]})
    return earned


# ── Intervention Feedback ─────────────────────────────────────
def record_intervention_feedback(user_id: int, intervention_id: str, title: str, helpful: bool):
    conn = get_db()
    c = _cursor(conn)
    c.execute(
        "INSERT INTO intervention_feedback (user_id, intervention_id, title, helpful) VALUES (%s,%s,%s,%s)",
        (user_id, intervention_id, title, 1 if helpful else 0)
    )
    conn.commit()
    conn.close()

def get_effective_interventions(user_id: int) -> list:
    conn = get_db()
    c = _cursor(conn)
    c.execute("""
        SELECT intervention_id, COUNT(*) as cnt
        FROM intervention_feedback
        WHERE user_id=%s AND helpful=1
        GROUP BY intervention_id
        ORDER BY cnt DESC LIMIT 10
    """, (user_id,))
    rows = c.fetchall()
    conn.close()
    return [r["intervention_id"] for r in rows]


# ── Migration helper ──────────────────────────────────────────
def migrate_from_sqlite(sqlite_path: str):
    """
    One-time migration from SQLite to PostgreSQL.
    Run once: python -c "from database_pg import migrate_from_sqlite; migrate_from_sqlite('mindcompanion.db')"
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
                print(f"  ⏭  {table}: empty")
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
