const ROUTES = {
  dashboard: ["Dashboard", "Pipeline overview and execution gates"],
  repositories: ["Repositories", "Source checkout, baseline identity, and project analysis"],
  discovery: ["Task Discovery", "Evidence-backed candidates from repository history"],
  generation: ["Task Generation", "Requirements and acceptance criteria preview"],
  solution: ["Reference Solution", "Implementation diff and verification state"],
  tests: ["Test Management", "Feature, regression, and negative validation tests"],
  harbor: ["Harbor Execution", "Task packages, lint checks, and execution evidence"],
  reports: ["Reports", "Machine-readable summaries and exports"],
};

const GATES = [
  { title: "Baseline repository tests", meta: "unmodified checkout", status: "not_run" },
  { title: "Reference satisfies requirements", meta: "criteria review", status: "not_run" },
  { title: "Feature tests on baseline", meta: "expected failure", status: "not_run" },
  { title: "Feature tests detect the gap", meta: "negative control", status: "not_run" },
  { title: "Feature tests on reference", meta: "expected pass", status: "not_run" },
  { title: "Regression tests on reference", meta: "existing suite", status: "not_run" },
  { title: "Clean-environment repeat", meta: "independent rerun", status: "not_run" },
  { title: "Evidence and logs saved", meta: "reproducible record", status: "not_run" },
];

const state = {
  route: "dashboard",
  meta: null,
  data: null,
  loading: true,
  error: null,
  endpointErrors: [],
  selected: new Set(),
  query: "",
  category: "all",
  testTab: "feature",
  taskId: null,
  reference: null,
  referenceError: null,
  referenceLoading: false,
  message: null,
  messageKind: "",
};

function sampleData() {
  const repo = {
    id: "click",
    url: "https://github.com/pallets/click",
    name: "pallets/click",
    analysis_status: "sample_analyzed",
    baseline_commit: "sample-7d31a9c",
    source_dirs: ["src/click"],
    test_dirs: ["tests"],
    dependencies: ["colorama; platform markers", "pytest; test only"],
    checked_at: null,
  };

  const candidates = [
    { id: "task_001", repository_id: "click", title: "Validate integer range boundaries in a parameter type", summary: "Add explicit lower and upper bound checks with deterministic error text.", category: "Parameter validation", difficulty: "medium", evidence_commit: "sample-a91f0c2", duplicate_of: null, status: "sample" },
    { id: "task_002", repository_id: "click", title: "Expose shell completion for enum-like choices", summary: "Return registered choices through the completion protocol for option values.", category: "Shell completion", difficulty: "medium", evidence_commit: "sample-44bc8e7", duplicate_of: null, status: "sample" },
    { id: "task_003", repository_id: "click", title: "Preserve line wrapping in narrow help output", summary: "Keep option help readable under constrained terminal widths.", category: "Help rendering", difficulty: "easy", evidence_commit: "sample-c7e21ab", duplicate_of: null, status: "sample" },
    { id: "task_004", repository_id: "click", title: "Normalise error messages for invalid path arguments", summary: "Report file and directory violations with consistent, actionable wording.", category: "Error handling", difficulty: "easy", evidence_commit: "sample-9d4f330", duplicate_of: null, status: "sample" },
    { id: "task_005", repository_id: "click", title: "Guard callback lifecycle against repeated invocation", summary: "Prevent a command callback from being executed twice in one context.", category: "Callback lifecycle", difficulty: "hard", evidence_commit: "sample-13ee6b5", duplicate_of: null, status: "sample" },
    { id: "task_006", repository_id: "click", title: "Reject contradictory path-type constraints", summary: "Fail early when a path argument disallows both files and directories.", category: "Path types", difficulty: "medium", evidence_commit: "sample-6ba902d", duplicate_of: "task_004", status: "sample" },
  ];

  const tasks = [
    {
      id: "task_001",
      title: "Validate integer range boundaries in a parameter type",
      status: "draft",
      baseline_commit: repo.baseline_commit,
      requirements: [
        "Reject values below the declared minimum with a UsageError.",
        "Reject values above the declared maximum with a UsageError.",
        "Accept values exactly on both boundaries.",
      ],
      acceptance_criteria: [
        "Baseline feature tests fail before the change.",
        "Reference implementation passes all feature tests.",
        "Existing regression tests remain green.",
      ],
      instruction: "Implement explicit lower and upper bound validation for the parameter type while preserving existing conversion behaviour.",
      changed_files: [],
      evidence_commit: "sample-a91f0c2",
    },
  ];

  const tests = {
    feature: [
      { id: "ft_range_lower", name: "rejects values below minimum", status: "not_run", expected: "UsageError with bound in message" },
      { id: "ft_range_upper", name: "rejects values above maximum", status: "not_run", expected: "UsageError with bound in message" },
      { id: "ft_range_edges", name: "accepts both boundary values", status: "not_run", expected: "converted value returned" },
    ],
    regression: [
      { id: "rt_conversion", name: "existing integer conversion still succeeds", status: "not_run", expected: "matches baseline behaviour" },
      { id: "rt_help", name: "existing help output remains stable", status: "not_run", expected: "no snapshot drift" },
    ],
    negative: [
      { id: "nt_non_integer", name: "non-integer input remains invalid", status: "not_run", expected: "BadParameter raised" },
      { id: "nt_none_input", name: "None is handled without crashing", status: "not_run", expected: "defined error path" },
    ],
  };

  const packages = [
    { name: "codeforge/task-001", schema_version: "1.4", lint_status: "not_run", execution_status: "not_run", reward: null, logs: [] },
  ];

  const report = {
    source: "sample",
    task_id: "task_001",
    repository: { name: "pallets/click", baseline_commit: "sample-7d31a9c" },
    generated_at: null,
    status: "not_generated",
    tests: { feature: 3, regression: 2, negative: 2, executed: 0 },
    validation: { steps_total: 8, steps_passed: 0 },
    harbor: { lint_status: "not_run", execution_status: "not_run", reward: null },
    note: "Illustrative schema only. No pipeline step has executed.",
  };

  return {
    meta: { product: "CodeForge AI", version: "0.1.0", harbor_version: "0.25.0", demo_mode: true, capabilities: { pipeline: false, task_generation: false, harbor_execution: false } },
    repositories: { items: [repo], source: "sample" },
    candidates: { items: candidates, source: "sample" },
    tasks: { items: tasks, source: "sample" },
    validation: { items: GATES, source: "sample" },
    harbor: { items: packages, source: "sample" },
    reports: { items: [report], source: "sample" },
    tests,
    diff: [
      "-        return value",
      "+        if value < self.min:",
      "+            raise UsageError(f\"value must be >= {self.min}\")",
      "+        if value > self.max:",
      "+            raise UsageError(f\"value must be <= {self.max}\")",
      "+        return value",
    ].join("\n"),
  };
}

const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

function icon(name) {
  const paths = {
    download: '<path d="M12 3v12m0 0 4-4m-4 4-4-4M4 17v3h16v-3"/>',
    warning: '<path d="M12 9v4m0 4h.01M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20.5h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
    arrow: '<path d="M5 12h14m0 0-5-5m5 5-5 5"/>',
    check: '<path d="m5 13 4 4L19 7"/>',
  };
  return `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${paths[name] || paths.arrow}</svg>`;
}

