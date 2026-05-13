// ══════════════════════════════════════════════════════════════
//  MindCompanion++ — Dashboard
// ══════════════════════════════════════════════════════════════
let moodChart = null;
let weekChart = null;
let heatmapMode = "calm";
let heatmapData = [];

const SC = {
  calm:     { bg:"#E1F5EE", color:"#0F6E56", label:"Calm",      emoji:"😌" },
  stressed: { bg:"#FAECE7", color:"#993C1D", label:"Stressed",  emoji:"😰" },
  sad:      { bg:"#E6F1FB", color:"#185FA5", label:"Sad",       emoji:"😢" },
  anxious:  { bg:"#FAEEDA", color:"#854F0B", label:"Anxious",   emoji:"😟" },
  happy:    { bg:"#EAF3DE", color:"#3B6D11", label:"Happy",     emoji:"😊" },
  neutral:  { bg:"#F1EFE8", color:"#5F5E5A", label:"Neutral",   emoji:"😐" },
};

// ── Theme ─────────────────────────────────────────────────────
const html      = document.documentElement;
const themeBtn  = document.getElementById("dash-theme-btn");
const savedTheme = localStorage.getItem("mc-theme") || "light";
html.setAttribute("data-theme", savedTheme);
themeBtn.textContent = savedTheme === "dark" ? "☀️" : "🌙";
themeBtn.addEventListener("click", () => {
  const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", next);
  localStorage.setItem("mc-theme", next);
  themeBtn.textContent = next === "dark" ? "☀️" : "🌙";
});

// ── Tab switching ─────────────────────────────────────────────
function showTab(name, btn) {
  ["overview","insights","heatmap","report","goals","journal-intel","profile"].forEach(t => {
    document.getElementById(`tab-${t}`).style.display = "none";
  });
  document.getElementById(`tab-${name}`).style.display = "block";
  document.querySelectorAll(".dash-nav .period-btn, .dashboard-wrap > div:nth-child(2) .period-btn")
    .forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");

  if (name === "heatmap")      renderHeatmap();
  if (name === "report")       loadWeeklyReport();
  if (name === "goals")        loadGoals();
  if (name === "profile")      loadProfile();
  if (name === "insights")     loadInsights();
  if (name === "journal-intel") loadJournalIntel();
}

// ── Init ──────────────────────────────────────────────────────
async function initDashboard() {
  try {
    const r = await fetch("/me", { credentials: "include" });
    if (!r.ok) { window.location.href = "/login-page"; return; }
    const d = await r.json();
    document.getElementById("dash-username").textContent = d.user.username;
  } catch (e) { window.location.href = "/login-page"; return; }

  await Promise.all([
    loadChart(7, document.querySelector(".period-btn.active")),
    loadSessions(),
    loadTrends(),
    loadStreak(),
    loadHeatmapData(),
  ]);
}

// ── Streak ────────────────────────────────────────────────────
async function loadStreak() {
  try {
    const r = await fetch("/streak", { credentials: "include" });
    if (!r.ok) return;
    const d = await r.json();
    const el = document.getElementById("stat-streak");
    if (el) el.textContent = d.streak || 0;
  } catch (_) {}
}

// ── Mood chart ────────────────────────────────────────────────
async function loadChart(days, btn) {
  document.querySelectorAll(".chart-wrap .period-btn, .period-btns .period-btn").forEach(b => {
    if (["7j","14j","30j"].some(l => b.textContent.includes(l))) b.classList.remove("active");
  });
  if (btn) btn.classList.add("active");

  try {
    const r = await fetch(`/mood/history?days=${days}`, { credentials: "include" });
    const d = await r.json();
    const h = d.history;
    if (!h.length) { renderEmptyChart(); return; }
    renderChart(
      h.map(x => fmtDate(x.date)),
      h.map(x => x.stress),
      h.map(x => x.calm),
      h.map(x => x.sad)
    );
    updateStats(h);
  } catch (e) { console.error(e); }
}

function fmtDate(d) {
  return new Date(d + "T00:00:00").toLocaleDateString("en-GB", { day:"numeric", month:"short" });
}

