const API = "http://127.0.0.1:5000/api";

// ── HELPERS ──────────────────────────────────
function riskColor(pct) {
  if (pct < 25) return "#06d6a0";
  if (pct < 50) return "#ffd166";
  if (pct < 70) return "#ff8c42";
  return "#ff3d6b";
}

function showAlert(id, msg, type = "e") {
  const el = document.getElementById(id);
  el.textContent = msg;
  el.className = `alert alert-${type}`;
  el.style.display = "block";
  setTimeout(() => el.style.display = "none", 4500);
}

function animCount(el, target, dur = 1200) {
  let v = 0;
  const step = target / (dur / 16);
  const t = setInterval(() => {
    v = Math.min(v + step, target);
    el.textContent = Math.round(v);
    if (v >= target) clearInterval(t);
  }, 16);
}

function setTgl(id, val, el) {
  document.getElementById(id).value = val;
  el.closest(".tgl-row").querySelectorAll(".tgl").forEach(b => b.classList.remove("on"));
  el.classList.add("on");
}

// init toggles
document.querySelectorAll(".tgl-row").forEach(g => g.querySelectorAll(".tgl")[0].classList.add("on"));

// ── TAB SWITCHING ─────────────────────────────
function goTab(name, btn) {
  document.querySelectorAll(".tab-content").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("tab-" + name).classList.add("active");
  btn.classList.add("active");
  if (name === "profile") loadUsers();
  if (name === "history") loadHistoryUsers();
  if (name === "symptoms") loadSymUsers();
}

// ── BADGE STYLES ──────────────────────────────
function badgeStyle(level) {
  return {
    "Excellent": "background:rgba(6,214,160,0.15);color:#06d6a0;border:1px solid rgba(6,214,160,0.3)",
    "Good":      "background:rgba(0,245,212,0.12);color:#00f5d4;border:1px solid rgba(0,245,212,0.25)",
    "Moderate":  "background:rgba(255,209,102,0.15);color:#ffd166;border:1px solid rgba(255,209,102,0.3)",
    "High Risk": "background:rgba(255,140,66,0.15);color:#ff8c42;border:1px solid rgba(255,140,66,0.3)",
    "Critical":  "background:rgba(255,61,107,0.15);color:#ff3d6b;border:1px solid rgba(255,61,107,0.3)",
  }[level] || "";
}

const scoreMessages = {
  "Excellent": { t: "Outstanding Health Profile", s: "Your vitals and lifestyle are in excellent shape. Keep it up!" },
  "Good":      { t: "Good Overall Health", s: "A few areas to monitor, but you're on a healthy trajectory." },
  "Moderate":  { t: "Moderate Risks Detected", s: "Targeted lifestyle changes can significantly improve your outlook." },
  "High Risk": { t: "Elevated Health Risks", s: "Multiple risk factors need attention. A doctor consultation is advised." },
  "Critical":  { t: "Critical Risks Flagged", s: "Please seek immediate medical evaluation. Do not delay." },
};

