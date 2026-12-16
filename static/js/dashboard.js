const chartInstances = {};

const PALETTE = {
  navy: "#0f172a",
  slateNavy: "#1e3a8a",
  bluePrimary: "#2563eb",
  skyBlue: "#0284c7",
  steelBlue: "#64748b",
  lightBlue: "#93c5fd",
  amber: "#d97706",
  crimson: "#dc2626",
};

function switchTab(tabId, btnEl) {
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
  document.getElementById(tabId).classList.add("active");
  if (btnEl) btnEl.classList.add("active");
  if (tabId === "analyticsTab") {
    Object.values(chartInstances).forEach((ch) => { if (ch) ch.resize(); });
  }
}

function destroyChartIfExists(key) {
  if (chartInstances[key]) {
    chartInstances[key].destroy();
    chartInstances[key] = null;
  }
}

async function submitInspection(event) {
  event.preventDefault();
  const form = document.getElementById("analyzeForm");
  const statusEl = document.getElementById("analyzeStatus");
  const btn = document.getElementById("btnAnalyze");
  const formData = new FormData(form);
  btn.disabled = true;
  statusEl.textContent = "Running M1 Site Risk, M2 PPE Safety, M3 Compliance & Insurance, and M4 Risk Engine...";
  try {
    const resp = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await resp.json();
    if (!resp.ok || !data.success) {
      statusEl.textContent = `Error: ${data.error || "Analysis failed."}`;
      btn.disabled = false;
      return;
    }
    statusEl.textContent = `Assessment #${data.assessment.assessment_id} completed across M1–M4 and saved to SQLite.`;
    renderLatestInspection(data.assessment);
    await loadDashboardData();
  } catch (err) {
    statusEl.textContent = `Network error: ${err.message}`;
  } finally {
    btn.disabled = false;
  }
}

function renderLatestInspection(a) {
  document.getElementById("inspectionEmptyState").classList.add("hidden");
  document.getElementById("inspectionResultContent").classList.remove("hidden");
  document.getElementById("resSiteRisk").textContent = `${a.site_risk_score} / 100`;
  document.getElementById("resCompliance").textContent = `${a.ppe_compliance_rate}% (${a.compliant_workers}/${a.workers_detected})`;
  document.getElementById("resRegIns").textContent = `${a.compliance_score}% | Ins ${a.insurance_risk_score}`;
  document.getElementById("resOverallRisk").textContent = `${a.overall_risk_score} / 100 (${a.risk_level})`;
  document.getElementById("resAnnotatedImg").src = `${a.annotated_url}?t=${Date.now()}`;
  document.getElementById("resSiteSummary").textContent = a.site_summary;
  document.getElementById("resSafetySummary").textContent = a.safety_summary;
  document.getElementById("resComplianceSummary").textContent = a.compliance_summary;
  document.getElementById("resInsuranceSummary").textContent = a.insurance_summary;
  document.getElementById("resIntelligenceSummary").textContent = a.intelligence_summary;
  document.getElementById("resHazardsList").innerHTML = (a.hazards || [])
    .map((h) => `<li><strong>[${h.severity}] ${h.category}:</strong> ${h.hazard_title} — ${h.description}</li>`).join("");
  document.getElementById("resViolationsList").innerHTML =
    a.violations && a.violations.length
      ? a.violations.map((v) => `<li><strong>[${v.severity}] ${v.worker_label}:</strong> ${v.violation_type} (conf. ${Math.round(v.confidence * 100)}%)</li>`).join("")
      : "<li>All detected workers compliant with Hard Hat &amp; Safety Vest checks.</li>";
  document.getElementById("resRecommendationsList").innerHTML = (a.recommendations || [])
    .slice(0, 6).map((r) => `<li><strong>${r.source}:</strong> ${r.text}</li>`).join("");
}

async function seedDemoScans() {
  const btn = document.getElementById("btnSeedDemo");
  btn.disabled = true;
  btn.textContent = "Running Demo Scans...";
  try {
    const resp = await fetch("/api/seed-demo", { method: "POST" });
    const data = await resp.json();
    if (data.success) {
      await loadDashboardData();
      switchTab("analyticsTab", document.querySelector('[data-tab="analyticsTab"]'));
    }
  } finally {
    btn.disabled = false;
    btn.textContent = "Run Illustrative Demo Scans";
  }
}

