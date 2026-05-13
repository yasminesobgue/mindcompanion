// ══════════════════════════════════════════════════════════════
//  MindCompanion++ — Daily Check-in + Enhanced SOS
// ══════════════════════════════════════════════════════════════

// ── Daily Check-in Modal ──────────────────────────────────────
const MOOD_EMOJIS = ["😢","😟","😐","🙂","😊","😄"];

function buildCheckinModal() {
  const el = document.createElement("div");
  el.id = "checkin-modal-overlay";
  el.style.cssText = `
    display:none;position:fixed;inset:0;
    background:rgba(15,10,30,0.7);backdrop-filter:blur(8px);
    z-index:11000;align-items:center;justify-content:center;padding:20px;
  `;
  el.innerHTML = `
    <div id="checkin-modal" style="
      background:var(--bg-surface);border-radius:24px;
      padding:32px 28px;width:100%;max-width:420px;
      box-shadow:0 20px 60px rgba(124,77,204,0.25);
      border:1px solid var(--border);animation:scaleIn .3s ease;
    ">
      <div style="text-align:center;margin-bottom:20px">
        <div style="font-size:32px;margin-bottom:8px">🌅</div>
        <h2 style="font-size:20px;font-weight:800;color:var(--gray-900);margin:0 0 4px">Daily Check-in</h2>
        <p style="font-size:13px;color:var(--gray-600);margin:0">How are you feeling today? This helps your AI companion understand you better.</p>
      </div>

      <!-- Mood emoji selector -->
      <div style="margin-bottom:20px">
        <div style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em;margin-bottom:10px">Overall Mood</div>
        <div id="ci-emoji-row" style="display:flex;justify-content:space-between;gap:6px">
          ${MOOD_EMOJIS.map((e,i) => `
            <button class="ci-emoji-btn" data-emoji="${e}" data-idx="${i}" onclick="selectMoodEmoji(this)" style="
              flex:1;padding:10px 4px;border:2px solid var(--border);border-radius:12px;
              background:var(--gray-100);font-size:22px;cursor:pointer;
              transition:all .2s;
            ">${e}</button>
          `).join("")}
        </div>
      </div>

      <!-- Energy slider -->
      <div style="margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;margin-bottom:6px">
          <span style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em">⚡ Energy Level</span>
          <span id="ci-energy-val" style="font-size:12px;font-weight:700;color:var(--lavender)">50%</span>
        </div>
        <input type="range" id="ci-energy" min="0" max="100" value="50"
          oninput="document.getElementById('ci-energy-val').textContent=this.value+'%'"
          style="width:100%;accent-color:var(--lavender);cursor:pointer"/>
      </div>

      <!-- Stress slider -->
      <div style="margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;margin-bottom:6px">
          <span style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em">😰 Stress Level</span>
          <span id="ci-stress-val" style="font-size:12px;font-weight:700;color:#D4537E">30%</span>
        </div>
        <input type="range" id="ci-stress" min="0" max="100" value="30"
          oninput="document.getElementById('ci-stress-val').textContent=this.value+'%'"
          style="width:100%;accent-color:#D4537E;cursor:pointer"/>
      </div>

      <!-- Sleep quality slider -->
      <div style="margin-bottom:20px">
        <div style="display:flex;justify-content:space-between;margin-bottom:6px">
          <span style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em">😴 Sleep Quality</span>
          <span id="ci-sleep-val" style="font-size:12px;font-weight:700;color:var(--teal-mid)">60%</span>
        </div>
        <input type="range" id="ci-sleep" min="0" max="100" value="60"
          oninput="document.getElementById('ci-sleep-val').textContent=this.value+'%'"
          style="width:100%;accent-color:var(--teal-mid);cursor:pointer"/>
      </div>

      <!-- Optional note -->
      <div style="margin-bottom:20px">
        <div style="font-size:11px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px">📝 Anything on your mind? (optional)</div>
        <textarea id="ci-note" placeholder="A few words about your day..." style="
          width:100%;padding:10px 12px;border:1px solid var(--gray-200);
          border-radius:10px;font-size:13px;font-family:var(--font);
          background:var(--bg-input);color:var(--gray-900);outline:none;
          resize:none;min-height:60px;box-sizing:border-box;
        "></textarea>
      </div>

      <div style="display:flex;gap:10px">
        <button onclick="submitCheckin()" style="
          flex:1;padding:13px;background:linear-gradient(135deg,var(--lavender),var(--lavender-mid));
          color:white;border:none;border-radius:12px;font-size:15px;font-weight:700;
          cursor:pointer;font-family:var(--font);
          box-shadow:0 4px 12px rgba(124,77,204,0.3);
        ">Save Check-in ✓</button>
        <button onclick="closeCheckin()" style="
          padding:13px 18px;background:var(--gray-100);color:var(--gray-600);
          border:1px solid var(--border);border-radius:12px;font-size:14px;
          cursor:pointer;font-family:var(--font);
        ">Skip</button>
      </div>
      <div id="ci-success" style="display:none;text-align:center;margin-top:12px;font-size:13px;color:var(--teal-mid);font-weight:600">
        ✅ Check-in saved! Your AI companion has been updated.
      </div>
    </div>
  `;
  document.body.appendChild(el);
}

