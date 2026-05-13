// ══════════════════════════════════════════════════════════════
//  MindCompanion++ — Onboarding Flow
//  Shows once per user (tracked via localStorage key per user ID)
// ══════════════════════════════════════════════════════════════

let obCurrentStep = 1;
let obSelectedReasons = new Set();
let obSelectedLang = "auto";

// ── Chip selection ────────────────────────────────────────────
document.querySelectorAll("#ob-reasons .ob-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    chip.classList.toggle("selected");
    const val = chip.dataset.val;
    if (obSelectedReasons.has(val)) obSelectedReasons.delete(val);
    else obSelectedReasons.add(val);
  });
});

document.querySelectorAll("#ob-langs .ob-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    document.querySelectorAll("#ob-langs .ob-chip").forEach(c => c.classList.remove("selected"));
    chip.classList.add("selected");
    obSelectedLang = chip.dataset.val;
  });
});

// ── Step navigation ───────────────────────────────────────────
function obNext(step) {
  // Validate step 2 — name is optional but trim it
  if (obCurrentStep === 2) {
    const nameEl = document.getElementById("ob-name");
    if (nameEl) nameEl.value = nameEl.value.trim();
  }

  // Build done message on step 5
  if (step === 5) {
    const name = document.getElementById("ob-name")?.value.trim();
    const msgEl = document.getElementById("ob-done-msg");
    if (msgEl) {
      msgEl.textContent = name
        ? `Welcome, ${name}! MindCompanion++ is ready to support you. Remember: this is a safe, confidential space.`
        : "MindCompanion++ is ready to support you. Remember: this is a safe, confidential space.";
    }
  }

  // Hide current, show next
  document.getElementById(`ob-step-${obCurrentStep}`)?.classList.remove("active");
  document.getElementById(`ob-dot-${obCurrentStep}`)?.classList.remove("active");

  obCurrentStep = step;

  document.getElementById(`ob-step-${obCurrentStep}`)?.classList.add("active");
  document.getElementById(`ob-dot-${obCurrentStep}`)?.classList.add("active");
}

// ── Finish ────────────────────────────────────────────────────
async function obFinish() {
  const name    = document.getElementById("ob-name")?.value.trim() || "";
  const reasons = [...obSelectedReasons];
  const lang    = obSelectedLang;

  // Save profile
  try {
    await fetch("/profile", {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        display_name:  name,
        bio:           reasons.length ? `Interests: ${reasons.join(", ")}` : "",
        language:      lang === "auto" ? "en" : lang,
        theme:         localStorage.getItem("mc-theme") || "light",
        notifications: true,
      }),
    });

    // Save stress triggers from reasons
    if (reasons.length) {
      await fetch("/profile/mental-triggers", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ triggers: reasons }),
      });
    }
  } catch (_) {}

  // Persist chat language
  if (lang !== "auto") {
    window.chatLanguage = lang;
    localStorage.setItem("mc-chat-lang", lang);
    const sel = document.getElementById("chat-lang-select");
    if (sel) sel.value = lang;
  }

  // Mark onboarding done for this user
  const userId = window._currentUserId || "default";
  localStorage.setItem(`mc-onboarded-${userId}`, "1");

  // Close overlay
  document.getElementById("onboarding-overlay").style.display = "none";

  // Send a personalised first message from the bot
  const displayName = name || "there";
  const reasonHint  = reasons.length
    ? ` I see you're here for: ${reasons.slice(0,3).join(", ")}.`
    : "";

  const firstMsg = `Hi ${displayName}! 👋 I'm MindCompanion++, your personal emotional support companion.${reasonHint} I'm here to listen, support, and help you build healthier emotional habits. How are you feeling right now?`;

  // Replace the default welcome message
  const messagesEl = document.getElementById("messages");
  if (messagesEl) {
    messagesEl.innerHTML = "";
    const wrap   = document.createElement("div");
    wrap.className = "msg bot";
    wrap.innerHTML = `<div class="bubble">${firstMsg}</div><div class="msg-meta">Now</div>`;
    messagesEl.appendChild(wrap);
  }

  // Update header username if name was provided
  if (name) {
    const el = document.getElementById("header-username");
    if (el) el.textContent = name;
  }
}

// ── Init: check if onboarding should show ────────────────────
async function initOnboarding() {
  try {
    const res  = await fetch("/me", { credentials: "include" });
    if (!res.ok) return;
    const data = await res.json();
    const uid  = data.user?.id;
    window._currentUserId = uid;

    // Already onboarded?
    if (localStorage.getItem(`mc-onboarded-${uid}`)) return;

    // Check if user has any existing profile data (returning user with cleared storage)
    const pr = await fetch("/profile", { credentials: "include" });
    if (pr.ok) {
      const pd = await pr.json();
      if (pd.profile?.display_name) {
        // Has a name already — mark as done and skip
        localStorage.setItem(`mc-onboarded-${uid}`, "1");
        return;
      }
    }

    // Show onboarding
    document.getElementById("onboarding-overlay").style.display = "flex";
  } catch (_) {}
}

// Run after a short delay so the main app loads first
setTimeout(initOnboarding, 400);
