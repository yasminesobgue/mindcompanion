// ══════════════════════════════════════════════════════════════
//  MindCompanion++ — Chat Engine
// ══════════════════════════════════════════════════════════════
const messagesEl  = document.getElementById("messages");
const inputEl     = document.getElementById("user-input");
const sendBtn     = document.getElementById("send-btn");
const micBtn      = document.getElementById("mic-btn");
const ttsBtn      = document.getElementById("tts-btn");
const badge       = document.getElementById("sentiment-badge");
const voiceStatus = document.getElementById("voice-status");

const history = [];
let ttsEnabled    = true;
let isRecording   = false;
let recognition   = null;
let sessionId     = null;
let currentUser   = null;
let lastSentiment = "neutral";

const SENTIMENT_STYLES = {
  calm:     { bg: "#E1F5EE", color: "#0F6E56", label: "Calm",      emoji: "😌" },
  stressed: { bg: "#FAECE7", color: "#993C1D", label: "Stressed",  emoji: "😰" },
  sad:      { bg: "#E6F1FB", color: "#185FA5", label: "Sad",       emoji: "😢" },
  anxious:  { bg: "#FAEEDA", color: "#854F0B", label: "Anxious",   emoji: "😟" },
  happy:    { bg: "#EAF3DE", color: "#3B6D11", label: "Happy",     emoji: "😊" },
  neutral:  { bg: "#F1EFE8", color: "#5F5E5A", label: "Neutral",   emoji: "😐" },
};

const DEFAULT_TIPS = {
  stressed: { title: "Box Breathing",      body: "Inhale 4s, hold 4s, exhale 4s, pause 4s. Repeat 4 times." },
  anxious:  { title: "5-4-3-2-1 Grounding", body: "Name 5 things you see, 4 you hear, 3 you touch, 2 you smell, 1 you taste." },
  sad:      { title: "Self-Compassion",    body: "Place a hand on your heart. Tell yourself: 'This is hard, and it's okay to feel this.'" },
  calm:     { title: "Mindfulness",        body: "Take 1 minute to observe your natural breathing without changing it." },
  happy:    { title: "Gratitude",          body: "Write down 3 small positive things from today to anchor this feeling." },
};

// ── Init ──────────────────────────────────────────────────────
async function initApp() {
  try {
    const res  = await fetch("/me", { credentials: "include" });
    if (!res.ok) { window.location.href = "/login-page"; return; }
    const data = await res.json();
    currentUser = data.user;

    const nameEl = document.getElementById("header-username");
    if (nameEl) nameEl.textContent = currentUser.username;

    const sRes  = await fetch("/sessions/new", { method: "POST", credentials: "include" });
    const sData = await sRes.json();
    sessionId   = sData.session_id;

    // Load today's mood scores to initialise the tracker
    loadTodayMood();

    await loadPendingCheckins();
  } catch (e) {
    console.error("Init error:", e);
  }
}

// ── Load today's mood from DB ─────────────────────────────────
async function loadTodayMood() {
  try {
    // Fetch last 2 days — use most recent available data
    const r = await fetch("/mood/history?days=2", { credentials: "include" });
    if (!r.ok) return;
    const d = await r.json();
    if (d.history && d.history.length > 0) {
      // Use the most recent entry (today if available, otherwise yesterday)
      const latest = d.history[d.history.length - 1];
      updateMoodBars(latest.stress, latest.calm, latest.sad);

      // If data is from a previous day, show a subtle note
      const today = new Date().toISOString().slice(0, 10);
      const hint  = document.getElementById("mood-tracker-hint");
      if (hint) {
        if (latest.date === today) {
          hint.style.display = "none";
        } else {
          hint.textContent = `Last recorded: ${latest.date}`;
          hint.style.display = "block";
        }
      }
    }
    // No history at all — bars stay at 0 with the hint visible
  } catch (_) {}
}

// ── Proactive check-ins ───────────────────────────────────────
async function loadPendingCheckins() {
  try {
    const res  = await fetch("/checkins/pending", { credentials: "include" });
    const data = await res.json();
    if (data.checkins?.length > 0) {
      data.checkins.forEach(ci => showCheckinBanner(ci.message, ci.type));
    }
  } catch (_) {}
}