// ── ANALYZE ───────────────────────────────────
async function runAnalysis() {
  const btn = document.getElementById("analyzeBtn");
  btn.classList.add("loading"); btn.textContent = "Analyzing..."; btn.disabled = true;

  const existingId = document.getElementById("existing_user").value;
  let userId = existingId ? parseInt(existingId) : null;

  const name = document.getElementById("name").value.trim();
  if (!userId && name) {
    try {
      const r = await fetch(`${API}/users`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, age: document.getElementById("age").value, gender: document.getElementById("gender").value })
      });
      const d = await r.json();
      userId = d.user_id;
    } catch(e) {}
  }

  const payload = {
    user_id: userId,
    age: document.getElementById("age").value,
    gender: document.getElementById("gender").value,
    bmi: document.getElementById("bmi").value,
    systolic_bp: document.getElementById("systolic_bp").value,
    diastolic_bp: document.getElementById("diastolic_bp").value,
    fasting_glucose: document.getElementById("fasting_glucose").value,
    cholesterol: document.getElementById("cholesterol").value,
    sleep_hours: document.getElementById("sleep_hours").value,
    activity_level: document.getElementById("activity_level").value,
    smoker: document.getElementById("smoker").value,
    family_history: document.getElementById("family_history").value,
  };

  const required = ["bmi","systolic_bp","diastolic_bp","fasting_glucose","cholesterol","sleep_hours"];
  if (required.some(k => !payload[k])) {
    showAlert("alert-analyze", "Please fill in all vital signs fields.");
    btn.classList.remove("loading"); btn.textContent = "⚡ RUN AI HEALTH ANALYSIS"; btn.disabled = false;
    return;
  }

  try {
    const res = await fetch(`${API}/analyze`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    displayResults(data);
    loadDropdowns();
  } catch(e) {
    showAlert("alert-analyze", "Cannot reach backend. Make sure Flask is running on port 5000.");
  }

  btn.classList.remove("loading"); btn.textContent = "⚡ RUN AI HEALTH ANALYSIS"; btn.disabled = false;
}

function displayResults(data) {
  const el = document.getElementById("results");
  el.style.display = "block";
  setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 100);

  const score = data.health_score;
  const circ = 414.69;
  const offset = circ - (score / 100) * circ;
  const arc = document.getElementById("score-arc");
  const ringColor = riskColor(100 - score);
  setTimeout(() => {
    arc.style.strokeDashoffset = offset;
    arc.style.stroke = ringColor;
    arc.style.filter = `drop-shadow(0 0 12px ${ringColor}88)`;
  }, 100);
  animCount(document.getElementById("s-num"), score);

  const level = data.risk_level;
  const badge = document.getElementById("s-badge");
  badge.textContent = level;
  badge.style.cssText = badgeStyle(level);
  const msg = scoreMessages[level] || scoreMessages["Moderate"];
  document.getElementById("s-title").textContent = msg.t;
  document.getElementById("s-sub").textContent = msg.s;

  // risk tiles
  const risks = [
    { name: "Heart Disease",  key: "heart_risk",        icon: "❤️" },
    { name: "Diabetes",       key: "diabetes_risk",      icon: "🩸" },
    { name: "Hypertension",   key: "hypertension_risk",  icon: "💉" },
    { name: "Obesity",        key: "obesity_risk",       icon: "⚖️" },
  ];
  const grid = document.getElementById("risk-grid");
  grid.innerHTML = "";
  risks.forEach(r => {
    const pct = data[r.key];
    const col = riskColor(pct);
    const tile = document.createElement("div");
    tile.className = "risk-tile";
    tile.style.borderColor = col + "40";
    tile.innerHTML = `
      <div style="position:absolute;top:0;left:0;right:0;height:2px;background:${col};box-shadow:0 0 10px ${col}66;"></div>
      <div class="rt-head">
        <div class="rt-name">${r.icon} ${r.name}</div>
        <div class="rt-pct" style="color:${col};text-shadow:0 0 16px ${col}88;">${pct}%</div>
      </div>
      <div class="rt-track"><div class="rt-fill" style="background:${col};box-shadow:0 0 8px ${col}66;" data-t="${pct}"></div></div>`;
    grid.appendChild(tile);
  });
  setTimeout(() => document.querySelectorAll(".rt-fill").forEach(f => f.style.width = f.dataset.t + "%"), 150);

  // explanations
  const ew = document.getElementById("explain-wrap");
  const el2 = document.getElementById("explain-list");
  el2.innerHTML = "";
  if (data.explanations?.length) {
    ew.style.display = "block";
    data.explanations.forEach(e => {
      const d = document.createElement("div"); d.className = "explain-item"; d.textContent = e;
      el2.appendChild(d);
    });
  } else { ew.style.display = "none"; }

  // recs
  const rl = document.getElementById("rec-list");
  rl.innerHTML = "";
  (data.recommendations || []).forEach((rec, i) => {
    const parts = rec.split(" "); const icon = parts[0]; const text = parts.slice(1).join(" ");
    const d = document.createElement("div"); d.className = "rec-item";
    d.style.animationDelay = `${i * 0.08}s`;
    d.innerHTML = `<div class="rec-ico">${icon}</div><div>${text}</div>`;
    rl.appendChild(d);
  });
}