function badge(status, label) {
  const map = {
    passed: ["badge-success", "dot-ok"],
    validated: ["badge-success", "dot-ok"],
    selected: ["badge-success", "dot-ok"],
    failed: ["badge-danger", "dot-danger"],
    running: ["badge-warning", "dot-warn"],
    analyzing: ["badge-warning", "dot-warn"],
    analyzing_sample: ["badge-warning", "dot-warn"],
    sample_analyzed: ["badge-warning", "dot-warn"],
    draft: ["badge", "dot-muted"],
    generated: ["badge-info", "dot-muted"],
    not_run: ["badge", "dot-muted"],
    not_generated: ["badge", "dot-muted"],
    not_analyzed: ["badge", "dot-muted"],
    unselected: ["badge", "dot-muted"],
    skipped: ["badge-warning", "dot-warn"],
    timeout: ["badge-warning", "dot-warn"],
    infrastructure_error: ["badge-danger", "dot-danger"],
    sample: ["badge-warning", "dot-warn"],
    duplicate: ["badge-warning", "dot-warn"],
    strong: ["badge-success", "dot-ok"],
    weak: ["badge-warning", "dot-warn"],
    rejected: ["badge-danger", "dot-danger"],
    not_assessed: ["badge", "dot-muted"],
  };
  const [cls, dot] = map[status] || ["badge", "dot-muted"];
  const text = label || String(status).replace(/_/g, " ");
  return `<span class="badge ${cls}"><span class="dot ${dot}" aria-hidden="true"></span>${esc(text)}</span>`;
}

function qualityBadge(task) {
  const quality = task?.quality;
  if (!quality) return badge("not_assessed", "not assessed");
  const label = `${quality.classification || "weak"} · ${quality.quality_score ?? "?"}/100`;
  return `<span title="${esc((quality.rejection_reasons || []).join("; "))}">${badge(quality.classification || "weak", label)}</span>`;
}

function endpointErrorBanner() {
  if (!state.endpointErrors?.length) return "";
  return `<div class="callout callout-error">${icon("warning")}<span><strong>Some endpoints failed.</strong><ul class="list">${state.endpointErrors.map((item) => `<li>${esc(item)}</li>`).join("")}</ul></span></div>`;
}

function sourceLabel(source) {
  if (source === "sample") return "sample data";
  if (source === "pipeline") return "pipeline data";
  return "data source unknown";
}

function emptyState(title, copy) {
  return `<div class="empty-state"><strong>${esc(title)}</strong><p>${esc(copy)}</p></div>`;
}

function pageHead(title, copy, actions = "") {
  return `<div class="page-head"><div><h2>${esc(title)}</h2><p>${esc(copy)}</p></div>${actions ? `<div class="page-actions">${actions}</div>` : ""}</div>`;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(body?.error?.message || `${response.status} ${response.statusText}`);
    error.status = response.status;
    error.code = body?.error?.code;
    throw error;
  }
  return body;
}

function emptyTests() {
  return { feature: [], regression: [], negative: [], baseline: [] };
}

async function load() {
  state.loading = true;
  state.error = null;
  state.endpointErrors = [];
  render();

  if (window.CODEFORGE_DEMO) {
    const sample = sampleData();
    state.meta = sample.meta;
    state.data = sample;
    state.loading = false;
    render();
    return;
  }

  try {
    state.meta = await api("/api/meta");
  } catch (error) {
    state.loading = false;
    state.error = `Backend unreachable: ${error.message}`;
    render();
    return;
  }

  const requests = [
    ["repositories", "/api/repositories"],
    ["candidates", `/api/candidates?repository_id=${encodeURIComponent(document.getElementById("repository-select")?.value || "click")}`],
    ["tasks", "/api/tasks"],
    ["harbor", "/api/harbor/packages"],
    ["reports", "/api/reports"],
  ];

  const settled = await Promise.allSettled(requests.map(([, path]) => api(path)));
  const data = { tests: emptyTests(), diff: "", validation: { items: [], source: "pipeline" } };
  requests.forEach(([key], index) => {
    const result = settled[index];
    if (result.status === "fulfilled") data[key] = result.value;
    else state.endpointErrors.push(`${key}: ${result.reason.message}`);
  });
  state.data = data;
  if (!data.tasks?.items?.some((item) => item.id === state.taskId)) {
    state.taskId = data.tasks?.items?.[0]?.id || null;
  }
  await loadTaskDetails(state.taskId);
  state.loading = false;
  render();
}

async function loadTaskDetails(taskId = state.taskId) {
  if (!taskId || !state.data) {
    state.reference = null;
    state.referenceError = null;
    if (state.data) { state.data.tests = emptyTests(); state.data.validation = { items: [], status: "not_run", source: "pipeline" }; }
    return;
  }
  const results = await Promise.allSettled([
    api("/api/tasks/" + encodeURIComponent(taskId) + "/reference"),
    api("/api/tests/" + encodeURIComponent(taskId)),
    api("/api/validation/" + encodeURIComponent(taskId)),
  ]);
  if (state.taskId !== taskId) return;
  if (results[0].status === "fulfilled") { state.reference = results[0].value; state.referenceError = null; }
  else { state.reference = null; state.referenceError = results[0].reason.status && results[0].reason.status !== 404 ? results[0].reason.message : null; }
  const tests = results[1].status === "fulfilled" ? results[1].value : {};
  state.data.tests = { ...emptyTests(), ...tests };
  state.data.validation = results[2].status === "fulfilled" ? results[2].value : { items: [], status: "not_run", source: "pipeline" };
}
function currentTask() {
  const all = tasks();
  return all.find((item) => item.id === state.taskId) || all[0] || null;
}

function currentReference() {
  const task = currentTask();
  return state.reference && state.reference.task_id === task?.id ? state.reference : null;
}

function taskPicker() {
  const all = tasks();
  if (!all.length) return "";
  const task = currentTask();
  return `<label class="select-wrap"><span class="sr-only">Active task</span><select id="task-select" aria-label="Active task">${all.map((item) => `<option value="${esc(item.id)}" ${item.id === task?.id ? "selected" : ""}>${esc(item.id)}</option>`).join("")}</select></label>`;
}

function items(key) {
  return state.data?.[key]?.items || [];
}

function repositories() { return items("repositories"); }
function candidates() { return items("candidates"); }
function tasks() { return items("tasks"); }
function packages() { return items("harbor"); }
function reports() { return items("reports"); }
function gates() { return items("validation"); }

function renderShell() {
  const [title, subtitle] = ROUTES[state.route];
  document.getElementById("page-title").textContent = title;
  document.getElementById("page-subtitle").textContent = subtitle;
  document.querySelectorAll(".nav a").forEach((link) => {
    if (link.dataset.route === state.route) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });

  const demo = Boolean(window.CODEFORGE_DEMO || state.meta?.demo_mode);
  document.getElementById("demo-banner").hidden = !demo;
  const modeBadge = document.getElementById("data-mode-badge");
  if (demo) {
    modeBadge.textContent = "SAMPLE DATA · NO RUN";
    modeBadge.className = "badge badge-sample";
    document.getElementById("nav-status").textContent = "Prototype mode — no backend";
  } else if (state.error) {
    modeBadge.textContent = "BACKEND OFFLINE";
    modeBadge.className = "badge badge-danger";
    document.getElementById("nav-status").textContent = "Backend unreachable";
  } else {
    modeBadge.textContent = "LIVE BACKEND";
    modeBadge.className = "badge badge-info";
    document.getElementById("nav-status").textContent = state.loading ? "Loading pipeline state" : "Backend connected";
  }
  document.getElementById("status-text").textContent = state.message || (demo ? "Prototype sample data — no execution claimed" : state.loading ? "Loading pipeline state" : "Ready");
}

