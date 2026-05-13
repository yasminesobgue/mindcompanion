/**
 * MindCompanion — New Features Module
 * Handles: Journal, Crisis Resources, PDF Export, Reminders, User Profile
 *
 * Include this script AFTER your existing chat.js:
 *   <script src="/static/js/features.js"></script>
 *
 * This file is self-contained and uses only vanilla JS + fetch().
 * It injects its own UI elements and CSS into the page automatically.
 */

(function () {
  "use strict";

  /* ─────────────────────────────────────────────────────────────
     CSS Injection
  ───────────────────────────────────────────────────────────── */
  const STYLES = `
    /* ── Sidebar nav tabs ─────────────────────────────────── */
    #mc-feature-tabs {
      display: flex; gap: 6px; padding: 10px 14px;
      background: #f3eeff; border-bottom: 1px solid #d8c8ff;
      flex-wrap: wrap;
    }
    #mc-feature-tabs button {
      padding: 6px 14px; border: none; border-radius: 20px;
      background: #e4d6ff; color: #5a3d9a; cursor: pointer;
      font-size: 13px; font-weight: 600; transition: all .2s;
    }
    #mc-feature-tabs button:hover, #mc-feature-tabs button.active {
      background: #7c4dcc; color: #fff;
    }

    /* ── Generic panel ────────────────────────────────────── */
    .mc-panel {
      display: none; padding: 18px; overflow-y: auto;
      max-height: calc(100vh - 120px);
    }
    .mc-panel.visible { display: block; }
    .mc-panel h2 { margin: 0 0 14px; color: #5a3d9a; font-size: 17px; }

    /* ── Journal ──────────────────────────────────────────── */
    #journal-list { list-style: none; padding: 0; margin: 0 0 16px; }
    #journal-list li {
      background: #f9f5ff; border: 1px solid #e0d0ff;
      border-radius: 10px; padding: 10px 14px; margin-bottom: 8px;
      cursor: pointer; display: flex; justify-content: space-between;
      align-items: center; transition: background .2s;
    }
    #journal-list li:hover { background: #ede5ff; }
    #journal-list li .jmeta { font-size: 11px; color: #888; }
    #journal-list li .jactions { display: flex; gap: 6px; }
    #journal-list li .jactions button {
      border: none; background: transparent; cursor: pointer;
      font-size: 15px; padding: 2px 4px;
    }
    #journal-form { display: flex; flex-direction: column; gap: 10px; }
    #journal-form input, #journal-form textarea, #journal-form select {
      border: 1px solid #c9b8f0; border-radius: 8px; padding: 8px 10px;
      font-size: 14px; font-family: inherit;
    }
    #journal-form textarea { min-height: 120px; resize: vertical; }
    #journal-form .row { display: flex; gap: 8px; }
    #journal-form .row select { flex: 1; }

    /* ── Crisis modal ─────────────────────────────────────── */
    #mc-crisis-btn {
      position: fixed; bottom: 24px; right: 24px;
      background: #e53935; color: #fff; border: none;
      border-radius: 50px; padding: 12px 20px;
      font-size: 14px; font-weight: 700; cursor: pointer;
      box-shadow: 0 4px 16px rgba(229,57,53,.4);
      z-index: 9000; display: flex; align-items: center; gap: 8px;
      transition: transform .2s, box-shadow .2s;
    }
    #mc-crisis-btn:hover { transform: scale(1.05); box-shadow: 0 6px 24px rgba(229,57,53,.5); }
    #mc-crisis-overlay {
      display: none; position: fixed; inset: 0;
      background: rgba(0,0,0,.5); z-index: 9500;
      align-items: center; justify-content: center;
    }
    #mc-crisis-overlay.open { display: flex; }
    #mc-crisis-modal {
      background: #fff; border-radius: 16px; padding: 28px;
      max-width: 520px; width: 92%; max-height: 80vh;
      overflow-y: auto; box-shadow: 0 8px 40px rgba(0,0,0,.25);
      position: relative;
    }
    #mc-crisis-modal h2 {
      color: #c62828; margin: 0 0 6px; font-size: 20px;
    }
    #mc-crisis-modal p.sub {
      color: #555; font-size: 14px; margin: 0 0 18px;
    }
    .crisis-card {
      border: 1px solid #ffcdd2; border-radius: 10px;
      padding: 12px 14px; margin-bottom: 10px;
      background: #fff8f8;
    }
    .crisis-card strong { color: #b71c1c; }
    .crisis-card .country-badge {
      display: inline-block; background: #ffebee;
      color: #c62828; border-radius: 12px; font-size: 11px;
      padding: 2px 8px; margin-bottom: 6px; font-weight: 600;
    }
    .crisis-card a { color: #1565c0; text-decoration: none; font-size: 13px; }
    .crisis-card a:hover { text-decoration: underline; }
    .crisis-card .phone {
      font-size: 18px; font-weight: 700; color: #b71c1c;
      display: block; margin: 4px 0;
    }
    #mc-crisis-close {
      position: absolute; top: 14px; right: 16px;
      background: none; border: none; font-size: 22px;
      cursor: pointer; color: #888;
    }

    /* ── Reminders ────────────────────────────────────────── */
    #reminder-list { list-style: none; padding: 0; margin: 0 0 16px; }
    #reminder-list li {
      background: #f3fff6; border: 1px solid #c8f0d5;
      border-radius: 10px; padding: 10px 14px; margin-bottom: 8px;
      display: flex; justify-content: space-between; align-items: center;
    }
    #reminder-list li .rmeta { font-size: 12px; color: #555; margin-top: 2px; }
    #reminder-list li .ractions { display: flex; gap: 6px; }
    #reminder-list li .ractions button {
      border: none; background: transparent; cursor: pointer; font-size: 15px;
    }
    #reminder-form { display: flex; flex-direction: column; gap: 10px; }
    #reminder-form input, #reminder-form select {
      border: 1px solid #a5d6a7; border-radius: 8px; padding: 8px 10px;
      font-size: 14px; font-family: inherit;
    }
    .day-picker { display: flex; gap: 6px; flex-wrap: wrap; }
    .day-pill {
      padding: 4px 12px; border-radius: 20px; font-size: 13px;
      border: 1px solid #a5d6a7; cursor: pointer; user-select: none;
      background: #fff; color: #388e3c; transition: all .15s;
    }
    .day-pill.selected { background: #388e3c; color: #fff; }
    .notif-note {
      font-size: 12px; color: #777; background: #fffde7;
      border: 1px solid #fff176; border-radius: 8px; padding: 8px 12px;
    }

    /* ── Profile ──────────────────────────────────────────── */
    #profile-form { display: flex; flex-direction: column; gap: 12px; }
    #profile-form label { font-size: 13px; color: #555; margin-bottom: 2px; }
    #profile-form input, #profile-form textarea, #profile-form select {
      border: 1px solid #c9b8f0; border-radius: 8px; padding: 8px 10px;
      font-size: 14px; font-family: inherit; width: 100%; box-sizing: border-box;
    }
    #profile-form textarea { min-height: 70px; resize: vertical; }
    .profile-section {
      background: #f9f5ff; border-radius: 12px; padding: 16px; margin-bottom: 16px;
    }
    .profile-section h3 { margin: 0 0 12px; color: #5a3d9a; font-size: 15px; }
    .profile-meta { font-size: 13px; color: #777; margin-bottom: 14px; }
    .toggle-row {
      display: flex; align-items: center; justify-content: space-between;
      padding: 8px 0;
    }
    .toggle-row label { font-size: 14px; color: #333; }
    .toggle {
      width: 44px; height: 24px; background: #ccc; border-radius: 12px;
      position: relative; cursor: pointer; transition: background .2s;
    }
    .toggle.on { background: #7c4dcc; }
    .toggle::after {
      content: ''; position: absolute; top: 3px; left: 3px;
      width: 18px; height: 18px; background: #fff; border-radius: 50%;
      transition: left .2s;
    }
    .toggle.on::after { left: 23px; }

    /* ── Shared buttons ───────────────────────────────────── */
    .mc-btn {
      padding: 9px 18px; border: none; border-radius: 8px;
      font-size: 14px; font-weight: 600; cursor: pointer; transition: all .2s;
    }
    .mc-btn-primary { background: #7c4dcc; color: #fff; }
    .mc-btn-primary:hover { background: #6a3ab5; }
    .mc-btn-danger { background: #e53935; color: #fff; }
    .mc-btn-danger:hover { background: #c62828; }
    .mc-btn-ghost {
      background: transparent; color: #7c4dcc;
      border: 1px solid #c9b8f0;
    }
    .mc-btn-ghost:hover { background: #f3eeff; }
    .mc-btn-row { display: flex; gap: 8px; margin-top: 4px; }
    .mc-success {
      background: #e8f5e9; color: #2e7d32; border-radius: 8px;
      padding: 8px 12px; font-size: 13px; margin-top: 8px; display: none;
    }
    .mc-error {
      background: #ffebee; color: #c62828; border-radius: 8px;
      padding: 8px 12px; font-size: 13px; margin-top: 8px; display: none;
    }
    .empty-state { text-align: center; color: #aaa; padding: 30px 10px; font-size: 14px; }
  `;

  const styleEl = document.createElement("style");
  styleEl.textContent = STYLES;
  document.head.appendChild(styleEl);

  /* ─────────────────────────────────────────────────────────────
     HTML Injection — Feature Tabs + Panels
  ───────────────────────────────────────────────────────────── */
  function buildFeatureTabs() {
    const container = document.createElement("div");
    container.innerHTML = `
      <!-- Tab bar -->
      <div id="mc-feature-tabs">
        <button class="tab-btn" data-tab="journal">📓 Journal</button>
        <button class="tab-btn" data-tab="reminders">⏰ Reminders</button>
        <button class="tab-btn" data-tab="profile">👤 Profile</button>
      </div>

      <!-- Journal Panel -->
      <div class="mc-panel" id="panel-journal">
        <h2>📓 Daily Journal</h2>
        <ul id="journal-list"><li class="empty-state">No entries yet.</li></ul>
        <details id="journal-editor" style="background:#f9f5ff;border-radius:12px;padding:14px;border:1px solid #e0d0ff;">
          <summary style="cursor:pointer;font-weight:700;color:#5a3d9a;font-size:14px;">✏️ New Entry</summary>
          <div id="journal-form" style="margin-top:12px;">
            <input id="j-title" type="text" placeholder="Title (optional)" />
            <div class="row">
              <select id="j-mood">
                <option value="neutral">😐 Neutral</option>
                <option value="happy">😊 Happy</option>
                <option value="calm">😌 Calm</option>
                <option value="sad">😢 Sad</option>
                <option value="anxious">😰 Anxious</option>
                <option value="stressed">😤 Stressed</option>
              </select>
            </div>
            <textarea id="j-content" placeholder="Write your thoughts..."></textarea>
            <div class="mc-btn-row">
              <button class="mc-btn mc-btn-primary" id="j-save-btn">Save Entry</button>
              <button class="mc-btn mc-btn-ghost" id="j-cancel-btn">Cancel</button>
            </div>
            <div class="mc-success" id="j-success">Entry saved!</div>
            <div class="mc-error" id="j-error"></div>
          </div>
        </details>
      </div>

      <!-- Reminders Panel -->
      <div class="mc-panel" id="panel-reminders">
        <h2>⏰ Reminders</h2>
        <div class="notif-note">
          ℹ️ Reminders are saved on the server. Browser notifications require you to grant permission below.
          <br><button class="mc-btn mc-btn-ghost" id="notif-perm-btn" style="margin-top:8px;font-size:12px;">Enable Browser Notifications</button>
        </div>
        <ul id="reminder-list" style="margin-top:14px;"><li class="empty-state">No reminders yet.</li></ul>
        <details style="background:#f3fff6;border-radius:12px;padding:14px;border:1px solid #c8f0d5;margin-top:4px;">
          <summary style="cursor:pointer;font-weight:700;color:#2e7d32;font-size:14px;">➕ New Reminder</summary>
          <div id="reminder-form" style="margin-top:12px;">
            <input id="r-label" type="text" placeholder="e.g. Morning breathing exercise" />
            <input id="r-time" type="time" />
            <div>
              <label style="font-size:13px;color:#555;">Repeat on:</label>
              <div class="day-picker" id="day-picker">
                ${["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].map(d =>
                  `<span class="day-pill" data-day="${d}">${d}</span>`
                ).join("")}
              </div>
            </div>
            <div class="mc-btn-row">
              <button class="mc-btn mc-btn-primary" id="r-save-btn">Save Reminder</button>
            </div>
            <div class="mc-success" id="r-success">Reminder saved!</div>
            <div class="mc-error" id="r-error"></div>
          </div>
        </details>
      </div>

      <!-- Profile Panel -->
      <div class="mc-panel" id="panel-profile">
        <h2>👤 Profile & Settings</h2>
        <div class="profile-section">
          <h3>Account</h3>
          <div class="profile-meta" id="profile-meta">Loading...</div>
          <div id="profile-form">
            <label>Display Name</label>
            <input id="p-display" type="text" placeholder="How should we call you?" />
            <label>Bio</label>
            <textarea id="p-bio" placeholder="A short bio..."></textarea>
            <label>Theme</label>
            <select id="p-theme">
              <option value="light">☀️ Light</option>
              <option value="dark">🌙 Dark</option>
              <option value="purple">💜 Purple</option>
            </select>
            <label>Language</label>
            <select id="p-lang">
              <option value="en">🇬🇧 English</option>
              <option value="fr">🇫🇷 Français</option>
            </select>
            <div class="toggle-row">
              <label>Browser Notifications</label>
              <div class="toggle" id="p-notif-toggle"></div>
            </div>
            <div class="mc-btn-row">
              <button class="mc-btn mc-btn-primary" id="p-save-btn">Save Profile</button>
            </div>
            <div class="mc-success" id="p-success">Profile saved!</div>
            <div class="mc-error" id="p-error"></div>
          </div>
        </div>

        <div class="profile-section">
          <h3>🔑 Change Password</h3>
          <input id="p-cur-pw" type="password" placeholder="Current password" style="margin-bottom:8px;width:100%;box-sizing:border-box;border:1px solid #c9b8f0;border-radius:8px;padding:8px 10px;font-size:14px;" />
          <input id="p-new-pw" type="password" placeholder="New password (min 6 chars)" style="margin-bottom:8px;width:100%;box-sizing:border-box;border:1px solid #c9b8f0;border-radius:8px;padding:8px 10px;font-size:14px;" />
          <input id="p-new-pw2" type="password" placeholder="Confirm new password" style="width:100%;box-sizing:border-box;border:1px solid #c9b8f0;border-radius:8px;padding:8px 10px;font-size:14px;" />
          <div class="mc-btn-row" style="margin-top:10px;">
            <button class="mc-btn mc-btn-primary" id="p-pw-btn">Change Password</button>
          </div>
          <div class="mc-success" id="p-pw-success">Password changed!</div>
          <div class="mc-error" id="p-pw-error"></div>
        </div>

        <!-- Export section -->
        <div class="profile-section" id="export-section">
          <h3>📥 Export Chat History</h3>
          <p style="font-size:13px;color:#555;margin:0 0 10px;">Download a past session as PDF.</p>
          <div style="display:flex;gap:8px;align-items:center;">
            <select id="export-session-select" style="flex:1;border:1px solid #c9b8f0;border-radius:8px;padding:8px 10px;font-size:14px;">
              <option value="">Select a session...</option>
            </select>
            <button class="mc-btn mc-btn-primary" id="export-btn">⬇️ Export</button>
          </div>
          <div class="mc-error" id="export-error"></div>
        </div>
      </div>

      <!-- Crisis Button (fixed) -->
      <button id="mc-crisis-btn">🆘 Crisis Help</button>

      <!-- Crisis Modal -->
      <div id="mc-crisis-overlay">
        <div id="mc-crisis-modal">
          <button id="mc-crisis-close">✕</button>
          <h2>🆘 Crisis Resources</h2>
          <p class="sub">If you're in immediate danger, call emergency services (911, 112, 15, etc.).<br>Below are crisis helplines by country.</p>
          <div id="crisis-cards">Loading...</div>
        </div>
      </div>
    `;
    document.body.appendChild(container);
  }

  buildFeatureTabs();

  /* ─────────────────────────────────────────────────────────────
     Attach tabs to an existing sidebar or create a sidebar
  ───────────────────────────────────────────────────────────── */
  function mountTabsInSidebar() {
    // Try to find an existing sidebar in common patterns
    const sidebar = document.querySelector(".sidebar, #sidebar, aside, .side-panel");
    const tabsEl  = document.getElementById("mc-feature-tabs");
    const panels  = ["panel-journal","panel-reminders","panel-profile"].map(id => document.getElementById(id));

    if (sidebar) {
      sidebar.appendChild(tabsEl);
      panels.forEach(p => sidebar.appendChild(p));
    } else {
      // Create a floating sidebar
      const floatSidebar = document.createElement("div");
      floatSidebar.id = "mc-float-sidebar";
      floatSidebar.style.cssText = `
        position: fixed; top: 0; right: 0; width: 340px; height: 100vh;
        background: #fff; border-left: 1px solid #e0d0ff;
        box-shadow: -4px 0 20px rgba(0,0,0,.08); z-index: 8000;
        display: flex; flex-direction: column; transform: translateX(100%);
        transition: transform .3s ease;
      `;

      // Toggle button
      const toggleBtn = document.createElement("button");
      toggleBtn.textContent = "☰ Tools";
      toggleBtn.style.cssText = `
        position: fixed; top: 16px; right: 16px; z-index: 8100;
        background: #7c4dcc; color: #fff; border: none; border-radius: 8px;
        padding: 8px 14px; font-size: 13px; font-weight: 700; cursor: pointer;
      `;
      toggleBtn.onclick = () => {
        const open = floatSidebar.style.transform === "translateX(0px)" ||
                     floatSidebar.style.transform === "translateX(0)";
        floatSidebar.style.transform = open ? "translateX(100%)" : "translateX(0)";
        toggleBtn.textContent = open ? "☰ Tools" : "✕ Close";
      };
      document.body.appendChild(toggleBtn);

      floatSidebar.appendChild(tabsEl);
      panels.forEach(p => floatSidebar.appendChild(p));
      document.body.appendChild(floatSidebar);
    }

    // Tab switching
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        panels.forEach(p => p.classList.remove("visible"));
        btn.classList.add("active");
        const panel = document.getElementById(`panel-${btn.dataset.tab}`);
        if (panel) panel.classList.add("visible");

        // Load data on first open
        if (btn.dataset.tab === "journal") loadJournal();
        if (btn.dataset.tab === "reminders") loadReminders();
        if (btn.dataset.tab === "profile") loadProfile();
      });
    });
  }

  mountTabsInSidebar();

  /* ─────────────────────────────────────────────────────────────
     API helpers
  ───────────────────────────────────────────────────────────── */
  async function api(method, path, body) {
    const opts = { method, credentials: "include", headers: {} };
    if (body) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    return res.json();
  }

  function flash(el, msg, type = "success") {
    el.textContent = msg;
    el.style.display = "block";
    el.className = type === "success" ? "mc-success" : "mc-error";
    setTimeout(() => { el.style.display = "none"; }, 3500);
  }

  /* ─────────────────────────────────────────────────────────────
     JOURNAL
  ───────────────────────────────────────────────────────────── */
  let editingEntryId = null;

  async function loadJournal() {
    const data = await api("GET", "/journal");
    const list = document.getElementById("journal-list");
    if (!data.entries || data.entries.length === 0) {
      list.innerHTML = `<li class="empty-state">No journal entries yet. Write your first one! 📝</li>`;
      return;
    }
    const moodEmoji = { happy:"😊", calm:"😌", sad:"😢", anxious:"😰", stressed:"😤", neutral:"😐" };
    list.innerHTML = data.entries.map(e => `
      <li data-id="${e.id}">
        <div>
          <strong>${e.title}</strong>
          <div class="jmeta">${moodEmoji[e.mood] || "😐"} ${e.mood} · ${e.created_at.slice(0,10)}</div>
          <div style="font-size:13px;color:#444;margin-top:4px;">${e.content.slice(0,80)}${e.content.length>80?"…":""}</div>
        </div>
        <div class="jactions">
          <button title="Edit" onclick="window._mcEditJournal(${e.id})">✏️</button>
          <button title="Delete" onclick="window._mcDeleteJournal(${e.id})">🗑️</button>
        </div>
      </li>
    `).join("");
  }

  window._mcEditJournal = async (id) => {
    const data = await api("GET", `/journal/${id}`);
    if (!data.entry) return;
    editingEntryId = id;
    document.getElementById("j-title").value   = data.entry.title;
    document.getElementById("j-content").value = data.entry.content;
    document.getElementById("j-mood").value    = data.entry.mood;
    document.getElementById("journal-editor").open = true;
    document.getElementById("j-save-btn").textContent = "Update Entry";
  };

  window._mcDeleteJournal = async (id) => {
    if (!confirm("Delete this journal entry?")) return;
    await api("DELETE", `/journal/${id}`);
    loadJournal();
  };

  document.getElementById("j-save-btn").addEventListener("click", async () => {
    const title   = document.getElementById("j-title").value.trim() || "My Note";
    const content = document.getElementById("j-content").value.trim();
    const mood    = document.getElementById("j-mood").value;
    const errEl   = document.getElementById("j-error");
    const okEl    = document.getElementById("j-success");
    if (!content) { flash(errEl, "Please write something!", "error"); return; }

    if (editingEntryId) {
      await api("PUT", `/journal/${editingEntryId}`, { title, content, mood });
      flash(okEl, "Entry updated!");
      editingEntryId = null;
      document.getElementById("j-save-btn").textContent = "Save Entry";
    } else {
      await api("POST", "/journal", { title, content, mood });
      flash(okEl, "Entry saved!");
    }
    document.getElementById("j-title").value   = "";
    document.getElementById("j-content").value = "";
    document.getElementById("j-mood").value    = "neutral";
    document.getElementById("journal-editor").open = false;
    loadJournal();
  });

  document.getElementById("j-cancel-btn").addEventListener("click", () => {
    editingEntryId = null;
    document.getElementById("j-title").value   = "";
    document.getElementById("j-content").value = "";
    document.getElementById("j-mood").value    = "neutral";
    document.getElementById("j-save-btn").textContent = "Save Entry";
    document.getElementById("journal-editor").open = false;
  });

  /* ─────────────────────────────────────────────────────────────
     CRISIS RESOURCES
  ───────────────────────────────────────────────────────────── */
  const crisisBtn     = document.getElementById("mc-crisis-btn");
  const crisisOverlay = document.getElementById("mc-crisis-overlay");
  const crisisClose   = document.getElementById("mc-crisis-close");

  crisisBtn.addEventListener("click", async () => {
    crisisOverlay.classList.add("open");
    const cardsEl = document.getElementById("crisis-cards");
    cardsEl.innerHTML = "Loading resources...";
    const data = await api("GET", "/crisis/resources");
    if (!data.resources) { cardsEl.innerHTML = "Could not load resources."; return; }
    cardsEl.innerHTML = data.resources.map(r => `
      <div class="crisis-card">
        <span class="country-badge">${r.country}</span><br>
        <strong>${r.name}</strong>
        ${r.phone ? `<span class="phone">📞 ${r.phone}</span>` : ""}
        <div style="margin-top:4px;">
          ${r.note ? `<span style="font-size:12px;color:#777;">${r.note}</span><br>` : ""}
          ${r.url ? `<a href="${r.url}" target="_blank" rel="noopener">🔗 ${r.url}</a>` : ""}
        </div>
      </div>
    `).join("");
  });

  crisisClose.addEventListener("click", () => crisisOverlay.classList.remove("open"));
  crisisOverlay.addEventListener("click", e => { if (e.target === crisisOverlay) crisisOverlay.classList.remove("open"); });

  /* ─────────────────────────────────────────────────────────────
     REMINDERS
  ───────────────────────────────────────────────────────────── */
  let selectedDays = new Set();

  document.querySelectorAll(".day-pill").forEach(pill => {
    pill.addEventListener("click", () => {
      const day = pill.dataset.day;
      if (selectedDays.has(day)) { selectedDays.delete(day); pill.classList.remove("selected"); }
      else { selectedDays.add(day); pill.classList.add("selected"); }
    });
  });

  document.getElementById("notif-perm-btn").addEventListener("click", () => {
    if ("Notification" in window) {
      Notification.requestPermission().then(p => {
        alert(p === "granted" ? "✅ Notifications enabled!" : "❌ Permission denied.");
      });
    } else {
      alert("Your browser does not support notifications.");
    }
  });

  async function loadReminders() {
    const data = await api("GET", "/reminders");
    const list = document.getElementById("reminder-list");
    if (!data.reminders || data.reminders.length === 0) {
      list.innerHTML = `<li class="empty-state">No reminders set yet.</li>`;
      scheduleReminders([]);
      return;
    }
    list.innerHTML = data.reminders.map(r => `
      <li data-id="${r.id}">
        <div>
          <strong>${r.label}</strong>
          <div class="rmeta">⏰ ${r.time} · ${r.days.length ? r.days.join(", ") : "Every day"} · ${r.enabled ? "✅ On" : "⏸ Off"}</div>
        </div>
        <div class="ractions">
          <button title="Toggle" onclick="window._mcToggleReminder(${r.id}, ${!r.enabled})">${r.enabled ? "⏸" : "▶️"}</button>
          <button title="Delete" onclick="window._mcDeleteReminder(${r.id})">🗑️</button>
        </div>
      </li>
    `).join("");
    scheduleReminders(data.reminders);
  }

  window._mcDeleteReminder = async (id) => {
    if (!confirm("Delete this reminder?")) return;
    await api("DELETE", `/reminders/${id}`);
    loadReminders();
  };

  window._mcToggleReminder = async (id, enabled) => {
    const data = await api("GET", "/reminders");
    const r = data.reminders.find(x => x.id === id);
    if (!r) return;
    await api("PUT", `/reminders/${id}`, { ...r, enabled });
    loadReminders();
  };

  document.getElementById("r-save-btn").addEventListener("click", async () => {
    const label = document.getElementById("r-label").value.trim();
    const time  = document.getElementById("r-time").value;
    const errEl = document.getElementById("r-error");
    const okEl  = document.getElementById("r-success");
    if (!label || !time) { flash(errEl, "Label and time are required.", "error"); return; }
    await api("POST", "/reminders", { label, time, days: [...selectedDays] });
    flash(okEl, "Reminder saved!");
    document.getElementById("r-label").value = "";
    document.getElementById("r-time").value  = "";
    selectedDays.clear();
    document.querySelectorAll(".day-pill").forEach(p => p.classList.remove("selected"));
    loadReminders();
  });

  // Browser-side reminder scheduler (fires notifications)
  function scheduleReminders(reminders) {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    if (window._mcReminderInterval) clearInterval(window._mcReminderInterval);
    const days = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"];
    window._mcReminderInterval = setInterval(() => {
      const now  = new Date();
      const hhmm = now.toTimeString().slice(0, 5);
      const day  = days[now.getDay()];
      reminders.forEach(r => {
        if (!r.enabled) return;
        if (r.time !== hhmm) return;
        if (r.days.length && !r.days.includes(day)) return;
        new Notification("MindCompanion Reminder 🌿", {
          body: r.label,
          icon: "/static/favicon.ico"
        });
      });
    }, 60000); // check every minute
  }

  /* ─────────────────────────────────────────────────────────────
     PROFILE & SETTINGS
  ───────────────────────────────────────────────────────────── */
  let notifEnabled = true;

  async function loadProfile() {
    const data = await api("GET", "/profile");
    const p = data.profile || {};

    document.getElementById("profile-meta").innerHTML =
      `👤 <strong>${data.username}</strong> · 📧 ${data.email} · 🗓 Joined ${(data.created_at||"").slice(0,10)}`;

    document.getElementById("p-display").value = p.display_name || "";
    document.getElementById("p-bio").value     = p.bio || "";
    document.getElementById("p-theme").value   = p.theme || "light";
    document.getElementById("p-lang").value    = p.language || "en";

    notifEnabled = !!p.notifications;
    const toggle = document.getElementById("p-notif-toggle");
    toggle.classList.toggle("on", notifEnabled);

    // Populate export session select
    const sessions = await api("GET", "/sessions/history");
    const sel = document.getElementById("export-session-select");
    sel.innerHTML = `<option value="">Select a session...</option>`;
    (sessions.sessions || []).forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.id;
      opt.textContent = `Session #${s.id} — ${s.started_at.slice(0,10)} (${s.avg_sentiment})`;
      sel.appendChild(opt);
    });
  }

  document.getElementById("p-notif-toggle").addEventListener("click", function () {
    notifEnabled = !notifEnabled;
    this.classList.toggle("on", notifEnabled);
  });

  document.getElementById("p-save-btn").addEventListener("click", async () => {
    const okEl = document.getElementById("p-success");
    const errEl = document.getElementById("p-error");
    const res = await api("PUT", "/profile", {
      display_name:  document.getElementById("p-display").value.trim(),
      bio:           document.getElementById("p-bio").value.trim(),
      theme:         document.getElementById("p-theme").value,
      language:      document.getElementById("p-lang").value,
      notifications: notifEnabled,
    });
    if (res.message) flash(okEl, "Profile saved!");
    else flash(errEl, res.error || "Error saving profile.", "error");
  });

  document.getElementById("p-pw-btn").addEventListener("click", async () => {
    const cur  = document.getElementById("p-cur-pw").value;
    const nw   = document.getElementById("p-new-pw").value;
    const nw2  = document.getElementById("p-new-pw2").value;
    const okEl = document.getElementById("p-pw-success");
    const errEl = document.getElementById("p-pw-error");
    if (nw !== nw2) { flash(errEl, "Passwords do not match.", "error"); return; }
    const res = await api("POST", "/profile/change-password", { current_password: cur, new_password: nw });
    if (res.message) {
      flash(okEl, res.message);
      ["p-cur-pw","p-new-pw","p-new-pw2"].forEach(id => document.getElementById(id).value = "");
    } else flash(errEl, res.error || "Error changing password.", "error");
  });

  // Export PDF
  document.getElementById("export-btn").addEventListener("click", () => {
    const sid = document.getElementById("export-session-select").value;
    const errEl = document.getElementById("export-error");
    if (!sid) { flash(errEl, "Please select a session.", "error"); return; }
    window.open(`/export/chat/${sid}`, "_blank");
  });

})();
