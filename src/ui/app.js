const apiStatus = document.querySelector("#apiStatus");
const claimsTable = document.querySelector("#claimsTable");
const dashboardCards = document.querySelector("#dashboardCards");
const investigationClaim = document.querySelector("#investigationClaim");
let approvalClaimId = null;
let approvalResolved = false;

function setApiStatus(available) {
  apiStatus.textContent = available ? "API connected" : "API unavailable";
  apiStatus.classList.toggle("error", !available);
}

async function apiRequest(path, options = {}) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({ detail: "Invalid API response" }));
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
  }
  return data;
}

async function loadDashboard() {
  try {
    const [dashboard, claims] = await Promise.all([
      apiRequest("/api/dashboard"),
      apiRequest("/api/claims"),
    ]);
    setApiStatus(true);
    dashboardCards.innerHTML = `
      <article class="card"><span>Total claims</span><strong>${dashboard.total_claims}</strong></article>
      <article class="card"><span>Awaiting review</span><strong>${dashboard.awaiting_review}</strong></article>
      <article class="card"><span>High risk</span><strong>${dashboard.high_risk_claims}</strong></article>
      <article class="card"><span>Missing documents</span><strong>${dashboard.claims_with_missing_documents}</strong></article>
    `;
    claimsTable.innerHTML = `
      <table>
        <thead><tr><th>Claim</th><th>Customer</th><th>Policy</th><th>Amount</th><th>Status</th></tr></thead>
        <tbody>${claims.map(claim => `
          <tr>
            <td>${claim.claim_id}</td>
            <td>${claim.customer_name}</td>
            <td>${claim.policy_type}</td>
            <td>${Number(claim.claim_amount).toLocaleString("en-IN")}</td>
            <td>${claim.investigation_status}</td>
          </tr>`).join("")}</tbody>
      </table>
    `;
    investigationClaim.innerHTML = claims.map(claim =>
      `<option value="${claim.claim_id}">${claim.claim_id} - ${claim.customer_name}</option>`
    ).join("");
  } catch (error) {
    setApiStatus(false);
    claimsTable.innerHTML = `<p class="error">${error.message}</p>`;
  }
}

document.querySelectorAll(".nav-button").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-button").forEach(item => item.classList.remove("active"));
    document.querySelectorAll(".view").forEach(view => view.classList.remove("active"));
    button.classList.add("active");
    document.querySelector(`#${button.dataset.section}`).classList.add("active");
  });
});

document.querySelector("#refreshDashboard").addEventListener("click", loadDashboard);

document.querySelector("#claimForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const formData = new FormData(form);
  const documents = formData.get("documents_submitted")
    .split(",")
    .map(documentName => documentName.trim())
    .filter(Boolean);
  const vehicleAge = formData.get("vehicle_age");
  const repairEstimate = formData.get("repair_estimate");
  const payload = {
    customer_name: formData.get("customer_name"),
    policy_type: formData.get("policy_type"),
    policy_number: formData.get("policy_number"),
    policy_valid_until: formData.get("policy_valid_until"),
    incident_date: formData.get("incident_date"),
    claim_submission_date: formData.get("claim_submission_date"),
    vehicle_type: formData.get("vehicle_type"),
    vehicle_age: vehicleAge ? Number(vehicleAge) : null,
    claim_amount: Number(formData.get("claim_amount")),
    repair_estimate: repairEstimate ? Number(repairEstimate) : null,
    previous_claim_count: Number(formData.get("previous_claim_count")),
    documents_submitted: documents,
    incident_description: formData.get("incident_description"),
  };

  const message = document.querySelector("#submissionMessage");
  message.textContent = "Submitting...";
  try {
    const claim = await apiRequest("/api/claims", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    message.textContent = `Claim ${claim.claim_id} submitted successfully.`;
    form.reset();
    await loadDashboard();
  } catch (error) {
    message.textContent = error.message;
  }
});

function resultPanel(title, content) {
  return `<article class="panel"><h3>${title}</h3>${content}</article>`;
}

async function analyseClaim() {
  const claimId = investigationClaim.value;
  const loading = document.querySelector("#investigationLoading");
  const errorPanel = document.querySelector("#investigationError");
  const output = document.querySelector("#investigationOutput");
  const approvalPanel = document.querySelector("#approvalPanel");
  loading.classList.remove("hidden");
  errorPanel.classList.add("hidden");
  approvalPanel.classList.add("hidden");
  output.innerHTML = "";

  try {
    const [deterministic, ai] = await Promise.all([
      apiRequest(`/api/claims/${claimId}/analysis`),
      apiRequest(`/api/claims/${claimId}/analysis/ai`, { method: "POST" }).catch(error => ({
        manual_review: true,
        error: error.message,
      })),
    ]);

    const result = deterministic.deterministic;
    output.innerHTML =
      resultPanel("Classification", `
        <p><strong>${result.claim_category}</strong></p>
        <p>Risk: ${result.risk_level} (${result.risk_score})</p>
        <p>Manual investigation: ${result.investigation_required ? "Yes" : "No"}</p>
        <ul>${result.explanation.map(item => `<li>${item}</li>`).join("")}</ul>
      `) +
      resultPanel("Policy references", `
        ${deterministic.policy_references.length
          ? `<ul>${deterministic.policy_references.map(reference => `<li>${reference}</li>`).join("")}</ul>`
          : "<p>No sufficient policy information found.</p>"}
      `) +
      resultPanel("AI validation", `
        ${ai.manual_review
          ? `<p class="error">${ai.error}</p>`
          : `<p>${ai.explanation}</p>
             <p>Confidence: ${ai.confidence}</p>
             <p>Action: ${ai.recommended_action}</p>`}
      `) +
      resultPanel("Retrieved context", `
        <p>${deterministic.policy_context.replace(/\n/g, "<br>")}</p>
      `);
  } catch (error) {
    errorPanel.textContent = error.message;
    errorPanel.classList.remove("hidden");
  } finally {
    loading.classList.add("hidden");
  }
}