function renderChart(labels, stress, calm, sad) {
  const ctx = document.getElementById("moodChart").getContext("2d");
  if (moodChart) moodChart.destroy();
  moodChart = new Chart(ctx, {
    type: "line",
    data: { labels, datasets: [
      { label:"Stress",    data:stress, borderColor:"#D4537E", backgroundColor:"rgba(212,83,126,0.07)",  borderWidth:2, pointBackgroundColor:"#D4537E", pointRadius:4, tension:0.4, fill:true },
      { label:"Calm",     data:calm,   borderColor:"#7C4DCC", backgroundColor:"rgba(124,77,204,0.07)",  borderWidth:2, pointBackgroundColor:"#7C4DCC", pointRadius:4, tension:0.4, fill:true },
      { label:"Sadness", data:sad,    borderColor:"#378ADD", backgroundColor:"rgba(55,138,221,0.07)",  borderWidth:2, pointBackgroundColor:"#378ADD", pointRadius:4, tension:0.4, fill:true },
    ]},
    options: {
      responsive:true, maintainAspectRatio:false,
      interaction:{ mode:"index", intersect:false },
      plugins:{
        legend:{ display:false },
        tooltip:{ backgroundColor:"var(--bg-surface)", titleColor:"var(--gray-900)", bodyColor:"var(--gray-600)", borderColor:"var(--border)", borderWidth:1, padding:10,
          callbacks:{ label: c => ` ${c.dataset.label} : ${c.parsed.y}%` }
        }
      },
      scales:{
        x:{ grid:{ color:"rgba(0,0,0,0.04)" }, ticks:{ color:"var(--gray-600)", font:{ size:11 } } },
        y:{ min:0, max:100, grid:{ color:"rgba(0,0,0,0.04)" }, ticks:{ color:"var(--gray-600)", font:{ size:11 }, callback: v => v+"%" } }
      }
    }
  });
}

function renderEmptyChart() {
  const ctx = document.getElementById("moodChart").getContext("2d");
  if (moodChart) moodChart.destroy();
  moodChart = new Chart(ctx, { type:"line", data:{ labels:[], datasets:[] }, options:{ responsive:true, maintainAspectRatio:false } });
}

function updateStats(h) {
  if (!h.length) return;
  const as = Math.round(h.reduce((s,x) => s+x.stress, 0) / h.length);
  const ac = Math.round(h.reduce((s,x) => s+x.calm,   0) / h.length);
  const ad = Math.round(h.reduce((s,x) => s+x.sad,    0) / h.length);
  let dom = "calm";
  if (as > ac && as > ad) dom = "stressed";
  else if (ad > ac && ad > as) dom = "sad";
  const s  = SC[dom];
  const el = document.getElementById("stat-mood");
  if (el) { el.textContent = `${s.emoji} ${s.label}`; el.style.color = s.color; }
  const stEl = document.getElementById("stat-stress");
  if (stEl) stEl.textContent = as + "%";
}

// ── Trends ────────────────────────────────────────────────────
async function loadTrends() {
  try {
    const [tr, pr] = await Promise.all([
      fetch("/ml/trends",  { credentials:"include" }).then(r => r.json()),
      fetch("/ml/predict", { credentials:"include" }).then(r => r.json()),
    ]);

    const card = document.getElementById("trend-card");
    const colors = {
      improving:        { bg:"#E1F5EE", color:"#0F6E56" },
      stable:           { bg:"#EDE7F6", color:"#7C4DCC" },
      mixed:            { bg:"#FAEEDA", color:"#BA7517" },
      worsening:        { bg:"#FAECE7", color:"#993C1D" },
      no_data:          { bg:"#F1EFE8", color:"#5F5E5A" },
      insufficient_data:{ bg:"#F1EFE8", color:"#5F5E5A" },
    };
    const c = colors[tr.trend] || colors.stable;
    card.style.background = c.bg;
    card.style.color      = c.color;
    card.style.border     = `1px solid ${c.color}30`;

    const riskEl = document.getElementById("trend-risk");
    if (riskEl) riskEl.textContent = tr.risk_score !== undefined ? tr.risk_score + "%" : "—";

    const domEl = document.getElementById("trend-dominant");
    if (domEl) domEl.textContent = SC[tr.dominant_emotion]?.emoji + " " + (SC[tr.dominant_emotion]?.label || "—");

    const msgEl = document.getElementById("trend-message");
    if (msgEl) msgEl.textContent = tr.message || "—";

    const predEl = document.getElementById("trend-predict");
    if (predEl && pr.predicted_stress !== undefined) {
      predEl.textContent = pr.predicted_stress + "%";
      predEl.style.color = pr.predicted_stress > 65 ? "#993C1D" : pr.predicted_stress > 40 ? "#BA7517" : "#0F6E56";
    }
  } catch (e) { console.error(e); }
}

