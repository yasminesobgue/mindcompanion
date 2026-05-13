// ══════════════════════════════════════════════════════════════
//  MindCompanion++ — App Shell (navigation + panels)
// ══════════════════════════════════════════════════════════════

// ── Theme ─────────────────────────────────────────────────────
const html    = document.documentElement;
const saved   = localStorage.getItem("mc-theme") || "light";
const themeBtn = document.getElementById("theme-btn");
html.setAttribute("data-theme", saved);
if (themeBtn) themeBtn.textContent = saved === "dark" ? "☀️" : "🌙";
if (themeBtn) themeBtn.addEventListener("click", () => {
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  localStorage.setItem("mc-theme", next);
  themeBtn.textContent = next === "dark" ? "☀️" : "🌙";
});

// ── Personality mode ──────────────────────────────────────────
const personalitySelect = document.getElementById("personality-select");
const personalityLabel  = document.getElementById("personality-label");
const avatarIcon        = document.getElementById("avatar-icon");

const PERSONALITY_META = {
  calm:         { label: "Calm mode",         avatar: "🌿" },
  motivational: { label: "Motivational mode", avatar: "⚡" },
  analytical:   { label: "Analytical mode",   avatar: "🔬" },
  friendly:     { label: "Friendly mode",     avatar: "😊" },
  cbt:          { label: "CBT mode",          avatar: "🧠" },
  mindfulness:  { label: "Mindfulness mode",  avatar: "🧘" },
};

const savedPersonality = localStorage.getItem("mc-personality") || "calm";
if (personalitySelect) personalitySelect.value = savedPersonality;
window.currentPersonality = savedPersonality;
applyPersonality(savedPersonality);

if (personalitySelect) personalitySelect.addEventListener("change", () => {
  const mode = personalitySelect.value;
  window.currentPersonality = mode;
  localStorage.setItem("mc-personality", mode);
  applyPersonality(mode);
});

function applyPersonality(mode) {
  const meta = PERSONALITY_META[mode] || PERSONALITY_META.calm;
  if (personalityLabel) personalityLabel.textContent = meta.label;
  if (avatarIcon) avatarIcon.textContent = meta.avatar;
}

// ── Chat language ─────────────────────────────────────────────
const chatLangSelect = document.getElementById("chat-lang-select");
const savedChatLang  = localStorage.getItem("mc-chat-lang") || "auto";
if (chatLangSelect) chatLangSelect.value = savedChatLang;
window.chatLanguage = savedChatLang;
if (chatLangSelect) chatLangSelect.addEventListener("change", () => {
  window.chatLanguage = chatLangSelect.value;
  localStorage.setItem("mc-chat-lang", chatLangSelect.value);
});

// ── View switching ────────────────────────────────────────────
const VIEWS = ["chat", "journal", "reminders", "profile"];
const SIDEBAR_EXTRAS = ["sidebar-mood","sidebar-tip","sidebar-goal","sidebar-predict","sidebar-rich-emotions"];

function showView(name) {
  // Toggle panels
  VIEWS.forEach(v => {
    const el = document.getElementById(`view-${v}`);
    if (el) el.classList.toggle("active", v === name);
  });

  // Toggle nav active state
  VIEWS.forEach(v => {
    const btn = document.getElementById(`nav-${v === "chat" ? "home" : v}`);
    if (btn) btn.classList.toggle("active", v === name);
  });

  // Hide sidebar widgets when not on chat
  SIDEBAR_EXTRAS.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = name === "chat" ? "" : "none";
  });

  // Load data for the view
  if (name === "journal")   loadJournal();
  if (name === "reminders") loadReminders();
  if (name === "profile")   loadProfilePanel();
}

// ── Sidebar data ──────────────────────────────────────────────
async function loadSidebarData() {
  try {
    const pr = await fetch("/ml/predict", { credentials: "include" });
    if (pr.ok) {
      const pd = await pr.json();
      const trendEl = document.getElementById("predict-trend");
      const riskEl  = document.getElementById("predict-risk");
      const labels  = { improving:"📈 Improving", stable:"➡️ Stable",
                        worsening:"📉 Worsening", mixed:"↕️ Mixed",
                        no_data:"—", insufficient_data:"—" };
      if (trendEl) { trendEl.textContent = labels[pd.trend] || "—"; trendEl.className = `predict-badge ${pd.trend}`; }
      if (riskEl)  {
        const r = pd.risk_score || 0;
        riskEl.textContent = r + "%";
        riskEl.style.color = r > 65 ? "#993C1D" : r > 40 ? "#BA7517" : "#0F6E56";
      }
    }
    const sr = await fetch("/streak", { credentials: "include" });
    if (sr.ok) {
      const sd = await sr.json();
      const el = document.getElementById("streak-count");
      if (el) el.textContent = sd.streak || 0;
    }
    const gr = await fetch("/goals/current", { credentials: "include" });
    if (gr.ok) {
      const gd = await gr.json();
      if (gd.goal) {
        const g = gd.goal;
        const titleEl = document.getElementById("goal-title");
        const barEl   = document.getElementById("goal-bar");
        const metaEl  = document.getElementById("goal-meta");
        if (titleEl) titleEl.textContent = g.title || "Goal";
        const pct = Math.min(100, Math.round((g.progress / g.target) * 100));
        if (barEl)  barEl.style.width = pct + "%";
        if (metaEl) metaEl.textContent = `${g.progress}/${g.target} days · ${pct}%`;
      }
    }
  } catch (_) {}
}

