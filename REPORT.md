# MindCompanion++ — Technical Functioning Report

**Project:** MindCompanion++ — Intelligent Mental Health Support Companion  
**Stack:** Python 3.10+, Flask, SQLite, Groq API (Llama 3.3 70B), scikit-learn  
**Timezone:** IST (UTC+5:30)

---

## 1. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        BROWSER (Client)                      │
│  index.html · mood_graph.html · login.html                   │
│  chat.js · app.js · dashboard.js · onboarding.js            │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP / JSON (REST API)
┌────────────────────────▼────────────────────────────────────┐
│                     Flask Server (app.py)                    │
│  30+ REST endpoints · Session auth · IST timestamps         │
└──────┬──────────────────┬──────────────────┬────────────────┘
       │                  │                  │
┌──────▼──────┐  ┌────────▼──────┐  ┌───────▼────────────────┐
│  ml_engine  │  │  database.py  │  │   Groq API (external)  │
│  .py        │  │  SQLite DB    │  │   llama-3.3-70b        │
│  (local ML) │  │  10 tables    │  │   (chat responses)     │
└─────────────┘  └───────────────┘  └────────────────────────┘
```

The system has three distinct processing layers:
- **Local ML layer** (`ml_engine.py`) — runs entirely on-device, no internet needed
- **Database layer** (`database.py`) — SQLite, all data stored locally
- **LLM layer** (Groq API) — cloud-based, used only for generating chat responses

---

## 2. Request Lifecycle — What Happens When a User Sends a Message

When a user types or speaks a message and hits Send, the following sequence executes:

```
User message
    │
    ▼
[1] Crisis Detection (ml_engine.py)
    └─ Scans for 27 high-risk phrases (EN + FR)
    └─ Classifies as: none / medium / high risk
    └─ If crisis → logs to crisis_events table
    │
    ▼
[2] Emotion Analysis (ml_engine.py)
    ├─ PRIMARY: Trained ML model (TF-IDF + Logistic Regression)
    │   └─ 91.8% accuracy on dair-ai/emotion dataset
    │   └─ Outputs: sentiment, confidence, stress/calm/sad scores
    └─ FALLBACK: Lexical analyzer (if model not loaded)
        └─ Keyword matching with negation + intensifier handling
    │
    ▼
[3] Personalization Update (ml_engine.py)
    └─ Extracts stress triggers (work, family, health, sleep, money, social)
    └─ Updates user_mental_profile in DB
    │
    ▼
[4] Explainability Generation (ml_engine.py)
    └─ Builds human-readable explanation of the emotion detection
    └─ Shows top TF-IDF features (ML) or matched keywords (lexical)
    │
    ▼
[5] LLM Call (Groq API)
    └─ Sends full conversation history + personality system prompt
    └─ 4 personality modes: calm / motivational / analytical / friendly
    └─ Crisis mode uses a dedicated safety-focused system prompt
    └─ LLM appends a JSON block with sentiment + mood scores + tip
    │
    ▼
[6] Response Parsing (app.py)
    └─ Strips JSON block from display text
    └─ Extracts: sentiment, stress%, calm%, sad%, tip_title, tip_body
    │
    ▼
[7] Persistence (database.py)
    └─ Saves user message + bot message to messages table
    └─ Upserts daily mood score (rolling average per day)
    └─ Increments total_messages counter
    │
    ▼
[8] Proactive Check-in Logic (ml_engine.py)
    └─ Checks if 24h have passed since last check-in
    └─ If recent stress > 65% or sadness > 60% → triggers stress/sad check-in
    └─ Generates personalized check-in message using known triggers
    └─ Stores in proactive_checkins table
    │
    ▼
[9] Response to Client
    └─ Returns: display text, sentiment, scores, explanation,
                crisis flag, check-ins, language detected