async function runAgent() {
  const claimId = investigationClaim.value;
  const output = document.querySelector("#investigationOutput");
  const errorPanel = document.querySelector("#investigationError");
  const approvalPanel = document.querySelector("#approvalPanel");
  approvalClaimId = null;
  approvalResolved = false;
  approvalPanel.classList.add("hidden");
  document.querySelectorAll(".approval-decision").forEach(button => {
    button.disabled = false;
  });
  document.querySelector("#approvalConfirmed").checked = false;
  document.querySelector("#approvalConfirmed").disabled = false;
  document.querySelector("#approvalMessage").textContent = "";
  errorPanel.classList.add("hidden");
  try {
    const summary = await apiRequest(`/api/claims/${claimId}/investigate`, { method: "POST" });
    approvalClaimId = claimId;
    output.innerHTML =
      resultPanel("Agent summary", `
        <p><strong>Status:</strong> ${summary.status}</p>
        <p><strong>Recommended next action:</strong> ${summary.next_action}</p>
        <p><strong>Insufficient information:</strong> ${summary.insufficient_information ? "Yes" : "No"}</p>
      `) +
      resultPanel("Evidence", `
        <p>Classification: ${summary.evidence.classification || "Unavailable"}</p>
        <p>Risk: ${summary.evidence.risk_level || "Unavailable"} (${summary.evidence.risk_score ?? "N/A"})</p>
        <p>Missing information: ${(summary.evidence.missing_information || []).join(", ") || "None"}</p>
      `) +
      resultPanel("Agent steps", `
        <ol>${summary.steps.map(step => `<li>${step.name}: ${step.success ? "completed" : "failed"}</li>`).join("")}</ol>
      `);
    document.querySelector("#approvalRecommendation").textContent =
      `Agent recommends ${summary.next_action} for ${claimId}. Choose a decision below.`;
    document.querySelector("#approvalConfirmed").checked = false;
    document.querySelector("#approvalMessage").textContent = "";
    approvalPanel.classList.remove("hidden");
  } catch (error) {
    errorPanel.textContent = error.message;
    errorPanel.classList.remove("hidden");
  }
}

document.querySelector("#analyseClaim").addEventListener("click", analyseClaim);
document.querySelector("#runAgent").addEventListener("click", runAgent);

document.querySelectorAll(".approval-decision").forEach(button => {
  button.addEventListener("click", async () => {
    if (!approvalClaimId || approvalResolved) return;
    const confirmed = document.querySelector("#approvalConfirmed").checked;
    const message = document.querySelector("#approvalMessage");
    const decisionButtons = document.querySelectorAll(".approval-decision");
    const decision = button.dataset.decision;
    decisionButtons.forEach(item => { item.disabled = true; });
    message.textContent = "";
    try {
      const result = await apiRequest(
        `/api/claims/${approvalClaimId}/investigate/approve`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ confirmed, decision }),
        },
      );
      approvalResolved = true;
      document.querySelector("#approvalConfirmed").disabled = true;
      decisionButtons.forEach(item => { item.disabled = true; });
      const decisionLabel = {
        approve: `Approved recommendation ${result.approved_action}`,
        reject: "Rejected claim",
        request_investigation: "Requested further investigation",
      }[result.decision];
      message.textContent =
        `${decisionLabel} for ${result.claim_id}. Status: ${result.investigation_status}.`;
      document.querySelector("#approvalConfirmed").checked = false;
      await loadDashboard();
    } catch (error) {
      message.textContent = error.message;
    } finally {
      if (!approvalResolved) {
        decisionButtons.forEach(item => { item.disabled = false; });
      }
    }
  });
});

function appendChatMessage(role, text) {
  const history = document.querySelector("#chatHistory");
  const message = document.createElement("div");
  message.className = `chat-message ${role}`;
  message.textContent = text;
  history.appendChild(message);
  history.scrollTop = history.scrollHeight;
}

document.querySelector("#chatForm").addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.querySelector("#chatMessage");
  const confirmed = document.querySelector("#chatConfirmed").checked;
  const message = input.value.trim();
  if (!message) return;
  appendChatMessage("user", message);
  input.value = "";
  try {
    const response = await apiRequest("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, confirmed }),
    });
    appendChatMessage("assistant", response.answer);
  } catch (error) {
    appendChatMessage("assistant", error.message);
  }
});

loadDashboard();