let selectedMoodEmoji = "😐";

function selectMoodEmoji(btn) {
  document.querySelectorAll(".ci-emoji-btn").forEach(b => {
    b.style.borderColor = "var(--border)";
    b.style.background  = "var(--gray-100)";
    b.style.transform   = "scale(1)";
  });
  btn.style.borderColor = "var(--lavender)";
  btn.style.background  = "var(--lavender-pale)";
  btn.style.transform   = "scale(1.1)";
  selectedMoodEmoji = btn.dataset.emoji;
}

async function submitCheckin() {
  const energy = parseInt(document.getElementById("ci-energy").value);
  const stress = parseInt(document.getElementById("ci-stress").value);
  const sleep  = parseInt(document.getElementById("ci-sleep").value);
  const note   = document.getElementById("ci-note").value.trim();

  try {
    await fetch("/checkin", {
      method: "POST", credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ energy, stress, sleep, mood_emoji: selectedMoodEmoji, note }),
    });
    document.getElementById("ci-success").style.display = "block";
    setTimeout(closeCheckin, 2000);
    // Update mood bars immediately
    if (typeof updateMoodBars === "function") {
      updateMoodBars(stress, 100 - stress, Math.max(0, 50 - energy));
    }
  } catch (_) {}
}

function openCheckin() {
  const overlay = document.getElementById("checkin-modal-overlay");
  if (overlay) overlay.style.display = "flex";
}

function closeCheckin() {
  const overlay = document.getElementById("checkin-modal-overlay");
  if (overlay) overlay.style.display = "none";
}

// Auto-show check-in once per day
async function maybeShowCheckin() {
  try {
    const r = await fetch("/checkin/today", { credentials: "include" });
    if (!r.ok) return;
    const d = await r.json();
    if (!d.checkin) {
      // No check-in today — show after 3 seconds
      setTimeout(openCheckin, 3000);
    }
  } catch (_) {}
}

