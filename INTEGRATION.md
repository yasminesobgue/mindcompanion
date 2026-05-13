# MindCompanion — New Features Integration Guide

## What was added

| Feature | Files changed |
|---|---|
| 📓 Journal (daily notes) | `database.py`, `app.py`, `features.js` |
| 🆘 Crisis/emergency resources button | `app.py`, `features.js` |
| 📥 Export chat history (PDF) | `app.py` (requires `fpdf2`) |
| ⏰ Reminders + browser notifications | `database.py`, `app.py`, `features.js` |
| 👤 User profile & settings page | `database.py`, `app.py`, `features.js` |

---

## Step 1 — Replace 
Copy the updated files into your project:

```
app.py          → replace your existing app.py
database.py     → replace your existing database.py
requirements.txt → replace your existing requirements.txt
static/js/features.js  → ADD this new file (create static/js/ if needed)
```

---

## Step 2 — Install new dependency

```bash
pip install -r requirements.txt
```

`fpdf2` is required for PDF export. If it's not installed, the export endpoint
will gracefully fall back to a plain `.txt` download.

---

## Step 3 — Add the script to your HTML template

In your `templates/index.html`, add this line just before `</body>`:

```html
<script src="/static/js/features.js"></script>
```

It must come **after** your existing `chat.js` script tag.

---

## Step 4 — Run the app (the DB migrates automatically)

```bash
python app.py
```

The new tables (`journal_entries`, `reminders`, `user_profiles`) are created
automatically on startup via `init_db()`.

---

## New API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/crisis/resources` | List of global crisis helplines |
| GET/POST | `/journal` | List or create journal entries |
| GET/PUT/DELETE | `/journal/<id>` | Read, update or delete an entry |
| GET/POST | `/reminders` | List or create reminders |
| PUT/DELETE | `/reminders/<id>` | Update or delete a reminder |
| GET/PUT | `/profile` | Get or update user profile |
| POST | `/profile/change-password` | Change password |
| GET | `/export/chat/<session_id>` | Download session as PDF |

---

## UI — What users will see

- **"☰ Tools" button** (top-right) opens a floating sidebar with 3 tabs:
  - 📓 **Journal** — write, edit, delete daily notes with mood tags
  - ⏰ **Reminders** — set timed reminders with day-of-week repeat; browser notifications supported
  - 👤 **Profile** — edit display name, bio, theme, language, change password, export chats

- **"🆘 Crisis Help" button** (fixed, bottom-right) — always visible; opens a modal with crisis hotlines for 7+ countries/regions

> If your existing HTML already has a `.sidebar` or `#sidebar` element,
> the tabs will be appended inside it automatically instead of creating
> the floating sidebar.

---

## Notes

- **Browser notifications** require the user to click "Enable Browser Notifications"
  and grant permission. The reminder scheduler checks every 60 seconds.
- **PDF export** uses `fpdf2`. If not installed, a `.txt` fallback is used.
- **Crisis resources** are hardcoded in `app.py` (no DB query) so they always
  load fast and work even if the DB is unavailable.
- All new routes are protected by `require_auth()` — unauthenticated requests
  get a 401 response.