async function generateReport() {
  const reportType = document.getElementById("reportTypeSelect").value;
  const resp = await fetch("/api/reports/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ report_type: reportType }),
  });
  const data = await resp.json();
  if (data.success) {
    document.getElementById("reportPreviewBox").textContent = data.preview_text;
    const dlLink = document.getElementById("reportDownloadLink");
    dlLink.href = data.download_url;
    dlLink.textContent = `Download ${data.filename}`;
    document.getElementById("reportActionBar").classList.remove("hidden");
  }
}

async function resolveAlert(alertId) {
  await fetch(`/api/alerts/${alertId}/resolve`, { method: "POST" });
  await loadDashboardData();
}

async function resetHistory() {
  if (!confirm("Clear all SQLite assessment history, compliance/insurance records, and alerts?")) return;
  await fetch("/api/assessments/reset", { method: "POST" });
  document.getElementById("inspectionResultContent").classList.add("hidden");
  document.getElementById("inspectionEmptyState").classList.remove("hidden");
  await loadDashboardData();
}

async function loadDashboardData() {
  try {
    const resp = await fetch("/api/dashboard");
    const data = await resp.json();
    if (!data.success) return;
    const k = data.kpis;
    const intel = data.portfolio_intelligence || {};
    document.getElementById("kpiOverallRisk").textContent = `${k.avg_overall_risk} / 100`;
    document.getElementById("kpiHealthSub").textContent = intel.portfolio_health || "Awaiting scan";
    document.getElementById("kpiSiteRisk").textContent = `${k.avg_site_risk} / 100`;
    document.getElementById("kpiHazardsSub").textContent = `${k.total_hazards} site hazards logged`;
    document.getElementById("kpiCompliance").textContent = `${k.avg_ppe_compliance}%`;
    document.getElementById("kpiWorkersSub").textContent = `${k.total_workers} workers inspected`;
    document.getElementById("kpiRegCompliance").textContent = `${k.avg_compliance_score}%`;
    document.getElementById("kpiInsRiskSub").textContent = `Ins. Risk: ${k.avg_insurance_risk} / 100`;
    document.getElementById("kpiOpenAlerts").textContent = k.open_alerts;
    document.getElementById("kpiViolationsSub").textContent = `${k.total_violations} PPE violations`;
    document.getElementById("alertCountBadge").textContent = k.open_alerts;

    document.getElementById("intelHealthStatus").textContent = intel.portfolio_health || "-";
    document.getElementById("intelIncidentRate").textContent = `${intel.predicted_incident_rate || 0}%`;
    document.getElementById("intelComplianceRate").textContent = `${intel.avg_compliance_score || 0}%`;
    document.getElementById("intelExposureUsd").textContent = `$${Number(intel.total_exposure_usd || 0).toLocaleString()}`;

    const patItems = (intel.top_recurring_patterns || []).map((p) => `<li><strong>${p.pattern}:</strong> ${p.occurrences} occurrence(s)</li>`);
    const actItems = (intel.priority_actions || []).map((act) => `<li><strong>Action:</strong> ${act}</li>`);
    document.getElementById("intelPatternsList").innerHTML = patItems.concat(actItems).join("") || "<li>No intelligence patterns recorded yet.</li>";

    const hasAssessments = (data.chronological_assessments || []).length > 0;
    const hasDemo = (data.chronological_assessments || []).some((item) => item.is_demo === 1);
    document.getElementById("noChartsDataBanner").classList.toggle("hidden", hasAssessments);
    document.getElementById("demoNoticeBanner").classList.toggle("hidden", !hasDemo);

    renderAllCharts(data);
    renderInsuranceTable(data.insurance_assessments || []);
    renderComplianceTable(data.compliance_checks || []);
    renderAlertsTable(data.recent_alerts || []);
    renderHistoryTable(data.recent_assessments || []);
  } catch (err) {
    console.error("Failed to load dashboard data:", err);
  }
}

function toggleChartEmpty(canvasId, emptyId, hasData) {
  const canvas = document.getElementById(canvasId);
  const emptyEl = document.getElementById(emptyId);
  if (canvas) canvas.classList.toggle("hidden", !hasData);
  if (emptyEl) emptyEl.classList.toggle("hidden", hasData);
}