function showCheckinBanner(message, type) {
  const banner = document.createElement("div");
  banner.className = "checkin-banner";
  banner.setAttribute("role", "status");
  banner.setAttribute("aria-live", "polite");
  const icon = type === "checkin_stress" ? "⚠️" : type === "checkin_sad" ? "💙" : "🌱";
  banner.innerHTML = `
    <span class="checkin-icon">${icon}</span>
    <span class="checkin-text">${escapeHtml(message)}</span>
    <button class="checkin-close" aria-label="Close" onclick="this.parentElement.remove()">✕</button>
  `;
  const chatArea  = document.getElementById("chat-area");
  const messagesDiv = document.getElementById("messages");
  if (!chatArea) return;
  if (messagesDiv) {
    chatArea.insertBefore(banner, messagesDiv);
  } else {
    chatArea.prepend(banner);
  }
  setTimeout(() => { if (banner.parentNode) banner.remove(); }, 14000);
}

// ── Crisis banner ─────────────────────────────────────────────
function showCrisisBanner(lang) {
  if (document.getElementById("crisis-banner")) return;
  const banner = document.createElement("div");
  banner.id = "crisis-banner";
  banner.setAttribute("role", "alert");
  banner.setAttribute("aria-live", "assertive");
  const msg = "🆘 If you're in immediate danger, call <strong>988</strong> (USA), <strong>3114</strong> (France), or <strong>999/112</strong>. You are not alone.";
  banner.innerHTML = `
    <div class="crisis-content">
      <span>${msg}</span>
      <a href="/crisis/resources" target="_blank" class="crisis-link">See all resources →</a>
    </div>
    <button class="crisis-close" aria-label="Close" onclick="document.getElementById('crisis-banner').remove()">✕</button>
  `;
  document.getElementById("chat-area").prepend(banner);
}

// ── Explainability panel ──────────────────────────────────────
function showExplanation(explanation, msgId) {
  const existingId = `explain-${msgId}`;
  const existing   = document.getElementById(existingId);
  if (existing) { existing.remove(); return; }

  // Guard: messagesEl must exist
  const container = document.getElementById("messages");
  if (!container) return;

  const panel = document.createElement("div");
  panel.id = existingId;
  panel.className = "explain-panel";
  panel.setAttribute("role", "note");
  panel.innerHTML = `
    <span class="explain-icon">🔍</span>
    <div style="flex:1">
      <div class="explain-text">${escapeHtml(explanation)}</div>
      <div class="xai-feedback" id="xai-${msgId}">
        <span style="font-size:10px;opacity:0.7">Was this explanation helpful?</span>
        <button onclick="submitXaiFeedback('${msgId}', true, this)">👍 Yes</button>
        <button onclick="submitXaiFeedback('${msgId}', false, this)">👎 No</button>
      </div>
    </div>
    <button class="explain-close" aria-label="Close" onclick="document.getElementById('${existingId}').remove()">✕</button>
  `;

  // Safe insert: after the message, or append at end
  const msgEl = document.getElementById(`msg-${msgId}`);
  if (msgEl) {
    const next = msgEl.nextSibling;
    if (next) {
      container.insertBefore(panel, next);
    } else {
      container.appendChild(panel);
    }
  } else {
    container.appendChild(panel);
  }
  container.scrollTop = container.scrollHeight;
}

async function submitXaiFeedback(msgId, helpful, btn) {
  const container = document.getElementById(`xai-${msgId}`);
  if (container) {
    container.innerHTML = helpful
      ? `<span style="color:var(--teal-mid);font-size:11px;">✅ Thanks for your feedback!</span>`
      : `<span style="color:var(--gray-600);font-size:11px;">📝 Noted — we'll improve explanations.</span>`;
  }
  try {
    await fetch("/xai/feedback", {
      method: "POST", credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ msg_id: msgId, helpful }),
    });
  } catch (_) {}
}

// ── Logout ────────────────────────────────────────────────────
async function doLogout() {
  if (sessionId) {
    await fetch("/sessions/close", {
      method: "POST", credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, avg_sentiment: lastSentiment }),
    });
  }
  await fetch("/logout", { method: "POST", credentials: "include" });
  window.location.href = "/login-page";
}