// ── Enhanced SOS Panel ────────────────────────────────────────
function buildSOSPanel() {
  const el = document.createElement("div");
  el.id = "sos-overlay";
  el.style.cssText = `
    display:none;position:fixed;inset:0;
    background:rgba(15,10,30,0.8);backdrop-filter:blur(10px);
    z-index:12000;align-items:center;justify-content:center;padding:20px;
  `;
  el.innerHTML = `
    <div style="
      background:var(--bg-surface);border-radius:24px;
      padding:28px;width:100%;max-width:480px;
      box-shadow:0 20px 60px rgba(229,57,53,0.3);
      border:2px solid #D4537E;animation:scaleIn .3s ease;
      max-height:90vh;overflow-y:auto;
    ">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:20px">
        <div>
          <h2 style="font-size:20px;font-weight:800;color:#D4537E;margin:0 0 4px">🆘 Crisis Support</h2>
          <p style="font-size:12px;color:var(--gray-600);margin:0">You are not alone. Help is available.</p>
        </div>
        <button onclick="closeSOS()" style="background:none;border:none;font-size:22px;cursor:pointer;color:var(--gray-600)">✕</button>
      </div>

      <!-- SOS Tabs -->
      <div style="display:flex;gap:6px;margin-bottom:20px;background:var(--gray-100);border-radius:12px;padding:4px">
        <button class="sos-tab active" onclick="showSOSTab('breathe',this)" style="flex:1;padding:8px;border:none;border-radius:10px;background:var(--lavender);color:white;font-size:12px;font-weight:700;cursor:pointer;font-family:var(--font)">🫁 Breathe</button>
        <button class="sos-tab" onclick="showSOSTab('ground',this)" style="flex:1;padding:8px;border:none;border-radius:10px;background:transparent;color:var(--gray-600);font-size:12px;font-weight:700;cursor:pointer;font-family:var(--font)">🌿 Ground</button>
        <button class="sos-tab" onclick="showSOSTab('lines',this)" style="flex:1;padding:8px;border:none;border-radius:10px;background:transparent;color:var(--gray-600);font-size:12px;font-weight:700;cursor:pointer;font-family:var(--font)">📞 Helplines</button>
      </div>

      <!-- Breathing Exercise -->
      <div id="sos-breathe">
        <div style="text-align:center;padding:10px 0">
          <div id="breath-circle" style="
            width:120px;height:120px;border-radius:50%;
            background:linear-gradient(135deg,var(--lavender),var(--lavender-mid));
            margin:0 auto 16px;display:flex;align-items:center;justify-content:center;
            font-size:14px;font-weight:700;color:white;
            box-shadow:0 0 0 0 rgba(124,77,204,0.4);
            animation:breathe-idle 4s ease-in-out infinite;
          ">Breathe</div>
          <div id="breath-instruction" style="font-size:18px;font-weight:700;color:var(--lavender);margin-bottom:8px">Press Start</div>
          <div id="breath-counter" style="font-size:13px;color:var(--gray-600);margin-bottom:20px">4-7-8 Breathing Technique</div>
          <button id="breath-btn" onclick="startBreathing()" style="
            padding:12px 28px;background:linear-gradient(135deg,var(--lavender),var(--lavender-mid));
            color:white;border:none;border-radius:12px;font-size:14px;font-weight:700;
            cursor:pointer;font-family:var(--font);
          ">▶ Start</button>
          <p style="font-size:12px;color:var(--gray-600);margin-top:14px;line-height:1.6">
            Inhale for 4 seconds → Hold for 7 seconds → Exhale for 8 seconds.<br>
            Repeat 4 cycles. This activates your parasympathetic nervous system.
          </p>
        </div>
      </div>

      <!-- Grounding Exercise -->
      <div id="sos-ground" style="display:none">
        <h3 style="font-size:15px;font-weight:700;color:var(--gray-900);margin:0 0 12px">5-4-3-2-1 Grounding</h3>
        <p style="font-size:13px;color:var(--gray-600);margin-bottom:16px;line-height:1.6">
          This technique anchors you to the present moment. Take your time with each step.
        </p>
        <div id="grounding-steps">
          ${[
            ["👁️","5 things you can SEE","Look around and name 5 things you can see right now."],
            ["👂","4 things you can HEAR","Listen carefully. Name 4 sounds you can hear."],
            ["✋","3 things you can TOUCH","Notice 3 textures or sensations you can feel."],
            ["👃","2 things you can SMELL","Name 2 scents you can detect, or imagine calming ones."],
            ["👅","1 thing you can TASTE","Notice any taste in your mouth, or take a sip of water."],
          ].map(([icon, title, desc], i) => `
            <div class="ground-step" data-step="${i}" onclick="completeGroundStep(${i})" style="
              display:flex;gap:12px;padding:12px 14px;border-radius:12px;
              border:1px solid var(--border);background:var(--gray-100);
              margin-bottom:8px;cursor:pointer;transition:all .2s;
            ">
              <span style="font-size:20px;flex-shrink:0">${icon}</span>
              <div>
                <div style="font-size:13px;font-weight:700;color:var(--gray-900)">${title}</div>
                <div style="font-size:11px;color:var(--gray-600);margin-top:2px">${desc}</div>
              </div>
            </div>
          `).join("")}
        </div>
        <div id="grounding-complete" style="display:none;text-align:center;padding:16px;background:var(--teal-light);border-radius:12px;color:var(--teal-dark);font-weight:700;font-size:14px">
          ✅ Well done. You are grounded in the present moment.
        </div>
      </div>

      <!-- Helplines -->
      <div id="sos-lines" style="display:none">
        <p style="font-size:13px;color:var(--gray-600);margin-bottom:14px;line-height:1.6">
          If you are in immediate danger, please call emergency services (911, 112, 999).
        </p>
        ${[
          ["🇺🇸 USA","988 Suicide & Crisis Lifeline","988","tel:988"],
          ["🇬🇧 UK","Samaritans","116 123","tel:116123"],
          ["🇫🇷 France","3114 — Prévention suicide","3114","tel:3114"],
          ["🇮🇳 India","iCall","9152987821","tel:9152987821"],
          ["🌍 International","IASP Crisis Centres","Directory","https://www.iasp.info/resources/Crisis_Centres/"],
        ].map(([country, name, number, href]) => `
          <a href="${href}" style="
            display:flex;align-items:center;justify-content:space-between;
            padding:12px 14px;border-radius:12px;border:1px solid #ffcdd2;
            background:#fff8f8;margin-bottom:8px;text-decoration:none;
            transition:background .2s;
          ">
            <div>
              <div style="font-size:12px;font-weight:700;color:#b71c1c">${country}</div>
              <div style="font-size:13px;color:#333;margin-top:2px">${name}</div>
            </div>
            <span style="font-size:16px;font-weight:800;color:#b71c1c">${number}</span>
          </a>
        `).join("")}
      </div>
    </div>
  `;
  document.body.appendChild(el);

  // Add breathing animation CSS
  const style = document.createElement("style");
  style.textContent = `
    @keyframes breathe-idle {
      0%,100% { transform:scale(1); box-shadow:0 0 0 0 rgba(124,77,204,0.4); }
      50%      { transform:scale(1.05); box-shadow:0 0 0 10px rgba(124,77,204,0); }
    }
    @keyframes breathe-in {
      from { transform:scale(1); box-shadow:0 0 0 0 rgba(124,77,204,0.5); }
      to   { transform:scale(1.4); box-shadow:0 0 0 20px rgba(124,77,204,0); }
    }
    @keyframes breathe-hold {
      from,to { transform:scale(1.4); }
    }
    @keyframes breathe-out {
      from { transform:scale(1.4); }
      to   { transform:scale(1); }
    }
    .sos-tab.active { background:var(--lavender)!important; color:white!important; }
    .ground-step.done { background:var(--teal-light)!important; border-color:var(--teal-mid)!important; }
  `;
  document.head.appendChild(style);
}