// ── SYMPTOM ANALYSIS ──────────────────────────
async function runSymptomAnalysis() {
  const btn = document.getElementById("symBtn");
  const text = document.getElementById("sym-input").value.trim();

  if (!text) { showAlert("alert-symptoms", "Please describe your symptoms."); return; }
  if (text.length < 15) { showAlert("alert-symptoms", "Please provide more detail."); return; }

  btn.classList.add("loading"); btn.textContent = "Analyzing with ClinicalBERT..."; btn.disabled = true;

  const userId = document.getElementById("sym-user").value;
  try {
    const res = await fetch(`${API}/analyze-symptoms`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, user_id: userId || null })
    });
    const data = await res.json();
    displaySymResults(data);
  } catch(e) {
    showAlert("alert-symptoms", "Cannot reach backend. Make sure Flask is running on port 5000.");
  }

  btn.classList.remove("loading"); btn.textContent = "🧠 ANALYZE WITH CLINICALBERT"; btn.disabled = false;
}

function displaySymResults(data) {
  // If it's an error that has NO interpretation (shouldn't happen now), show message
  if (data.error && !data.interpretation) {
    showAlert("alert-symptoms", `⚠️ ${data.message || data.error}`);
    return;
  }

  const res = document.getElementById("sym-results");
  res.style.display = "block";
  setTimeout(() => res.scrollIntoView({ behavior: "smooth", block: "start" }), 100);

  const interp = data.interpretation || {};
  const level = interp.urgency_level || "none";
  const urgMsg = interp.urgency || "No significant signals detected.";
  const cats = interp.detected_categories || [];
  const total = interp.total_signals || 0;

  // urgency banner styles
  const US = {
    critical: { bg:"rgba(255,61,107,0.1)",  border:"rgba(255,61,107,0.3)",  color:"#ff3d6b", icon:"🚨", title:"CRITICAL — Seek Emergency Care Now" },
    moderate: { bg:"rgba(255,140,66,0.1)",  border:"rgba(255,140,66,0.3)",  color:"#ff8c42", icon:"⚠️", title:"MODERATE — See a Doctor Within 48 Hours" },
    low:      { bg:"rgba(255,209,102,0.08)",border:"rgba(255,209,102,0.25)",color:"#ffd166", icon:"🟡", title:"LOW-MODERATE — Monitor & Consult if Persisting" },
    minimal:  { bg:"rgba(6,214,160,0.08)",  border:"rgba(6,214,160,0.25)", color:"#06d6a0", icon:"✅", title:"MINIMAL — Rest and Monitor" },
    none:     { bg:"rgba(61,96,128,0.08)",  border:"rgba(61,96,128,0.25)", color:"#8eafc4", icon:"💬", title:"No High-Risk Signals Detected" },
  };
  const s = US[level] || US.none;
  const ub = document.getElementById("urgency-banner");
  ub.style.background = s.bg;
  ub.style.border = `1px solid ${s.border}`;
  ub.style.borderRadius = "14px";
  ub.innerHTML = `
    <div class="urg-icon">${s.icon}</div>
    <div>
      <div class="urg-title" style="color:${s.color};">${s.title}</div>
      <div class="urg-msg">${urgMsg}</div>
      ${total > 0 ? `<div class="urg-count" style="color:${s.color};">${total} symptom categor${total===1?"y":"ies"} flagged</div>` : ""}
    </div>`;

  // signal cards
  const sw = document.getElementById("signals-wrap");
  sw.innerHTML = "";
  if (cats.length === 0) {
    sw.innerHTML = `
      <div class="no-sig">
        <strong>No specific signals detected in your description</strong>
        Try being more specific. Examples:
        <div class="tip-chips">
          <span class="tip-chip">"sharp chest pain"</span>
          <span class="tip-chip">"frequent urination at night"</span>
          <span class="tip-chip">"severe dizziness"</span>
          <span class="tip-chip">"radiating arm pain"</span>
          <span class="tip-chip">"shortness of breath"</span>
          <span class="tip-chip">"extreme fatigue"</span>
        </div>
      </div>`;
  } else {
    cats.forEach((cat, i) => {
      const isHigh = cat.priority.includes("High");
      const isMod  = cat.priority.includes("Moderate");
      const col  = isHigh ? "#ff3d6b" : isMod ? "#ff8c42" : "#ffd166";
      const bg   = isHigh ? "rgba(255,61,107,0.06)" : isMod ? "rgba(255,140,66,0.06)" : "rgba(255,209,102,0.06)";
      const bdr  = isHigh ? "rgba(255,61,107,0.2)"  : isMod ? "rgba(255,140,66,0.2)"  : "rgba(255,209,102,0.2)";
      const priBg= isHigh ? "rgba(255,61,107,0.2)"  : isMod ? "rgba(255,140,66,0.2)"  : "rgba(255,209,102,0.2)";

      const card = document.createElement("div");
      card.className = "sig-card";
      card.style.cssText = `background:${bg};border:1px solid ${bdr};animation-delay:${i*0.08}s`;
      card.innerHTML = `
        <div style="position:absolute;top:0;left:0;right:0;height:2px;background:${col};box-shadow:0 0 10px ${col}66;"></div>
        <div class="sig-top">
          <div class="sig-cat">${cat.category}</div>
          <div class="sig-pri" style="background:${priBg};color:${col};">${cat.priority}</div>
        </div>
        <div class="sig-kw">
          🔍 Keywords matched:
          ${cat.matched.map(kw => `<span class="kw-chip">${kw}</span>`).join("")}
        </div>
        <div class="sig-adv">💡 ${cat.advice}</div>`;
      sw.appendChild(card);
    });
  }

  document.getElementById("disc-text").textContent =
    interp.disclaimer || "This is an AI interpretation aid only. Always consult a licensed physician.";
}