// ── API helper ────────────────────────────────────────────────
async function api(method, path, body) {
  const opts = { method, credentials: "include", headers: {} };
  if (body) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
  const res = await fetch(path, opts);
  return res.json();
}

function flashMsg(elId, msg, type = "success") {
  const el = document.getElementById(elId);
  if (!el) return;
  el.textContent = msg;
  el.style.display = "block";
  el.className = type === "success" ? "panel-success" : "panel-error";
  setTimeout(() => { el.style.display = "none"; }, 3500);
}

// ══════════════════════════════════════════════════════════════
//  JOURNAL
// ══════════════════════════════════════════════════════════════
let editingJournalId = null;

async function loadJournal() {
  const data = await api("GET", "/journal");
  const container = document.getElementById("journal-entries-list");
  if (!container) return;

  if (!data.entries || !data.entries.length) {
    container.innerHTML = `<div style="text-align:center;color:var(--gray-600);padding:30px;font-size:13px;">No journal entries yet. Write your first one above! 📝</div>`;
    return;
  }

  const moodEmoji = { happy:"😊", calm:"😌", sad:"😢", anxious:"😰", stressed:"😤", neutral:"😐" };
  container.innerHTML = data.entries.map(e => `
    <div class="journal-entry">
      <div style="flex:1;min-width:0">
        <div class="journal-entry-title">${escHtml(e.title)}</div>
        <div class="journal-entry-meta">${moodEmoji[e.mood] || "😐"} ${e.mood} · ${e.created_at.slice(0,10)}</div>
        <div class="journal-entry-preview">${escHtml(e.content.slice(0,100))}${e.content.length > 100 ? "…" : ""}</div>
      </div>
      <div class="journal-entry-actions">
        <button class="icon-btn" onclick="editJournalEntry(${e.id})" title="Edit">✏️</button>
        <button class="icon-btn" onclick="deleteJournalEntry(${e.id})" title="Delete">🗑️</button>
      </div>
    </div>
  `).join("");
}

async function saveJournalEntry() {
  const title   = document.getElementById("j-title").value.trim() || "My Note";
  const content = document.getElementById("j-content").value.trim();
  const mood    = document.getElementById("j-mood").value;
  if (!content) { flashMsg("j-error", "Please write something!", "error"); return; }

  if (editingJournalId) {
    await api("PUT", `/journal/${editingJournalId}`, { title, content, mood });
    flashMsg("j-success", "Entry updated!");
    cancelJournalEdit();
  } else {
    await api("POST", "/journal", { title, content, mood });
    flashMsg("j-success", "Entry saved!");
    document.getElementById("j-title").value   = "";
    document.getElementById("j-content").value = "";
    document.getElementById("j-mood").value    = "neutral";
  }
  loadJournal();
}

async function editJournalEntry(id) {
  const data = await api("GET", `/journal/${id}`);
  if (!data.entry) return;
  editingJournalId = id;
  document.getElementById("j-title").value   = data.entry.title;
  document.getElementById("j-content").value = data.entry.content;
  document.getElementById("j-mood").value    = data.entry.mood;
  document.getElementById("journal-form-title").textContent = "✏️ Edit Entry";
  document.getElementById("j-cancel-btn").style.display = "inline-flex";
  document.getElementById("j-content").focus();
  document.getElementById("view-journal").querySelector(".panel-body").scrollTop = 0;
}

function cancelJournalEdit() {
  editingJournalId = null;
  document.getElementById("j-title").value   = "";
  document.getElementById("j-content").value = "";
  document.getElementById("j-mood").value    = "neutral";
  document.getElementById("journal-form-title").textContent = "✏️ New Entry";
  document.getElementById("j-cancel-btn").style.display = "none";
}