function showSOSTab(tab, btn) {
  ["breathe","ground","lines"].forEach(t => {
    document.getElementById(`sos-${t}`).style.display = "none";
  });
  document.getElementById(`sos-${tab}`).style.display = "block";
  document.querySelectorAll(".sos-tab").forEach(b => {
    b.classList.remove("active");
    b.style.background = "transparent";
    b.style.color = "var(--gray-600)";
  });
  btn.classList.add("active");
  btn.style.background = "var(--lavender)";
  btn.style.color = "white";
}

// Breathing exercise
let breathInterval = null;
function startBreathing() {
  const circle = document.getElementById("breath-circle");
  const instr  = document.getElementById("breath-instruction");
  const counter = document.getElementById("breath-counter");
  const btn    = document.getElementById("breath-btn");

  if (breathInterval) {
    clearInterval(breathInterval);
    breathInterval = null;
    btn.textContent = "▶ Start";
    circle.style.animation = "breathe-idle 4s ease-in-out infinite";
    instr.textContent = "Press Start";
    counter.textContent = "4-7-8 Breathing Technique";
    return;
  }

  btn.textContent = "⏹ Stop";
  let cycle = 0;
  const maxCycles = 4;

  function runCycle() {
    if (cycle >= maxCycles) {
      clearInterval(breathInterval);
      breathInterval = null;
      btn.textContent = "▶ Start";
      circle.style.animation = "breathe-idle 4s ease-in-out infinite";
      instr.textContent = "✅ Well done!";
      counter.textContent = "You completed 4 breathing cycles";
      return;
    }
    cycle++;
    counter.textContent = `Cycle ${cycle} of ${maxCycles}`;

    // Inhale 4s
    instr.textContent = "Inhale...";
    circle.style.animation = "breathe-in 4s ease-in-out forwards";
    setTimeout(() => {
      // Hold 7s
      instr.textContent = "Hold...";
      circle.style.animation = "breathe-hold 7s linear forwards";
      setTimeout(() => {
        // Exhale 8s
        instr.textContent = "Exhale...";
        circle.style.animation = "breathe-out 8s ease-in-out forwards";
        setTimeout(runCycle, 8000);
      }, 7000);
    }, 4000);
  }
  runCycle();
}