// ── USER MANAGEMENT ───────────────────────────
async function createProfile() {
  const name = document.getElementById("p-name").value.trim();
  if (!name) { showAlert("alert-profile", "Please enter a name."); return; }
  try {
    await fetch(`${API}/users`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, age: document.getElementById("p-age").value, gender: document.getElementById("p-gender").value })
    });
    document.getElementById("p-name").value = "";
    showAlert("alert-profile", `Profile "${name}" created!`, "s");
    loadUsers(); loadDropdowns();
  } catch(e) { showAlert("alert-profile", "Backend not reachable."); }
}

async function loadUsers() {
  try {
    const res = await fetch(`${API}/users`);
    const users = await res.json();
    const list = document.getElementById("user-list");
    if (!users.length) { list.innerHTML = '<p style="color:var(--muted);font-size:14px;">No profiles yet.</p>'; return; }
    list.innerHTML = users.map(u => `
      <div class="user-row" onclick="selectUser(${u.id},'${u.name}')">
        <div class="u-avatar">${u.name[0].toUpperCase()}</div>
        <div>
          <div class="u-name">${u.name}</div>
          <div class="u-meta">${u.gender||''} · Age ${u.age||'?'} · Since ${(u.created_at||'').slice(0,10)}</div>
        </div>
      </div>`).join("");
  } catch(e) {}
}

async function loadDropdowns() {
  try {
    const res = await fetch(`${API}/users`);
    const users = await res.json();
    const opts = '<option value="">— New Session —</option>' + users.map(u => `<option value="${u.id}">${u.name}</option>`).join("");
    document.getElementById("existing_user").innerHTML = opts;
  } catch(e) {}
}