function renderAllCharts(data) {
  const assessments = data.chronological_assessments || [];
  const hazards = data.hazard_distribution || [];
  const violations = data.violation_distribution || [];
  const zones = data.zone_analytics || [];
  const kpis = data.kpis || {};

  destroyChartIfExists("chartHazardDist");
  toggleChartEmpty("chartHazardDist", "emptyChart1", hazards.length > 0);
  if (hazards.length > 0) {
    chartInstances["chartHazardDist"] = new Chart(document.getElementById("chartHazardDist").getContext("2d"), {
      type: "bar",
      data: {
        labels: hazards.map((h) => h.category),
        datasets: [{ label: "Detected Hazards Count", data: hazards.map((h) => h.count), backgroundColor: [PALETTE.navy, PALETTE.bluePrimary, PALETTE.skyBlue, PALETTE.slateNavy, PALETTE.steelBlue], borderRadius: 6 }],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } }, x: { grid: { display: false } } } },
    });
  }

  destroyChartIfExists("chartPpeCompliance");
  const compliantWorkers = kpis.total_compliant_workers || 0;
  const helmetViol = violations.filter((v) => v.violation_type.toLowerCase().includes("helmet")).reduce((a, v) => a + v.count, 0);
  const vestViol = violations.filter((v) => v.violation_type.toLowerCase().includes("vest")).reduce((a, v) => a + v.count, 0);
  const hasPpeData = (kpis.total_workers || 0) > 0 || compliantWorkers + helmetViol + vestViol > 0;
  toggleChartEmpty("chartPpeCompliance", "emptyChart2", hasPpeData);
  if (hasPpeData) {
    chartInstances["chartPpeCompliance"] = new Chart(document.getElementById("chartPpeCompliance").getContext("2d"), {
      type: "doughnut",
      data: {
        labels: ["PPE-Compliant Workers", "Missing Hard Hat / Helmet", "Missing Safety Vest"],
        datasets: [{ data: [compliantWorkers, helmetViol, vestViol], backgroundColor: [PALETTE.bluePrimary, PALETTE.crimson, PALETTE.amber], borderColor: "#ffffff", borderWidth: 2 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }

  destroyChartIfExists("chartRiskScoreComp");
  toggleChartEmpty("chartRiskScoreComp", "emptyChart3", assessments.length > 0);
  if (assessments.length > 0) {
    const slice = assessments.slice(-10);
    chartInstances["chartRiskScoreComp"] = new Chart(document.getElementById("chartRiskScoreComp").getContext("2d"), {
      type: "bar",
      data: {
        labels: slice.map((a) => `#${a.assessment_id} (${a.site_zone.split("-")[0].trim()})`),
        datasets: [
          { label: "Site Risk Score (M1)", data: slice.map((a) => a.site_risk_score), backgroundColor: PALETTE.skyBlue, borderRadius: 4 },
          { label: "Overall Project Risk (M1–M4)", data: slice.map((a) => a.overall_risk_score), backgroundColor: PALETTE.navy, borderRadius: 4 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 100 }, x: { grid: { display: false } } } },
    });
  }

  destroyChartIfExists("chartRiskTrend");
  toggleChartEmpty("chartRiskTrend", "emptyChart4", assessments.length > 0);
  if (assessments.length > 0) {
    chartInstances["chartRiskTrend"] = new Chart(document.getElementById("chartRiskTrend").getContext("2d"), {
      type: "line",
      data: {
        labels: assessments.map((a) => `#${a.assessment_id} (${a.created_at.slice(11, 16)})`),
        datasets: [
          { label: "Overall Risk Score", data: assessments.map((a) => a.overall_risk_score), borderColor: PALETTE.navy, backgroundColor: "rgba(15, 23, 42, 0.12)", tension: 0.25, fill: true },
          { label: "Site Risk Score (M1)", data: assessments.map((a) => a.site_risk_score), borderColor: PALETTE.bluePrimary, borderDash: [5, 4], tension: 0.25 },
          { label: "PPE Compliance (%)", data: assessments.map((a) => a.ppe_compliance_rate), borderColor: PALETTE.skyBlue, tension: 0.25 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 100 }, x: { grid: { display: false } } } },
    });
  }

  destroyChartIfExists("chartZoneAnalytics");
  toggleChartEmpty("chartZoneAnalytics", "emptyChart5", zones.length > 0);
  if (zones.length > 0) {
    chartInstances["chartZoneAnalytics"] = new Chart(document.getElementById("chartZoneAnalytics").getContext("2d"), {
      type: "bar",
      data: {
        labels: zones.map((z) => z.site_zone),
        datasets: [
          { label: "Avg Site Risk (0–100)", data: zones.map((z) => z.avg_site_risk), backgroundColor: PALETTE.navy, borderRadius: 4 },
          { label: "Avg Overall Risk (0–100)", data: zones.map((z) => z.avg_overall_risk), backgroundColor: PALETTE.bluePrimary, borderRadius: 4 },
          { label: "Avg PPE Compliance (%)", data: zones.map((z) => z.avg_compliance), backgroundColor: PALETTE.lightBlue, borderRadius: 4 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, max: 100 }, x: { grid: { display: false } } } },
    });
  }

  destroyChartIfExists("chartViolationDist");
  toggleChartEmpty("chartViolationDist", "emptyChart6", violations.length > 0);
  if (violations.length > 0) {
    chartInstances["chartViolationDist"] = new Chart(document.getElementById("chartViolationDist").getContext("2d"), {
      type: "bar",
      data: {
        labels: violations.map((v) => v.violation_type),
        datasets: [{ label: "Recorded PPE Violations", data: violations.map((v) => v.count), backgroundColor: [PALETTE.crimson, PALETTE.amber, PALETTE.slateNavy], borderRadius: 6 }],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } }, x: { grid: { display: false } } } },
    });
  }
}

function renderInsuranceTable(rows) {
  const tbody = document.getElementById("insuranceTableBody");
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="text-center">No insurance risk records yet.</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map((r) => `
    <tr>
      <td>#${r.assessment_id}</td>
      <td><strong>${r.project_name}</strong><br /><small>${r.site_zone}</small></td>
      <td><strong>${r.insurance_risk_score} / 100</strong></td>
      <td>${r.exposure_tier}</td>
      <td>${r.claim_probability}%</td>
      <td>$${Number(r.estimated_exposure_usd).toLocaleString()}</td>
      <td>${r.premium_impact}</td>
      <td>${r.claim_readiness}</td>
    </tr>`).join("");
}

function renderComplianceTable(rows) {
  const tbody = document.getElementById("complianceTableBody");
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="text-center">No compliance checks yet.</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map((c) => `
    <tr>
      <td>#${c.assessment_id}</td>
      <td><strong>${c.standard_code}</strong></td>
      <td>${c.policy_name}</td>
      <td>${c.site_zone}</td>
      <td><span class="badge sev-${c.severity}">${c.status}</span></td>
      <td>${c.due_date}</td>
      <td>${c.findings}<br /><small>${c.recommendation}</small></td>
    </tr>`).join("");
}

function renderAlertsTable(alerts) {
  const tbody = document.getElementById("alertsTableBody");
  if (!alerts.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="text-center">No safety or compliance alerts recorded yet.</td></tr>';
    return;
  }
  tbody.innerHTML = alerts.map((a) => `
    <tr>
      <td>#${a.alert_id}</td>
      <td><strong>${a.project_name}</strong></td>
      <td>${a.site_zone}</td>
      <td>${a.source_agent}</td>
      <td><strong>${a.alert_type}</strong></td>
      <td><span class="badge sev-${a.severity}">${a.severity}</span></td>
      <td>${a.message}</td>
      <td>${a.created_at}</td>
      <td>${a.status}</td>
      <td>${a.status === "Open" ? `<button class="btn btn-secondary" onclick="resolveAlert(${a.alert_id})">Resolve</button>` : "Resolved"}</td>
    </tr>`).join("");
}

function renderHistoryTable(rows) {
  const tbody = document.getElementById("historyTableBody");
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="text-center">No assessments stored in SQLite yet.</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map((h) => `
    <tr>
      <td>#${h.assessment_id}</td>
      <td>${h.created_at}</td>
      <td><strong>${h.project_name}</strong><br /><small>${h.site_zone}</small></td>
      <td>${h.original_filename}</td>
      <td>${h.workers_detected} (${h.ppe_compliance_rate}% PPE)</td>
      <td>${h.compliance_score}%</td>
      <td>${h.insurance_risk_score} / 100</td>
      <td><span class="badge sev-${h.risk_level}">${h.overall_risk_score}/100 (${h.risk_level})</span></td>
      <td><a href="/static/annotated/${h.annotated_filename}" target="_blank">View Annotated</a></td>
    </tr>`).join("");
}

document.addEventListener("DOMContentLoaded", loadDashboardData);