function renderError() {
  return `${pageHead("Dashboard", "Pipeline overview and execution gates")}
    <div class="panel"><div class="panel-body">
      <div class="callout callout-error">${icon("warning")}<span><strong>Backend unreachable.</strong> ${esc(state.error)} Use the retry button after starting the Python API.</span></div>
      <p><button class="btn" data-action="retry">Retry connection</button></p>
    </div></div>`;
}

function renderLoading() {
  return `${pageHead("Loading", "Reading pipeline state from the backend")}
    <div class="panel"><div class="panel-body"><div class="empty-state"><strong>Loading pipeline state</strong><p>Repository, task, and validation data are being requested from the API.</p></div></div></div>`;
}

function renderDashboard() {
  const repo = repositories()[0];
  const allTasks = tasks();
  const validated = allTasks.filter((task) => task.status === "validated").length;
  const rejectedIds = new Set(allTasks.filter((task) => task.status === "failed" || task.quality?.classification === "rejected").map((task) => task.id));
  const strongQuality = allTasks.filter((task) => task.quality?.classification === "strong").length;
  const gateRows = gates().length ? gates() : GATES;
  const passedGates = gateRows.filter((gate) => gate.status === "passed").length;
  const failedGates = gateRows.filter((gate) => gate.status === "failed").length;
  const canRun = Boolean(state.meta?.capabilities?.eight_gate_validation) && allTasks.length > 0;
  const recentReports = [...reports()].sort((left, right) => String(right.generated_at || "").localeCompare(String(left.generated_at || ""))).slice(0, 5);

  return `${pageHead("Dashboard", "Eight validation gates must be backed by real evidence before any task is shown as validated.",
    `<button class="btn btn-primary" data-action="run-validation" ${canRun ? "" : "disabled aria-disabled=true title='Generate a task before running validation'"}>${icon("arrow")}Run validation</button>`)}
    <div class="stack">
      <div class="metric-grid">
        <div class="metric"><div class="metric-label">Task candidates</div><div class="metric-value">${candidates().length}</div><div class="metric-note">${esc(sourceLabel(state.data?.candidates?.source))}</div></div>
        <div class="metric"><div class="metric-label">Generated tasks</div><div class="metric-value">${allTasks.length}</div><div class="metric-note">${strongQuality} strong quality assessment(s)</div></div>
        <div class="metric"><div class="metric-label">Validated tasks</div><div class="metric-value">${validated}</div><div class="metric-note">All eight gates passed</div></div>
        <div class="metric"><div class="metric-label">Rejected / failed</div><div class="metric-value">${rejectedIds.size}</div><div class="metric-note">Quality rejection or failed validation</div></div>
        <div class="metric"><div class="metric-label">Baseline commit</div><div class="metric-value small mono">${repo ? esc(repo.baseline_commit || "not pinned") : "no repository"}</div><div class="metric-note">${repo ? esc(repo.name) : "add a repository"}</div></div>
      </div>

      <div class="two-col">
        <section class="panel">
          <div class="panel-head"><div><h3>Validation sequence</h3><p>Step status comes from saved run evidence</p></div>${badge(failedGates ? "failed" : passedGates === 8 ? "passed" : "not_run", `${passedGates} of 8 complete`)}</div>
          <div class="pipeline-rail">${gateRows.map((gate, index) => `
            <div class="gate">
              <span class="gate-index">${index + 1}</span>
              <div><div class="gate-title">${esc(gate.title || gate.name || "Validation step")}</div><div class="gate-meta">${esc(gate.meta || gate.description || gate.detail || "not recorded")}</div></div>
              ${badge(gate.status || "not_run")}
            </div>`).join("")}</div>
        </section>

        <section class="panel">
          <div class="panel-head"><div><h3>Repository snapshot</h3><p>Current analysis state</p></div>${badge(repo?.analysis_status || "not_analyzed")}</div>
          <div class="panel-body">
            ${repo ? `<dl class="detail-grid">
              <div class="kv"><dt>Repository</dt><dd class="mono">${esc(repo.name)}</dd></div>
              <div class="kv"><dt>Analysis</dt><dd>${badge(repo.analysis_status)}</dd></div>
              <div class="kv"><dt>Source directories</dt><dd class="mono">${esc((repo.source_dirs || []).join(", ") || "none detected")}</dd></div>
              <div class="kv"><dt>Test directories</dt><dd class="mono">${esc((repo.test_dirs || []).join(", ") || "none detected")}</dd></div>
              <div class="kv"><dt>Dependencies</dt><dd>${esc((repo.dependencies || []).length)} declared</dd></div>
              <div class="kv"><dt>Checked at</dt><dd class="mono">${esc(repo.checked_at || "not recorded")}</dd></div>
            </dl>` : emptyState("No repository registered", "Add a repository to begin analysis.")}
            <p><button class="btn" data-action="go" data-route="repositories">Open repository management ${icon("arrow")}</button></p>
          </div>
        </section>
      </div>

      <section class="panel">
        <div class="panel-head"><div><h3>Recent reports</h3><p>Generated report snapshots only</p></div></div>
        ${recentReports.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Status</th><th>Generated</th><th>Export</th></tr></thead><tbody>${recentReports.map((report) => `<tr><td class="mono">${esc(report.task_id)}</td><td>${badge(report.status || "not_generated")}</td><td class="mono">${esc(report.generated_at || "unknown")}</td><td><button class="btn btn-ghost" data-action="export" data-task-id="${esc(report.task_id)}">${icon("download")}JSON</button></td></tr>`).join("")}</tbody></table></div>` : emptyState("No report recorded", "Run validation or execution to create a timestamped report.")}
      </section>
    </div>`;
}

function renderRepositories() {
  const repo = repositories()[0];
  return `${pageHead("Repository Management", "Register a supported repository, verify its identity, and pin an exact baseline commit.")}
    <div class="stack">
      <section class="panel"><div class="panel-head"><div><h3>Register repository</h3><p>URL syntax is checked locally; analysis requires the Python backend</p></div></div>
        <div class="panel-body">
          <form class="form-row" id="repo-form">
            <div class="field"><label for="repo-url">Repository URL</label><input id="repo-url" type="url" placeholder="https://github.com/pallets/click" required></div>
            <button class="btn btn-primary" type="submit">Validate URL</button>
          </form>
          <div class="message" id="repo-message" role="status" aria-live="polite">${state.message ? esc(state.message) : ""}</div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head"><div><h3>Registered repositories</h3><p>${repositories().length} source of truth</p></div>${repo ? badge(repo.analysis_status) : ""}</div>
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>Repository</th><th>Baseline</th><th>Source</th><th>Tests</th><th>Dependencies</th><th>Status</th></tr></thead>
          <tbody>${repo ? `<tr>
            <td class="primary-cell">${esc(repo.name)}<div class="mono">${esc(repo.url)}</div></td>
            <td class="mono">${esc(repo.baseline_commit || "not pinned")}</td>
            <td class="mono">${esc((repo.source_dirs || []).join(", ") || "—")}</td>
            <td class="mono">${esc((repo.test_dirs || []).join(", ") || "—")}</td>
            <td>${(repo.dependencies || []).length} detected</td>
            <td>${badge(repo.analysis_status)}</td>
          </tr>` : `<tr><td colspan="6">${emptyState("No repository registered", "Add a GitHub URL above.")}</td></tr>`}</tbody>
        </table></div>
      </section>

      <section class="panel"><div class="panel-head"><div><h3>Analysis record</h3><p>Identity is never inferred from a branch name</p></div></div>
        <div class="panel-body">${repo ? `<dl class="detail-grid">
          <div class="kv"><dt>Identity verified</dt><dd>${repo.baseline_commit ? "Pinned commit recorded" : "Not verified"}</dd></div>
          <div class="kv"><dt>Language detection</dt><dd>Python (from repository evidence)</dd></div>
          <div class="kv"><dt>History preserved</dt><dd>Clone retains full metadata</dd></div>
          <div class="kv"><dt>Working copy</dt><dd>Isolated from generated solutions</dd></div>
        </dl>` : emptyState("Nothing to inspect", "Repository analysis populates this record.")}</div>
      </section>
    </div>`;
}

function filteredCandidates() {
  const query = state.query.trim().toLowerCase();
  return candidates().filter((item) => {
    const matchesQuery = !query || `${item.title} ${item.summary} ${item.category}`.toLowerCase().includes(query);
    const matchesCategory = state.category === "all" || item.category === state.category;
    return matchesQuery && matchesCategory;
  });
}

function candidateRows() {
  const rows = filteredCandidates();
  if (!rows.length) return `<tr><td colspan="6">${emptyState("No candidates match", "Clear the filters or run discovery again.")}</td></tr>`;
  return rows.map((item) => `<tr class="${state.selected.has(item.id) ? "is-selected" : ""}">
    <td><label class="checkbox"><input type="checkbox" data-candidate-id="${esc(item.id)}" ${state.selected.has(item.id) ? "checked" : ""}><span class="sr-only">Select ${esc(item.id)}</span></label></td>
    <td class="primary-cell">${esc(item.title)}<div class="muted small">${esc(item.summary)}</div></td>
    <td>${esc(item.category)}</td>
    <td>${esc(item.difficulty)}</td>
    <td class="mono">${esc(item.evidence_commit)}</td>
    <td>${item.duplicate_of ? badge("duplicate", `duplicate of ${item.duplicate_of}`) : badge("unselected", "distinct")}</td>
  </tr>`).join("");
}

function candidateDetail() {
  const selected = candidates().filter((item) => state.selected.has(item.id));
  if (!selected.length) return emptyState("No candidate selected", "Select a row to inspect its evidence and generation readiness.");
  const item = selected[0];
  return `<dl class="detail-grid">
    <div class="kv"><dt>Candidate ID</dt><dd class="mono">${esc(item.id)}</dd></div>
    <div class="kv"><dt>Category</dt><dd>${esc(item.category)}</dd></div>
    <div class="kv"><dt>Difficulty</dt><dd>${esc(item.difficulty)}</dd></div>
    <div class="kv"><dt>Evidence commit</dt><dd class="mono">${esc(item.evidence_commit)}</dd></div>
    <div class="kv"><dt>Task baseline</dt><dd class="mono">${esc(item.base_commit || "—")}</dd></div>
    <div class="kv"><dt>Evidence files</dt><dd class="mono">${esc((item.evidence_paths || []).join(", ") || "—")}</dd></div>
    <div class="kv"><dt>Duplicate check</dt><dd>${item.duplicate_of ? esc(item.duplicate_of) : "No duplicate found"}</dd></div>
    <div class="kv"><dt>Selection</dt><dd>${badge("selected", `${selected.length} selected`)}</dd></div>
  </dl>
  <p class="muted small">${esc(item.summary)}</p>
  <p><button class="btn" data-action="go" data-route="generation">Review requirements ${icon("arrow")}</button></p>`;
}

function renderDiscovery() {
  const categories = [...new Set(candidates().map((item) => item.category))];
  const canDiscover = Boolean(state.meta?.capabilities?.discovery && repositories().length);
  return `${pageHead("Task Discovery", "Candidates are accepted only with repository evidence and a duplicate check.")}
    <div class="stack">
      <section class="panel">
        <div class="panel-head"><div><h3>Discovered candidates</h3><p id="candidate-count">${filteredCandidates().length} of ${candidates().length} shown · <span id="selection-count">${state.selected.size}</span> selected</p></div>
          <div class="page-actions">${badge(state.data?.candidates?.source || "not_run")}<button class="btn btn-primary" data-action="discover" ${canDiscover ? "" : "disabled aria-disabled=true title='Analyze a repository first'"}>${icon("arrow")}Discover from history</button></div>
        </div>
        <div class="panel-body">
          <div class="toolbar">
            <div class="field"><label for="candidate-query">Search</label><input id="candidate-query" type="search" placeholder="Title, summary, or category" value="${esc(state.query)}"></div>
            <div class="field"><label for="candidate-category">Category</label><select id="candidate-category" data-filter="category"><option value="all">All categories</option>${categories.map((category) => `<option value="${esc(category)}" ${state.category === category ? "selected" : ""}>${esc(category)}</option>`).join("")}</select></div>
          </div>
        </div>
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>Select</th><th>Candidate</th><th>Category</th><th>Difficulty</th><th>Evidence</th><th>Check</th></tr></thead>
          <tbody id="candidate-rows">${candidateRows()}</tbody>
        </table></div>
      </section>
      <section class="panel"><div class="panel-head"><div><h3>Candidate detail</h3><p>Selection is local until generation runs</p></div></div><div class="panel-body" id="candidate-detail">${candidateDetail()}</div></section>
    </div>`;
}

function renderGeneration() {
  const selected = candidates().filter((item) => state.selected.has(item.id));
  const allTasks = tasks();
  const task = currentTask();
  const canGenerate = Boolean(state.meta?.capabilities?.task_generation) && selected.length > 0;
  const gateHint = state.meta?.capabilities?.task_generation
    ? "Select at least one candidate"
    : "Task generation is not available in this build";
  return `${pageHead("Task Generation", "Requirements are deterministic projections of verified candidate evidence, not reworded copies.")}
    <div class="two-col">
      <div class="stack">
        <section class="panel"><div class="panel-head"><div><h3>Generated tasks</h3><p>${allTasks.length} task(s) stored</p></div>${taskPicker()}</div>
          <div class="table-wrap"><table class="data-table"><thead><tr><th>ID</th><th>Title</th><th>Status</th><th>Quality</th><th>Inspect</th></tr></thead><tbody>
            ${allTasks.length ? allTasks.map((item) => `<tr class="${item.id === task?.id ? "is-selected" : ""}"><td class="mono">${esc(item.id)}</td><td class="primary-cell">${esc(item.title)}${item.quality?.rejection_reasons?.length ? `<div class="muted small">${esc(item.quality.rejection_reasons.join("; "))}</div>` : ""}</td><td>${badge(item.status || "generated")}<div class="muted small">${item.execution_status ? `execution ${esc(item.execution_status)}` : "execution not run"}</div></td><td>${qualityBadge(item)}</td><td><button class="btn btn-ghost" data-action="inspect-task" data-task-id="${esc(item.id)}">Open</button></td></tr>`).join("") : `<tr><td colspan="5">${emptyState("No tasks generated", "Select candidates and run generation to create structured tasks.")}</td></tr>`}
          </tbody></table></div>
        </section>
        <section class="panel"><div class="panel-head"><div><h3>Selected candidates</h3><p>${selected.length} queued for generation</p></div><button class="btn btn-primary" data-action="generate" ${canGenerate ? "" : `disabled aria-disabled=true title='${gateHint}'`}>Generate task package</button></div>
          <div class="table-wrap"><table class="data-table"><thead><tr><th>ID</th><th>Title</th><th>Evidence</th></tr></thead><tbody>
            ${selected.length ? selected.map((item) => `<tr><td class="mono">${esc(item.id)}</td><td class="primary-cell">${esc(item.title)}</td><td class="mono">${esc(item.evidence_commit)}</td></tr>`).join("") : `<tr><td colspan="3">${emptyState("No candidates selected", "Select candidates in Task Discovery.")}</td></tr>`}
          </tbody></table></div>
        </section>
        <section class="panel"><div class="panel-head"><div><h3>Requirements preview</h3><p>${task ? esc(task.id) : "No task available"}</p></div>${task ? `${badge(task.status)} ${qualityBadge(task)}` : ""}</div>
          <div class="panel-body">${task ? `<ul class="list">${(task.requirements || []).map((item) => `<li>${esc(item)}</li>`).join("")}</ul>` : emptyState("No requirements yet", "Generation creates requirements from the selected evidence.")}</div>
        </section>
      </div>
      <div class="stack">
        <section class="panel"><div class="panel-head"><div><h3>Acceptance criteria</h3><p>Each criterion maps to a saved check</p></div></div>
          <div class="panel-body">${task ? `<ul class="list">${(task.acceptance_criteria || []).map((item) => `<li>${esc(item)}</li>`).join("")}</ul>` : emptyState("No criteria yet", "Criteria appear after generation.")}</div>
        </section>
        <section class="panel"><div class="panel-head"><div><h3>Instruction preview</h3><p>Shown to the agent inside Harbor</p></div></div><div class="panel-body"><pre class="code-block">${esc(task?.instruction || "No instruction generated.")}</pre></div></section>
      </div>
    </div>`;
}

function renderSolution() {
  const task = currentTask();
  const reference = currentReference();
  const demo = Boolean(window.CODEFORGE_DEMO);
  const patch = reference?.patch || (demo ? state.data?.diff : "");
  const checks = reference?.checks || [];
  const tests = reference?.tests || state.data?.tests || emptyTests();
  const changed = reference?.changed_files || task?.changed_files || [];
  const canExtract = !demo && Boolean(state.meta?.capabilities?.reference_solutions) && Boolean(task);
  const extractLabel = reference ? "Re-extract reference" : "Extract reference";
  const extractButton = canExtract
    ? `<button class="btn btn-primary" data-action="extract-reference" ${state.referenceLoading ? "disabled aria-disabled=true" : ""}>${icon("arrow")}${state.referenceLoading ? "Extracting…" : extractLabel}</button>`
    : "";

  return `${pageHead("Reference Solution", "A solution is verified only after its own tests and the existing suite run successfully.", `${taskPicker()}${extractButton}`)}
    <div class="two-col">
      <section class="panel"><div class="panel-head"><div><h3>Implementation diff</h3><p>${task ? esc(task.id) : "No task"}</p></div>${reference ? badge("generated", "patch captured") : badge("not_run", "not prepared")}</div>
        ${patch ? `<pre class="code-block">${esc(patch)}</pre>` : `<div class="panel-body">${emptyState("No reference patch yet", "Extract the reference to apply the evidence diff in an isolated worktree.")}</div>`}
      </section>
      <div class="stack">
        <section class="panel"><div class="panel-head"><div><h3>Extraction checks</h3><p>Patch and tree identity, not test execution</p></div></div><div class="panel-body">
          ${state.referenceError ? `<div class="callout callout-error">${icon("warning")}<span><strong>Extraction failed.</strong> ${esc(state.referenceError)}</span></div>` : ""}
          ${checks.length ? `<ul class="list">${checks.map((check) => `<li>${esc(check.name)} ${badge(check.passed ? "passed" : "failed")}<div class="muted small">${esc(check.detail)}</div></li>`).join("")}</ul>` : emptyState("No checks recorded", "Checks report whether the patch applies at the baseline and reproduces the evidence tree.")}
          <dl class="detail-grid">
            <div class="kv"><dt>Baseline commit</dt><dd class="mono">${esc(task?.baseline_commit || "not pinned")}</dd></div>
            <div class="kv"><dt>Prepared at</dt><dd class="mono">${esc(reference?.prepared_at || "not prepared")}</dd></div>
            <div class="kv"><dt>Feature tests</dt><dd>${tests.feature.length} extracted ${badge(aggregateStatus(tests.feature))}</dd></div>
            <div class="kv"><dt>Regression tests</dt><dd>${tests.regression.length} extracted ${badge(aggregateStatus(tests.regression))}</dd></div>
            <div class="kv"><dt>Negative tests</dt><dd>${tests.negative.length} extracted ${badge(aggregateStatus(tests.negative))}</dd></div>
            <div class="kv"><dt>Reference execution</dt><dd>${badge(aggregateStatus([...(tests.feature || []), ...(tests.regression || []), ...(tests.negative || [])]))}</dd></div>
            <div class="kv"><dt>Baseline comparison</dt><dd>${badge(baselineStatus(tests.baseline || []))}</dd></div>
            <div class="kv"><dt>Task / execution</dt><dd>${badge(task?.status || "generated")} ${task?.execution_status ? badge(task.execution_status) : badge("not_run", "execution not run")}</dd></div>
            <div class="kv"><dt>Quality assessment</dt><dd>${qualityBadge(task)}</dd></div>
          </dl>
        </div></section>
        <section class="panel"><div class="panel-head"><div><h3>Files changed</h3><p>Repository-relative paths only</p></div></div><div class="panel-body">${changed.length ? `<ul class="list">${changed.map((file) => `<li class="mono">${esc(file)}</li>`).join("")}</ul>` : emptyState("No files changed", "The reference patch is created in an isolated working copy.")}</div></section>
      </div>
    </div>`;
}

function aggregateStatus(rows) {
  if (!rows.length) return "not_run";
  if (rows.some((row) => row.status === "infrastructure_error")) return "infrastructure_error";
  if (rows.some((row) => row.status === "timeout")) return "timeout";
  if (rows.some((row) => row.status === "failed")) return "failed";
  if (rows.every((row) => row.status === "passed")) return "passed";
  return "not_run";
}

function baselineStatus(rows) {
  if (!rows.length) return "not_run";
  if (rows.some((row) => row.status === "infrastructure_error")) return "infrastructure_error";
  if (rows.some((row) => row.status === "timeout")) return "timeout";
  if (rows.every((row) => row.status === "failed")) return "passed";
  if (rows.some((row) => row.status === "passed")) return "failed";
  return "not_run";
}

function testRows(rows = state.data?.tests?.[state.testTab] || [], phase = "reference") {
  if (!rows.length) return `<tr><td colspan="5">${emptyState("No tests recorded", "Test generation has not produced this category yet.")}</td></tr>`;
  return rows.map((test) => {
    const label = test.name || test.file || test.id;
    const failure = test.failure_reason ? ` <span class="muted small">${esc(test.failure_reason)}</span>` : "";
    const log = test.log_path
      ? `<a class="mono" href="/api/tasks/${encodeURIComponent(state.taskId)}/logs/${encodeURIComponent(test.id)}?phase=${phase}" target="_blank" rel="noopener">log</a>`
      : `<span class="muted small">none</span>`;
    return `<tr><td class="mono">${esc(test.id)}</td><td class="primary-cell">${esc(label)}${failure}</td><td>${esc(test.expected)}</td><td>${badge(test.status || "not_run")}</td><td>${log}</td></tr>`;
  }).join("");
}

function renderTests() {
  const tabs = [["feature", "Feature tests"], ["regression", "Regression tests"], ["negative", "Negative / boundary"]];
  const reference = currentReference();
  const task = currentTask();
  const demo = Boolean(window.CODEFORGE_DEMO);
  const executionEnabled = Boolean(state.meta?.capabilities?.local_test_execution_enabled);
  const canExtract = !demo && Boolean(state.meta?.capabilities?.reference_solutions) && Boolean(task);
  const extractButton = canExtract
    ? `<button class="btn btn-primary" data-action="extract-reference" ${state.referenceLoading ? "disabled aria-disabled=true" : ""}>${icon("arrow")}${state.referenceLoading ? "Extracting…" : "Extract reference"}</button>`
    : "";
  const sourceNote = reference
    ? `Test plan extracted from the evidence diff at ${esc(reference.prepared_at)}. Execution statuses below are updated only after a run.`
    : "Tests appear after the reference solution is extracted. No execution is claimed before that.";
  const executionNote = executionEnabled
    ? ""
    : `<div class="callout">${icon("warning")}<span><strong>Local execution is disabled.</strong> Set <code>execution.allow_local_execution: true</code> (or <code>CODEFORGE_ALLOW_LOCAL_EXECUTION=true</code>) only for repositories you trust.</span></div>`;
  const activeRows = state.data?.tests?.[state.testTab] || [];
  const baselineRows = state.data?.tests?.baseline || [];
  const baselinePanel = baselineRows.length
    ? `<section class="panel">
        <div class="panel-head"><div><h3>Baseline comparison</h3><p>Changed feature/negative tests on the unfixed baseline; every row should fail</p></div>${badge(baselineStatus(baselineRows))}</div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Test ID</th><th>Behaviour checked</th><th>Expected result</th><th>Baseline run</th><th>Evidence</th></tr></thead><tbody>${testRows(baselineRows, "baseline")}</tbody></table></div>
      </section>`
    : "";
  const runButton = task
    ? `<button class="btn" data-action="execute-tests" ${executionEnabled ? "" : "disabled title='Local execution is disabled in config'"}>Run local tests</button><button class="btn" data-action="run-validation">Run validation</button>`
    : "";
  return `${pageHead("Test Management", "Tests assert behaviour. File-existence checks alone are not accepted as evidence.", `${taskPicker()}${extractButton}${runButton}`)}
    <section class="panel">
      <div class="tabs" role="tablist" aria-label="Test categories">${tabs.map(([key, label]) => `<button class="tab" role="tab" aria-selected="${state.testTab === key}" data-action="tab" data-tab="${key}">${label}</button>`).join("")}</div>
      <div class="panel-body"><p class="muted small">${sourceNote}</p><p class="muted small">Reference execution: ${badge(aggregateStatus(activeRows))}</p>${executionNote}</div>
      <div class="table-wrap"><table class="data-table"><thead><tr><th>Test ID</th><th>Behaviour checked</th><th>Expected result</th><th>Last run</th><th>Evidence</th></tr></thead><tbody>${testRows()}</tbody></table></div>
      <div class="panel-body"><div class="callout">${icon("warning")}<span>Execution results are written by the validation engine. A test that has not run never displays as passing.</span></div></div>
    </section>
    ${baselinePanel}`;
}

function renderHarbor() {
  const task = currentTask();
  const pkg = packages().find((item) => item.task_id === task?.id);
  const caps = state.meta?.capabilities || {};
  const command = pkg?.package_path ? "harbor lint " + pkg.package_path : "Generate a Harbor package first";
  const actions = task
    ? `${taskPicker()}<button class="btn btn-primary" data-action="harbor-generate" ${caps.harbor_package_generation ? "" : "disabled"}>Generate Harbor package</button>${pkg ? `<button class="btn" data-action="harbor-lint" ${caps.harbor_lint ? "" : "disabled title='Install pinned Harbor CLI'"}>Run Harbor lint</button><button class="btn" data-action="harbor-run" ${caps.harbor_execution ? "" : "disabled title='Enable Harbor execution and Docker'"}>Run reference trial</button>` : ""}`
    : "";
  return `${pageHead("Harbor Execution", "Generate a Harbor-compatible task, lint it with the pinned CLI, and run the reference solution inside Docker.", actions)}
    <div class="stack">
      <section class="panel"><div class="panel-head"><div><h3>Task packages</h3><p>Schema version and verification state</p></div></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Package</th><th>Schema</th><th>Lint</th><th>Execution</th><th>Reward</th><th>Targets</th><th>Logs</th></tr></thead><tbody>
          ${packages().length ? packages().map((pkg) => `<tr>
            <td class="primary-cell mono">${esc(pkg.name)}<div class="muted small mono">${esc((pkg.package_hash || "no package hash").slice(0, 16))}</div></td><td class="mono">${esc(pkg.schema_version)}</td><td>${badge(pkg.lint_status || "not_run")}</td><td>${badge(pkg.execution_status || "not_run")}</td><td class="mono">${pkg.reward == null ? "null" : esc(pkg.reward)}</td><td class="mono">${(pkg.verification_targets || []).length}</td><td class="muted small">${(pkg.logs || []).length ? esc((pkg.logs || []).join(", ")) : "none recorded"}</td>
          </tr>`).join("") : `<tr><td colspan="7">${emptyState("No packages generated", "Generate a task package to populate this table.")}</td></tr>`}
        </tbody></table></div>
      </section>
      <div class="two-col">
        <section class="panel"><div class="panel-head"><div><h3>Verification command</h3><p>Copy exactly as generated</p></div><button class="btn btn-ghost" data-action="copy" data-command="${esc(command)}">${icon("copy")}Copy</button></div><div class="panel-body"><pre class="code-block">${esc(command)}</pre><div class="message" id="copy-message" role="status"></div></div></section>
        <section class="panel"><div class="panel-head"><div><h3>Execution history</h3><p>Harbor trials only</p></div></div>${pkg && pkg.execution_status && pkg.execution_status !== "not_run" ? `<div class="panel-body"><dl class="kv">
          <div class="kv"><dt>Status</dt><dd>${badge(pkg.execution_status)}</dd></div>
          <div class="kv"><dt>Reward</dt><dd class="mono">${pkg.reward == null ? "null" : esc(pkg.reward)}</dd></div>
          <div class="kv"><dt>Environment</dt><dd>${esc(pkg.execution_environment || "not recorded")}</dd></div>
          <div class="kv"><dt>Run</dt><dd class="mono">${esc(pkg.run_id || "not recorded")}</dd></div>
          <div class="kv"><dt>Started</dt><dd class="mono">${esc(pkg.trial_started_at || pkg.executed_at || "not recorded")}</dd></div>
          <div class="kv"><dt>Finished</dt><dd class="mono">${esc(pkg.trial_finished_at || pkg.executed_at || "not recorded")}</dd></div>
          <div class="kv"><dt>Evidence</dt><dd class="mono">${esc(pkg.execution_url || "not recorded")}</dd></div>
        </dl><pre class="code-block">${esc(pkg.execution_detail || "No execution detail recorded.")}</pre><ul class="list">${(pkg.logs || []).map((log) => `<li class="mono">${esc(log)}</li>`).join("") || "<li>No logs recorded.</li>"}</ul></div>` : emptyState("No Harbor trial recorded", "The runner becomes available when Docker and Harbor v0.25.0 are installed.")}</section>
      </div>
    </div>`;
}

function reportBody(record) {
  return record?.body || record || {
    source: "pipeline",
    status: "not_generated",
    generated_at: null,
    note: "No report has been generated.",
  };
}

function reportJson() {
  return JSON.stringify(reportBody(reports()[0]), null, 2);
}

function renderReports() {
  return `${pageHead("Reports", "Export the exact stored report body; the API wrapper is not presented as evidence.")}
    <div class="two-col">
      <section class="panel"><div class="panel-head"><div><h3>Generated reports</h3><p>${reports().length} available</p></div></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Status</th><th>Generated</th><th>Export</th></tr></thead><tbody>
          ${reports().length ? reports().map((report) => `<tr><td class="primary-cell mono">${esc(report.task_id || "unknown")}</td><td>${badge(report.status || "not_generated")}</td><td class="mono">${esc(report.generated_at || "not generated")}</td><td><button class="btn btn-ghost" data-action="export" data-format="json" data-task-id="${esc(report.task_id)}">${icon("download")}JSON</button> <button class="btn btn-ghost" data-action="export" data-format="csv" data-task-id="${esc(report.task_id)}">${icon("download")}CSV</button></td></tr>`).join("") : `<tr><td colspan="4">${emptyState("No reports", "Reports are written after validation completes.")}</td></tr>`}
        </tbody></table></div>
      </section>
      <section class="panel"><div class="panel-head"><div><h3>Report body preview</h3><p>Read-only view of the first stored report</p></div>${badge(state.data?.reports?.source || "not_run")}</div><pre class="code-block">${esc(reportJson())}</pre></section>
    </div>`;
}

function updateCandidateRegion() {
  const rows = document.getElementById("candidate-rows");
  const count = document.getElementById("candidate-count");
  const selection = document.getElementById("selection-count");
  const detail = document.getElementById("candidate-detail");
  if (rows) rows.innerHTML = candidateRows();
  if (count) count.innerHTML = `${filteredCandidates().length} of ${candidates().length} shown · <span id="selection-count">${state.selected.size}</span> selected`;
  if (selection) selection.textContent = state.selected.size;
  if (detail) detail.innerHTML = candidateDetail();
}

function render() {
  renderShell();
  const main = document.getElementById("main-content");
  if (state.loading) main.innerHTML = renderLoading();
  else if (state.error) main.innerHTML = renderError();
  else {
    const views = {
      dashboard: renderDashboard,
      repositories: renderRepositories,
      discovery: renderDiscovery,
      generation: renderGeneration,
      solution: renderSolution,
      tests: renderTests,
      harbor: renderHarbor,
      reports: renderReports,
    };
    main.innerHTML = endpointErrorBanner() + views[state.route]();
  }
}

function setMessage(text, kind = "") {
  state.message = text;
  state.messageKind = kind;
  const repoMessage = document.getElementById("repo-message");
  if (repoMessage) {
    repoMessage.textContent = text;
    repoMessage.className = `message ${kind === "ok" ? "message-ok" : kind === "error" ? "message-error" : ""}`;
  }
  document.getElementById("status-text").textContent = text;
}

function demoReportCsv(report) {
  const body = reportBody(report);
  const rows = [["section", "field", "value"], ["report", "task_id", body.task_id], ["report", "status", body.status], ["report", "generated_at", body.generated_at]];
  for (const [group, counts] of Object.entries(body.tests || {})) {
    if (counts && typeof counts === "object") rows.push([`tests:${group}`, "total", counts.total ?? counts]);
  }
  for (const item of body.validation?.items || []) rows.push(["gate", item.id, item.status]);
  return rows.map((row) => row.map((value) => `"${String(value ?? "").replace(/"/g, '""')}"`).join(",")).join("\n") + "\n";
}

