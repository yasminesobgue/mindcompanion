function showTab(tab) {
  document.getElementById("form-login").style.display    = tab === "login"    ? "block" : "none";
  document.getElementById("form-register").style.display = tab === "register" ? "block" : "none";
  document.getElementById("tab-login").classList.toggle("active",    tab === "login");
  document.getElementById("tab-register").classList.toggle("active", tab === "register");
  hideAlert();
}

function showAlert(msg, type = "error") {
  const el = document.getElementById("auth-alert");
  el.textContent = msg;
  el.className = "auth-alert " + type;
  el.style.display = "block";
}

function hideAlert() {
  document.getElementById("auth-alert").style.display = "none";
}

async function doLogin() {
  const email    = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  if (!email || !password) { showAlert("Please fill in all fields."); return; }
  const btn = document.getElementById("login-btn");
  btn.disabled = true; btn.textContent = "Signing in...";
  try {
    const res  = await fetch("/login", {
      method: "POST", headers: { "Content-Type": "application/json" },
      credentials: "include", body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (!res.ok) { showAlert(data.error || "Incorrect email or password."); return; }
    showAlert("Welcome back, " + data.user.username + "! Redirecting...", "success");
    setTimeout(() => window.location.href = "/", 900);
  } catch (e) {
    showAlert("Network error. Make sure the server is running.");
  } finally {
    btn.disabled = false; btn.textContent = "Sign In";
  }
}

async function doRegister() {
  const username = document.getElementById("reg-username").value.trim();
  const email    = document.getElementById("reg-email").value.trim();
  const password = document.getElementById("reg-password").value;
  const confirm  = document.getElementById("reg-confirm").value;
  if (!username || !email || !password || !confirm) { showAlert("Please fill in all fields."); return; }
  if (password !== confirm) { showAlert("Passwords do not match."); return; }
  if (password.length < 6)  { showAlert("Password must be at least 6 characters."); return; }
  const btn = document.getElementById("register-btn");
  btn.disabled = true; btn.textContent = "Creating account...";
  try {
    const res  = await fetch("/register", {
      method: "POST", headers: { "Content-Type": "application/json" },
      credentials: "include", body: JSON.stringify({ username, email, password })
    });
    const data = await res.json();
    if (!res.ok) { showAlert(data.error || "Registration failed."); return; }
    showAlert("Account created! Please sign in.", "success");
    await fetch("/logout", { method: "POST", credentials: "include" });
    setTimeout(() => { showTab("login"); showAlert("Account created! Enter your credentials.", "success"); }, 1500);
  } catch (e) {
    showAlert("Network error. Make sure the server is running.");
  } finally {
    btn.disabled = false; btn.textContent = "Create Account";
  }
}

document.addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  const loginVisible = document.getElementById("form-login").style.display !== "none";
  if (loginVisible) doLogin(); else doRegister();
});
