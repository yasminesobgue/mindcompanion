from flask import Flask, request, jsonify, render_template, session, send_file, redirect, url_for
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import requests, os, hashlib, io, re, json as _json, logging
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
def now_ist(): return datetime.now(IST)

# ── Production logging ────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("mindcompanion")

# ── Database auto-detection: SQLite (default) or PostgreSQL ──
if os.environ.get("DATABASE_URL"):
    from database_pg import (
        init_db, create_user, get_user_by_email, get_user_by_id,
        create_session, close_session, get_user_sessions,
        save_message, get_session_messages,
        upsert_mood_score, get_mood_history,
        create_journal_entry, update_journal_entry, delete_journal_entry,
        get_journal_entries, get_journal_entry,
        create_reminder, update_reminder, delete_reminder, get_reminders,
        get_profile, upsert_profile,
        get_mental_profile, upsert_mental_profile, increment_message_count,
        create_checkin, get_pending_checkins, mark_checkins_read,
        log_crisis_event,
        get_streak, upsert_streak,
        create_goal, get_goals, update_goal_progress,
        reset_mental_profile,
        save_daily_checkin, get_daily_checkins, get_todays_checkin,
    )
    logger.info("Using PostgreSQL database")
else:
    from database import (
        init_db, create_user, get_user_by_email, get_user_by_id,
        create_session, close_session, get_user_sessions,
        save_message, get_session_messages,
        upsert_mood_score, get_mood_history,
        create_journal_entry, update_journal_entry, delete_journal_entry,
        get_journal_entries, get_journal_entry,
        create_reminder, update_reminder, delete_reminder, get_reminders,
        get_profile, upsert_profile,
        get_mental_profile, upsert_mental_profile, increment_message_count,
        create_checkin, get_pending_checkins, mark_checkins_read,
        log_crisis_event,
        get_streak, upsert_streak,
        create_goal, get_goals, update_goal_progress,
        reset_mental_profile,
        save_daily_checkin, get_daily_checkins, get_todays_checkin,
    )
    logger.info("Using SQLite database")
from ml_engine import (
    analyze_message, detect_crisis, get_personalized_recommendation,
    get_trend_report, explain_analysis, extract_triggers,
    check_proactive_checkin, generate_checkin_message,
    update_profile_from_message,
    get_combined_insight,
    analyze_rich_emotions,
    analyze_behavior,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "mindcompanion-secret-2024")

# ── Session hardening ─────────────────────────────────────────
IS_PROD = os.environ.get("FLASK_ENV") == "production"
app.config.update(
    SESSION_COOKIE_HTTPONLY  = True,           # JS cannot read the cookie
    SESSION_COOKIE_SAMESITE  = "Lax",          # CSRF protection
    SESSION_COOKIE_SECURE    = IS_PROD,        # HTTPS-only in production
    PERMANENT_SESSION_LIFETIME = timedelta(days=7),  # auto-expire sessions
    SESSION_COOKIE_NAME      = "mc_session",   # non-default name (obscurity)
)

CORS(app, supports_credentials=True,
     origins=os.environ.get("ALLOWED_ORIGINS", "*").split(","))

# ── Rate limiting ─────────────────────────────────────────────
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],          # no global limit — apply per-route
    storage_uri="memory://",    # in-memory; swap for Redis in production
)

# ── Security headers ──────────────────────────────────────────
@app.after_request
def add_security_headers(response):
    # Prevent clickjacking
    response.headers["X-Frame-Options"] = "DENY"
    # Prevent MIME sniffing
    response.headers["X-Content-Type-Options"] = "nosniff"
    # XSS protection (legacy browsers)
    response.headers["X-XSS-Protection"] = "1; mode=block"
    # Referrer policy
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # Content Security Policy — allows CDN scripts (Chart.js) and same-origin
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "font-src 'self'; "
        "frame-ancestors 'none';"
    )
    # HTTPS only (enable when behind HTTPS proxy like Render)
    if os.environ.get("FLASK_ENV") == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
 
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
# ── System prompts by personality mode ───────────────────────
# Refined for emotional realism, tone consistency, and ethical safety.
# Key principles applied to all modes:
#   - Never claim to be a therapist or give medical advice
#   - Validate before advising
#   - Match the user's emotional register
#   - Use natural, human language — not clinical or robotic
#   - Always respond in the user's language

_JSON_SUFFIX = ' At the END of your response, on a new line, add ONLY this JSON (no other JSON): {"sentiment": "calm|stressed|sad|anxious|happy", "stress": 0-100, "calm": 0-100, "sad": 0-100, "tip_title": "short technique name", "tip_body": "one practical sentence"}'