```

---

## 3. ML Engine — Detailed Breakdown

### 3.1 Trained Emotion Classifier

| Property | Value |
|---|---|
| Algorithm | TF-IDF Vectorizer + Logistic Regression |
| Dataset | dair-ai/emotion (HuggingFace) |
| Training samples | 16,000 labeled English tweets |
| Test samples | 2,000 |
| Accuracy | **91.8%** |
| Model size | 2.0 MB |
| Classes | sad, happy, stressed, anxious |
| Features | 30,000 TF-IDF n-grams (unigrams + bigrams) |

**Label mapping from dataset to app:**

| Dataset label | App emotion |
|---|---|
| joy | happy |
| love | happy |
| surprise | happy |
| sadness | sad |
| fear | anxious |
| anger | stressed |

**Emotion → Score mapping:**

| Emotion | Stress% | Calm% | Sad% |
|---|---|---|---|
| happy | 15 | 80 | 10 |
| sad | 35 | 30 | 75 |
| anxious | 60 | 25 | 35 |
| stressed | 75 | 20 | 30 |
| neutral | 30 | 60 | 20 |

**Limitation:** The model was trained on English data only. French and other languages fall back to the lexical analyzer.

### 3.2 Lexical Fallback Analyzer

Used when the ML model file is not present. Operates on:
- **Positive words:** 40 EN + 40 FR keywords
- **Negative words:** 50 EN + 50 FR keywords
- **Stress words:** 20 terms
- **Anxiety words:** 18 terms
- **Sad words:** 20 terms
- **Negation handling:** "not happy" → negative signal
- **Intensifier handling:** "very sad" → 1.5× weight

### 3.3 Crisis Detector

Scans every user message for 27 high-risk phrases in English and French before any other processing. Two risk levels:

- **High risk:** Direct self-harm phrases (suicide, kill myself, want to die, etc.) → switches to dedicated crisis system prompt + logs event
- **Medium risk:** Indirect phrases (disappear forever, no reason to live, etc.) → logs event, shows crisis banner

### 3.4 Trend Detector

Runs on the last 14 days of daily mood scores using **simple linear regression** (no external library):

- Computes slope of stress, calm, and sadness over time
- Classifies trend as: `improving / stable / mixed / worsening / insufficient_data`
- Calculates a **risk score (0–100):** `avg_stress × 0.4 + avg_sad × 0.35 + stress_slope × 0.15 + sad_slope × 0.10`
- **Predicts next-day stress** by extrapolating the current slope

### 3.5 Personalization Engine

Extracts stress triggers from conversation text by matching against 6 categories:

| Trigger | Keywords (sample) |
|---|---|
| work | deadline, boss, burnout, boulot |
| family | parents, children, partner, conjoint |
| health | sick, pain, doctor, maladie |
| social | lonely, isolated, seul |
| sleep | insomnia, tired, sommeil |
| money | debt, financial, argent |

Triggers are stored in `user_mental_profile` and used to:
1. Personalize proactive check-in messages
2. Prioritize relevant coping recommendations

---

## 4. Database Schema

10 tables, all with IST timestamps:

| Table | Purpose | Key fields |
|---|---|---|
| `users` | Accounts | id, username, email, password_hash (SHA-256) |
| `sessions` | Chat sessions | user_id, started_at, ended_at, avg_sentiment |
| `messages` | All messages | session_id, role, content, sentiment, stress, calm, sad |
| `mood_scores` | Daily aggregates | user_id, date, stress, calm, sad (UNIQUE per user/day) |
| `journal_entries` | Private journal | user_id, title, content, mood |
| `reminders` | Scheduled alerts | user_id, label, time, days (JSON), enabled |
| `user_profiles` | Settings | display_name, bio, theme, language |
| `user_mental_profile` | AI-learned data | stress_triggers, coping_styles, total_messages, crisis_count |
| `proactive_checkins` | Check-in queue | user_id, message, type, read |
| `crisis_events` | Safety log | user_id, message, risk_level |
| `goals` | Wellness goals | user_id, title, type, target, progress |

**Mood score aggregation:** When multiple messages arrive on the same day, scores are averaged: `new = (existing + new) / 2`

---

## 5. API Endpoints (30 total)

| Category | Method | Endpoint | Description |
|---|---|---|---|
| Auth | POST | `/register` | Create account |
| Auth | POST | `/login` | Sign in |
| Auth | POST | `/logout` | Sign out |
| Auth | GET | `/me` | Current user |
| Chat | POST | `/chat` | Send message, get AI response |
| Sessions | POST | `/sessions/new` | Start session |
| Sessions | POST | `/sessions/close` | End session |
| Sessions | GET | `/sessions/history` | List sessions |
| Mood | GET | `/mood/history` | Mood scores (N days) |
| ML | POST | `/ml/analyze` | Analyze text |
| ML | GET | `/ml/trends` | 14-day trend report |
| ML | POST | `/ml/recommend` | Coping recommendations |
| ML | GET | `/ml/predict` | Next-day prediction |
| ML | GET | `/ml/weekly-report` | Weekly mental health report |
| Journal | GET/POST | `/journal` | List / create entries |
| Journal | GET/PUT/DELETE | `/journal/<id>` | CRUD operations |
| Reminders | GET/POST | `/reminders` | List / create |
| Reminders | PUT/DELETE | `/reminders/<id>` | Update / delete |
| Profile | GET/PUT | `/profile` | View / update |
| Profile | POST | `/profile/change-password` | Change password |
| Profile | POST | `/profile/reset-mental` | Reset AI profile |
| Profile | POST | `/profile/mental-triggers` | Save onboarding triggers |
| Goals | GET/POST | `/goals` | List / create goals |
| Goals | GET | `/goals/current` | Active goal |
| Check-ins | GET | `/checkins/pending` | Pending check-ins |
| Crisis | GET | `/crisis/resources` | 7 global helplines |
| Export | GET | `/export/chat/<id>` | PDF / TXT export |
| XAI | POST | `/xai/feedback` | Explanation feedback |
| Streak | GET | `/streak` | Consecutive days |
| Pages | GET | `/`, `/dashboard`, `/login-page` | HTML pages |

---

## 6. Frontend Architecture

The frontend is **vanilla HTML/CSS/JavaScript** — no frameworks.

### Pages
- `/` → `index.html` — main app (chat + journal + reminders + profile in one page)
- `/dashboard` → `mood_graph.html` — analytics dashboard
- `/login-page` → `login.html` — authentication

### JavaScript modules
| File | Responsibility |
|---|---|
| `chat.js` | Message sending, TTS, voice input, sentiment badge, crisis banner, XAI panel |
| `app.js` | View switching (Home/Journal/Reminders/Profile), sidebar data, all panel logic |
| `dashboard.js` | Charts, heatmap, weekly report, goals, profile (dashboard page) |
| `onboarding.js` | 5-step first-time setup flow |
| `auth.js` | Login / register forms |

### Navigation model
The main page uses a **single-page application pattern** — clicking Journal/Reminders/Profile swaps the `<main>` content area without a page reload. The sidebar collapses to a bottom tab bar on mobile.

---

## 7. AI Personality Modes

The system prompt sent to Groq changes based on the selected mode:

| Mode | Tone | Use case |
|---|---|---|
| 🌿 Calm | Soft, soothing, validating | Default — general emotional support |
| ⚡ Motivational | Energetic, encouraging, action-oriented | When user needs a push |
| 🔬 Analytical | Structured, psychological, pattern-focused | When user wants to understand their emotions |
| 😊 Friendly | Casual, conversational, peer-like | When user wants a friend, not a therapist |

Crisis mode overrides all personality modes with a safety-focused prompt.

---

## 8. Onboarding Flow

Shown once per user (tracked in localStorage per user ID). 5 steps:

1. **Welcome** — introduction
2. **Name** — personalizes all future messages
3. **Reason** — 8 chips (stress, anxiety, sleep, work, etc.) → saved as stress triggers
4. **Language** — sets chat language preference
5. **Confirmation** — disclaimer about AI limitations

On completion: saves profile, sets triggers, replaces generic welcome message with a personalized one.

---

## 9. Known Limitations

| Area | Limitation |
|---|---|
| ML model | English-only — French/Arabic/other languages use lexical fallback |
| Password hashing | SHA-256 (should be bcrypt/argon2 for production) |
| Database | SQLite — not suitable for concurrent multi-user production deployment |
| Crisis detection | Keyword-based — can miss subtle or indirect crisis signals |
| Trend prediction | Simple linear extrapolation — not a true time-series forecast |
| Reminders | Browser notifications only fire when the tab is open (no service worker) |
| API key | Groq key is hardcoded as fallback — should be environment variable only |
| Multilingual ML | No multilingual emotion model trained |

---

## 10. Data Flow Summary

```
User types message
        ↓
Crisis check (local, <1ms)
        ↓
ML emotion classification (local, ~5ms)
        ↓
Trigger extraction + profile update (local, <1ms)
        ↓
Groq API call (network, ~1-3s)
        ↓
Parse LLM response + extract JSON
        ↓
Save to SQLite (local, <5ms)
        ↓
Check-in logic (local, <1ms)
        ↓
Return JSON to browser
        ↓
Update UI: message, sentiment badge, mood bars, tip card, streak
```

**Total latency:** dominated by the Groq API call (~1–3 seconds). All local processing adds less than 10ms.

---

*Report generated from source code analysis of app.py, ml_engine.py, database.py, and frontend files.*