// ── Sessions ──────────────────────────────────────────────────
async function loadSessions() {
  try {
    const r = await fetch("/sessions/history", { credentials:"include" });
    const d = await r.json();
    const el = document.getElementById("sessions-list");
    const statEl = document.getElementById("stat-sessions");
    if (statEl) statEl.textContent = d.sessions.length;
    if (!d.sessions.length) {
      el.innerHTML = `<div class="empty-msg">No sessions yet. Start chatting!</div>`;
      return;
    }
    el.innerHTML = d.sessions.map(s => {
      const dt   = new Date(s.started_at);
      const date = dt.toLocaleDateString("en-GB", { day:"numeric", month:"long", year:"numeric" });
      const time = dt.toLocaleTimeString("en-GB", { hour:"2-digit", minute:"2-digit" });
      const mood = SC[s.avg_sentiment] || SC.neutral;
      const stat = s.ended_at ? "Ended" : "Active";
      return `<div class="session-row">
        <div>
          <div class="session-date">${date}</div>
          <div class="session-time">${time} · ${stat}</div>
        </div>
        <span class="session-badge" style="background:${mood.bg};color:${mood.color}">${mood.emoji} ${mood.label}</span>
      </div>`;
    }).join("");
  } catch (e) { console.error(e); }
}

// ── Heatmap ───────────────────────────────────────────────────
async function loadHeatmapData() {
  try {
    const r = await fetch("/mood/history?days=365", { credentials:"include" });
    const d = await r.json();
    heatmapData = d.history || [];
  } catch (_) {}
}