// ── TTS ───────────────────────────────────────────────────────
function speak(text) {
  if (!ttsEnabled) return;
  window.speechSynthesis.cancel();
  const utt = new SpeechSynthesisUtterance(text);
  // Use selected chat language for TTS, default to English
  const langMap = { auto:"en-US", en:"en-US", fr:"fr-FR", es:"es-ES", ar:"ar-SA", de:"de-DE", pt:"pt-BR", zh:"zh-CN" };
  const chatLang = window.chatLanguage || "auto";
  utt.lang  = langMap[chatLang] || "en-US";
  utt.rate  = 0.95; utt.pitch = 1.05;
  const voices = window.speechSynthesis.getVoices();
  const match  = voices.find(v => v.lang.startsWith(utt.lang.split("-")[0]));
  if (match) utt.voice = match;
  window.speechSynthesis.speak(utt);
}
window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();

ttsBtn.addEventListener("click", () => {
  ttsEnabled = !ttsEnabled;
  ttsBtn.style.background = ttsEnabled ? "var(--lavender)" : "";
  ttsBtn.style.color      = ttsEnabled ? "white" : "";
  if (!ttsEnabled) window.speechSynthesis.cancel();
  setVoiceStatus(ttsEnabled ? "🔊 Voix activée" : "🔇 Voix désactivée", 1500);
});
ttsBtn.style.background = "var(--lavender)";
ttsBtn.style.color = "white";

// ── Microphone ────────────────────────────────────────────────
function initRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { micBtn.disabled = true; return null; }
  const r = new SR();
  const langMap = { auto:"en-US", en:"en-US", fr:"fr-FR", es:"es-ES", ar:"ar-SA", de:"de-DE", pt:"pt-BR", zh:"zh-CN" };
  r.lang = langMap[window.chatLanguage || "auto"] || "en-US";
  r.interimResults = true; r.maxAlternatives = 1;
  r.onstart = () => {
    isRecording = true;
    micBtn.style.background = "#D4537E";
    micBtn.style.color = "white";
    setVoiceStatus("🎤 Enregistrement en cours... Parlez !");
  };
  r.onresult = (e) => {
    const t = Array.from(e.results).map(r => r[0].transcript).join("");
    inputEl.value = t;
    autoResizeInput();
    if (e.results[e.results.length - 1].isFinal) {
      stopRecording();
      setTimeout(() => sendMessage(), 300);
    }
  };
  r.onerror = (e) => { stopRecording(); setVoiceStatus("⚠️ Erreur micro : " + e.error, 2000); };
  r.onend   = () => stopRecording();
  return r;
}

function stopRecording() {
  isRecording = false;
  micBtn.style.background = "";
  micBtn.style.color = "";
  try { if (recognition) recognition.stop(); } catch (_) {}
  setVoiceStatus("", 0);
}

micBtn.addEventListener("click", () => {
  if (isRecording) { stopRecording(); return; }
  if (!recognition) recognition = initRecognition();
  if (!recognition) return;
  try { recognition.start(); } catch (_) {}
});

function setVoiceStatus(msg, duration) {
  voiceStatus.textContent = msg;
  if (duration > 0) setTimeout(() => { voiceStatus.textContent = ""; }, duration);
}

// ── Helpers ───────────────────────────────────────────────────
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function getTime() {
  return new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
}

function autoResizeInput() {
  inputEl.style.height = "auto";
  inputEl.style.height = Math.min(inputEl.scrollHeight, 120) + "px";
}

let msgCounter = 0;