async function deleteJournalEntry(id) {
  if (!confirm("Delete this journal entry?")) return;
  await api("DELETE", `/journal/${id}`);
  loadJournal();
}

// ══════════════════════════════════════════════════════════════
//  REMINDERS
// ══════════════════════════════════════════════════════════════
let selectedDays = new Set();

document.querySelectorAll(".day-pill").forEach(pill => {
  pill.addEventListener("click", () => {
    const day = pill.dataset.day;
    if (selectedDays.has(day)) { selectedDays.delete(day); pill.classList.remove("selected"); }
    else { selectedDays.add(day); pill.classList.add("selected"); }
  });
});

function requestNotifPermission() {
  if (!("Notification" in window)) { alert("Your browser does not support notifications."); return; }
  Notification.requestPermission().then(p => {
    alert(p === "granted" ? "✅ Notifications enabled!" : "❌ Permission denied.");
  });
}

async function loadReminders() {
  const data = await api("GET", "/reminders");
  const container = document.getElementById("reminders-list");
  if (!container) return;

  if (!data.reminders || !data.reminders.length) {
    container.innerHTML = `<div style="text-align:center;color:var(--gray-600);padding:30px;font-size:13px;">No reminders yet. Add one above! ⏰</div>`;
    scheduleReminders([]);
    return;
  }

  container.innerHTML = data.reminders.map(r => `
    <div class="reminder-item">
      <div>
        <div class="reminder-label">${escHtml(r.label)}</div>
        <div class="reminder-meta">⏰ ${r.time} · ${r.days.length ? r.days.join(", ") : "Every day"} · ${r.enabled ? "✅ On" : "⏸ Off"}</div>
      </div>
      <div class="reminder-actions">
        <button class="icon-btn" onclick="toggleReminder(${r.id}, ${!r.enabled})" title="${r.enabled ? "Pause" : "Enable"}">${r.enabled ? "⏸" : "▶️"}</button>
        <button class="icon-btn" onclick="deleteReminder(${r.id})" title="Delete">🗑️</button>
      </div>
    </div>
  `).join("");
  scheduleReminders(data.reminders);
}

async function saveReminder() {
  const label = document.getElementById("r-label").value.trim();
  const time  = document.getElementById("r-time").value;
  if (!label || !time) { flashMsg("r-error", "Label and time are required.", "error"); return; }
  await api("POST", "/reminders", { label, time, days: [...selectedDays] });
  flashMsg("r-success", "Reminder saved!");
  document.getElementById("r-label").value = "";
  document.getElementById("r-time").value  = "";
  selectedDays.clear();
  document.querySelectorAll(".day-pill").forEach(p => p.classList.remove("selected"));
  loadReminders();
}

async function deleteReminder(id) {
  if (!confirm("Delete this reminder?")) return;
  await api("DELETE", `/reminders/${id}`);
  loadReminders();
}

async function toggleReminder(id, enabled) {
  const data = await api("GET", "/reminders");
  const r = data.reminders?.find(x => x.id === id);
  if (!r) return;
  await api("PUT", `/reminders/${id}`, { ...r, enabled });
  loadReminders();
}

function scheduleReminders(reminders) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  if (window._reminderInterval) clearInterval(window._reminderInterval);
  const days = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
  window._reminderInterval = setInterval(() => {
    const now  = new Date();
    const hhmm = now.toTimeString().slice(0, 5);
    const day  = days[now.getDay()];
    reminders.forEach(r => {
      if (!r.enabled || r.time !== hhmm) return;
      if (r.days.length && !r.days.includes(day)) return;
      new Notification("MindCompanion++ 🌿", { body: r.label });
    });
  }, 60000);
}