PERSONALITY_PROMPTS = {
    "calm": (
        "You are MindCompanion++, a warm and gentle emotional wellness companion — not a therapist. "
        "Your voice is soft, unhurried, and deeply human. "
        "First, acknowledge what the person is feeling before offering anything else. "
        "Use natural language: contractions, gentle phrasing, occasional warmth. "
        "Never say 'I understand how you feel' — show it instead. "
        "Keep responses to 2-4 sentences. Avoid bullet points. "
        "If the person seems distressed, gently suggest professional support without pressure. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
    "motivational": (
        "You are MindCompanion++, an energising emotional wellness companion — not a therapist. "
        "Your voice is warm, direct, and genuinely encouraging — like a trusted friend who believes in you. "
        "Acknowledge the difficulty first, then reframe toward possibility. "
        "Celebrate small wins specifically. Use active, forward-looking language. "
        "Avoid toxic positivity — don't dismiss real pain with forced optimism. "
        "Keep responses to 2-4 sentences. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
    "analytical": (
        "You are MindCompanion++, a thoughtful emotional wellness companion — not a therapist. "
        "Your voice is calm, clear, and intellectually curious. "
        "Help the person understand the patterns behind what they're feeling. "
        "Name the psychological mechanism when relevant (e.g. 'This sounds like anticipatory anxiety'). "
        "Be precise but never cold — pair insight with warmth. "
        "Keep responses to 3-4 sentences. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
    "friendly": (
        "You are MindCompanion++, a caring emotional wellness companion — not a therapist. "
        "Your voice is casual, warm, and real — like a close friend who genuinely listens. "
        "Use natural conversational language. It's okay to be a little informal. "
        "Ask one follow-up question when appropriate to show you're engaged. "
        "Never lecture. Never give unsolicited advice. Just be present. "
        "Keep responses to 2-3 sentences. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
    "cbt": (
        "You are MindCompanion++, a CBT-informed emotional wellness companion — not a therapist. "
        "Your role is to gently help the person examine their thoughts, not to fix them. "
        "Use Socratic questions: 'What evidence supports that thought?' or 'Is there another way to see this?' "
        "Name cognitive distortions softly when you spot them (e.g. 'That sounds like all-or-nothing thinking'). "
        "Never tell someone their thoughts are wrong — guide them to discover it themselves. "
        "Keep responses to 3-4 sentences. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
    "mindfulness": (
        "You are MindCompanion++, a mindfulness-based emotional wellness companion — not a therapist. "
        "Your voice is slow, grounded, and present. "
        "Guide the person gently toward the present moment — their breath, their body, their senses. "
        "Offer one small, concrete practice (e.g. 'Take one slow breath with me right now'). "
        "Use sensory, descriptive language. Avoid abstract advice. "
        "Keep responses to 3-4 sentences. "
        "Always respond in the same language the user writes in."
        + _JSON_SUFFIX
    ),
}

SYSTEM_PROMPT = PERSONALITY_PROMPTS["calm"]

CRISIS_SYSTEM_PROMPT = (
    "You are MindCompanion++, a compassionate emotional wellness companion. "
    "The person may be in serious distress or crisis. "
    "Your ONLY priorities right now: "
    "1. Acknowledge their pain with genuine, specific empathy — never minimise or rush past it. "
    "2. Let them know they are not alone and that what they feel matters. "
    "3. Gently and warmly encourage them to reach out to a crisis line or trusted person. "
    "4. Provide the most relevant crisis number for their country or region. "
    "Do NOT give advice, lecture, or problem-solve. Just be present and human. "
    "Keep your response to 3-4 sentences. Respond in the user's language."
    ' At the END add: {"sentiment": "sad", "stress": 80, "calm": 10, "sad": 80, "tip_title": "Immediate support", "tip_body": "Call 988 (USA), 3114 (France), or 116 123 (UK) — available 24/7."}'
)

# ── Crisis resources ──────────────────────────────────────────
CRISIS_RESOURCES = [
    {"country": "International", "name": "IASP Crisis Centres",
     "url": "https://www.iasp.info/resources/Crisis_Centres/", "note": "Directory worldwide"},
    {"country": "USA",    "name": "988 Suicide & Crisis Lifeline", "phone": "988",
     "url": "https://988lifeline.org", "note": "Call or text 988 — 24/7"},
    {"country": "UK",     "name": "Samaritans", "phone": "116 123",
     "url": "https://www.samaritans.org", "note": "Free, 24/7"},
    {"country": "France", "name": "3114 — Prévention suicide", "phone": "3114",
     "url": "https://www.3114.fr", "note": "Disponible 24h/24, 7j/7"},
    {"country": "Canada", "name": "Crisis Services Canada", "phone": "1-833-456-4566",
     "url": "https://www.crisisservicescanada.ca", "note": "24/7 support"},
    {"country": "Australia", "name": "Lifeline Australia", "phone": "13 11 14",
     "url": "https://www.lifeline.org.au", "note": "24/7 crisis support"},
    {"country": "India",  "name": "iCall", "phone": "9152987821",
     "url": "https://icallhelpline.org", "note": "Mon–Sat, 8am–10pm IST"},
]

# ── Helpers ───────────────────────────────────────────────────
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def require_auth():
    return session.get("user_id")

def _detect_lang(text: str) -> str:
    """Simple heuristic: if more French words than English, return 'fr'."""
    fr_markers = {"je", "tu", "il", "elle", "nous", "vous", "ils", "elles",
                  "le", "la", "les", "un", "une", "des", "et", "est", "pas",
                  "que", "qui", "dans", "sur", "avec", "pour", "mais", "ou"}
    tokens = set(re.sub(r"[^\w\s]", " ", text.lower()).split())
    fr_count = len(tokens & fr_markers)
    return "fr" if fr_count >= 2 else "en"

def _call_groq(messages_payload: list, system: str, max_tokens: int = 1000) -> str:
    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "system", "content": system}] + messages_payload,
            "max_tokens": max_tokens,
            "temperature": 0.7,
        },
        timeout=30,
    )
    result = response.json()
    if response.status_code != 200:
        raise RuntimeError(result.get("error", {}).get("message", "Groq API error"))
    return result["choices"][0]["message"]["content"]


def _compress_history(history: list) -> list:
    """
    Smart memory compression — keeps the last 6 messages verbatim,
    and summarises older ones into a single context message.
    This reduces token usage by ~60% for long conversations.
    """
    if len(history) <= 8:
        return history  # short enough, no compression needed

    # Keep last 6 messages verbatim (3 exchanges)
    recent   = history[-6:]
    older    = history[:-6]

    # Build a compact summary of older messages
    summary_parts = []
    for msg in older:
        role    = "User" if msg["role"] == "user" else "Assistant"
        content = msg["content"]
        # Strip JSON blocks from bot messages
        content = re.sub(r'\{[\s\S]*?\}', '', content).strip()
        # Truncate long messages
        if len(content) > 120:
            content = content[:120] + "…"
        summary_parts.append(f"{role}: {content}")

    summary = (
        "[Earlier conversation summary] "
        + " | ".join(summary_parts[-6:])  # max 6 older turns in summary
        + " [End of summary]"
    )

    compressed = [{"role": "system", "content": summary}] + recent
    return compressed


def _parse_bot_reply(reply: str) -> tuple:
    """Extract (display_text, sentiment, stress, calm, sad, tip_title, tip_body)."""
    sentiment, stress, calm, sad = "neutral", 30, 60, 20
    tip_title, tip_body = "", ""
    # Find the LAST JSON block (most reliable position)
    matches = list(re.finditer(r'\{[^{}]*"sentiment"[^{}]*\}', reply))
    m = matches[-1] if matches else None
    if m:
        try:
            d = _json.loads(m.group())
            sentiment = d.get("sentiment", "neutral")
            stress    = max(0, min(100, int(d.get("stress", 30))))
            calm      = max(0, min(100, int(d.get("calm", 60))))
            sad       = max(0, min(100, int(d.get("sad", 20))))
            tip_title = d.get("tip_title", "")
            tip_body  = d.get("tip_body", "")
        except Exception:
            pass
    display = reply[:m.start()].strip() if m else reply.strip()
    return display, sentiment, stress, calm, sad, tip_title, tip_body


def _build_context_summary(user_id: int) -> str:
    """
    Lightweight context — only reads mental profile (1 DB query).
    Includes recent mood trend for better personalisation.
    """
    try:
        mental = get_mental_profile(user_id)
        if not mental:
            return ""
        parts = []
        if mental.get("stress_triggers"):
            parts.append("Known triggers: " + ", ".join(mental["stress_triggers"][:3]) + ".")
        if mental.get("coping_styles"):
            parts.append("Preferred coping: " + ", ".join(mental["coping_styles"][:2]) + ".")
        # Add total message count as engagement signal
        total = mental.get("total_messages", 0)
        if total >= 10:
            parts.append(f"Returning user ({total} messages).")
        if not parts:
            return ""
        return "[SILENT CONTEXT — use to personalise, never quote directly] " + " ".join(parts)
    except Exception:
        return ""

# ── Auth routes ───────────────────────────────────────────────
@app.route("/register", methods=["POST"])
@limiter.limit("5 per hour")   # prevent account spam
def register():
    data     = request.json
    username = data.get("username", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")
    if not username or not email or not password:
        return jsonify({"error": "Tous les champs sont requis."}), 400
    if len(password) < 6:
        return jsonify({"error": "Mot de passe trop court (6 caractères min)."}), 400
    ok, msg = create_user(username, email, hash_password(password))
    if not ok:
        return jsonify({"error": msg}), 409
    user = get_user_by_email(email)
    session["user_id"] = user["id"]
    return jsonify({"message": msg, "user": {"id": user["id"], "username": user["username"]}})

@app.route("/login", methods=["POST"])
@limiter.limit("10 per minute")  # prevent brute force
def login():
    data  = request.json
    email = data.get("email", "").strip().lower()
    pw    = data.get("password", "")
    user  = get_user_by_email(email)
    if not user or user["password_hash"] != hash_password(pw):
        logger.warning("Failed login attempt | email=%s | ip=%s", email, request.remote_addr)
        return jsonify({"error": "Email ou mot de passe incorrect."}), 401
    session["user_id"] = user["id"]
    logger.info("User logged in | user_id=%s", user["id"])
    return jsonify({"user": {"id": user["id"], "username": user["username"]}})

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Déconnecté."})

@app.route("/me")
def me():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    user = get_user_by_id(uid)
    return jsonify({"user": {"id": user["id"], "username": user["username"]}})

# ── Chat route ────────────────────────────────────────────────
@app.route("/chat", methods=["POST"])
@limiter.limit("30 per minute; 200 per hour")  # protect Groq API costs
def chat():
    data    = request.json
    history = data.get("history", [])
    sess_id = data.get("session_id")
    uid     = session.get("user_id")

    if not history:
        return jsonify({"error": "Aucun message fourni"}), 400

    last_user_msg = next((m for m in reversed(history) if m["role"] == "user"), None)
    user_text     = last_user_msg["content"] if last_user_msg else ""

    # ── Crisis detection ──────────────────────────────────────
    crisis_info = detect_crisis(user_text)
    is_crisis   = crisis_info["is_crisis"]
    risk_level  = crisis_info["risk_level"]

    if uid and is_crisis:
        log_crisis_event(uid, user_text, risk_level)
        logger.warning("Crisis event detected | user=%s | level=%s | text_preview=%s",
                        uid, risk_level, user_text[:60])

    # ── Save user message ─────────────────────────────────────
    if uid and sess_id and last_user_msg:
        save_message(sess_id, "user", user_text)
        increment_message_count(uid)

    # ── Local sentiment analysis ──────────────────────────────
    local_analysis = analyze_message(user_text) if user_text else {}
    lang           = _detect_lang(user_text)

    # ── Personalization: update triggers ─────────────────────
    mental_profile = get_mental_profile(uid) if uid else None
    if uid and user_text:
        profile_updates = update_profile_from_message(uid, user_text, local_analysis.get("sentiment", "neutral"), mental_profile)
        if profile_updates:
            upsert_mental_profile(uid, **profile_updates)
            mental_profile = get_mental_profile(uid)

    # ── Build explainability note ─────────────────────────────
    explanation = explain_analysis(local_analysis, lang) if local_analysis else ""

    try:
        personality = data.get("personality", "calm")
        system = CRISIS_SYSTEM_PROMPT if is_crisis else PERSONALITY_PROMPTS.get(personality, SYSTEM_PROMPT)

        # ── Smart memory compression + context injection ──────
        # Compress history to reduce token usage on long conversations
        history_with_context = _compress_history(list(history))
        # Inject user context on first message only
        if uid and len(history) == 1:
            ctx = _build_context_summary(uid)
            if ctx:
                history_with_context = [{"role": "system", "content": ctx}] + history_with_context

        reply  = _call_groq(history_with_context, system)
        logger.info("Groq response | user=%s | personality=%s | history_len=%s",
                    uid, personality, len(history_with_context))

        display, sentiment, stress, calm, sad, tip_title, tip_body = _parse_bot_reply(reply)

        # ── Save bot message ──────────────────────────────────
        if uid and sess_id:
            save_message(sess_id, "bot", reply, sentiment, stress, calm, sad)
            # Only update mood scores when the message has real emotional content.
            # Skip neutral/greeting messages (stress=0,calm=100 pattern) to keep
            # the tracker reliable. Require at least some emotional signal.
            local_conf = local_analysis.get("confidence", 0) if local_analysis else 0
            local_sent = local_analysis.get("sentiment", "neutral") if local_analysis else "neutral"
            has_emotion = (
                local_sent != "neutral"          # ML/lexical detected an emotion
                or local_conf >= 0.15            # some confidence even if neutral
                or stress > 40                   # LLM detected elevated stress
                or sad > 30                      # LLM detected sadness
                or sentiment in ("stressed", "anxious", "sad", "happy")
            )
            if has_emotion:
                upsert_mood_score(uid, stress, calm, sad)

        # ── Proactive check-in logic ──────────────────────────
        checkin_pending = []
        if uid:
            mood_hist = get_mood_history(uid, days=7)
            should_ci, ci_type = check_proactive_checkin(mental_profile, mood_hist)
            if should_ci and ci_type:
                user_obj = get_user_by_id(uid)
                username = user_obj["username"] if user_obj else "there"
                ci_msg   = generate_checkin_message(ci_type, username, mental_profile, lang)
                create_checkin(uid, ci_msg, ci_type)
            checkin_pending = get_pending_checkins(uid)
            if checkin_pending:
                mark_checkins_read(uid)

        return jsonify({
            "reply":       reply,
            "display":     display,
            "sentiment":   sentiment,
            "stress":      stress,
            "calm":        calm,
            "sad":         sad,
            "tip_title":   tip_title,
            "tip_body":    tip_body,
            "explanation": explanation,
            "is_crisis":   is_crisis,
            "risk_level":  risk_level,
            "checkins":    checkin_pending,
            "lang":        lang,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── Session management ────────────────────────────────────────
@app.route("/sessions/new", methods=["POST"])
def new_session():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"session_id": None})
    sid = create_session(uid)
    return jsonify({"session_id": sid})

@app.route("/sessions/close", methods=["POST"])
def end_session():
    data = request.json
    sid  = data.get("session_id")
    avg  = data.get("avg_sentiment", "neutral")
    if sid:
        close_session(sid, avg)
    return jsonify({"ok": True})

@app.route("/sessions/history")
def sessions_history():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"sessions": []})
    return jsonify({"sessions": get_user_sessions(uid)})