async function downloadReport(taskId, format = "json") {
  const report = reports().find((item) => item.task_id === taskId);
  if (!report) { setMessage("No report exists for this task", "error"); return; }
  const prefix = window.CODEFORGE_DEMO ? "sample-" : "";
  const filename = `${prefix}codeforge-${String(taskId || "report").replace(/[^a-zA-Z0-9_-]+/g, "_")}-report.${format}`;
  let content;
  let type;
  if (window.CODEFORGE_DEMO) {
    content = format === "csv" ? demoReportCsv(report) : JSON.stringify(reportBody(report), null, 2);
    type = format === "csv" ? "text/csv" : "application/json";
  } else {
    const response = await fetch(`/api/reports/${encodeURIComponent(taskId)}/download?format=${encodeURIComponent(format)}`, { headers: { Accept: "*/*" } });
    if (!response.ok) {
      const errorBody = await response.json().catch(() => null);
      throw new Error(errorBody?.error?.message || `${response.status} ${response.statusText}`);
    }
    content = await response.text();
    type = response.headers.get("content-type") || (format === "csv" ? "text/csv" : "application/json");
  }
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  setMessage(`Report exported as ${format.toUpperCase()}`, "ok");
}

async function handleAction(event) {
  const target = event.target.closest("[data-action]");
  if (!target) return;

  if (target.disabled || target.getAttribute("aria-disabled") === "true") return;

  switch (target.dataset.action) {
    case "go":
      state.route = target.dataset.route;
      location.hash = `#/${state.route}`;
      render();
      break;
    case "tab":
      state.testTab = target.dataset.tab;
      render();
      break;
    case "inspect-task": {
      state.taskId = target.dataset.taskId;
      state.reference = null;
      state.referenceError = null;
      state.data.tests = emptyTests();
      await loadTaskDetails(state.taskId)
      state.route = "solution";
      if (location.hash !== "#/solution") location.hash = "#/solution";
      render();
      break;
    }
    case "extract-reference": {
      const task = currentTask();
      if (!task || window.CODEFORGE_DEMO) return;
      state.referenceLoading = true;
      setMessage(`Extracting reference for ${task.id}…`);
      render();
      try {
        const reference = await api(`/api/tasks/${encodeURIComponent(task.id)}/reference`, { method: "POST" });
        if (state.taskId === reference.task_id) {
          state.reference = reference;
          state.referenceError = null;
          state.data.tests = reference.tests || emptyTests();
        }
        const passed = (reference.checks || []).filter((check) => check.passed).length;
        setMessage(`Reference prepared: ${passed}/${(reference.checks || []).length} extraction checks passed`, "ok");
      } catch (error) {
        state.referenceError = error.message;
        setMessage(`Reference extraction failed: ${error.message}`, "error");
      } finally {
        state.referenceLoading = false;
        render();
      }
      break;
    }
    case "retry":
      load();
      break;
    case "export":
      try {
        await downloadReport(target.dataset.taskId, target.dataset.format || "json");
      } catch (error) {
        setMessage(`Report export failed: ${error.message}`, "error");
      }
      break;
    case "copy":
      try {
        await navigator.clipboard.writeText(target.dataset.command);
        const message = document.getElementById("copy-message");
        if (message) { message.textContent = "Command copied"; message.className = "message message-ok"; }
      } catch {
        const message = document.getElementById("copy-message");
        if (message) { message.textContent = "Clipboard unavailable; select the command manually"; message.className = "message message-error"; }
      }
      break;
    case "discover": {
      if (window.CODEFORGE_DEMO || !state.meta?.capabilities?.discovery) return;
      const repositoryId = document.getElementById("repository-select")?.value || "click";
      setMessage("Mining pinned repository history…");
      try {
        const body = await api("/api/discovery", {
          method: "POST",
          body: JSON.stringify({ repository_id: repositoryId, limit: 25 }),
        });
        state.selected.clear();
        setMessage(`Discovery complete: ${body.items.length} candidates from ${body.stats.commits_scanned} commits`, "ok");
        await load();
      } catch (error) {
        setMessage(`Discovery failed: ${error.message}`, "error");
      }
      break;
    }
    case "generate": {
      if (window.CODEFORGE_DEMO || !state.meta?.capabilities?.task_generation) return;
      const selectedIds = [...state.selected];
      if (!selectedIds.length) return;
      setMessage("Generating tasks from evidence…");
      try {
        const body = await api("/api/tasks/generate", {
          method: "POST",
          body: JSON.stringify({ candidate_ids: selectedIds }),
        });
        state.selected.clear();
        setMessage(`Generated ${body.items.length} task(s)`, "ok");
        await load();
      } catch (error) {
        setMessage(`Generation failed: ${error.message}`, "error");
      }
      break;
    }
    case "run-validation": {
      const task = currentTask(); if (!task) return;
      setMessage("Running eight validation gates for " + task.id + "…");
      try {
        const result = await api("/api/validation/" + encodeURIComponent(task.id) + "/run", { method: "POST" });
        state.data.validation = { items: result.items, status: result.status, source: "pipeline" };
        state.data.tasks = await api("/api/tasks"); state.data.reports = await api("/api/reports");
        setMessage("Validation " + result.status + ": " + result.passed + "/" + result.total + " passed, " + result.failed + " failed, " + result.not_run + " not run", result.status === "passed" ? "ok" : "error");
      } catch (error) { setMessage("Validation failed to run: " + error.message, "error"); }
      render(); break;
    }
    case "execute-tests": {
      const task = currentTask(); if (!task || !state.meta?.capabilities?.local_test_execution_enabled) return;
      setMessage("Executing extracted tests for " + task.id + "…");
      try {
        const result = await api("/api/tasks/" + encodeURIComponent(task.id) + "/execute", { method: "POST" });
        await loadTaskDetails(task.id); state.data.tasks = await api("/api/tasks"); state.data.reports = await api("/api/reports");
        const summary = result.summary || {};
        const baselineRows = result.baseline_feature || [];
        const baselineFailures = baselineRows.filter((row) => row.status === "failed").length;
        const baselineNote = baselineRows.length ? `; baseline failures ${baselineFailures}/${baselineRows.length}` : "; baseline not captured";
        setMessage("Local execution " + result.status + ": " + (summary.passed || 0) + "/" + (summary.total || 0) + " passed" + baselineNote, result.status === "passed" ? "ok" : "error");
      } catch (error) { setMessage("Test execution failed: " + error.message, "error"); }
      render(); break;
    }
    case "harbor-generate": {
      const task = currentTask(); if (!task) return;
      setMessage("Generating Harbor package for " + task.id + "…");
      try { await api("/api/harbor/packages/" + encodeURIComponent(task.id), { method: "POST" }); state.data.harbor = await api("/api/harbor/packages"); setMessage("Harbor task package generated", "ok"); }
      catch (error) { setMessage("Harbor package generation failed: " + error.message, "error"); }
      render(); break;
    }
    case "harbor-lint": {
      const task = currentTask(); if (!task) return;
      setMessage("Linting Harbor package for " + task.id + "…");
      try { const result = await api("/api/harbor/packages/" + encodeURIComponent(task.id) + "/lint", { method: "POST" }); state.data.harbor = await api("/api/harbor/packages"); setMessage(result.lint_status === "passed" ? "Harbor lint passed" : "Harbor lint failed: " + (result.lint_detail || "see saved logs"), result.lint_status === "passed" ? "ok" : "error"); }
      catch (error) { setMessage("Harbor lint unavailable: " + error.message, "error"); }
      render(); break;
    }
    case "harbor-run": {
      const task = currentTask(); if (!task) return;
      setMessage("Starting isolated Harbor reference trial for " + task.id + "…");
      try {
        const result = await api("/api/harbor/packages/" + encodeURIComponent(task.id) + "/run", { method: "POST" });
        state.data.harbor = await api("/api/harbor/packages");
        const validation = await api("/api/validation/" + encodeURIComponent(task.id) + "/run", { method: "POST" });
        state.data.validation = { items: validation.items, status: validation.status, source: "pipeline" };
        state.data.tasks = await api("/api/tasks"); state.data.reports = await api("/api/reports");
        setMessage("Harbor trial " + result.execution_status + ": reward " + (result.reward ?? "not recorded") + "; validation " + validation.status, result.execution_status === "passed" ? "ok" : "error");
      } catch (error) { setMessage("Harbor trial could not run: " + error.message, "error"); }
      render(); break;
    }
    default:
      break;
  }
}