// ══════════════════════════════════════════════════════════════
//  PROFILE
// ══════════════════════════════════════════════════════════════
async function loadProfilePanel() {
  const data = await api("GET", "/profile");
  const p = data.profile || {};
  const m = data.mental_profile || {};

  const metaEl = document.getElementById("profile-meta-row");
  if (metaEl) metaEl.innerHTML = `👤 <strong>${data.username}</strong> · 📧 ${data.email} · 🗓 Joined ${(data.created_at||"").slice(0,10)}`;

  const dispEl = document.getElementById("p-display");
  const bioEl  = document.getElementById("p-bio");
  const langEl = document.getElementById("p-lang");
  if (dispEl) dispEl.value = p.display_name || "";
  if (bioEl)  bioEl.value  = p.bio || "";
  if (langEl) langEl.value = p.language || "en";

  // AI insights
  const insightsEl = document.getElementById("ai-profile-insights");
  if (insightsEl) {
    const triggers  = m.stress_triggers || [];
    const totalMsgs = m.total_messages  || 0;
    const baseline  = { stress: m.baseline_stress || 30, calm: m.baseline_calm || 60, sad: m.baseline_sad || 20 };
    insightsEl.innerHTML = `
      <div class="insight-card">
        <div class="insight-label">📊 Emotional Baseline</div>
        Stress: <strong>${baseline.stress}%</strong> · Calm: <strong>${baseline.calm}%</strong> · Sadness: <strong>${baseline.sad}%</strong>
        <br><small style="color:var(--gray-600)">${totalMsgs} messages analysed</small>
      </div>
      ${triggers.length ? `
      <div class="insight-card" style="margin-top:10px">
        <div class="insight-label">⚡ Detected Stress Triggers</div>
        ${triggers.map(t => `<span class="trigger-pill">${t}</span>`).join("")}
      </div>` : ""}
    `;
  }

  // Populate export session select
  const sessions = await api("GET", "/sessions/history");
  const sel = document.getElementById("export-session-select");
  if (sel) {
    sel.innerHTML = `<option value="">Select a session...</option>`;
    (sessions.sessions || []).forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `Session #${s.id} — ${s.started_at.slice(0,10)} (${s.avg_sentiment})`;
      sel.appendChild(opt);
    });
  }

  // Load badges
  loadBadges();
}

async function saveProfile() {
  const res = await api("PUT", "/profile", {
    display_name:  document.getElementById("p-display")?.value.trim() || "",
    bio:           document.getElementById("p-bio")?.value.trim() || "",
    language:      document.getElementById("p-lang")?.value || "en",
    theme:         localStorage.getItem("mc-theme") || "light",
    notifications: true,
  });
  if (res.message) flashMsg("p-success", "Profile saved!");
  else flashMsg("p-error", res.error || "Error saving profile.", "error");
}

async function changePassword() {
  const cur  = document.getElementById("p-cur-pw")?.value;
  const nw   = document.getElementById("p-new-pw")?.value;
  const nw2  = document.getElementById("p-new-pw2")?.value;
  if (nw !== nw2) { flashMsg("pw-error", "Passwords do not match.", "error"); return; }
  const res = await api("POST", "/profile/change-password", { current_password: cur, new_password: nw });
  if (res.message) {
    flashMsg("pw-success", res.message);
    ["p-cur-pw","p-new-pw","p-new-pw2"].forEach(id => { const el = document.getElementById(id); if (el) el.value = ""; });
  } else flashMsg("pw-error", res.error || "Error.", "error");
}

function exportSession() {
  const sid = document.getElementById("export-session-select")?.value;
  if (!sid) { flashMsg("export-error", "Please select a session.", "error"); return; }
  window.open(`/export/chat/${sid}`, "_blank");
}

async function resetAiProfile() {
  if (!confirm("Reset your AI profile? This will clear all learned triggers and preferences.")) return;
  await api("POST", "/profile/reset-mental");
  loadProfilePanel();
}

// ══════════════════════════════════════════════════════════════
//  CRISIS MODAL
// ══════════════════════════════════════════════════════════════
async function openCrisisModal() {
  const overlay = document.getElementById("crisis-overlay");
  overlay.style.display = "flex";
  const cardsEl = document.getElementById("crisis-cards-modal");
  cardsEl.innerHTML = "Loading resources...";
  const data = await api("GET", "/crisis/resources");
  if (!data.resources) { cardsEl.innerHTML = "Could not load resources."; return; }
  cardsEl.innerHTML = data.resources.map(r => `
    <div style="border:1px solid #ffcdd2;border-radius:10px;padding:12px 14px;margin-bottom:10px;background:#fff8f8;">
      <span style="display:inline-block;background:#ffebee;color:#c62828;border-radius:12px;font-size:11px;padding:2px 8px;margin-bottom:6px;font-weight:600;">${r.country}</span><br>
      <strong style="color:#b71c1c;">${r.name}</strong>
      ${r.phone ? `<span style="font-size:18px;font-weight:700;color:#b71c1c;display:block;margin:4px 0;">📞 ${r.phone}</span>` : ""}
      <div style="margin-top:4px;">
        ${r.note ? `<span style="font-size:12px;color:#777;">${r.note}</span><br>` : ""}
        ${r.url ? `<a href="${r.url}" target="_blank" rel="noopener" style="color:#1565c0;font-size:13px;">🔗 ${r.url}</a>` : ""}
      </div>
    </div>
  `).join("");
}

function closeCrisisModal() {
  document.getElementById("crisis-overlay").style.display = "none";
}

