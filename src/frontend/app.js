const API_BASE = window.KYC_API_BASE || "";
let activeChallengeId = null;

async function checkHealth() {
  const dot = document.querySelector("#apiStatus .dot");
  const statusText = document.getElementById("statusText");
  const versionEl = document.getElementById("appVersion");
  try {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    dot.classList.remove("offline");
    dot.classList.add("online");
    statusText.textContent = "API Online";
    versionEl.textContent = data.version || "App Version: v1.0.0";
  } catch (err) {
    dot.classList.remove("online");
    dot.classList.add("offline");
    statusText.textContent = "API Unreachable";
    versionEl.textContent = "App Version: offline";
  }
}

async function refreshStatsAndAudits() {
  try {
    const [statsRes, auditsRes] = await Promise.all([
      fetch(`${API_BASE}/api/v1/stats`),
      fetch(`${API_BASE}/api/v1/audits?limit=15`),
    ]);
    if (statsRes.ok) {
      const s = await statsRes.json();
      document.getElementById("kpiTotal").textContent = s.total_checks;
      document.getElementById("kpiPassed").textContent = s.passed;
      document.getElementById("kpiFlagged").textContent = s.flagged;
      document.getElementById("kpiRejected").textContent = s.rejected;
      document.getElementById("kpiLatency").textContent = `${s.avg_latency_ms} ms`;
    }
    if (auditsRes.ok) {
      const rows = await auditsRes.json();
      const tbody = document.getElementById("auditRows");
      if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="muted">No audit sessions yet.</td></tr>';
        return;
      }
      tbody.innerHTML = rows
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.session_id}</td>
            <td>${escapeHtml(r.applicant_name)}</td>
            <td>${escapeHtml(r.scenario)}</td>
            <td class="mono">${r.visual_risk} / ${r.acoustic_risk} / ${r.lipsync_risk}</td>
            <td><strong>${r.risk_score}</strong></td>
            <td><span class="badge ${r.decision}">${r.decision}</span></td>
            <td>${r.latency_ms} ms</td>
          </tr>`
        )
        .join("");
    }
  } catch (_) {}
}

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, (m) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[m]));
}

function colorForRisk(v) {
  if (v <= 30) return "#22c55e";
  if (v <= 65) return "#f59e0b";
  return "#ef4444";
}

function renderResult(data) {
  document.getElementById("resultEmpty").classList.add("hidden");
  document.getElementById("resultContent").classList.remove("hidden");

  document.getElementById("resScore").textContent = `${data.risk_score}`;
  const badge = document.getElementById("resDecision");
  badge.textContent = data.decision;
  badge.className = `badge ${data.decision}`;

  const v = data.branches.visual.risk_score;
  const a = data.branches.acoustic.risk_score;
  const l = data.branches.lipsync.risk_score;

  document.getElementById("bVisual").textContent = `${v}%`;
  document.getElementById("bAcoustic").textContent = `${a}%`;
  document.getElementById("bLipsync").textContent = `${l}%`;

  const setBar = (id, val) => {
    const el = document.getElementById(id);
    el.style.width = `${Math.min(100, Math.max(2, val))}%`;
    el.style.background = colorForRisk(val);
  };
  setBar("barVisual", v);
  setBar("barAcoustic", a);
  setBar("barLipsync", l);

  document.getElementById("resSession").textContent = data.session_id;
  document.getElementById("resLatency").textContent = `Latency: ${data.latency_ms} ms`;

  document.getElementById("resTags").innerHTML = data.artifact_tags
    .map((t) => `<li>${escapeHtml(t)}</li>`)
    .join("");
}

document.getElementById("btnChallenge").addEventListener("click", async () => {
  const res = await fetch(`${API_BASE}/api/v1/challenges`, { method: "POST" });
  if (res.ok) {
    const data = await res.json();
    activeChallengeId = data.challenge_id;
    document.getElementById("challengePhrase").textContent = `"${data.phrase}"`;
    document.getElementById("challengeId").textContent = `ID: ${data.challenge_id}`;
  }
});

document.getElementById("verifyForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("btnVerify");
  btn.disabled = true;
  btn.textContent = "Analyzing...";
  try {
    const fileInput = document.getElementById("videoFile");
    const payload = {
      challenge_id: activeChallengeId,
      applicant_name: document.getElementById("applicantName").value.trim(),
      scenario: document.getElementById("scenario").value,
      video_filename: fileInput.files[0]?.name || null,
    };
    const res = await fetch(`${API_BASE}/api/v1/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      const data = await res.json();
      renderResult(data);
      await refreshStatsAndAudits();
    }
  } finally {
    btn.disabled = false;
    btn.textContent = "Run Multimodal Verification";
  }
});

document.getElementById("btnRefresh").addEventListener("click", refreshStatsAndAudits);

checkHealth();
refreshStatsAndAudits();