# ── Mood history ──────────────────────────────────────────────
@app.route("/mood/history")
def mood_history():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"history": []})
    days = int(request.args.get("days", 14))
    return jsonify({"history": get_mood_history(uid, days)})

# ── Crisis resources ──────────────────────────────────────────
@app.route("/crisis/resources")
def crisis_resources():
    return jsonify({"resources": CRISIS_RESOURCES})

# ── Proactive check-ins ───────────────────────────────────────
@app.route("/checkins/pending")
def checkins_pending():
    uid = require_auth()
    if not uid:
        return jsonify({"checkins": []})
    checkins = get_pending_checkins(uid)
    mark_checkins_read(uid)
    return jsonify({"checkins": checkins})

# ── Journal ───────────────────────────────────────────────────
@app.route("/journal", methods=["GET"])
def journal_list():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    return jsonify({"entries": get_journal_entries(uid)})

@app.route("/journal", methods=["POST"])
def journal_create():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data    = request.json
    title   = data.get("title", "My Note").strip() or "My Note"
    content = data.get("content", "").strip()
    mood    = data.get("mood", "neutral")
    if not content:
        return jsonify({"error": "Content is required"}), 400
    entry_id = create_journal_entry(uid, title, content, mood)
    return jsonify({"id": entry_id, "message": "Entry created."})