async function loadSymUsers() {
  try {
    const res = await fetch(`${API}/users`);
    const users = await res.json();
    document.getElementById("sym-user").innerHTML =
      '<option value="">— Anonymous —</option>' + users.map(u => `<option value="${u.id}">${u.name}</option>`).join("");
  } catch(e) {}
}

async function loadHistoryUsers() {
  try {
    const res = await fetch(`${API}/users`);
    const users = await res.json();
    document.getElementById("hist-user").innerHTML =
      '<option value="">— Choose Profile —</option>' + users.map(u => `<option value="${u.id}">${u.name}</option>`).join("");
  } catch(e) {}
}

function selectUser(id, name) {
  document.querySelectorAll(".tab-content").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("tab-analyze").classList.add("active");
  document.querySelectorAll(".tab-btn")[0].classList.add("active");
  document.getElementById("existing_user").value = id;
  document.getElementById("name").value = name;
}

async function loadHistory() {
  const uid = document.getElementById("hist-user").value;
  if (!uid) return;
  try {
    const res = await fetch(`${API}/history/${uid}`);
    const records = await res.json();
    const card = document.getElementById("hist-card");
    card.style.display = "block";
    const tbody = document.getElementById("hist-body");
    if (!records.length) {
      tbody.innerHTML = '<tr><td colspan="7" style="color:var(--muted);text-align:center;padding:24px;">No history yet.</td></tr>';
      return;
    }
    tbody.innerHTML = records.map(r => {
      const col = riskColor(100 - r.health_score);
      return `<tr>
        <td>${(r.recorded_at||'').replace('T',' ').slice(0,16)}</td>
        <td><strong style="color:${col};text-shadow:0 0 8px ${col}66;">${r.health_score}</strong></td>
        <td>${r.heart_risk}%</td><td>${r.diabetes_risk}%</td>
        <td>${r.hypertension_risk}%</td><td>${r.obesity_risk}%</td>
        <td><span style="font-size:11px;padding:3px 10px;border-radius:100px;${badgeStyle(r.risk_level)}">${r.risk_level}</span></td>
      </tr>`;
    }).join("");
  } catch(e) {}
}

// ── INIT ──────────────────────────────────────
loadDropdowns();

// ── AUTH GUARD + SIGNOUT ──────────────────────
async function checkAuth() {
  const tok = localStorage.getItem("vs_token");

  // No token stored at all → send to login immediately
  if (!tok) {
    window.location.href = "/auth.html";
    return;
  }

  try {
    const res = await fetch(`${API}/auth/me`, {
      headers: { "Authorization": "Bearer " + tok }
    });

    if (res.status === 401) {
      // Token expired or invalid → clear it and redirect
      localStorage.removeItem("vs_token");
      window.location.href = "/auth.html";
      return;
    }

    if (!res.ok) {
      // Server error — don't redirect, just warn
      console.warn("Auth check returned:", res.status);
      return;
    }

    const data = await res.json();
    if (!data.authenticated) {
      localStorage.removeItem("vs_token");
      window.location.href = "/auth.html";
      return;
    }

    // ✅ Authenticated — show user name in header
    const el = document.getElementById("header-user");
    if (el && data.user?.name) el.textContent = `👤 ${data.user.name}`;

  } catch(e) {
    // Network error (backend not running) — don't redirect in dev
    console.warn("Auth check failed (backend unreachable) — skipping auth guard.");
  }
}

async function doSignout() {
  const tok = localStorage.getItem("vs_token");
  try {
    await fetch(`${API}/auth/signout`, {
      method: "POST",
      headers: tok ? { "Authorization": "Bearer " + tok } : {}
    });
  } catch(e) {}
  localStorage.removeItem("vs_token");
  window.location.href = "/auth.html";
}

checkAuth();