document.addEventListener("click", handleAction);

document.addEventListener("input", (event) => {
  if (event.target.id === "candidate-query") {
    state.query = event.target.value;
    updateCandidateRegion();
  }
});

document.addEventListener("change", async (event) => {
  if (event.target.id === "task-select") {
    state.taskId = event.target.value;
    state.reference = null;
    state.referenceError = null;
    state.data.tests = emptyTests();
    await loadTaskDetails(state.taskId);
    render();
    return;
  }
  if (event.target.dataset.candidateId) {
    const id = event.target.dataset.candidateId;
    if (event.target.checked) state.selected.add(id);
    else state.selected.delete(id);
    updateCandidateRegion();
    setMessage(`${state.selected.size} candidate(s) selected`);
  }
  if (event.target.dataset.filter === "category") {
    state.category = event.target.value;
    updateCandidateRegion();
  }
});

document.addEventListener("submit", async (event) => {
  if (event.target.id !== "repo-form") return;
  event.preventDefault();
  const input = document.getElementById("repo-url");
  let parsed;
  try { parsed = new URL(input.value); } catch { setMessage("Enter a valid absolute repository URL", "error"); return; }
  if (parsed.protocol !== "https:") { setMessage("Only HTTPS repository URLs are accepted", "error"); return; }
  if (parsed.hostname !== "github.com") { setMessage("Only github.com repositories are currently supported", "error"); return; }
  if (window.CODEFORGE_DEMO || !state.meta?.capabilities?.repository_analysis) {
    setMessage("URL is valid. Repository analysis requires the Python backend.", "ok");
    return;
  }
  setMessage("Registering repository…");
  try {
    await api("/api/repositories", {
      method: "POST",
      body: JSON.stringify({ url: input.value }),
    });
    setMessage("Repository registered", "ok");
    await load();
  } catch (error) {
    setMessage(`Registration failed: ${error.message}`, "error");
  }
});

window.addEventListener("hashchange", () => {
  const route = location.hash.replace(/^#\//, "") || "dashboard";
  state.route = ROUTES[route] ? route : "dashboard";
  render();
});

state.route = location.hash.replace(/^#\//, "") || "dashboard";
if (!ROUTES[state.route]) state.route = "dashboard";
load();