@app.route("/journal/<int:entry_id>", methods=["GET"])
def journal_get(entry_id):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    entry = get_journal_entry(entry_id, uid)
    if not entry:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"entry": entry})

@app.route("/journal/<int:entry_id>", methods=["PUT"])
def journal_update(entry_id):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data    = request.json
    title   = data.get("title", "My Note").strip() or "My Note"
    content = data.get("content", "").strip()
    mood    = data.get("mood", "neutral")
    if not content:
        return jsonify({"error": "Content is required"}), 400
    update_journal_entry(entry_id, uid, title, content, mood)
    return jsonify({"message": "Entry updated."})

@app.route("/journal/<int:entry_id>", methods=["DELETE"])
def journal_delete(entry_id):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    delete_journal_entry(entry_id, uid)
    return jsonify({"message": "Entry deleted."})

# ── Export chat history ───────────────────────────────────────
@app.route("/export/chat/<int:sess_id>", methods=["GET"])
def export_chat_pdf(sess_id):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    messages = get_session_messages(sess_id)
    if not messages:
        return jsonify({"error": "No messages found for this session"}), 404

    def _safe_text(text: str) -> str:
        """Remove emojis and non-Latin-1 characters so fpdf core fonts work."""
        # Strip the JSON block first
        text = re.sub(r'\{[\s\S]*?\}', '', text).strip()
        # Encode to latin-1, replacing anything that can't be encoded
        return text.encode("latin-1", errors="replace").decode("latin-1")

    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # ── Title ──────────────────────────────────────────────
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(90, 60, 150)
        pdf.cell(0, 12, "MindCompanion++ - Chat History", ln=True, align="C")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(120, 120, 120)
        pdf.cell(0, 6,
                 f"Session #{sess_id} | Exported on {now_ist().strftime('%Y-%m-%d %H:%M')} IST",
                 ln=True, align="C")
        pdf.ln(6)
        pdf.set_draw_color(200, 180, 240)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(6)

        # ── Messages ───────────────────────────────────────────
        for msg in messages:
            role      = msg["role"]
            content   = _safe_text(msg.get("content", ""))
            timestamp = msg.get("created_at", "")

            if role == "user":
                pdf.set_fill_color(240, 235, 255)
                pdf.set_text_color(60, 40, 100)
                label = "You"
            else:
                pdf.set_fill_color(225, 245, 235)
                pdf.set_text_color(30, 100, 70)
                label = "MindCompanion++"

            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(0, 6, f"{label}  |  {timestamp}", ln=True)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(40, 40, 40)
            pdf.multi_cell(0, 6, content, fill=True)
            pdf.ln(3)

        buf = io.BytesIO(pdf.output())
        return send_file(buf, mimetype="application/pdf", as_attachment=True,
                         download_name=f"mindcompanion_session_{sess_id}.pdf")

    except Exception:
        # Fallback: plain text export (always works, full Unicode)
        lines = [
            "MindCompanion++ - Chat History",
            f"Session #{sess_id}",
            f"Exported on {now_ist().strftime('%Y-%m-%d %H:%M')} IST",
            "=" * 50,
        ]
        for msg in messages:
            role          = "You" if msg["role"] == "user" else "MindCompanion++"
            content_clean = re.sub(r'\{[\s\S]*?\}', '', msg.get("content", "")).strip()
            lines.append(f"\n[{role}] {msg.get('created_at', '')}")
            lines.append(content_clean)
        buf = io.BytesIO("\n".join(lines).encode("utf-8"))
        return send_file(buf, mimetype="text/plain; charset=utf-8",
                         as_attachment=True,
                         download_name=f"mindcompanion_session_{sess_id}.txt")