// Grounding exercise
let groundCompleted = 0;
function completeGroundStep(idx) {
  const step = document.querySelector(`.ground-step[data-step="${idx}"]`);
  if (step) step.classList.add("done");
  groundCompleted++;
  if (groundCompleted >= 5) {
    document.getElementById("grounding-complete").style.display = "block";
  }
}

function openSOS() {
  const overlay = document.getElementById("sos-overlay");
  if (overlay) overlay.style.display = "flex";
  groundCompleted = 0;
  document.querySelectorAll(".ground-step").forEach(s => s.classList.remove("done"));
  document.getElementById("grounding-complete").style.display = "none";
}

function closeSOS() {
  const overlay = document.getElementById("sos-overlay");
  if (overlay) overlay.style.display = "none";
  if (breathInterval) { clearInterval(breathInterval); breathInterval = null; }
}

// ── Rich emotion display in chat sidebar ──────────────────────
async function loadRichEmotions(text) {
  if (!text || text.length < 10) return;
  try {
    const r = await fetch("/ml/rich-emotions", {
      method: "POST", credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!r.ok) return;
    const d = await r.json();
    renderRichEmotions(d);
  } catch (_) {}
}

function renderRichEmotions(data) {
  const container = document.getElementById("rich-emotions-panel");
  if (!container) return;

  const emotions = data.emotions || {};
  const dominant = data.dominant || "calm";
  const conf     = Math.round((data.confidence || 0) * 100);

  const EMOTION_META = {
    calm:        { emoji: "😌", color: "#1D9E75", label: "Calm" },
    hopefulness: { emoji: "🌟", color: "#7C4DCC", label: "Hopefulness" },
    anxiety:     { emoji: "😟", color: "#BA7517", label: "Anxiety" },
    sadness:     { emoji: "😢", color: "#378ADD", label: "Sadness" },
    anger:       { emoji: "😠", color: "#D4537E", label: "Anger" },
    fatigue:     { emoji: "😴", color: "#6B6580", label: "Mental Fatigue" },
    loneliness:  { emoji: "🤝", color: "#185FA5", label: "Loneliness" },
  };

  // Sort by score descending, show top 5
  const sorted = Object.entries(emotions)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);

  container.innerHTML = `
    <div style="font-size:10px;font-weight:700;color:var(--gray-600);text-transform:uppercase;letter-spacing:.06em;margin-bottom:10px">
      Emotion Analysis · ${conf}% confidence
    </div>
    ${sorted.map(([emotion, score]) => {
      const meta = EMOTION_META[emotion] || { emoji: "😐", color: "var(--lavender)", label: emotion };
      return `
        <div style="margin-bottom:8px">
          <div style="display:flex;justify-content:space-between;margin-bottom:3px">
            <span style="font-size:11px;color:var(--gray-900)">${meta.emoji} ${meta.label}</span>
            <span style="font-size:11px;font-weight:700;color:${meta.color}">${score}%</span>
          </div>
          <div style="height:5px;background:var(--gray-200);border-radius:3px;overflow:hidden">
            <div style="height:100%;width:${score}%;background:${meta.color};border-radius:3px;transition:width .8s cubic-bezier(.4,0,.2,1)"></div>
          </div>
        </div>
      `;
    }).join("")}
  `;
  container.style.display = "block";
}

// ── Boot ──────────────────────────────────────────────────────
buildCheckinModal();
buildSOSPanel();

// Override the crisis FAB to open enhanced SOS
setTimeout(() => {
  const fab = document.getElementById("crisis-fab");
  if (fab) fab.onclick = openSOS;
}, 500);

// Show check-in after app loads
setTimeout(maybeShowCheckin, 2000);