function appendMessage(role, text, sentiment, explanation) {
  const id   = ++msgCounter;
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;
  wrap.id = `msg-${id}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  const meta = document.createElement("div");
  meta.className = "msg-meta";
  meta.textContent = getTime();

  if (sentiment && role === "bot") {
    const s = SENTIMENT_STYLES[sentiment];
    if (s) {
      const tag = document.createElement("span");
      tag.className = "sentiment-tag";
      tag.style.background = s.bg;
      tag.style.color = s.color;
      tag.textContent = `${s.emoji} ${s.label}`;
      meta.appendChild(document.createTextNode(" · "));
      meta.appendChild(tag);
    }
  }

  // XAI explain button
  if (role === "bot" && explanation) {
    const explainBtn = document.createElement("button");
    explainBtn.className = "explain-btn";
    explainBtn.title = "Pourquoi cette réponse ?";
    explainBtn.setAttribute("aria-label", "Voir l'explication");
    explainBtn.textContent = "🔍";
    explainBtn.addEventListener("click", () => showExplanation(explanation, id));
    meta.appendChild(document.createTextNode(" "));
    meta.appendChild(explainBtn);
  }

  wrap.appendChild(bubble);
  wrap.appendChild(meta);
  messagesEl.appendChild(wrap);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return id;
}

function showTyping() {
  const wrap = document.createElement("div");
  wrap.className = "msg bot"; wrap.id = "typing";
  wrap.innerHTML = `<div class="bubble typing-wrap"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>`;
  messagesEl.appendChild(wrap);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}
function removeTyping() { document.getElementById("typing")?.remove(); }

function updateMoodBars(stress, calm, sad) {
  const set = (id, val) => {
    const bar = document.getElementById(`bar-${id}`);
    const lbl = document.getElementById(`val-${id}`);
    if (bar) bar.style.width = val + "%";
    if (lbl) lbl.textContent = val + "%";
  };
  set("stress", Math.round(stress));
  set("calm",   Math.round(calm));
  set("sad",    Math.round(sad));
  // Hide the "no data" hint once we have real values
  const hint = document.getElementById("mood-tracker-hint");
  if (hint) hint.style.display = "none";
}

function updateBadge(sentiment) {
  const s = SENTIMENT_STYLES[sentiment] || SENTIMENT_STYLES.neutral;
  badge.style.background = s.bg;
  badge.style.color      = s.color;
  badge.textContent      = `${s.emoji} ${s.label}`;
}

function updateTip(title, body) {
  const t = document.getElementById("tip-title");
  const b = document.getElementById("tip-body");
  if (title && t) t.textContent = title;
  if (body  && b) b.textContent = body;
}

// ── Send message ──────────────────────────────────────────────
async function sendMessage() {
  const text = inputEl.value.trim();
  if (!text) return;

  inputEl.value = "";
  autoResizeInput();
  appendMessage("user", text);
  history.push({ role: "user", content: text });
  sendBtn.disabled = true;
  showTyping();

  try {
    const personality = window.currentPersonality || "calm";
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ history, session_id: sessionId, personality }),
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || "Erreur serveur");

    removeTyping();

    const display     = json.display   || json.reply || "";
    const sentiment   = json.sentiment || "neutral";
    const stress      = json.stress    ?? 40;
    const calm        = json.calm      ?? 60;
    const sad         = json.sad       ?? 20;
    const explanation = json.explanation || "";
    const iscrisis    = json.is_crisis || false;
    const lang        = json.lang || "fr";

    lastSentiment = sentiment;

    appendMessage("bot", display, sentiment, explanation);
    history.push({ role: "assistant", content: json.reply || display });

    updateBadge(sentiment);
    updateMoodBars(stress, calm, sad);

    const tip = DEFAULT_TIPS[sentiment] || DEFAULT_TIPS.calm;
    updateTip(json.tip_title || tip.title, json.tip_body || tip.body);

    speak(display);

    // Update rich emotion panel with the user's message text
    if (typeof loadRichEmotions === "function") {
      loadRichEmotions(text);
      const emptyEl = document.getElementById("rich-emotions-empty");
      if (emptyEl) emptyEl.style.display = "none";
    }

    if (iscrisis) showCrisisBanner(lang);

    if (json.checkins?.length > 0) {
      json.checkins.forEach(ci => showCheckinBanner(ci.message, ci.type));
    }

    // Refresh streak (debounced — only every 5 messages to avoid extra requests)
    if (msgCounter % 5 === 0) {
      fetch("/streak", { credentials: "include" })
        .then(r => r.ok ? r.json() : null)
        .then(d => {
          if (d) {
            const el = document.getElementById("streak-count");
            if (el) el.textContent = d.streak || 0;
          }
        }).catch(() => {});
    }

  } catch (err) {
    removeTyping();
    appendMessage("bot", "⚠️ " + (err.message || "Une erreur s'est produite."));
  } finally {
    sendBtn.disabled = false;
    inputEl.focus();
  }
}

// ── Event listeners ───────────────────────────────────────────
sendBtn.addEventListener("click", sendMessage);
inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});
inputEl.addEventListener("input", autoResizeInput);

// ── Boot ──────────────────────────────────────────────────────
initApp();