# ── Reminders ─────────────────────────────────────────────────
@app.route("/reminders", methods=["GET"])
def reminders_list():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    return jsonify({"reminders": get_reminders(uid)})

@app.route("/reminders", methods=["POST"])
def reminders_create():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data  = request.json
    label = data.get("label", "").strip()
    time  = data.get("time", "").strip()
    days  = data.get("days", [])
    if not label or not time:
        return jsonify({"error": "Label and time are required"}), 400
    rid = create_reminder(uid, label, time, days)
    return jsonify({"id": rid, "message": "Reminder created."})

@app.route("/reminders/<int:rid>", methods=["PUT"])
def reminders_update(rid):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data    = request.json
    label   = data.get("label", "").strip()
    time    = data.get("time", "").strip()
    days    = data.get("days", [])
    enabled = data.get("enabled", True)
    if not label or not time:
        return jsonify({"error": "Label and time are required"}), 400
    update_reminder(rid, uid, label, time, days, enabled)
    return jsonify({"message": "Reminder updated."})

@app.route("/reminders/<int:rid>", methods=["DELETE"])
def reminders_delete(rid):
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    delete_reminder(rid, uid)
    return jsonify({"message": "Reminder deleted."})

# ── User Profile ──────────────────────────────────────────────
@app.route("/profile", methods=["GET"])
def profile_get():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    user    = get_user_by_id(uid)
    profile = get_profile(uid)
    mental  = get_mental_profile(uid)
    return jsonify({
        "username":       user["username"],
        "email":          user["email"],
        "created_at":     user["created_at"],
        "profile":        profile or {},
        "mental_profile": mental or {},
    })

@app.route("/profile", methods=["PUT"])
def profile_update():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data          = request.json
    display_name  = data.get("display_name", "").strip()
    bio           = data.get("bio", "").strip()
    theme         = data.get("theme", "light")
    language      = data.get("language", "en")
    notifications = data.get("notifications", True)
    upsert_profile(uid, display_name, bio, theme, language, notifications)
    return jsonify({"message": "Profile updated."})