document.getElementById("crisis-overlay")?.addEventListener("click", e => {
  if (e.target === document.getElementById("crisis-overlay")) closeCrisisModal();
});

// ── Helpers ───────────────────────────────────────────────────
function escHtml(str) {
  return String(str || "")
    .replace(/&/g,"&amp;").replace(/</g,"&lt;")
    .replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

// ── Crisis FAB styling ────────────────────────────────────────
const fabStyle = document.createElement("style");
fabStyle.textContent = `
  #crisis-fab {
    position: fixed; bottom: 24px; right: 24px;
    background: #e53935; color: #fff; border: none;
    border-radius: 50px; padding: 12px 18px;
    font-size: 14px; font-weight: 700; cursor: pointer;
    box-shadow: 0 4px 16px rgba(229,57,53,.4);
    z-index: 8000; transition: transform .2s, box-shadow .2s;
  }
  #crisis-fab:hover { transform: scale(1.05); box-shadow: 0 6px 24px rgba(229,57,53,.5); }
  .insight-card { background:var(--lavender-pale); border:1px solid var(--border); border-radius:var(--radius-md); padding:12px 14px; font-size:12px; color:var(--gray-900); line-height:1.55; }
  .insight-label { font-size:10px; font-weight:700; color:var(--lavender); text-transform:uppercase; letter-spacing:.05em; margin-bottom:5px; }
  .trigger-pill { display:inline-block; padding:3px 10px; border-radius:20px; background:var(--lavender-light); color:var(--lavender); font-size:11px; font-weight:600; margin:2px; }
`;
document.head.appendChild(fabStyle);

// ── Boot ──────────────────────────────────────────────────────
loadSidebarData();

// ══════════════════════════════════════════════════════════════
//  BADGES & MILESTONES
// ══════════════════════════════════════════════════════════════
async function loadBadges() {
  const grid = document.getElementById("badges-grid");
  if (!grid) return;
  try {
    const data = await api("GET", "/badges");
    const badges = data.badges || [];
    if (!badges.length) {
      grid.innerHTML = `<div style="text-align:center;color:var(--gray-600);font-size:13px;padding:20px;grid-column:1/-1">No badges yet. Start chatting! 🌱</div>`;
      return;
    }
    grid.innerHTML = badges.map(b => `
      <div style="
        text-align:center;padding:14px 10px;
        background:${b.earned ? "var(--lavender-pale)" : "var(--gray-100)"};
        border:1px solid ${b.earned ? "var(--lavender)" : "var(--border)"};
        border-radius:var(--radius-md);
        opacity:${b.earned ? "1" : "0.5"};
        transition:transform .2s;
      " title="${b.desc}">
        <div style="font-size:28px;margin-bottom:6px">${b.emoji}</div>
        <div style="font-size:12px;font-weight:700;color:${b.earned ? "var(--lavender)" : "var(--gray-600)"}">${b.title}</div>
        <div style="font-size:10px;color:var(--gray-600);margin-top:3px;line-height:1.4">${b.desc}</div>
        ${!b.earned && b.target ? `
          <div style="margin-top:6px;height:4px;background:var(--gray-200);border-radius:2px;overflow:hidden">
            <div style="height:100%;background:var(--lavender);width:${Math.min(100,Math.round((b.progress/b.target)*100))}%;border-radius:2px"></div>
          </div>
          <div style="font-size:10px;color:var(--gray-600);margin-top:2px">${b.progress}/${b.target}</div>
        ` : ""}
        ${b.earned ? '<div style="font-size:10px;color:var(--lavender);margin-top:4px;font-weight:700">✅ Earned</div>' : ""}
      </div>
    `).join("");
  } catch (_) {}
}

// ══════════════════════════════════════════════════════════════
//  PRIVACY & DATA
// ══════════════════════════════════════════════════════════════
function exportMyData() {
  window.open("/account/export-data", "_blank");
}

async function deleteAccount() {
  const pw    = document.getElementById("delete-pw")?.value;
  const errEl = document.getElementById("delete-error");
  if (!pw) { flashMsg("delete-error", "Please enter your password.", "error"); return; }
  if (!confirm("⚠️ This will permanently delete your account and ALL your data. This cannot be undone. Are you absolutely sure?")) return;
  try {
    const res = await api("POST", "/account/delete", { password: pw });
    if (res.message) {
      alert("Your account has been deleted. Goodbye.");
      window.location.href = "/login-page";
    } else {
      flashMsg("delete-error", res.error || "Deletion failed.", "error");
    }
  } catch (_) {
    flashMsg("delete-error", "Network error.", "error");
  }
}