function setHeatmapMode(mode, btn) {
  heatmapMode = mode;
  document.querySelectorAll("#tab-heatmap .period-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  renderHeatmap();
}

function renderHeatmap() {
  const grid    = document.getElementById("heatmap-grid");
  const tooltip = document.getElementById("heatmap-tooltip");
  if (!grid) return;

  // Build date → data map
  const dataMap = {};
  heatmapData.forEach(h => { dataMap[h.date] = h; });

  // Generate 52 weeks × 7 days grid (starting from ~1 year ago)
  const today = new Date();
  const start = new Date(today);
  start.setDate(start.getDate() - 364);
  // Align to Sunday
  start.setDate(start.getDate() - start.getDay());

  grid.innerHTML = "";
  for (let day = 0; day < 7; day++) {
    for (let week = 0; week < 52; week++) {
      const d = new Date(start);
      d.setDate(d.getDate() + week * 7 + day);
      const dateStr = d.toISOString().slice(0, 10);
      const entry   = dataMap[dateStr];

      const cell = document.createElement("div");
      cell.className = "heatmap-cell";
      cell.title = dateStr;

      if (entry) {
        let val, level;
        if (heatmapMode === "stress") {
          val = entry.stress;
          level = val > 75 ? 4 : val > 55 ? 3 : val > 35 ? 2 : 1;
          cell.setAttribute("data-stress", level);
        } else {
          val = entry.calm;
          level = val > 75 ? 4 : val > 55 ? 3 : val > 35 ? 2 : 1;
          cell.setAttribute("data-level", level);
        }
        cell.addEventListener("mouseenter", () => {
          tooltip.textContent = `${dateStr} — Stress: ${entry.stress}% · Calm: ${entry.calm}% · Sadness: ${entry.sad}%`;
        });
        cell.addEventListener("mouseleave", () => { tooltip.textContent = ""; });
      }
      grid.appendChild(cell);
    }
  }
}

// ── Weekly Report ─────────────────────────────────────────────
async function loadWeeklyReport() {
  try {
    const r = await fetch("/ml/weekly-report", { credentials:"include" });
    if (!r.ok) return;
    const d = await r.json();

    const now   = new Date();
    const start = new Date(now); start.setDate(now.getDate() - 6);
    document.getElementById("report-period").textContent =
      `Week of ${start.toLocaleDateString("en-GB", { day:"numeric", month:"long" })} – ${now.toLocaleDateString("en-GB", { day:"numeric", month:"long" })}`;

    const badge = document.getElementById("report-badge");
    const trendLabels = { improving:"📈 Improving", stable:"➡️ Stable", worsening:"📉 Worsening", mixed:"↕️ Mixed", no_data:"📊 Insufficient data" };
    badge.textContent = trendLabels[d.trend] || "—";
    badge.style.background = d.trend === "worsening" ? "#D4537E" : d.trend === "improving" ? "#1D9E75" : "#7C4DCC";

    document.getElementById("rpt-stress").textContent     = (d.avg_stress || 0) + "%";
    document.getElementById("rpt-stress-sub").textContent = d.stress_change > 0 ? `↑ +${d.stress_change}% vs last week` : `↓ ${d.stress_change}% vs last week`;
    document.getElementById("rpt-calm").textContent       = (d.avg_calm || 0) + "%";
    document.getElementById("rpt-calm-sub").textContent   = d.calm_change > 0 ? `↑ +${d.calm_change}% vs last week` : `↓ ${d.calm_change}% vs last week`;
    document.getElementById("rpt-best").textContent       = d.best_day ? fmtDate(d.best_day) : "—";
    document.getElementById("rpt-best-sub").textContent   = "Highest calm";
    document.getElementById("rpt-worst").textContent      = d.worst_day ? fmtDate(d.worst_day) : "—";
    document.getElementById("rpt-worst-sub").textContent  = "Highest stress";
    document.getElementById("report-insight-text").textContent = d.insight || "Keep using MindCompanion++ to get personalised insights.";

    // Week chart
    if (d.history && d.history.length) {
      const ctx = document.getElementById("weekChart").getContext("2d");
      if (weekChart) weekChart.destroy();
      weekChart = new Chart(ctx, {
        type: "bar",
        data: {
          labels: d.history.map(h => fmtDate(h.date)),
          datasets: [
            { label:"Stress", data:d.history.map(h => h.stress), backgroundColor:"rgba(212,83,126,0.7)", borderRadius:4 },
            { label:"Calm",   data:d.history.map(h => h.calm),   backgroundColor:"rgba(124,77,204,0.7)", borderRadius:4 },
          ]
        },
        options: {
          responsive:true, maintainAspectRatio:false,
          plugins:{ legend:{ display:true, labels:{ font:{ size:11 }, color:"var(--gray-600)" } } },
          scales:{
            x:{ grid:{ display:false }, ticks:{ color:"var(--gray-600)", font:{ size:11 } } },
            y:{ min:0, max:100, ticks:{ color:"var(--gray-600)", font:{ size:11 }, callback: v => v+"%" } }
          }
        }
      });
    }
  } catch (e) { console.error(e); }
}

// ── Goals ─────────────────────────────────────────────────────
async function loadGoals() {
  try {
    const r = await fetch("/goals", { credentials:"include" });
    if (!r.ok) return;
    const d = await r.json();
    const grid = document.getElementById("goals-grid");
    if (!d.goals || !d.goals.length) {
      grid.innerHTML = `<div class="empty-msg" style="grid-column:1/-1">No goals yet. Create your first one! 🎯</div>`;
      return;
    }
    grid.innerHTML = d.goals.map(g => {
      const pct = Math.min(100, Math.round((g.progress / g.target) * 100));
      const done = pct >= 100;
      return `<div class="goal-item ${done ? 'goal-complete' : ''}">
        <div class="goal-item-header">
          <span class="goal-item-title">${done ? "✅ " : ""}${g.title}</span>
          <span class="goal-item-pct">${pct}%</span>
        </div>
        <div class="goal-item-bar-wrap"><div class="goal-item-bar" style="width:${pct}%"></div></div>
        <div class="goal-item-meta">${g.progress}/${g.target} days · ${g.type_label || g.type}</div>
      </div>`;
    }).join("");
  } catch (e) { console.error(e); }
}

function openGoalModal() {
  const m = document.getElementById("goal-modal");
  m.style.display = "flex";
}
function closeGoalModal() {
  document.getElementById("goal-modal").style.display = "none";
}

async function saveGoal() {
  const title  = document.getElementById("goal-title-input").value.trim();
  const type   = document.getElementById("goal-type-input").value;
  const target = parseInt(document.getElementById("goal-target-input").value) || 7;
  const errEl  = document.getElementById("goal-error");
  if (!title) { flash(errEl, "Please enter a title.", "error"); return; }
  try {
    const r = await fetch("/goals", {
      method:"POST", credentials:"include",
      headers:{ "Content-Type":"application/json" },
      body: JSON.stringify({ title, type, target }),
    });
    const d = await r.json();
    if (d.error) { flash(errEl, d.error, "error"); return; }
    closeGoalModal();
    loadGoals();
  } catch (e) { flash(errEl, "Network error.", "error"); }
}

// ── Profile ───────────────────────────────────────────────────
async function loadProfile() {
  try {
    const r = await fetch("/profile", { credentials:"include" });
    const d = await r.json();
    const p = d.profile || {};
    const m = d.mental_profile || {};

    document.getElementById("p-display").value = p.display_name || "";
    document.getElementById("p-bio").value     = p.bio || "";
    document.getElementById("p-lang").value    = p.language || "fr";

    // Mental insights
    const insightsEl = document.getElementById("mental-insights");
    const triggers   = m.stress_triggers || [];
    const coping     = m.coping_styles   || [];
    const totalMsgs  = m.total_messages  || 0;
    const baseline   = { stress: m.baseline_stress || 30, calm: m.baseline_calm || 60, sad: m.baseline_sad || 20 };

    insightsEl.innerHTML = `
      <div class="insight-card">
        <div class="insight-label">📊 Emotional Baseline</div>
        Typical stress: <strong>${baseline.stress}%</strong> · Calm: <strong>${baseline.calm}%</strong> · Sadness: <strong>${baseline.sad}%</strong>
        <br><small style="color:var(--gray-600)">${totalMsgs} messages analysed</small>
      </div>
      ${triggers.length ? `
      <div class="insight-card">
        <div class="insight-label">⚡ Detected Stress Triggers</div>
        ${triggers.map(t => `<span class="trigger-pill">${t}</span>`).join("")}
        <br><small style="color:var(--gray-600);margin-top:6px;display:block">These situations appear linked to your stress.</small>
      </div>` : ""}
      ${coping.length ? `
      <div class="insight-card">
        <div class="insight-label">🧘 Preferred Coping Techniques</div>
        ${coping.map(c => `<span class="trigger-pill">${c}</span>`).join("")}
      </div>` : ""}
      <div class="insight-card" style="background:var(--gray-100)">
        <div class="insight-label">ℹ️ About these insights</div>
        These are AI-generated from your conversations. They are indicative and do not constitute a medical diagnosis.
      </div>
    `;
  } catch (e) { console.error(e); }
}

async function saveProfile() {
  const okEl  = document.getElementById("p-success");
  const errEl = document.getElementById("p-error");
  try {
    const r = await fetch("/profile", {
      method:"PUT", credentials:"include",
      headers:{ "Content-Type":"application/json" },
      body: JSON.stringify({
        display_name:  document.getElementById("p-display").value.trim(),
        bio:           document.getElementById("p-bio").value.trim(),
        language:      document.getElementById("p-lang").value,
        theme:         localStorage.getItem("mc-theme") || "light",
        notifications: true,
      }),
    });
    const d = await r.json();
    if (d.message) flash(okEl, "Profile saved!");
    else flash(errEl, d.error || "Error.", "error");
  } catch (_) { flash(errEl, "Network error.", "error"); }
}

async function changePassword() {
  const cur   = document.getElementById("p-cur-pw").value;
  const nw    = document.getElementById("p-new-pw").value;
  const nw2   = document.getElementById("p-new-pw2").value;
  const okEl  = document.getElementById("pw-success");
  const errEl = document.getElementById("pw-error");
  if (nw !== nw2) { flash(errEl, "Les mots de passe ne correspondent pas.", "error"); return; }
  try {
    const r = await fetch("/profile/change-password", {
      method:"POST", credentials:"include",
      headers:{ "Content-Type":"application/json" },
      body: JSON.stringify({ current_password: cur, new_password: nw }),
    });
    const d = await r.json();
    if (d.message) {
      flash(okEl, d.message);
      ["p-cur-pw","p-new-pw","p-new-pw2"].forEach(id => document.getElementById(id).value = "");
    } else flash(errEl, d.error || "Error.", "error");
  } catch (_) { flash(errEl, "Network error.", "error"); }
}

async function resetMentalProfile() {
  if (!confirm("Reset your AI profile? This will clear all learned triggers and preferences.")) return;
  try {
    await fetch("/profile/reset-mental", { method:"POST", credentials:"include" });
    loadProfile();
  } catch (_) {}
}

// ── Helpers ───────────────────────────────────────────────────
function flash(el, msg, type = "success") {
  el.textContent = msg;
  el.style.display = "block";
  el.className = type === "success" ? "mc-success" : "mc-error";
  setTimeout(() => { el.style.display = "none"; }, 3500);
}

async function doLogout() {
  await fetch("/logout", { method:"POST", credentials:"include" });
  window.location.href = "/login-page";
}

// ── Boot ──────────────────────────────────────────────────────
initDashboard();

// ══════════════════════════════════════════════════════════════
//  AI INSIGHTS — Predictive + Explainable + Interventions
// ══════════════════════════════════════════════════════════════
let _insightData = null;

async function loadInsights() {
  try {
    const r = await fetch("/ml/insight", { credentials: "include" });
    if (!r.ok) return;
    _insightData = await r.json();
    renderWarnings(_insightData.early_warnings || []);
    renderRiskGrid(_insightData.predictions || {});
    renderExplanation();
    renderStabilityResilience(_insightData.predictions || {});
    renderInterventions(_insightData.interventions || []);
  } catch (e) { console.error("Insights error:", e); }
}

// ── Early warnings ────────────────────────────────────────────
function renderWarnings(warnings) {
  const el = document.getElementById("insight-warnings");
  if (!el) return;
  if (!warnings.length) { el.innerHTML = ""; return; }
  el.innerHTML = warnings.map(w => `
    <div class="insight-warning ${w.level}">
      <span class="insight-warning-icon">${w.icon}</span>
      <span>${w.message}</span>
    </div>
  `).join("");
}

// ── Risk score grid ───────────────────────────────────────────
function renderRiskGrid(preds) {
  const el = document.getElementById("insight-risk-grid");
  if (!el) return;

  const conf = document.getElementById("insight-confidence");
  if (conf) conf.textContent = `Confidence: ${Math.round((preds.confidence || 0) * 100)}%`;

  const risks = [
    { key: "burnout_risk",    label: "Burnout Risk",          icon: "🔥" },
    { key: "relapse_risk",    label: "Emotional Decline Risk", icon: "💙" },
    { key: "anxiety_risk",    label: "Anxiety Escalation",    icon: "😟" },
    { key: "loneliness_risk", label: "Loneliness Risk",       icon: "🤝" },
  ];

  el.innerHTML = risks.map(r => {
    const val   = preds[r.key] || 0;
    const level = val >= 65 ? "high" : val >= 40 ? "medium" : "low";
    const label = val >= 65 ? "High" : val >= 40 ? "Moderate" : "Low";
    return `
      <div class="risk-card ${level}">
        <div class="risk-card-label">${r.icon} ${r.label}</div>
        <div class="risk-card-value">${val}%</div>
        <div class="risk-card-bar-wrap">
          <div class="risk-card-bar" style="width:${val}%"></div>
        </div>
        <div class="risk-card-sub">${label} risk · click Explanations to see why</div>
      </div>
    `;
  }).join("");
}

// ── Explanations ──────────────────────────────────────────────
function renderExplanation() {
  if (!_insightData) return;
  const sel     = document.getElementById("explain-select");
  const panel   = document.getElementById("explanation-panel");
  if (!sel || !panel) return;

  const key     = sel.value;
  const factors = (_insightData.explanations || {})[key] || [];

  if (!factors.length) {
    panel.innerHTML = `<div class="explain-empty">✅ No significant ${key} risk factors detected in your recent data.</div>`;
    return;
  }

  panel.innerHTML = factors.map(f => `
    <div class="explain-factor">
      <div style="flex:1">
        <div class="explain-factor-name">${f.factor}</div>
        <div class="explain-factor-detail">${f.detail}</div>
      </div>
      <div style="text-align:right;flex-shrink:0">
        <div class="explain-factor-value">${f.value}</div>
        <div class="explain-factor-bar-wrap" style="margin-top:4px">
          <div class="explain-factor-bar" style="width:${Math.round(f.weight * 100)}%"></div>
        </div>
        <div style="font-size:10px;color:var(--gray-600);margin-top:2px">weight: ${Math.round(f.weight * 100)}%</div>
      </div>
    </div>
  `).join("");
}

// ── Stability & Resilience ────────────────────────────────────
function renderStabilityResilience(preds) {
  const stability  = preds.mood_stability  || 0;
  const resilience = preds.resilience      || 0;

  const sEl = document.getElementById("stability-score");
  const rEl = document.getElementById("resilience-score");
  const sBar = document.getElementById("stability-bar");
  const rBar = document.getElementById("resilience-bar");

  if (sEl)  sEl.textContent  = stability;
  if (rEl)  rEl.textContent  = resilience;
  if (sBar) sBar.style.width = stability + "%";
  if (rBar) rBar.style.width = resilience + "%";

  // Colour stability score
  if (sEl) sEl.style.color = stability >= 65 ? "var(--lavender)" : stability >= 40 ? "#BA7517" : "#993C1D";
  if (rEl) rEl.style.color = resilience >= 65 ? "var(--teal-mid)" : resilience >= 40 ? "#BA7517" : "#993C1D";
}

// ── Interventions ─────────────────────────────────────────────
function renderInterventions(interventions) {
  const el = document.getElementById("interventions-panel");
  if (!el) return;

  if (!interventions.length) {
    el.innerHTML = `<div class="empty-msg">No specific interventions needed right now. Keep up the good work! 🌱</div>`;
    return;
  }

  const triggerLabels = {
    burnout_risk:    "Burnout risk",
    relapse_risk:    "Emotional decline risk",
    anxiety_risk:    "Anxiety risk",
    loneliness_risk: "Loneliness risk",
    sadness:         "Elevated sadness",
    high_stress:     "High stress",
    maintenance:     "Maintenance",
  };

  el.innerHTML = interventions.map((iv, i) => `
    <div class="intervention-card">
      <div class="intervention-header">
        <span class="intervention-title">${i + 1}. ${iv.title}</span>
        <div class="intervention-meta">
          <span class="intervention-badge ${iv.urgency}">${iv.urgency === "high" ? "🔴 Urgent" : iv.urgency === "medium" ? "🟡 Recommended" : "🟢 Optional"}</span>
          <span class="intervention-time">⏱ ${iv.time}</span>
          ${iv.effort ? `<span class="intervention-time">💪 ${iv.effort} effort</span>` : ""}
        </div>
      </div>
      <div class="intervention-body">${iv.body}</div>
      <div class="intervention-rationale">💡 Why this works: ${iv.rationale}</div>
      <div style="display:flex;gap:10px;margin-top:8px;flex-wrap:wrap;align-items:center">
        <span class="intervention-trigger">Triggered by: ${triggerLabels[iv.triggered_by] || iv.triggered_by}</span>
        ${iv.personalised ? '<span class="intervention-personalised">⭐ Personalised for you</span>' : ""}
        <div style="margin-left:auto;display:flex;gap:6px">
          <button onclick="rateIntervention('${iv.id}','${iv.title.replace(/'/g,"\\'")}',true,this)" style="
            padding:3px 10px;border:1px solid var(--teal-mid);border-radius:20px;
            background:none;color:var(--teal-mid);font-size:11px;cursor:pointer;
            font-family:var(--font);transition:all .2s;
          " title="This helped me">👍 Helped</button>
          <button onclick="rateIntervention('${iv.id}','${iv.title.replace(/'/g,"\\'")}',false,this)" style="
            padding:3px 10px;border:1px solid var(--border);border-radius:20px;
            background:none;color:var(--gray-600);font-size:11px;cursor:pointer;
            font-family:var(--font);transition:all .2s;
          " title="Not helpful">👎</button>
        </div>
      </div>
    </div>
  `).join("");
}

// ══════════════════════════════════════════════════════════════
//  JOURNAL INTELLIGENCE
// ══════════════════════════════════════════════════════════════
async function loadJournalIntel() {
  const summaryEl   = document.getElementById("ji-summary");
  const triggersEl  = document.getElementById("ji-triggers");
  const positiveEl  = document.getElementById("ji-positive");
  const countEl     = document.getElementById("ji-count");

  if (summaryEl) summaryEl.textContent = "Analysing your journal entries...";

  try {
    const r = await fetch("/journal/intelligence", { credentials: "include" });
    if (!r.ok) return;
    const d = await r.json();

    if (summaryEl) summaryEl.textContent = d.summary || "Keep journaling to unlock AI insights.";

    if (triggersEl) {
      if (d.triggers && d.triggers.length) {
        triggersEl.innerHTML = d.triggers.map(t =>
          `<span style="display:inline-block;padding:3px 10px;border-radius:20px;background:#FAECE7;color:#993C1D;font-size:11px;font-weight:600;margin:2px">${t}</span>`
        ).join("");
      } else {
        triggersEl.textContent = "No recurring triggers detected yet.";
      }
    }

    if (positiveEl) {
      if (d.positive_moments && d.positive_moments.length) {
        positiveEl.innerHTML = d.positive_moments.map(p =>
          `<div style="font-size:12px;color:var(--teal-dark);margin-bottom:4px">✅ ${p}</div>`
        ).join("");
      } else {
        positiveEl.textContent = "Write more journal entries to identify positive moments.";
      }
    }

    if (countEl) countEl.textContent = `Based on ${d.entry_count || 0} journal entries`;

  } catch (e) {
    if (summaryEl) summaryEl.textContent = "Could not load journal analysis.";
    console.error(e);
  }

  // Also load behavioral analysis
  loadBehavioralAnalysis();
}

// ══════════════════════════════════════════════════════════════
//  BEHAVIORAL ANALYSIS
// ══════════════════════════════════════════════════════════════
async function loadBehavioralAnalysis() {
  const panel = document.getElementById("behavioral-panel");
  if (!panel) return;

  try {
    const r = await fetch("/ml/behavioral", { credentials: "include" });
    if (!r.ok) return;
    const d = await r.json();

    const score  = d.exhaustion_score || 0;
    const level  = d.level || "low";
    const signals = d.signals || [];
    const summary = d.summary || "";

    const levelColors = {
      high:     { bg: "#FAECE7", color: "#993C1D", bar: "#D4537E" },
      moderate: { bg: "#FAEEDA", color: "#854F0B", bar: "#BA7517" },
      low:      { bg: "#EAF3DE", color: "#3B6D11", bar: "#1D9E75" },
    };
    const lc = levelColors[level] || levelColors.low;

    panel.innerHTML = `
      <!-- Exhaustion score -->
      <div style="background:${lc.bg};border-radius:var(--radius-md);padding:16px;margin-bottom:14px;border-left:4px solid ${lc.bar}">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
          <div style="font-size:13px;font-weight:700;color:${lc.color}">Emotional Exhaustion Indicator</div>
          <div style="font-size:24px;font-weight:800;color:${lc.color}">${score}%</div>
        </div>
        <div style="height:6px;background:rgba(0,0,0,0.1);border-radius:3px;overflow:hidden;margin-bottom:10px">
          <div style="height:100%;width:${score}%;background:${lc.bar};border-radius:3px;transition:width 1s ease"></div>
        </div>
        <div style="font-size:12px;color:${lc.color};line-height:1.5">${summary}</div>
      </div>

      <!-- Detected signals -->
      ${signals.length ? `
        <div style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em;margin-bottom:10px">Detected Behavioral Signals</div>
        ${signals.map(s => `
          <div style="display:flex;align-items:flex-start;gap:10px;padding:10px 12px;background:var(--gray-100);border-radius:var(--radius-sm);margin-bottom:6px;font-size:12px;color:var(--gray-900)">
            <span style="color:var(--lavender);flex-shrink:0">◆</span>
            <span>${s}</span>
          </div>
        `).join("")}
      ` : `
        <div style="text-align:center;color:var(--gray-600);padding:20px;font-size:13px">
          No significant behavioral signals detected. Keep using the app to build your profile.
        </div>
      `}

      <div style="font-size:11px;color:var(--gray-600);margin-top:12px;padding:10px;background:var(--gray-100);border-radius:var(--radius-sm);line-height:1.5">
        ℹ️ Behavioral analysis is based on your usage patterns and message content. It is indicative only and not a clinical assessment.
      </div>
    `;
  } catch (e) {
    panel.innerHTML = `<div class="empty-msg">Could not load behavioral analysis.</div>`;
    console.error(e);
  }
}

// ── Intervention feedback (adaptive learning) ─────────────────
async function rateIntervention(id, title, helpful, btn) {
  try {
    await fetch("/interventions/feedback", {
      method: "POST", credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ intervention_id: id, title, helpful }),
    });
    // Visual feedback
    const card = btn.closest(".intervention-card");
    if (card) {
      const fb = document.createElement("div");
      fb.style.cssText = "font-size:11px;color:var(--teal-mid);margin-top:4px;font-weight:600";
      fb.textContent = helpful ? "✅ Noted — we'll recommend this more often." : "📝 Noted — we'll adjust your recommendations.";
      card.appendChild(fb);
      btn.parentElement.style.display = "none";
    }
  } catch (_) {}
}
