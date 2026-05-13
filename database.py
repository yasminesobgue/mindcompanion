import sqlite3
import os
import json
from datetime import datetime, timezone, timedelta

# IST = UTC+5:30
IST = timezone(timedelta(hours=5, minutes=30))

def now_ist():
    """Return current datetime in IST."""
    return datetime.now(IST)

def now_ist_str():
    """Return current IST datetime as ISO string (for DB storage)."""
    return now_ist().strftime("%Y-%m-%d %H:%M:%S")

DB_PATH = os.path.join(
    os.environ.get("RENDER_DISK_PATH", os.path.dirname(__file__)),
    "mindcompanion.db"
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            email         TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            started_at    TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes')),
            ended_at      TEXT,
            avg_sentiment TEXT    DEFAULT 'neutral',
            notes         TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            role       TEXT    NOT NULL CHECK(role IN ('user','bot')),
            content    TEXT    NOT NULL,
            sentiment  TEXT    DEFAULT 'neutral',
            stress     INTEGER DEFAULT 30,
            calm       INTEGER DEFAULT 60,
            sad        INTEGER DEFAULT 20,
            created_at TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS mood_scores (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            date       TEXT    NOT NULL,
            stress     INTEGER DEFAULT 30,
            calm       INTEGER DEFAULT 60,
            sad        INTEGER DEFAULT 20,
            UNIQUE(user_id, date)
        );

        CREATE TABLE IF NOT EXISTS journal_entries (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title      TEXT    NOT NULL DEFAULT 'My Note',
            content    TEXT    NOT NULL,
            mood       TEXT    DEFAULT 'neutral',
            created_at TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes')),
            updated_at TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS reminders (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            label      TEXT    NOT NULL,
            time       TEXT    NOT NULL,
            days       TEXT    NOT NULL DEFAULT '[]',
            enabled    INTEGER NOT NULL DEFAULT 1,
            created_at TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS user_profiles (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id          INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            display_name     TEXT,
            bio              TEXT,
            theme            TEXT    DEFAULT 'light',
            language         TEXT    DEFAULT 'en',
            notifications    INTEGER DEFAULT 1,
            updated_at       TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS user_mental_profile (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id             INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            stress_triggers     TEXT    DEFAULT '[]',
            coping_styles       TEXT    DEFAULT '[]',
            preferred_lang      TEXT    DEFAULT 'auto',
            baseline_stress     INTEGER DEFAULT 30,
            baseline_calm       INTEGER DEFAULT 60,
            baseline_sad        INTEGER DEFAULT 20,
            total_messages      INTEGER DEFAULT 0,
            crisis_count        INTEGER DEFAULT 0,
            last_checkin        TEXT,
            checkin_frequency   INTEGER DEFAULT 24,
            updated_at          TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );

        CREATE TABLE IF NOT EXISTS proactive_checkins (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            message     TEXT    NOT NULL,
            type        TEXT    DEFAULT 'checkin',
            sent_at     TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes')),
            read        INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS crisis_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            message     TEXT    NOT NULL,
            risk_level  TEXT    DEFAULT 'medium',
            handled     INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        );
    """)
    conn.commit()
    conn.close()
    print("✅ Base de données initialisée.")

# ── Users ────────────────────────────────────────────────────
def create_user(username, email, password_hash):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
            (username, email, password_hash)
        )
        conn.commit()
        return True, "Compte créé avec succès."
    except sqlite3.IntegrityError as e:
        if "username" in str(e):
            return False, "Ce nom d'utilisateur est déjà pris."
        return False, "Cet email est déjà utilisé."
    finally:
        conn.close()

def get_user_by_email(email):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_id(user_id):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

# ── Sessions ─────────────────────────────────────────────────
def create_session(user_id):
    conn = get_db()
    cur = conn.execute("INSERT INTO sessions (user_id) VALUES (?)", (user_id,))
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id

def close_session(session_id, avg_sentiment="neutral"):
    conn = get_db()
    conn.execute(
        "UPDATE sessions SET ended_at=datetime('now'), avg_sentiment=? WHERE id=?",
        (avg_sentiment, session_id)
    )
    conn.commit()
    conn.close()

def get_user_sessions(user_id, limit=20):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM sessions WHERE user_id=? ORDER BY started_at DESC LIMIT ?",
        (user_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ── Messages ─────────────────────────────────────────────────
def save_message(session_id, role, content, sentiment="neutral", stress=30, calm=60, sad=20):
    conn = get_db()
    conn.execute(
        "INSERT INTO messages (session_id,role,content,sentiment,stress,calm,sad) VALUES (?,?,?,?,?,?,?)",
        (session_id, role, content, sentiment, stress, calm, sad)
    )
    conn.commit()
    conn.close()

def get_session_messages(session_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM messages WHERE session_id=? ORDER BY created_at ASC",
        (session_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ── Mood scores ───────────────────────────────────────────────
def upsert_mood_score(user_id, stress, calm, sad):
    today = now_ist().strftime("%Y-%m-%d")
    conn = get_db()
    conn.execute("""
        INSERT INTO mood_scores (user_id, date, stress, calm, sad)
        VALUES (?,?,?,?,?)
        ON CONFLICT(user_id, date) DO UPDATE SET
            stress = (stress + excluded.stress) / 2,
            calm   = (calm   + excluded.calm)   / 2,
            sad    = (sad    + excluded.sad)     / 2
    """, (user_id, today, stress, calm, sad))
    conn.commit()
    conn.close()

def get_mood_history(user_id, days=14):
    conn = get_db()
    rows = conn.execute("""
        SELECT date, stress, calm, sad FROM mood_scores
        WHERE user_id=?
        ORDER BY date DESC LIMIT ?
    """, (user_id, days)).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]

# ── Journal ───────────────────────────────────────────────────
def create_journal_entry(user_id, title, content, mood="neutral"):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO journal_entries (user_id, title, content, mood) VALUES (?,?,?,?)",
        (user_id, title, content, mood)
    )
    conn.commit()
    entry_id = cur.lastrowid
    conn.close()
    return entry_id

def update_journal_entry(entry_id, user_id, title, content, mood):
    conn = get_db()
    conn.execute(
        """UPDATE journal_entries
           SET title=?, content=?, mood=?, updated_at=datetime('now')
           WHERE id=? AND user_id=?""",
        (title, content, mood, entry_id, user_id)
    )
    conn.commit()
    conn.close()

def delete_journal_entry(entry_id, user_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM journal_entries WHERE id=? AND user_id=?",
        (entry_id, user_id)
    )
    conn.commit()
    conn.close()

def get_journal_entries(user_id, limit=50):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM journal_entries WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_journal_entry(entry_id, user_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM journal_entries WHERE id=? AND user_id=?",
        (entry_id, user_id)
    ).fetchone()
    conn.close()
    return dict(row) if row else None

# ── Reminders ─────────────────────────────────────────────────
def create_reminder(user_id, label, time, days):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO reminders (user_id, label, time, days) VALUES (?,?,?,?)",
        (user_id, label, time, json.dumps(days))
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return rid

def update_reminder(reminder_id, user_id, label, time, days, enabled):
    conn = get_db()
    conn.execute(
        "UPDATE reminders SET label=?, time=?, days=?, enabled=? WHERE id=? AND user_id=?",
        (label, time, json.dumps(days), 1 if enabled else 0, reminder_id, user_id)
    )
    conn.commit()
    conn.close()

def delete_reminder(reminder_id, user_id):
    conn = get_db()
    conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?", (reminder_id, user_id))
    conn.commit()
    conn.close()

def get_reminders(user_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM reminders WHERE user_id=? ORDER BY time ASC",
        (user_id,)
    ).fetchall()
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
    row = conn.execute(
        "SELECT * FROM user_profiles WHERE user_id=?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def upsert_profile(user_id, display_name, bio, theme, language, notifications):
    conn = get_db()
    conn.execute("""
        INSERT INTO user_profiles (user_id, display_name, bio, theme, language, notifications)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            display_name  = excluded.display_name,
            bio           = excluded.bio,
            theme         = excluded.theme,
            language      = excluded.language,
            notifications = excluded.notifications,
            updated_at    = datetime('now')
    """, (user_id, display_name, bio, theme, language, 1 if notifications else 0))
    conn.commit()
    conn.close()

# ── Mental Profile (personalization) ─────────────────────────
def get_mental_profile(user_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM user_mental_profile WHERE user_id=?", (user_id,)
    ).fetchone()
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
    existing = conn.execute(
        "SELECT id FROM user_mental_profile WHERE user_id=?", (user_id,)
    ).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO user_mental_profile (user_id) VALUES (?)", (user_id,)
        )
        conn.commit()
    sets, vals = [], []
    for k, v in kwargs.items():
        if k in ("stress_triggers", "coping_styles") and isinstance(v, list):
            v = json.dumps(v)
        sets.append(f"{k}=?")
        vals.append(v)
    if sets:
        vals += [now_ist_str(), user_id]
        conn.execute(
            f"UPDATE user_mental_profile SET {', '.join(sets)}, updated_at=? WHERE user_id=?",
            vals
        )
        conn.commit()
    conn.close()

def increment_message_count(user_id):
    conn = get_db()
    conn.execute(
        "INSERT INTO user_mental_profile (user_id, total_messages) VALUES (?,1) "
        "ON CONFLICT(user_id) DO UPDATE SET total_messages=total_messages+1, updated_at=datetime('now')",
        (user_id,)
    )
    conn.commit()
    conn.close()

# ── Proactive check-ins ───────────────────────────────────────
def create_checkin(user_id, message, checkin_type="checkin"):
    conn = get_db()
    conn.execute(
        "INSERT INTO proactive_checkins (user_id, message, type) VALUES (?,?,?)",
        (user_id, message, checkin_type)
    )
    conn.execute(
        "UPDATE user_mental_profile SET last_checkin=datetime('now') WHERE user_id=?",
        (user_id,)
    )
    conn.commit()
    conn.close()

def get_pending_checkins(user_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM proactive_checkins WHERE user_id=? AND read=0 ORDER BY sent_at DESC LIMIT 3",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_checkins_read(user_id):
    conn = get_db()
    conn.execute(
        "UPDATE proactive_checkins SET read=1 WHERE user_id=?", (user_id,)
    )
    conn.commit()
    conn.close()

# ── Crisis events ─────────────────────────────────────────────
def log_crisis_event(user_id, message, risk_level="medium"):
    conn = get_db()
    conn.execute(
        "INSERT INTO crisis_events (user_id, message, risk_level) VALUES (?,?,?)",
        (user_id, message, risk_level)
    )
    conn.execute(
        "INSERT INTO user_mental_profile (user_id, crisis_count) VALUES (?,1) "
        "ON CONFLICT(user_id) DO UPDATE SET crisis_count=crisis_count+1, updated_at=datetime('now')",
        (user_id,)
    )
    conn.commit()
    conn.close()

# ── Streak ────────────────────────────────────────────────────
def get_streak(user_id: int) -> int:
    """Count consecutive days the user has mood data."""
    conn = get_db()
    rows = conn.execute(
        "SELECT date FROM mood_scores WHERE user_id=? ORDER BY date DESC LIMIT 365",
        (user_id,)
    ).fetchall()
    conn.close()
    if not rows:
        return 0
    dates = sorted([r["date"] for r in rows], reverse=True)
    today = now_ist().strftime("%Y-%m-%d")
    streak = 0
    expected = today
    for d in dates:
        if d == expected:
            streak += 1
            dt = datetime.strptime(expected, "%Y-%m-%d")
            dt -= __import__("datetime").timedelta(days=1)
            expected = dt.strftime("%Y-%m-%d")
        else:
            break
    return streak

def upsert_streak(user_id: int):
    """Called on each chat — updates mood_scores which drives streak."""
    pass  # streak is computed from mood_scores, no separate table needed

# ── Goals ─────────────────────────────────────────────────────
def _ensure_goals_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title      TEXT    NOT NULL,
            type       TEXT    NOT NULL DEFAULT 'reduce_stress',
            target     INTEGER NOT NULL DEFAULT 7,
            progress   INTEGER NOT NULL DEFAULT 0,
            completed  INTEGER NOT NULL DEFAULT 0,
            created_at TEXT    DEFAULT (datetime('now')),
            updated_at TEXT    DEFAULT (datetime('now'))
        )
    """)

def create_goal(user_id: int, title: str, goal_type: str, target: int) -> int:
    conn = get_db()
    _ensure_goals_table(conn)
    cur = conn.execute(
        "INSERT INTO goals (user_id, title, type, target) VALUES (?,?,?,?)",
        (user_id, title, goal_type, target)
    )
    conn.commit()
    gid = cur.lastrowid
    conn.close()
    return gid

def get_goals(user_id: int) -> list:
    conn = get_db()
    _ensure_goals_table(conn)
    rows = conn.execute(
        "SELECT * FROM goals WHERE user_id=? ORDER BY created_at DESC LIMIT 20",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_goal_progress(user_id: int):
    """Auto-advance streak-type goals based on mood data."""
    conn = get_db()
    _ensure_goals_table(conn)
    goals = conn.execute(
        "SELECT * FROM goals WHERE user_id=? AND completed=0", (user_id,)
    ).fetchall()
    today = now_ist().strftime("%Y-%m-%d")
    for g in goals:
        g = dict(g)
        if g["type"] == "streak":
            # progress = current streak
            from database import get_streak as _gs
            pass  # handled separately
        else:
            # progress = days with mood data since goal creation
            count = conn.execute(
                "SELECT COUNT(*) as c FROM mood_scores WHERE user_id=? AND date >= ?",
                (user_id, g["created_at"][:10])
            ).fetchone()["c"]
            new_progress = min(count, g["target"])
            completed    = 1 if new_progress >= g["target"] else 0
            conn.execute(
                "UPDATE goals SET progress=?, completed=?, updated_at=? WHERE id=?",
                (new_progress, completed, today, g["id"])
            )
    conn.commit()
    conn.close()

# ── Reset mental profile ──────────────────────────────────────
def reset_mental_profile(user_id: int):
    conn = get_db()
    conn.execute(
        """UPDATE user_mental_profile SET
           stress_triggers='[]', coping_styles='[]',
           baseline_stress=30, baseline_calm=60, baseline_sad=20,
           updated_at=datetime('now')
           WHERE user_id=?""",
        (user_id,)
    )
    conn.commit()
    conn.close()


# ── Badges & Milestones ───────────────────────────────────────
BADGE_DEFINITIONS = [
    # (id, title, emoji, description, check_fn_name)
    {"id": "first_chat",    "title": "First Step",       "emoji": "🌱",
     "desc": "Sent your first message",          "threshold": 1,   "metric": "total_messages"},
    {"id": "chat_10",       "title": "Opening Up",       "emoji": "💬",
     "desc": "Sent 10 messages",                 "threshold": 10,  "metric": "total_messages"},
    {"id": "chat_50",       "title": "Regular",          "emoji": "🗣️",
     "desc": "Sent 50 messages",                 "threshold": 50,  "metric": "total_messages"},
    {"id": "chat_100",      "title": "Committed",        "emoji": "💪",
     "desc": "Sent 100 messages",                "threshold": 100, "metric": "total_messages"},
    {"id": "streak_3",      "title": "3-Day Streak",     "emoji": "🔥",
     "desc": "Used MindCompanion++ 3 days in a row", "threshold": 3,  "metric": "streak"},
    {"id": "streak_7",      "title": "Week Warrior",     "emoji": "⚡",
     "desc": "7-day streak",                     "threshold": 7,   "metric": "streak"},
    {"id": "streak_30",     "title": "Monthly Champion", "emoji": "🏆",
     "desc": "30-day streak",                    "threshold": 30,  "metric": "streak"},
    {"id": "journal_1",     "title": "First Entry",      "emoji": "📓",
     "desc": "Wrote your first journal entry",   "threshold": 1,   "metric": "journal_count"},
    {"id": "journal_10",    "title": "Reflective",       "emoji": "✍️",
     "desc": "Wrote 10 journal entries",         "threshold": 10,  "metric": "journal_count"},
    {"id": "goal_1",        "title": "Goal Setter",      "emoji": "🎯",
     "desc": "Created your first wellness goal", "threshold": 1,   "metric": "goals_created"},
    {"id": "goal_complete", "title": "Goal Achiever",    "emoji": "✅",
     "desc": "Completed a wellness goal",        "threshold": 1,   "metric": "goals_completed"},
    {"id": "no_crisis_7",   "title": "Safe Week",        "emoji": "💙",
     "desc": "7 days without a crisis event",    "threshold": 7,   "metric": "days_since_crisis"},
]

def compute_badges(user_id: int) -> list:
    """Compute which badges the user has earned."""
    conn = get_db()

    mental = conn.execute(
        "SELECT total_messages FROM user_mental_profile WHERE user_id=?", (user_id,)
    ).fetchone()
    total_messages = mental["total_messages"] if mental else 0

    streak = get_streak(user_id)

    journal_count = conn.execute(
        "SELECT COUNT(*) as c FROM journal_entries WHERE user_id=?", (user_id,)
    ).fetchone()["c"]

    _ensure_goals_table(conn)
    goals_created = conn.execute(
        "SELECT COUNT(*) as c FROM goals WHERE user_id=?", (user_id,)
    ).fetchone()["c"]
    goals_completed = conn.execute(
        "SELECT COUNT(*) as c FROM goals WHERE user_id=? AND completed=1", (user_id,)
    ).fetchone()["c"]

    # Days since last crisis event
    last_crisis = conn.execute(
        "SELECT created_at FROM crisis_events WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
        (user_id,)
    ).fetchone()
    if last_crisis:
        try:
            lc_dt = datetime.strptime(last_crisis["created_at"][:10], "%Y-%m-%d")
            days_since_crisis = (now_ist().replace(tzinfo=None) - lc_dt).days
        except Exception:
            days_since_crisis = 999
    else:
        days_since_crisis = 999  # never had a crisis

    conn.close()

    metrics = {
        "total_messages":  total_messages,
        "streak":          streak,
        "journal_count":   journal_count,
        "goals_created":   goals_created,
        "goals_completed": goals_completed,
        "days_since_crisis": days_since_crisis,
    }

    earned = []
    for badge in BADGE_DEFINITIONS:
        metric_val = metrics.get(badge["metric"], 0)
        if metric_val >= badge["threshold"]:
            earned.append({
                "id":    badge["id"],
                "title": badge["title"],
                "emoji": badge["emoji"],
                "desc":  badge["desc"],
                "earned": True,
            })
        else:
            earned.append({
                "id":      badge["id"],
                "title":   badge["title"],
                "emoji":   badge["emoji"],
                "desc":    badge["desc"],
                "earned":  False,
                "progress": metric_val,
                "target":   badge["threshold"],
            })

    return earned



# ── Daily Check-ins ───────────────────────────────────────────
def _ensure_checkin_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_checkins (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            date         TEXT    NOT NULL,
            energy       INTEGER DEFAULT 50,
            stress       INTEGER DEFAULT 30,
            sleep        INTEGER DEFAULT 60,
            mood_emoji   TEXT    DEFAULT "😐",
            note         TEXT    DEFAULT "",
            created_at   TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes')),
            UNIQUE(user_id, date)
        )
    """)

def save_daily_checkin(user_id: int, energy: int, stress: int, sleep: int,
                        mood_emoji: str, note: str) -> bool:
    conn = get_db()
    _ensure_checkin_table(conn)
    today = now_ist().strftime("%Y-%m-%d")
    conn.execute("""
        INSERT INTO daily_checkins (user_id, date, energy, stress, sleep, mood_emoji, note)
        VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(user_id, date) DO UPDATE SET
            energy=excluded.energy, stress=excluded.stress,
            sleep=excluded.sleep, mood_emoji=excluded.mood_emoji, note=excluded.note
    """, (user_id, today, energy, stress, sleep, mood_emoji, note))
    conn.commit()
    conn.close()
    return True

def get_daily_checkins(user_id: int, days: int = 14) -> list:
    conn = get_db()
    _ensure_checkin_table(conn)
    rows = conn.execute("""
        SELECT * FROM daily_checkins WHERE user_id=?
        ORDER BY date DESC LIMIT ?
    """, (user_id, days)).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]

def get_todays_checkin(user_id: int) -> dict:
    conn = get_db()
    _ensure_checkin_table(conn)
    today = now_ist().strftime("%Y-%m-%d")
    row = conn.execute(
        "SELECT * FROM daily_checkins WHERE user_id=? AND date=?", (user_id, today)
    ).fetchone()
    conn.close()
    return dict(row) if row else None



# ── Intervention feedback (adaptive learning) ────────────────
def _ensure_intervention_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS intervention_feedback (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            intervention_id TEXT    NOT NULL,
            title           TEXT    NOT NULL,
            helpful         INTEGER NOT NULL DEFAULT 1,
            created_at      TEXT    DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now', '+5 hours', '30 minutes'))
        )
    """)

def record_intervention_feedback(user_id: int, intervention_id: str, title: str, helpful: bool):
    conn = get_db()
    _ensure_intervention_table(conn)
    conn.execute(
        "INSERT INTO intervention_feedback (user_id, intervention_id, title, helpful) VALUES (?,?,?,?)",
        (user_id, intervention_id, title, 1 if helpful else 0)
    )
    conn.commit()
    conn.close()

def get_effective_interventions(user_id: int) -> list:
    """Returns list of intervention IDs the user found helpful (sorted by frequency)."""
    conn = get_db()
    _ensure_intervention_table(conn)
    rows = conn.execute("""
        SELECT intervention_id, COUNT(*) as cnt
        FROM intervention_feedback
        WHERE user_id=? AND helpful=1
        GROUP BY intervention_id
        ORDER BY cnt DESC LIMIT 10
    """, (user_id,)).fetchall()
    conn.close()
    return [r["intervention_id"] for r in rows]


if __name__ == "__main__":
    init_db()