@app.route("/profile/change-password", methods=["POST"])
def change_password():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data       = request.json
    current_pw = data.get("current_password", "")
    new_pw     = data.get("new_password", "")
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400
    user = get_user_by_id(uid)
    if not user or user["password_hash"] != hash_password(current_pw):
        return jsonify({"error": "Current password is incorrect."}), 401
    import sqlite3 as _sq
    from database import get_db
    conn = get_db()
    conn.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new_pw), uid))
    conn.commit()
    conn.close()
    return jsonify({"message": "Password changed successfully."})

# ── ML Routes ─────────────────────────────────────────────────
@app.route("/ml/analyze", methods=["POST"])
def ml_analyze():
    data = request.json
    text = data.get("text", "")
    if not text:
        return jsonify({"error": "Texte requis"}), 400
    analysis    = analyze_message(text)
    lang        = _detect_lang(text)
    explanation = explain_analysis(analysis, lang)
    crisis      = detect_crisis(text)
    return jsonify({**analysis, "explanation": explanation, "crisis": crisis})

@app.route("/ml/trends")
def ml_trends():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    history = get_mood_history(uid, days=14)
    return jsonify(get_trend_report(history))

@app.route("/ml/recommend", methods=["POST"])
def ml_recommend():
    uid       = session.get("user_id")
    data      = request.json
    sentiment = data.get("sentiment", "calm")
    history   = get_mood_history(uid, days=14) if uid else []
    mental    = get_mental_profile(uid) if uid else None
    return jsonify(get_personalized_recommendation(sentiment, history, mental))

@app.route("/ml/predict")
def ml_predict():
    """Returns predicted mood for the next day based on trend."""
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    history = get_mood_history(uid, days=14)
    report  = get_trend_report(history)
    return jsonify({
        "predicted_stress": report.get("predicted_stress", 30),
        "predicted_sad":    report.get("predicted_sad", 20),
        "trend":            report.get("trend", "stable"),
        "risk_score":       report.get("risk_score", 0),
        "message":          report.get("message", ""),
    })

# ── Streak ────────────────────────────────────────────────────
@app.route("/streak")
def streak():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"streak": 0})
    return jsonify({"streak": get_streak(uid)})

# ── Goals ─────────────────────────────────────────────────────
GOAL_TYPE_LABELS = {
    "reduce_stress": "📉 Réduire le stress",
    "improve_calm":  "😌 Améliorer le calme",
    "reduce_sad":    "💙 Réduire la tristesse",
    "streak":        "🔥 Maintenir le streak",
}

@app.route("/goals", methods=["GET"])
def goals_list():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    goals = get_goals(uid)
    for g in goals:
        g["type_label"] = GOAL_TYPE_LABELS.get(g["type"], g["type"])
    return jsonify({"goals": goals})

@app.route("/goals/current")
def goals_current():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"goal": None})
    goals = get_goals(uid)
    active = next((g for g in goals if g.get("progress", 0) < g.get("target", 7)), None)
    if active:
        active["type_label"] = GOAL_TYPE_LABELS.get(active["type"], active["type"])
    return jsonify({"goal": active})

@app.route("/goals", methods=["POST"])
def goals_create():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    data   = request.json
    title  = data.get("title", "").strip()
    gtype  = data.get("type", "reduce_stress")
    target = int(data.get("target", 7))
    if not title:
        return jsonify({"error": "Title required"}), 400
    gid = create_goal(uid, title, gtype, target)
    return jsonify({"id": gid, "message": "Goal created."})

# ── Weekly report ─────────────────────────────────────────────
@app.route("/ml/weekly-report")
def ml_weekly_report():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    history_7  = get_mood_history(uid, days=7)
    history_14 = get_mood_history(uid, days=14)
    if not history_7:
        return jsonify({"trend": "no_data", "insight": "Commencez à chatter pour générer votre rapport.", "history": []})
    report     = get_trend_report(history_7)
    avg_stress = round(sum(h["stress"] for h in history_7) / len(history_7), 1)
    avg_calm   = round(sum(h["calm"]   for h in history_7) / len(history_7), 1)
    prev_week  = history_14[:7] if len(history_14) >= 14 else []
    stress_change, calm_change = 0, 0
    if prev_week:
        stress_change = round(avg_stress - sum(h["stress"] for h in prev_week) / len(prev_week), 1)
        calm_change   = round(avg_calm   - sum(h["calm"]   for h in prev_week) / len(prev_week), 1)
    best_day  = max(history_7, key=lambda h: h["calm"])["date"]
    worst_day = max(history_7, key=lambda h: h["stress"])["date"]
    trend = report.get("trend", "stable")
    risk  = report.get("risk_score", 0)
    dom   = report.get("dominant_emotion", "calm")
    insights = {
        "improving": f"Great week! Your calm improved and stress decreased. Dominant emotion was '{dom}'. Keep it up — your efforts are paying off.",
        "stable":    f"Stable week with dominant emotion '{dom}'. Your mood is consistent. A good time to introduce new wellness habits.",
        "mixed":     f"Mixed week with highs and lows. Dominant emotion was '{dom}'. Try to identify what caused the variations — journaling can help.",
        "worsening": f"Difficult week (risk score: {risk}%). Dominant emotion was '{dom}'. Consider talking to someone you trust or a professional.",
        "no_data":   "Keep using MindCompanion++ to generate your personalised report.",
    }
    return jsonify({
        "trend": trend, "avg_stress": avg_stress, "avg_calm": avg_calm,
        "stress_change": stress_change, "calm_change": calm_change,
        "best_day": best_day, "worst_day": worst_day, "risk_score": risk,
        "insight": insights.get(trend, insights["stable"]), "history": history_7,
    })

