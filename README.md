# MindCompanion++

An intelligent mental health support companion built with Flask and the Groq LLM API. Goes beyond a basic chatbot — it detects emotions, learns user patterns, predicts emotional trends, and proactively checks in when it senses rising stress.

---

## Features

| Feature | Description |
|---|---|
| 💬 AI Chat | Powered by Llama 3.3 70B via Groq. Responds in any language the user writes in. |
| 😌 Emotion Detection | Lexical analysis detects stress, anxiety, sadness, calm, happiness per message. |
| 🔮 Predictive Engine | Linear trend analysis over 14 days predicts next-day emotional risk. |
| 🧬 Personalized Profile | Learns stress triggers and coping preferences from conversations. |
| 🔥 Wellness Streak | Tracks consecutive days of use. |
| 🎯 Goal Setting | Weekly wellness goals with progress tracking. |
| 📓 Journal | Private daily journal with mood tagging. |
| ⏰ Reminders | Scheduled wellness reminders with browser notifications. |
| 📊 Dashboard | Mood history charts, emotion heatmap, weekly mental health report. |
| 🆘 Crisis Detection | Detects high-risk phrases and immediately surfaces crisis resources. |
| 🔍 Explainable AI | Every response has a "Why this reply?" toggle showing detected keywords and confidence. |
| 🤖 AI Personality Modes | Calm / Motivational / Analytical / Friendly — changes the AI's tone. |
| 🌙 Dark / Light Mode | Persisted per browser. |
| 🎤 Voice Input + TTS | Speak your message, hear the response. |

---

## Tech Stack

- **Backend** — Python 3.10+, Flask, Flask-CORS
- **AI** — Groq API (llama-3.3-70b-versatile)
- **Database** — SQLite (via Python's built-in `sqlite3`)
- **Frontend** — Vanilla HTML5 / CSS3 / JavaScript (no frameworks)
- **Charts** — Chart.js (CDN)
- **PDF Export** — fpdf2

---

## Project Structure

```
mindcompanion/
├── app.py              ← Flask server, all API routes
├── database.py         ← SQLite schema + all DB functions
├── ml_engine.py        ← Sentiment analysis, trend detection, crisis detection, XAI
├── requirements.txt
├── mindcompanion.db    ← Auto-created on first run
├── templates/
│   ├── index.html      ← Main chat interface
│   ├── mood_graph.html ← Dashboard
│   └── login.html      ← Auth page
└── static/
    ├── css/
    │   ├── style.css   ← Main styles (dark/light mode)
    │   ├── dashboard.css
    │   └── auth.css
    └── js/
        ├── chat.js     ← Chat engine
        ├── app.js      ← Navigation + Journal/Reminders/Profile panels
        ├── dashboard.js
        └── auth.js
```

---

## Setup & Run

### 1. Clone / download the project

```bash
git clone <repo-url>
cd mindcompanion
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Groq API key

Get a free key at https://console.groq.com

**Option A — environment variable (recommended):**
```bash
# Windows CMD
set GROQ_API_KEY=gsk_your_key_here

# Windows PowerShell
$env:GROQ_API_KEY="gsk_your_key_here"

# Mac / Linux
export GROQ_API_KEY=gsk_your_key_here
```

**Option B — edit `app.py` directly:**
```python
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "gsk_your_key_here")
```

### 5. Run

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

The SQLite database (`mindcompanion.db`) is created automatically on first run.

---

## Usage

1. **Sign up** with a username, email, and password (min 6 chars).
2. **Chat** — type or speak how you're feeling. The AI responds in your language.
3. **Sidebar nav** — switch between Chat, Journal, Reminders, and Profile without leaving the page.
4. **Dashboard** — click "📊 Dashboard" for mood history, heatmap, weekly report, and goals.
5. **AI Personality** — use the dropdown in the chat header to switch modes.
6. **Dark mode** — click the 🌙 button in the header.

---

## Notes

- All data is stored locally in `mindcompanion.db` — nothing is sent to external servers except the chat messages to the Groq API.
- Timestamps use **IST (UTC+5:30)**.
- The crisis detection system surfaces emergency resources but is **not a substitute for professional help**.
- AI-generated profile insights are indicative only and not diagnostic.

---

## Deployment — Phase 2 (Render)

Deploy MindCompanion++ online so anyone can access it from any device — no local server needed.

### Step 1 — Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit — MindCompanion++"
git remote add origin https://github.com/YOUR_USERNAME/mindcompanion.git
git push -u origin main
```

> `.gitignore` already excludes `mindcompanion.db` and `models/` — user data and the trained model are not committed to git.

### Step 2 — Create a Render account

Go to **https://render.com** → sign up (free tier available).

### Step 3 — Create a new Web Service

1. Click **New → Web Service**
2. Connect your GitHub repository
3. Render auto-detects `render.yaml` and configures the build/start commands

### Step 4 — Set environment variables

In Render dashboard → **Environment** tab:

| Key | Value |
|---|---|
| `GROQ_API_KEY` | Your key from https://console.groq.com |
| `RENDER_DISK_PATH` | `/data` |

`SECRET_KEY` is auto-generated by Render (defined in `render.yaml`).

### Step 5 — Add a persistent disk

Render dashboard → **Disks** tab:
- Mount path: `/data`
- Size: 1 GB

This stores the SQLite database and trained model between deploys.

### Step 6 — Train the model (first deploy only)

After the first deploy, open Render **Shell** tab and run:

```bash
python train_emotion_model.py
```

This saves the model to `/data/models/emotion_classifier.pkl`.

### Step 7 — Deploy

Click **Deploy**. Your app will be live at `https://mindcompanion-plus.onrender.com`.

**Free tier note:** Render free tier sleeps after 15 min of inactivity. First request after sleep takes ~30s. Upgrade to Starter ($7/mo) for always-on.

---

## Deployment Architecture

```
Internet
    ↓
Render Web Service
├── Flask + Gunicorn (2 workers)
├── Persistent Disk /data/
│   ├── mindcompanion.db
│   └── models/emotion_classifier.pkl
└── Environment Variables
    ├── GROQ_API_KEY
    └── SECRET_KEY
```

---

## Phase 3 — Advanced (PostgreSQL + Docker)

When you need multiple concurrent users:

```bash
# 1. Add PostgreSQL support
pip install psycopg2-binary

# 2. In database.py, replace SQLite with:
#    conn = psycopg2.connect(os.environ["DATABASE_URL"])

# 3. Docker
docker build -t mindcompanion .
docker run -p 5000:5000 -e GROQ_API_KEY=your_key mindcompanion
```

Add a `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["bash", "startup.sh"]
```