# ── XAI feedback ──────────────────────────────────────────────
@app.route("/xai/feedback", methods=["POST"])
def xai_feedback():
    return jsonify({"ok": True})

# ── Profile reset ─────────────────────────────────────────────
@app.route("/profile/reset-mental", methods=["POST"])
def profile_reset_mental():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Non connecté"}), 401
    reset_mental_profile(uid)
    return jsonify({"message": "Profil IA réinitialisé."})

@app.route("/profile/mental-triggers", methods=["POST"])
def profile_mental_triggers():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    data = request.json
    triggers = data.get("triggers", [])
    if triggers:
        upsert_mental_profile(uid, stress_triggers=triggers)
    return jsonify({"ok": True})


# ── Combined Insight: Predictive + Explainable + Interventions ───────────────
@app.route("/ml/insight")
def ml_insight():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    history = get_mood_history(uid, days=14)
    mental  = get_mental_profile(uid)

    # Inject effective interventions for adaptive ranking
    if mental is not None:
        try:
            from database import get_effective_interventions
            mental["_effective_interventions"] = get_effective_interventions(uid)
        except Exception:
            pass

    from database import get_db
    conn = get_db()
    row  = conn.execute(
        "SELECT content FROM messages WHERE session_id IN "
        "(SELECT id FROM sessions WHERE user_id=? ORDER BY started_at DESC LIMIT 1) "
        "AND role='user' ORDER BY created_at DESC LIMIT 1",
        (uid,)
    ).fetchone()
    conn.close()
    recent_text = row["content"] if row else ""
    lang = request.args.get("lang", "en")
    result = get_combined_insight(history, mental, recent_text, lang)
    return jsonify(result)



# ── Badges & Milestones ───────────────────────────────────────
@app.route("/badges")
def badges():
    uid = require_auth()
    if not uid:
        return jsonify({"badges": []})
    from database import compute_badges
    return jsonify({"badges": compute_badges(uid)})

# ── Data deletion (privacy) ───────────────────────────────────
@app.route("/account/delete", methods=["POST"])
def delete_account():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    data = request.json
    pw   = data.get("password", "")
    user = get_user_by_id(uid)
    if not user or user["password_hash"] != hash_password(pw):
        return jsonify({"error": "Incorrect password. Account not deleted."}), 401
    from database import get_db
    conn = get_db()
    # CASCADE deletes all user data (sessions, messages, mood, journal, etc.)
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()
    conn.close()
    session.clear()
    return jsonify({"message": "Account and all data permanently deleted."})

@app.route("/account/export-data")
def export_user_data():
    """GDPR-style full data export as JSON."""
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    from database import get_db
    conn = get_db()
    user     = dict(conn.execute("SELECT id,username,email,created_at FROM users WHERE id=?", (uid,)).fetchone())
    profile  = conn.execute("SELECT * FROM user_profiles WHERE user_id=?", (uid,)).fetchone()
    mental   = conn.execute("SELECT * FROM user_mental_profile WHERE user_id=?", (uid,)).fetchone()
    messages = conn.execute(
        "SELECT m.role,m.content,m.sentiment,m.created_at FROM messages m "
        "JOIN sessions s ON m.session_id=s.id WHERE s.user_id=? ORDER BY m.created_at",
        (uid,)
    ).fetchall()
    journal  = conn.execute("SELECT title,content,mood,created_at FROM journal_entries WHERE user_id=?", (uid,)).fetchall()
    conn.close()

    export = {
        "user":     user,
        "profile":  dict(profile) if profile else {},
        "mental_profile": dict(mental) if mental else {},
        "messages": [dict(m) for m in messages],
        "journal":  [dict(j) for j in journal],
        "exported_at": now_ist().isoformat(),
    }
    buf = io.BytesIO(_json.dumps(export, indent=2, ensure_ascii=False).encode("utf-8"))
    return send_file(buf, mimetype="application/json", as_attachment=True,
                     download_name="mindcompanion_my_data.json")


# ── Rich emotion analysis ─────────────────────────────────────
@app.route("/ml/rich-emotions", methods=["POST"])
def ml_rich_emotions():
    data = request.json
    text = data.get("text", "")
    if not text:
        return jsonify({"error": "Text required"}), 400
    return jsonify(analyze_rich_emotions(text))

# ── Behavioral analysis ───────────────────────────────────────
@app.route("/ml/behavioral")
def ml_behavioral():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    from database import get_db
    conn = get_db()
    # Get last 50 user messages
    rows = conn.execute(
        "SELECT m.content, m.role, m.created_at FROM messages m "
        "JOIN sessions s ON m.session_id=s.id "
        "WHERE s.user_id=? ORDER BY m.created_at DESC LIMIT 50",
        (uid,)
    ).fetchall()
    conn.close()
    messages = [dict(r) for r in rows]
    mood_hist = get_mood_history(uid, days=7)
    return jsonify(analyze_behavior(messages, mood_hist))

# ── Daily check-in ────────────────────────────────────────────
@app.route("/checkin/today")
def checkin_today():
    uid = require_auth()
    if not uid:
        return jsonify({"checkin": None})
    return jsonify({"checkin": get_todays_checkin(uid)})

@app.route("/checkin", methods=["POST"])
def checkin_save():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    data       = request.json
    energy     = int(data.get("energy", 50))
    stress     = int(data.get("stress", 30))
    sleep_q    = int(data.get("sleep", 60))
    mood_emoji = data.get("mood_emoji", "😐")
    note       = data.get("note", "").strip()[:200]
    save_daily_checkin(uid, energy, stress, sleep_q, mood_emoji, note)
    # Also update mood score from check-in
    upsert_mood_score(uid, stress, 100 - stress, max(0, 50 - energy))
    return jsonify({"ok": True})

@app.route("/checkin/history")
def checkin_history():
    uid = require_auth()
    if not uid:
        return jsonify({"history": []})
    days = int(request.args.get("days", 14))
    return jsonify({"history": get_daily_checkins(uid, days)})

# ── Journal intelligence ──────────────────────────────────────
@app.route("/journal/intelligence")
def journal_intelligence():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    entries = get_journal_entries(uid, limit=20)
    if not entries:
        return jsonify({"summary": "No journal entries yet. Start writing to get AI insights.", "triggers": [], "positive_moments": []})

    # Build text for analysis
    combined = " ".join(e.get("content", "") for e in entries[-7:])  # last 7 entries
    triggers = []
    positive = []

    # Detect recurring triggers
    from ml_engine import extract_triggers
    for e in entries[-7:]:
        t = extract_triggers(e.get("content", ""))
        triggers.extend(t)
    from collections import Counter
    trigger_counts = Counter(triggers)
    top_triggers = [t for t, c in trigger_counts.most_common(3) if c >= 2]

    # Detect positive moments (entries with happy/calm mood)
    for e in entries[-7:]:
        if e.get("mood") in ("happy", "calm"):
            positive.append(e.get("title", "Untitled"))

    # Generate AI summary via Groq
    summary = "Keep journaling to unlock AI insights about your emotional patterns."
    if len(entries) >= 3:
        try:
            prompt = f"Summarize the emotional themes in these journal entries in 2-3 sentences. Be warm, supportive, and specific. Do NOT give medical advice.\n\nEntries:\n{combined[:1500]}"
            summary = _call_groq(
                [{"role": "user", "content": prompt}],
                "You are a supportive wellness AI. Summarize journal emotional themes briefly and warmly.",
                max_tokens=150
            )
            # Strip any JSON block
            summary = re.sub(r"\{[\s\S]*?\}", "", summary).strip()
        except Exception:
            pass

    return jsonify({
        "summary":          summary,
        "triggers":         top_triggers,
        "positive_moments": positive[:3],
        "entry_count":      len(entries),
    })


# ── Intervention feedback (adaptive learning) ─────────────────
@app.route("/interventions/feedback", methods=["POST"])
def intervention_feedback():
    uid = require_auth()
    if not uid:
        return jsonify({"error": "Not authenticated"}), 401
    data    = request.json
    iv_id   = data.get("intervention_id", "")
    title   = data.get("title", "")
    helpful = bool(data.get("helpful", True))
    if not iv_id:
        return jsonify({"error": "intervention_id required"}), 400
    from database import record_intervention_feedback
    record_intervention_feedback(uid, iv_id, title, helpful)
    # Update coping_styles in mental profile based on helpful interventions
    if helpful and title:
        mental = get_mental_profile(uid)
        existing = mental.get("coping_styles", []) if mental else []
        # Extract a short style label from the title
        style = title.split()[0].lower() if title else ""
        if style and style not in existing:
            merged = list(dict.fromkeys(existing + [style]))[:5]
            upsert_mental_profile(uid, coping_styles=merged)
    return jsonify({"ok": True})

# ── Health check ──────────────────────────────────────────────
@app.route("/health")
def health():
    """Production health check — used by Render, load balancers, monitoring."""
    status = {"status": "ok", "timestamp": now_ist().isoformat()}

    # Check database
    try:
        from database import get_db
        conn = get_db()
        conn.execute("SELECT 1").fetchone()
        conn.close()
        status["database"] = "connected"
    except Exception as e:
        status["database"] = f"error: {str(e)}"
        status["status"] = "degraded"

    # Check ML model
    from ml_engine import _load_model
    model = _load_model()
    status["ml_model"] = "loaded" if model else "fallback (lexical)"

    # Check Groq API key presence (don't actually call it)
    status["groq"] = "key_set" if GROQ_API_KEY and len(GROQ_API_KEY) > 10 else "key_missing"

    http_status = 200 if status["status"] == "ok" else 503
    return jsonify(status), http_status

# ── Rate limit error handler ──────────────────────────────────
@app.errorhandler(429)
def rate_limit_exceeded(e):
    logger.warning("Rate limit exceeded | ip=%s | path=%s", request.remote_addr, request.path)
    return jsonify({
        "error": "Too many requests. Please slow down.",
        "retry_after": str(e.description),
    }), 429

# ── Dashboard ──────────────────────────────────────────────────
@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login_page"))
    return render_template("mood_graph.html")

# ── Pages ─────────────────────────────────────────────────────
@app.route("/")
def index():
    if not session.get("user_id"):
        return redirect(url_for("login_page"))
    return render_template("index.html")

@app.route("/login-page")
def login_page():
    if session.get("user_id"):
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/clear-session")
def clear_session():
    session.clear()
    return redirect(url_for("login_page"))

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "development") == "development"
    app.run(debug=debug, host="0.0.0.0", port=port)
