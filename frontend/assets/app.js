const ROUTES = {
  dashboard: { title: "Dashboard", group: "Overview", icon: "grid", subtitle: "Evidence-led state of the active workspace." },
  pipeline: { title: "Pipeline", group: "Overview", icon: "pipeline", subtitle: "The recorded lifecycle from repository to report." },
  execution: { title: "Execution", group: "Overview", icon: "pulse", subtitle: "Reference and baseline runs, compared at row level." },
  repositories: { title: "Repositories", group: "Build", icon: "repo", subtitle: "Pinned checkout, analysis identity, and runtime context." },
  discovery: { title: "Task discovery", group: "Build", icon: "sparkles", subtitle: "Evidence-backed candidates from repository history." },
  generation: { title: "Task factory", group: "Build", icon: "layers", subtitle: "Generate and review tasks from the selected candidate queue." },
  tasks: { title: "Task explorer", group: "Verify", icon: "list", subtitle: "Search every generated task and inspect its evidence." },
  solution: { title: "Reference", group: "Verify", icon: "code", subtitle: "Implementation diff, extraction checks, and test targets." },
  tests: { title: "Test plans", group: "Verify", icon: "flask", subtitle: "Feature, regression, negative, and baseline evidence." },
  harbor: { title: "Harbor", group: "Verify", icon: "package", subtitle: "Package identity, lint findings, and trial outcomes." },
  reports: { title: "Reports", group: "Deliver", icon: "report", subtitle: "Machine-readable snapshots and explicit exports." },
};

const GATES = [
  { id: "task_specification", title: "Task specification", detail: "instruction and acceptance criteria", status: "not_run" },
  { id: "reference_artifacts", title: "Reference artifacts", detail: "solution.patch and tests.patch", status: "not_run" },
  { id: "solution_patch", title: "Solution patch verification", detail: "solution applies at baseline", status: "not_run" },
  { id: "test_patch", title: "Test patch verification", detail: "tests apply at baseline", status: "not_run" },
  { id: "evidence_reconstruction", title: "Evidence reconstruction", detail: "patched tree matches evidence commit", status: "not_run" },
  { id: "test_plan", title: "Extracted test plan", detail: "feature, regression, negative targets", status: "not_run" },
  { id: "reference_tests", title: "Reference test execution", detail: "reference run and baseline control", status: "not_run" },
  { id: "harbor_validation", title: "Harbor package validation", detail: "Harbor lint and trial result", status: "not_run" },
];

const STATUS_LABELS = {
  passed: "Passed",
  failed: "Failed",
  timeout: "Timed out",
  infrastructure_error: "Infrastructure error",
  not_run: "Not run",
  skipped: "Skipped",
  running: "Running",
  analyzing: "Analyzing",
  analyzing_sample: "Analyzing sample",
  sample_analyzed: "Sample analyzed",
  generated: "Generated",
  validated: "Validated",
  draft: "Draft",
  strong: "Strong",
  weak: "Weak",
  rejected: "Rejected",
  selected: "Selected",
  unselected: "Unselected",
  not_assessed: "Not assessed",
  queued: "Queued",
  blocked: "Blocked",
  sample: "Sample",
};

const state = {
  route: "dashboard",
  meta: null,
  data: null,
  loading: true,
  detailLoading: false,
  error: null,
  endpointErrors: [],
  detailErrors: [],
  repositoryId: null,
  selected: new Set(),
  candidateId: null,
  query: "",
  category: "all",
  testTab: "feature",
  taskId: null,
  reference: null,
  referenceError: null,
  referenceLoading: false,
  message: null,
  messageKind: "",
  taskQuery: "",
  taskStatus: "all",
  taskQuality: "all",
  taskSort: "generated_desc",
  analyticsRange: 7,
  executionQuery: "",
  executionStatus: "all",
  pipelineStage: null,
  commandQuery: "",
  commandIndex: 0,
  reportId: null,
  log: { testId: null, phase: "reference", title: "Execution log", meta: "No log selected", raw: "", error: null },
};

const ICONS = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  pipeline: '<circle cx="5" cy="6" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="18" r="2"/><path d="M7 7.3l3.4 3.1M13.3 13.4l3.4 3.1"/>',
  pulse: '<path d="M3 12h4l2.2-6 4 12 2.2-6H21"/>',
  repo: '<path d="M4 20V5a2 2 0 0 1 2-2h12v15H6a2 2 0 0 0-2 2Z"/><path d="M6 17h12M8 7h7"/>',
  sparkles: '<path d="M12 3l1.4 4.2L18 9l-4.6 1.8L12 15l-1.4-4.2L6 9l4.6-1.8L12 3Z"/><path d="M19 14l.8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14Z"/>',
  layers: '<path d="M12 3 3 7.5 12 12l9-4.5L12 3Z"/><path d="m3 12 9 4.5 9-4.5M3 16.5 12 21l9-4.5"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',
  code: '<path d="m8 8-5 4 5 4M16 8l5 4-5 4M14 4l-4 16"/>',
  flask: '<path d="M9 3h6M10 3v5.2L4.7 18a2 2 0 0 0 1.7 3h11.2a2 2 0 0 0 1.7-3L14 8.2V3"/><path d="M7.5 14h9"/>',
  package: '<path d="m3 7 9-4 9 4v10l-9 4-9-4V7Z"/><path d="m3 7 9 4 9-4M12 11v10"/>',
  report: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v5h5M9 12h6M9 16h6"/>',
  search: '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/>',
  command: '<path d="M9 9h6v6H9z"/><path d="M9 4H7a3 3 0 1 0 0 6h2M15 4h2a3 3 0 1 1 0 6h-2M9 20H7a3 3 0 1 1 0-6h2M15 20h2a3 3 0 1 0 0-6h-2"/>',
  chevronRight: '<path d="m9 5 7 7-7 7"/>',
  chevronDown: '<path d="m5 9 7 7 7-7"/>',
  arrowRight: '<path d="M5 12h14M14 7l5 5-5 5"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
  warning: '<path d="M12 9v4M12 17h.01M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20.5h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/>',
  check: '<path d="m5 12 4.2 4.2L19 6.5"/>',
  x: '<path d="m6 6 12 12M18 6 6 18"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  play: '<path d="m8 5 11 7-11 7V5Z"/>',
  refresh: '<path d="M20 6v5h-5M4 18v-5h5"/><path d="M6.1 9a7 7 0 0 1 11.3-2.5L20 11M4 13l2.6 4.5A7 7 0 0 0 17.9 15"/>',
  external: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M19 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h4"/>',
  terminal: '<path d="m4 7 5 5-5 5M12 17h8"/>',
  gitBranch: '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><path d="M6 8v8M8 6h5a5 5 0 0 1 5 5v0"/>',
  commit: '<circle cx="12" cy="12" r="4"/><path d="M3 12h5M16 12h5"/>',
  shield: '<path d="M12 3 4 6v5c0 5 3.5 8.5 8 10 4.5-1.5 8-5 8-10V6l-8-3Z"/><path d="m9 12 2 2 4-4"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  panelLeft: '<path d="M9 5v14M15 9l-3 3 3 3"/>',
  log: '<path d="M4 5h16v14H4z"/><path d="M8 9h8M8 13h8M8 17h4"/>',
  eye: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/>',
  sort: '<path d="M8 4v16M5 17l3 3 3-3M16 20V4M13 7l3-3 3 3"/>',
  activity: '<path d="M3 12h3l2-7 4 14 2-7h7"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
  server: '<rect x="3" y="4" width="18" height="6" rx="2"/><rect x="3" y="14" width="18" height="6" rx="2"/><path d="M7 7h.01M7 17h.01"/>',
  database: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7"/>',
  file: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v5h5"/>',
  filter: '<path d="M3 5h18l-7 8v6l-4-2v-4L3 5Z"/>',
};

function icon(name, size = 16) {
  const body = ICONS[name] || ICONS.info;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

function hydrateIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((node) => {
    node.innerHTML = icon(node.dataset.icon);
    node.removeAttribute("data-icon");
  });
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[char]);
}

function humanize(value) {
  if (value === null || value === undefined || value === "") return "Unknown";
  const text = String(value).replace(/_/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function statusLabel(value) {
  return STATUS_LABELS[value] || humanize(value);
}

function badgeTone(value) {
  if (["passed", "validated", "selected", "strong", "available"].includes(value)) return "success";
  if (["failed", "rejected"].includes(value)) return "danger";
  if (value === "timeout") return "timeout";
  if (value === "infrastructure_error") return "infra";
  if (["running", "analyzing"].includes(value)) return "running";
  if (["weak", "warning", "sample", "sample_analyzed", "blocked"].includes(value)) return "warning";
  if (["generated", "queued", "info"].includes(value)) return "info";
  if (value === "sample_analyzed") return "warning";
  return "neutral";
}

function badgeDot(tone) {
  return { success: "dot-ok", danger: "dot-danger", warning: "dot-warn", info: "dot-info", running: "dot-running", timeout: "dot-warn", infra: "dot-info", neutral: "dot-muted" }[tone] || "dot-muted";
}

function statusBadge(value, label = null, extra = "") {
  const tone = badgeTone(value);
  return `<span class="badge badge-${tone} ${extra}"><span class="dot ${badgeDot(tone)}" aria-hidden="true"></span>${esc(label || statusLabel(value))}</span>`;
}

function qualityBadge(task) {
  const quality = task?.quality;
  if (!quality || !quality.classification) {
    return `<span class="badge badge-neutral"><span class="dot dot-muted" aria-hidden="true"></span>Not assessed</span>`;
  }
  const tone = badgeTone(quality.classification);
  return `<span class="badge badge-${tone}"><span class="dot ${badgeDot(tone)}" aria-hidden="true"></span>${esc(statusLabel(quality.classification))}${Number.isFinite(quality.quality_score) ? ` · ${quality.quality_score}` : ""}</span>`;
}

function formatTimestamp(value) {
  if (!value) return "not recorded";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return `${date.toLocaleString("en-GB", { timeZone: "UTC", year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false })} UTC`;
}

function formatTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString("en-GB", { timeZone: "UTC", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
}

function formatDay(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString("en-GB", { timeZone: "UTC", day: "2-digit", month: "short", year: "numeric" });
}

function formatDuration(ms) {
  if (ms === null || ms === undefined || Number.isNaN(Number(ms))) return "not recorded";
  const value = Number(ms);
  if (value < 1000) return `${Math.round(value)} ms`;
  if (value < 60000) return `${(value / 1000).toFixed(2)} s`;
  const minutes = Math.floor(value / 60000);
  const seconds = Math.round((value % 60000) / 1000);
  return `${minutes}m ${seconds}s`;
}

function durationBetween(start, end) {
  if (!start || !end) return null;
  const a = new Date(start).getTime();
  const b = new Date(end).getTime();
  if (Number.isNaN(a) || Number.isNaN(b)) return null;
  return Math.max(0, b - a);
}

function shortSha(value) {
  if (!value) return "not pinned";
  return String(value).slice(0, 12);
}

function countLabel(count, singular, plural = `${singular}s`) {
  return `${count} ${count === 1 ? singular : plural}`;
}
const sampleMeta = {
  product: "CodeForge AI",
  version: "0.1.0",
  harbor_version: "0.25.0",
  demo_mode: true,
  runtime: {
    cli_installed: true,
    cli_version: "0.25.0",
    version_matches: true,
    lint_ready: true,
    docker_installed: true,
    docker_ready: false,
    execution_enabled: false,
    execution_ready: false,
    required_version: "0.25.0",
  },
  capabilities: {
    pipeline: false,
    repository_analysis: true,
    discovery: true,
    task_generation: true,
    reference_solutions: true,
    test_execution: true,
    local_test_execution_enabled: true,
    eight_gate_validation: true,
    harbor_package_generation: true,
    harbor_lint: true,
    harbor_execution: false,
    reports: true,
  },
};

const sampleRepo = {
  id: "sample",
  url: "https://github.com/example/checkout-service",
  name: "example/checkout-service",
  language: "python",
  analysis_status: "sample_analyzed",
  baseline_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
  source_dirs: ["src/checkout", "src/pricing"],
  test_dirs: ["tests", "tests/checkout"],
  dependencies: [],
  analysis: {
    module_count: 42,
    class_count: 61,
    function_count: 284,
    source_module_count: 22,
    source_class_count: 34,
    source_function_count: 188,
    primary_source_dir: "src/checkout",
    files_seen: 96,
    files_parsed: 42,
    files_skipped: 54,
    truncated: false,
    third_party_imports: [],
    dependency_groups: { tests: ["pytest"], dev: ["ruff"] },
    entry_points: [],
    test_command: "python -m pytest",
    syntax_errors: [],
    metadata_errors: [],
  },
  local_path: "repositories/sample",
  checked_at: "2026-01-14T08:03:00+00:00",
  failure_reason: null,
  source: "sample",
};

const sampleCandidates = [
  {
    id: "cand_sample_001",
    repository_id: "sample",
    title: "Reject expired coupons at checkout",
    summary: "Changes src/checkout/coupons.py with coverage in tests/checkout/test_coupons.py.",
    category: "validation",
    difficulty: "medium",
    evidence_commit: "b8d2a7e1c9f6b3d5a2c4a1e8f3c2b7d9a6e5c0f4",
    base_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    duplicate_of: null,
    evidence_paths: ["src/checkout/coupons.py", "tests/checkout/test_coupons.py"],
    rejected_reason: null,
    selection_state: "selected",
    checks: [
      { name: "ancestor_of_baseline", passed: true, detail: "commit is listed in the pinned baseline history" },
      { name: "source_present_at_parent", passed: true, detail: "1 source file exists at the baseline" },
      { name: "tests_present_at_commit", passed: true, detail: "1 test file is present at the evidence commit" },
    ],
    evidence: {
      commit_date: "2026-01-02T10:22:16+00:00",
      subject: "Reject expired coupons at checkout",
      source_files: ["src/checkout/coupons.py"],
      test_files: ["tests/checkout/test_coupons.py"],
      source_additions: 18,
      source_deletions: 4,
      test_additions: 26,
      test_deletions: 0,
      source_churn: 22,
      test_churn: 26,
    },
  },
  {
    id: "cand_sample_002",
    repository_id: "sample",
    title: "Round cart totals before tax",
    summary: "Changes src/pricing/totals.py with coverage in tests/checkout/test_totals.py.",
    category: "behaviour change",
    difficulty: "easy",
    evidence_commit: "c9f6b3d5a2c4a1e8f3c2b7d9a6e5c0f4b8d2a7e1",
    base_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    duplicate_of: null,
    evidence_paths: ["src/pricing/totals.py", "tests/checkout/test_totals.py"],
    rejected_reason: null,
    selection_state: "unselected",
    checks: [
      { name: "ancestor_of_baseline", passed: true, detail: "commit is listed in the pinned baseline history" },
      { name: "source_present_at_parent", passed: true, detail: "1 source file exists at the baseline" },
    ],
    evidence: {
      commit_date: "2026-01-05T15:41:00+00:00",
      subject: "Round cart totals before tax",
      source_files: ["src/pricing/totals.py"],
      test_files: ["tests/checkout/test_totals.py"],
      source_additions: 9,
      source_deletions: 2,
      test_additions: 12,
      test_deletions: 1,
      source_churn: 11,
      test_churn: 13,
    },
  },
  {
    id: "cand_sample_003",
    repository_id: "sample",
    title: "Preserve currency precision in order summaries",
    summary: "Changes src/checkout/summary.py with coverage in tests/checkout/test_summary.py.",
    category: "data integrity",
    difficulty: "hard",
    evidence_commit: "d5a2c4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d",
    base_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    duplicate_of: null,
    evidence_paths: ["src/checkout/summary.py", "tests/checkout/test_summary.py"],
    rejected_reason: null,
    selection_state: "unselected",
    checks: [{ name: "ancestor_of_baseline", passed: true, detail: "commit is listed in the pinned baseline history" }],
    evidence: {
      commit_date: "2026-01-07T09:18:00+00:00",
      subject: "Preserve currency precision in order summaries",
      source_files: ["src/checkout/summary.py"],
      test_files: ["tests/checkout/test_summary.py"],
      source_additions: 21,
      source_deletions: 7,
      test_additions: 18,
      test_deletions: 2,
      source_churn: 28,
      test_churn: 20,
    },
  },
];

const sampleTasks = [
  {
    id: "task_sample_001",
    title: "Reject expired coupons at checkout",
    status: "validated",
    repository_id: "sample",
    candidate_id: "cand_sample_001",
    baseline_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    evidence_commit: "b8d2a7e1c9f6b3d5a2c4a1e8f3c2b7d9a6e5c0f4",
    category: "validation",
    difficulty: "medium",
    requirements: [
      "Reject a coupon when its expiry timestamp is before checkout time.",
      "Preserve valid coupon behaviour and keep the change inside the checkout production modules.",
      "Do not modify test files; they describe the expected behaviour.",
    ],
    acceptance_criteria: [
      "Expired coupons return a validation error before totals are calculated.",
      "Valid coupons still apply without changing unrelated totals.",
    ],
    constraints: ["No test file changes", "Keep the patch limited to checkout coupon handling"],
    expected_behaviour: "An expired coupon must not reduce the payable total.",
    instruction: "Update the coupon validation path so expired coupons are rejected at checkout.",
    technical_context: ["Coupon validation currently checks format but not expiry."],
    changed_files: ["src/checkout/coupons.py"],
    test_files: ["tests/checkout/test_coupons.py"],
    execution_status: "passed",
    quality: {
      classification: "strong",
      quality_score: 92,
      evidence_completeness: 100,
      diversity_score: 86,
      specificity_score: 91,
      changed_symbols: ["validate_coupon"],
      test_targets: ["tests/checkout/test_coupons.py::test_expired_coupon_is_rejected"],
      feature_tests: 1,
      negative_tests: 0,
      baseline_passed: [],
      duplicate_of: null,
      duplicate_similarity: null,
      rejection_reasons: [],
      assessed_from: "git_diff_and_test_plan",
    },
    generated_at: "2026-01-14T08:20:00+00:00",
    source: "sample",
  },
  {
    id: "task_sample_002",
    title: "Round cart totals before tax",
    status: "failed",
    repository_id: "sample",
    candidate_id: "cand_sample_002",
    baseline_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    evidence_commit: "c9f6b3d5a2c4a1e8f3c2b7d9a6e5c0f4b8d2a7e1",
    category: "behaviour change",
    difficulty: "easy",
    requirements: ["Round the cart subtotal before tax is applied.", "Preserve unrelated line-item totals."],
    acceptance_criteria: ["Tax is calculated from the rounded subtotal.", "Existing totals tests still pass."],
    constraints: ["No test file changes"],
    expected_behaviour: "The subtotal is rounded once before tax.",
    instruction: "Move rounding to the subtotal boundary so tax is calculated from a stable value.",
    technical_context: ["Tax rounds independently of the cart subtotal."],
    changed_files: ["src/pricing/totals.py"],
    test_files: ["tests/checkout/test_totals.py"],
    execution_status: "passed",
    quality: {
      classification: "weak",
      quality_score: 48,
      evidence_completeness: 62,
      diversity_score: 40,
      specificity_score: 44,
      changed_symbols: ["calculate_total"],
      test_targets: ["tests/checkout/test_totals.py::test_rounding"],
      feature_tests: 1,
      negative_tests: 0,
      baseline_passed: ["tests/checkout/test_totals.py::test_rounding"],
      duplicate_of: null,
      duplicate_similarity: null,
      rejection_reasons: [],
      assessed_from: "git_diff_and_test_plan",
    },
    generated_at: "2026-01-14T08:22:00+00:00",
    source: "sample",
  },
  {
    id: "task_sample_003",
    title: "Preserve currency precision in order summaries",
    status: "generated",
    repository_id: "sample",
    candidate_id: "cand_sample_003",
    baseline_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
    evidence_commit: "d5a2c4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d",
    category: "data integrity",
    difficulty: "hard",
    requirements: ["Keep currency precision when building the order summary.", "Preserve output for existing currencies."],
    acceptance_criteria: ["Summary money values keep two decimal places.", "Existing summary tests pass."],
    constraints: ["No production behaviour outside summary construction"],
    expected_behaviour: "Money values retain their stored precision in the summary.",
    instruction: "Stop truncating currency values when the order summary is serialized.",
    technical_context: ["Summary serialization casts Decimal values through float."],
    changed_files: ["src/checkout/summary.py"],
    test_files: ["tests/checkout/test_summary.py"],
    execution_status: "not_run",
    quality: { classification: "strong", quality_score: 84, evidence_completeness: 91, diversity_score: 72, specificity_score: 86, changed_symbols: ["build_summary"], test_targets: [], feature_tests: 1, negative_tests: 0, baseline_passed: [], duplicate_of: null, duplicate_similarity: null, rejection_reasons: [], assessed_from: "git_diff_and_test_plan" },
    generated_at: "2026-01-14T08:24:00+00:00",
    source: "sample",
  },
];
const sampleTests1 = {
  feature: [
    {
      id: "ft_expired_coupon",
      name: "test_expired_coupon_is_rejected",
      file: "tests/checkout/test_coupons.py",
      expected: "matches the evidence behaviour",
      status: "passed",
      duration_ms: 212,
      exit_code: 0,
      failure_reason: null,
      log_path: "generated_tasks/task_sample_001/execution/001-feature.log",
      executed_at: "2026-01-14T09:12:01.220000+00:00",
    },
  ],
  regression: [
    {
      id: "rt_coupon_tests",
      name: "Existing tests in tests/checkout/test_coupons.py",
      file: "tests/checkout/test_coupons.py",
      expected: "baseline behaviour unchanged",
      status: "passed",
      duration_ms: 190,
      exit_code: 0,
      failure_reason: null,
      log_path: "generated_tasks/task_sample_001/execution/002-regression.log",
      executed_at: "2026-01-14T09:12:02.410000+00:00",
    },
  ],
  negative: [],
  baseline: [
    {
      id: "ft_expired_coupon",
      name: "test_expired_coupon_is_rejected",
      file: "tests/checkout/test_coupons.py",
      expected: "matches the evidence behaviour",
      status: "failed",
      duration_ms: 248,
      exit_code: 1,
      failure_reason: "pytest exited with code 1",
      log_path: "generated_tasks/task_sample_001/execution/baseline-001.log",
      executed_at: "2026-01-14T09:12:00.780000+00:00",
    },
  ],
  execution: {
    status: "passed",
    execution_mode: "local_process",
    started_at: "2026-01-14T09:12:00.210000+00:00",
    finished_at: "2026-01-14T09:12:02.902000+00:00",
    summary: { total: 2, passed: 2, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
    security_note: "Tests ran as local subprocesses; this is not a security sandbox.",
  },
  prepared_at: "2026-01-14T08:35:00+00:00",
  source: "sample",
};

const sampleTests2 = {
  feature: [
    {
      id: "ft_rounding",
      name: "test_rounding",
      file: "tests/checkout/test_totals.py",
      expected: "matches the evidence behaviour",
      status: "passed",
      duration_ms: 175,
      exit_code: 0,
      failure_reason: null,
      log_path: "generated_tasks/task_sample_002/execution/001-feature.log",
      executed_at: "2026-01-14T10:04:01.000000+00:00",
    },
  ],
  regression: [
    {
      id: "rt_total_tests",
      name: "Existing tests in tests/checkout/test_totals.py",
      file: "tests/checkout/test_totals.py",
      expected: "baseline behaviour unchanged",
      status: "passed",
      duration_ms: 160,
      exit_code: 0,
      failure_reason: null,
      log_path: "generated_tasks/task_sample_002/execution/002-regression.log",
      executed_at: "2026-01-14T10:04:01.800000+00:00",
    },
  ],
  negative: [],
  baseline: [
    {
      id: "ft_rounding",
      name: "test_rounding",
      file: "tests/checkout/test_totals.py",
      expected: "matches the evidence behaviour",
      status: "passed",
      duration_ms: 188,
      exit_code: 0,
      failure_reason: null,
      log_path: "generated_tasks/task_sample_002/execution/baseline-001.log",
      executed_at: "2026-01-14T10:04:00.400000+00:00",
    },
  ],
  execution: {
    status: "passed",
    execution_mode: "local_process",
    started_at: "2026-01-14T10:04:00.100000+00:00",
    finished_at: "2026-01-14T10:04:02.200000+00:00",
    summary: { total: 2, passed: 2, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
    security_note: "Tests ran as local subprocesses; this is not a security sandbox.",
  },
  prepared_at: "2026-01-14T09:40:00+00:00",
  source: "sample",
};

const sampleEmptyTests = { feature: [], regression: [], negative: [], baseline: [], execution: null, prepared_at: null, source: "sample" };

const sampleValidation1 = {
  items: GATES.map((gate) => ({
    ...gate,
    status: "passed",
    command: gate.id === "reference_tests" ? "python -m pytest -q <feature/regression/negative targets>" : null,
    exit_code: null,
    duration_ms: gate.id === "reference_tests" ? 2692 : null,
    log_path: null,
    started_at: gate.id === "reference_tests" ? "2026-01-14T09:12:00.210000+00:00" : null,
    finished_at: gate.id === "reference_tests" ? "2026-01-14T09:12:02.902000+00:00" : null,
    failure_reason: null,
    detail:
      gate.id === "task_specification"
        ? "Task has an instruction and acceptance criteria"
        : gate.id === "reference_tests"
          ? "2/2 reference test records passed; all 1 changed feature/negative test failed on the baseline as expected"
          : gate.id === "harbor_validation"
            ? "Harbor lint passed and the sample trial completed with reward 1.0"
            : `Sample evidence for ${gate.title}`,
    evidence: gate.id === "reference_tests"
      ? {
          reference: { passed: 2, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
          baseline: { passed: 0, failed: 1, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
          baseline_required: true,
          applicable_tests: 1,
          missing_baseline: [],
          non_discriminating: [],
        }
      : {},
  })),
  status: "passed",
  source: "sample",
};

const sampleValidation2 = {
  items: GATES.map((gate) => ({
    ...gate,
    status: gate.id === "reference_tests" ? "failed" : "passed",
    command: gate.id === "reference_tests" ? "python -m pytest -q <feature/regression/negative targets>" : null,
    exit_code: gate.id === "reference_tests" ? 1 : null,
    duration_ms: gate.id === "reference_tests" ? 2100 : null,
    log_path: null,
    started_at: gate.id === "reference_tests" ? "2026-01-14T10:04:00.100000+00:00" : null,
    finished_at: gate.id === "reference_tests" ? "2026-01-14T10:04:02.200000+00:00" : null,
    failure_reason: gate.id === "reference_tests" ? "Feature tests passed on the unfixed baseline and do not demonstrate the missing behaviour" : null,
    detail:
      gate.id === "reference_tests"
        ? "Feature tests passed on the unfixed baseline and do not demonstrate the missing behaviour"
        : `Sample evidence for ${gate.title}`,
    evidence: gate.id === "reference_tests"
      ? {
          reference: { passed: 2, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
          baseline: { passed: 1, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 },
          baseline_required: true,
          applicable_tests: 1,
          missing_baseline: [],
          non_discriminating: ["ft_rounding"],
        }
      : {},
  })),
  status: "failed",
  source: "sample",
};

const sampleValidationEmpty = { items: GATES.map((gate) => ({ ...gate, command: null, exit_code: null, duration_ms: null, log_path: null, started_at: null, finished_at: null, failure_reason: null, evidence: {} })), status: "not_run", source: "sample" };

const sampleReference = {
  task_id: "task_sample_001",
  repository_id: "sample",
  baseline_commit: "4a1e8f3c2b7d9a6e5c0f4b8d2a7e1c9f6b3d5a2c",
  evidence_commit: "b8d2a7e1c9f6b3d5a2c4a1e8f3c2b7d9a6e5c0f4",
  changed_files: ["src/checkout/coupons.py"],
  test_files: ["tests/checkout/test_coupons.py"],
  artifacts: {
    solution_patch: "generated_tasks/task_sample_001/solution.patch",
    tests_patch: "generated_tasks/task_sample_001/tests.patch",
    metadata: "generated_tasks/task_sample_001/metadata.json",
  },
  checks: [
    { name: "solution_applies_at_base", passed: true, detail: "solution patch applies at the pinned baseline" },
    { name: "tests_apply_at_base", passed: true, detail: "test patch applies at the pinned baseline" },
    { name: "patched_tree_matches_evidence", passed: true, detail: "patched tree matches the evidence commit" },
  ],
  prepared_at: "2026-01-14T08:35:00+00:00",
  patch: "diff --git a/src/checkout/coupons.py b/src/checkout/coupons.py\nindex 2f1b9a0..9d3e8c2 100644\n--- a/src/checkout/coupons.py\n+++ b/src/checkout/coupons.py\n@@ -14,7 +14,10 @@ def validate_coupon(coupon, now):\n     if not coupon.code:\n         raise ValidationError(\"missing code\")\n-    return True\n+    if coupon.expires_at and coupon.expires_at <= now:\n+        raise ValidationError(\"coupon expired\")\n+\n+    return True\n",
  tests: sampleTests1,
  source: "sample",
};

const samplePackages = [
  {
    task_id: "task_sample_001",
    name: "codeforge/task_sample_001",
    schema_version: "1.4",
    package_path: "generated_tasks/task_sample_001/harbor_task",
    package_hash: "9e0d3c7f0a2b5d8e1c4f7a0b3d6e9c2f5a8b1d4e7c0f3a6b9d2e5c8f1a4b7d0e",
    combined_patch_sha256: "1a4b7d0e3c6f9a2b5d8e1c4f7a0b3d6e9c2f5a8b1d4e7c0f3a6b9d2e5c8f4a7b",
    verification_targets: ["tests/checkout/test_coupons.py::test_expired_coupon_is_rejected", "tests/checkout/test_coupons.py"],
    generated_at: "2026-01-14T10:20:00+00:00",
    lint_status: "passed",
    lint_findings: [],
    execution_status: "passed",
    reward: 1.0,
    logs: [],
    lint_detail: "Harbor lint completed with no findings",
    linted_at: "2026-01-14T10:21:10+00:00",
    execution_environment: "sample",
    run_id: "sample_run_001",
    executed_at: "2026-01-14T10:24:00+00:00",
    execution_detail: "Sample oracle trial completed with reward 1.0",
    source: "sample",
  },
  {
    task_id: "task_sample_002",
    name: "codeforge/task_sample_002",
    schema_version: "1.4",
    package_path: "generated_tasks/task_sample_002/harbor_task",
    package_hash: "6f1a4b7d0e9c2f5a8b1d4e7c0f3a6b9d2e5c8f1a4b7d0e3c6f9a2b5d8e1c4f7a",
    combined_patch_sha256: "2b5d8e1c4f7a0b3d6e9c2f5a8b1d4e7c0f3a6b9d2e5c8f1a4b7d0e3c6f9a2b5d",
    verification_targets: ["tests/checkout/test_totals.py::test_rounding"],
    generated_at: "2026-01-14T10:28:00+00:00",
    lint_status: "passed",
    lint_findings: [],
    execution_status: "not_run",
    reward: null,
    logs: [],
    lint_detail: "Harbor lint completed with no findings",
    linted_at: "2026-01-14T10:28:30+00:00",
    source: "sample",
  },
];

const sampleReports = [
  {
    task_id: "task_sample_001",
    status: "passed",
    generated_at: "2026-01-14T10:40:00+00:00",
    path: "reports/tasks/task_sample_001.json",
    download_url: "/api/reports/task_sample_001/download",
    body: {
      report_schema_version: 1,
      product: "CodeForge AI",
      task_id: "task_sample_001",
      generated_at: "2026-01-14T10:40:00+00:00",
      status: "passed",
      task: sampleTasks[0],
      repository: sampleRepo,
      candidate: sampleCandidates[0],
      reference: sampleReference,
      tests: sampleTests1,
      execution_summary: sampleTests1.execution,
      validation: sampleValidation1,
      harbor_packages: [samplePackages[0]],
      source: "sample",
    },
    source: "sample",
  },
  {
    task_id: "task_sample_002",
    status: "failed",
    generated_at: "2026-01-14T10:41:00+00:00",
    path: "reports/tasks/task_sample_002.json",
    download_url: "/api/reports/task_sample_002/download",
    body: {
      report_schema_version: 1,
      product: "CodeForge AI",
      task_id: "task_sample_002",
      generated_at: "2026-01-14T10:41:00+00:00",
      status: "failed",
      task: sampleTasks[1],
      repository: sampleRepo,
      candidate: sampleCandidates[1],
      reference: null,
      tests: sampleTests2,
      execution_summary: sampleTests2.execution,
      validation: sampleValidation2,
      harbor_packages: [samplePackages[1]],
      source: "sample",
    },
    source: "sample",
  },
];

const sampleDetails = {
  task_sample_001: { tests: sampleTests1, validation: sampleValidation1, reference: sampleReference },
  task_sample_002: { tests: sampleTests2, validation: sampleValidation2, reference: null },
  task_sample_003: { tests: sampleEmptyTests, validation: sampleValidationEmpty, reference: null },
};

const sampleData = {
  repositories: { items: [sampleRepo], source: "sample" },
  candidates: { items: sampleCandidates, source: "sample" },
  tasks: { items: sampleTasks, source: "sample" },
  packages: { items: samplePackages, source: "sample" },
  reports: { items: sampleReports, source: "sample" },
  tests: sampleTests1,
  validation: sampleValidation1,
  reference: sampleReference,
};
function items(value) {
  if (Array.isArray(value)) return value;
  return Array.isArray(value?.items) ? value.items : [];
}

function repositories() { return items(state.data?.repositories); }
function candidates() { return items(state.data?.candidates); }
function tasks() { return items(state.data?.tasks); }
function packages() { return items(state.data?.packages); }
function reports() { return items(state.data?.reports); }

function activeTasks() {
  const all = tasks();
  if (!state.repositoryId) return all;
  const scoped = all.filter((task) => task.repository_id === state.repositoryId);
  return scoped.length ? scoped : all;
}

function activeRepository() {
  return repositories().find((repo) => repo.id === state.repositoryId) || repositories()[0] || null;
}

function currentTask() {
  const all = tasks();
  return all.find((task) => task.id === state.taskId) || activeTasks()[0] || all[0] || null;
}

function currentReference() {
  return state.reference;
}

function testData() {
  return state.data?.tests || sampleEmptyTests;
}

function validationRows() {
  return Array.isArray(state.data?.validation?.items) ? state.data.validation.items : [];
}

function gateById(id) {
  return validationRows().find((gate) => gate.id === id) || GATES.find((gate) => gate.id === id) || { id, title: humanize(id), status: "not_run", detail: "" };
}

function testRows(category, phase = "reference") {
  return Array.isArray(testData()[category]) ? testData()[category] : [];
}

function allReferenceRows() {
  return ["feature", "regression", "negative"].flatMap((category) =>
    testRows(category).map((row) => ({ ...row, category })),
  );
}

function baselineRows() {
  return testRows("baseline").map((row) => ({ ...row, category: "baseline" }));
}

function rowCounts(rows) {
  const counts = { total: rows.length, passed: 0, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0, running: 0 };
  rows.forEach((row) => {
    const key = row.status || "not_run";
    counts[key] = (counts[key] || 0) + 1;
  });
  return counts;
}

function aggregateRowStatus(rows) {
  if (!rows.length) return "not_run";
  if (rows.some((row) => row.status === "infrastructure_error")) return "infrastructure_error";
  if (rows.some((row) => row.status === "timeout")) return "timeout";
  if (rows.some((row) => row.status === "failed")) return "failed";
  if (rows.some((row) => row.status === "running")) return "running";
  if (rows.every((row) => row.status === "passed")) return "passed";
  return "not_run";
}

function aggregateGateStatus(gates) {
  if (!gates.length) return "not_run";
  if (gates.some((gate) => gate.status === "failed")) return "failed";
  if (gates.some((gate) => gate.status === "running")) return "running";
  if (gates.every((gate) => gate.status === "passed")) return "passed";
  return "not_run";
}

function packageFor(taskId) {
  return packages().find((pkg) => pkg.task_id === taskId) || null;
}

function reportFor(taskId) {
  return reports().find((record) => record.task_id === taskId) || null;
}

function reportBody(record) {
  if (!record) return null;
  return record.body || record;
}

function selectedCandidate() {
  return candidates().find((candidate) => candidate.id === state.candidateId) || candidates()[0] || null;
}

function executionStatus(task) {
  return task?.execution_status || "not_run";
}

function validationStatus() {
  return state.data?.validation?.status || aggregateGateStatus(validationRows());
}

function pageHead(title, copy, actions = "") {
  return `<header class="page-head"><div><h1>${esc(title)}</h1><p>${esc(copy)}</p></div>${actions ? `<div class="page-actions">${actions}</div>` : ""}</header>`;
}

function emptyState(title, copy, iconName = "info", action = "") {
  return `<div class="empty-state"><span class="empty-state-icon">${icon(iconName)}</span><strong>${esc(title)}</strong><p>${esc(copy)}</p>${action}</div>`;
}

function callout(kind, body, iconName = "info") {
  return `<div class="callout callout-${kind}">${icon(iconName)}<div>${body}</div></div>`;
}

function statusKey() {
  const entries = [
    ["passed", "Passed"],
    ["failed", "Failed"],
    ["timeout", "Timed out"],
    ["infrastructure_error", "Infrastructure"],
    ["not_run", "Not run"],
    ["blocked", "Blocked"],
  ];
  return `<div class="status-key">${entries.map(([status, label]) => `<span class="status-key-item"><span class="dot ${badgeDot(badgeTone(status))}"></span>${esc(label)}</span>`).join("")}</div>`;
}

function stat(label, value, note = "", tone = "") {
  return `<div class="stat"><span class="stat-label">${esc(label)}</span><span class="stat-value">${value}</span><span class="stat-note ${tone}">${note}</span></div>`;
}

function barChart(rows, total) {
  if (!rows.length) return `<p class="bar-empty">No records available.</p>`;
  const denominator = Math.max(Number(total) || 0, ...rows.map((row) => Number(row.value) || 0), 1);
  return `<div class="bars">${rows.map((row) => {
    const width = Math.max(0, Math.min(100, ((Number(row.value) || 0) / denominator) * 100));
    return `<div class="bar-row"><span class="bar-label"><span class="dot ${badgeDot(badgeTone(row.status || "neutral"))}"></span><span>${esc(row.label)}</span></span><span class="bar-track"><span class="bar-fill is-${row.tone || "success"}" style="width:${width}%"></span></span><span class="bar-count">${row.value}</span></div>`;
  }).join("")}</div>`;
}

function meterRow(label, value, max = 100) {
  const width = Math.max(0, Math.min(100, (Number(value) || 0) / (Number(max) || 100) * 100));
  return `<div class="meter-row"><span class="meter-label">${esc(label)}</span><span class="meter-track"><span class="meter-fill" style="width:${width}%"></span></span><span class="meter-value">${value ?? "—"}</span></div>`;
}

function taskPicker(label = "Active task") {
  const tasksList = activeTasks();
  const selected = currentTask();
  return `<label class="select-wrap"><span class="sr-only">${esc(label)}</span><select id="task-select" aria-label="${esc(label)}">${tasksList.length ? tasksList.map((task) => `<option value="${esc(task.id)}" ${task.id === selected?.id ? "selected" : ""}>${esc(task.title)}</option>`).join("") : `<option>No tasks available</option>`}</select></label>`;
}

function endpointBanners() {
  const messages = [...state.endpointErrors, ...state.detailErrors];
  if (!messages.length) return "";
  return callout("warning", `<strong>Some records could not be loaded.</strong><ul>${messages.map((message) => `<li>${esc(message)}</li>`).join("")}</ul>`, "warning");
}

function patchBlock(patch, label = "Implementation patch") {
  if (!patch) return emptyState("No patch stored", "Extract the reference to create a solution patch.", "code");
  const lines = String(patch).split(/\r?\n/);
  return `<div class="code-label"><strong>${esc(label)}</strong><span>${lines.length} lines</span></div><pre class="code-block patch is-tall" aria-label="${esc(label)}">${lines.map((line) => {
    const cls = line.startsWith("+") && !line.startsWith("+++") ? "is-add" : line.startsWith("-") && !line.startsWith("---") ? "is-del" : line.startsWith("@@") ? "is-hunk" : line.startsWith("diff ") || line.startsWith("index ") || line.startsWith("---") || line.startsWith("+++") ? "is-meta" : "";
    return `<span class="patch-line ${cls}">${esc(line) || " "}</span>`;
  }).join("")}</pre>`;
}

function checkList(checks, emptyCopy = "No checks recorded.") {
  if (!Array.isArray(checks) || !checks.length) return `<p class="panel-note">${esc(emptyCopy)}</p>`;
  return `<ul class="check-list">${checks.map((check) => `<li><span class="check-mark ${check.passed ? "is-pass" : "is-fail"}">${icon(check.passed ? "check" : "x")}</span><span><strong class="mono">${esc(check.name)}</strong>${check.detail ? ` · ${esc(check.detail)}` : ""}</span></li>`).join("")}</ul>`;
}

function simpleList(entries) {
  if (!entries.length) return `<p class="panel-note">Nothing recorded.</p>`;
  return `<ul class="list">${entries.map((entry) => `<li><span class="list-copy">${entry.html || esc(entry.text)}</span>${entry.aside ? `<span class="list-aside">${entry.aside}</span>` : ""}</li>`).join("")}</ul>`;
}

function detailsGrid(entries) {
  return `<dl class="detail-grid">${entries.filter(Boolean).map(([label, value, mono]) => `<div class="kv"><dt>${esc(label)}</dt><dd class="${mono ? "mono" : ""}">${value}</dd></div>`).join("")}</dl>`;
}

function statusIcon(status) {
  if (["passed", "validated", "selected", "strong"].includes(status)) return "check";
  if (["failed", "rejected"].includes(status)) return "x";
  if (["timeout", "infrastructure_error"].includes(status)) return "warning";
  if (["running", "analyzing"].includes(status)) return "activity";
  return "clock";
}

function validationBadge() {
  const status = validationStatus();
  return statusBadge(status, status === "not_run" ? "Validation not run" : `Validation ${statusLabel(status).toLowerCase()}`);
}

function qualityScore(value) {
  return Number.isFinite(Number(value)) ? `${Math.round(Number(value))}` : "—";
}

function reportDownloadUrl(record, format = "json") {
  if (!record) return "#";
  return `/api/reports/${encodeURIComponent(record.task_id)}/download?format=${encodeURIComponent(format)}`;
}

function downloadReport(taskId, format = "json") {
  if (!taskId) return;
  const link = document.createElement("a");
  link.href = reportDownloadUrl({ task_id: taskId }, format);
  link.download = "";
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setMessage(`Export started · ${format.toUpperCase()}`, "");
}
function emptyTests() {
  return { feature: [], regression: [], negative: [], baseline: [], execution: null, prepared_at: null, source: "pipeline" };
}

function emptyValidation() {
  return { items: [], status: "not_run", source: "pipeline" };
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { Accept: "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
  });
  const text = await response.text();
  let body = null;
  try { body = text ? JSON.parse(text) : null; } catch { body = text; }
  if (!response.ok) {
    const error = new Error(body?.error?.message || `${response.status} ${response.statusText}`);
    error.status = response.status;
    error.code = body?.error?.code;
    error.details = body?.error?.details;
    throw error;
  }
  return body;
}

async function load() {
  if (window.CODEFORGE_DEMO) {
    state.meta = sampleMeta;
    state.data = sampleData;
    state.repositoryId = sampleRepo.id;
    state.taskId = sampleTasks[0].id;
    state.candidateId = sampleCandidates[0].id;
    state.selected = new Set(sampleCandidates.filter((candidate) => candidate.selection_state === "selected").map((candidate) => candidate.id));
    state.loading = false;
    state.error = null;
    state.endpointErrors = [];
    state.detailErrors = [];
    render();
    return;
  }

  state.loading = true;
  state.error = null;
  state.endpointErrors = [];
  render();

  // The repository picker is rendered by renderShell(), so it may still hold its placeholder text on the first load.
  let repositoryId = state.repositoryId || "";
  const requests = [
    ["meta", () => api("/api/meta")],
    ["repositories", () => api("/api/repositories")],
    ["candidates", () => api(`/api/candidates?repository_id=${encodeURIComponent(repositoryId)}`)],
    ["tasks", () => api("/api/tasks")],
    ["packages", () => api("/api/harbor/packages")],
    ["reports", () => api("/api/reports")],
  ];
  const settled = await Promise.allSettled(requests.map(([, request]) => request()));
  const values = {};
  const labels = requests.map(([label]) => label);
  settled.forEach((result, index) => {
    if (result.status === "fulfilled") values[labels[index]] = result.value;
    else state.endpointErrors.push(`${labels[index]}: ${result.reason?.message || "unavailable"}`);
  });

  if (!values.meta) {
    state.loading = false;
    state.error = "The API did not return runtime metadata. Confirm the FastAPI server is running and this page is served from the same origin.";
    render();
    return;
  }

  const previous = state.data || {};
  state.meta = values.meta;
  state.data = {
    repositories: values.repositories || previous.repositories || { items: [] },
    candidates: values.candidates || previous.candidates || { items: [] },
    tasks: values.tasks || previous.tasks || { items: [] },
    packages: values.packages || previous.packages || { items: [] },
    reports: values.reports || previous.reports || { items: [] },
    tests: previous.tests || emptyTests(),
    validation: previous.validation || emptyValidation(),
  };

  const repoList = repositories();
  if (!repositoryId || !repoList.some((repo) => repo.id === repositoryId)) repositoryId = repoList[0]?.id || repositoryId;
  state.repositoryId = repositoryId;

  if (values.repositories && state.data.candidates && state.data.candidates.source !== "sample") {
    const requested = requests[2][1] && repositoryId;
    if (requested) {
      const current = state.data.candidates.items || [];
      if (current.some((candidate) => candidate.repository_id !== repositoryId)) {
        try { state.data.candidates = await api(`/api/candidates?repository_id=${encodeURIComponent(repositoryId)}`); }
        catch (error) { state.endpointErrors.push(`candidates: ${error.message}`); }
      }
    }
  }

  state.selected = new Set(candidates().filter((candidate) => candidate.selection_state === "selected").map((candidate) => candidate.id));
  if (!state.candidateId || !candidates().some((candidate) => candidate.id === state.candidateId)) state.candidateId = candidates()[0]?.id || null;
  const taskList = activeTasks();
  if (!state.taskId || !tasks().some((task) => task.id === state.taskId)) {
    // Open on a fully validated task when one exists; failures stay visible in history and the explorer.
    const landing = taskList.find((task) => task.status === "validated") || taskList[0] || tasks()[0];
    state.taskId = landing?.id || null;
  }
  if (state.taskId) await loadTaskDetails(state.taskId);
  state.loading = false;
  render();
}

async function loadTaskDetails(taskId) {
  if (!taskId) return;
  if (window.CODEFORGE_DEMO) {
    const detail = sampleDetails[taskId] || { tests: emptyTests(), validation: sampleValidationEmpty, reference: null };
    state.data.tests = detail.tests;
    state.data.validation = detail.validation;
    state.reference = detail.reference;
    state.referenceError = null;
    state.detailErrors = [];
    return;
  }
  state.referenceLoading = true;
  state.detailErrors = [];
  const [reference, tests, validation] = await Promise.allSettled([
    api(`/api/tasks/${encodeURIComponent(taskId)}/reference`),
    api(`/api/tests/${encodeURIComponent(taskId)}`),
    api(`/api/validation/${encodeURIComponent(taskId)}`),
  ]);

  if (reference.status === "fulfilled") state.reference = reference.value;
  else {
    state.reference = null;
    if (reference.reason?.status !== 404) state.referenceError = reference.reason?.message || "Reference could not be loaded.";
  }

  if (tests.status === "fulfilled") state.data.tests = tests.value;
  else {
    state.data.tests = emptyTests();
    if (tests.reason?.status !== 404) state.detailErrors.push(`tests: ${tests.reason?.message || "unavailable"}`);
  }

  if (validation.status === "fulfilled") state.data.validation = validation.value;
  else {
    state.data.validation = emptyValidation();
    if (validation.reason?.status !== 404) state.detailErrors.push(`validation: ${validation.reason?.message || "unavailable"}`);
  }
  state.referenceLoading = false;
}

async function chooseTask(taskId) {
  if (!taskId) return;
  state.taskId = taskId;
  state.detailLoading = true;
  state.reference = null;
  state.referenceError = null;
  state.detailErrors = [];
  state.data.tests = emptyTests();
  state.data.validation = emptyValidation();
  render();
  await loadTaskDetails(taskId);
  state.detailLoading = false;
  render();
}

function setMessage(text, kind = "") {
  state.message = text;
  state.messageKind = kind;
  const statusText = document.getElementById("status-text");
  if (statusText) statusText.textContent = text || ROUTES[state.route]?.title || "Ready";
  const mark = document.querySelector(".status-mark");
  if (mark) {
    mark.style.background = kind === "error" ? "var(--danger)" : kind === "ok" ? "var(--success)" : kind === "warning" ? "var(--warning)" : "var(--gold)";
  }
  if (text && ["ok", "error", "warning"].includes(kind)) toast(text, kind);
}

function toast(text, kind = "info") {
  const region = document.getElementById("toast-region");
  if (!region) return;
  const node = document.createElement("div");
  node.className = `toast is-${kind}`;
  node.innerHTML = `${icon(kind === "ok" ? "check" : kind === "error" ? "x" : kind === "warning" ? "warning" : "info")}<span>${esc(text)}</span>`;
  region.appendChild(node);
  window.setTimeout(() => {
    node.style.opacity = "0";
    node.style.transform = "translateY(4px)";
    window.setTimeout(() => node.remove(), 180);
  }, 4200);
}

function syncRepositorySelect() {
  const select = document.getElementById("repository-select");
  if (!select) return;
  const repoList = repositories();
  if (!repoList.length) {
    select.innerHTML = `<option>No repository</option>`;
    select.disabled = true;
    return;
  }
  const selected = repoList.find((repo) => repo.id === state.repositoryId)?.id || repoList[0].id;
  select.innerHTML = repoList.map((repo) => `<option value="${esc(repo.id)}" ${repo.id === selected ? "selected" : ""}>${esc(repo.name)}</option>`).join("");
  select.value = selected;
  select.disabled = Boolean(window.CODEFORGE_DEMO);
  select.title = window.CODEFORGE_DEMO ? "Repository switching is disabled in sample mode" : "Active repository";
}

function renderShell() {
  const route = ROUTES[state.route] || ROUTES.dashboard;
  document.title = `CodeForge AI — ${route.title}`;
  const group = document.getElementById("breadcrumb-group");
  const page = document.getElementById("breadcrumb-page");
  if (group) group.textContent = route.group;
  if (page) page.textContent = route.title;
  document.querySelectorAll("#primary-nav a[data-route]").forEach((link) => {
    if (link.dataset.route === state.route) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });

  const repo = activeRepository();
  const workspaceName = document.getElementById("workspace-name");
  const workspaceDetail = document.getElementById("workspace-detail");
  if (workspaceName) workspaceName.textContent = repo?.name || (state.loading ? "Connecting…" : "No repository");
  if (workspaceDetail) workspaceDetail.textContent = repo ? `baseline ${shortSha(repo.baseline_commit)}` : "No baseline pinned";

  const meta = state.meta;
  const runtime = meta?.runtime;
  const sidebarMeta = document.getElementById("sidebar-meta");
  if (sidebarMeta) sidebarMeta.textContent = `v${meta?.version || "—"} · Harbor ${meta?.harbor_version || "—"}`;
  const statusRuntime = document.getElementById("status-runtime");
  if (statusRuntime) statusRuntime.textContent = `${window.CODEFORGE_DEMO ? "Sample" : "API"} · v${meta?.version || "—"} · Harbor ${meta?.harbor_version || "—"}`;

  const mode = document.getElementById("data-mode-badge");
  if (mode) {
    if (window.CODEFORGE_DEMO) mode.outerHTML = statusBadge("sample", "Sample data", "");
    else if (state.loading) mode.outerHTML = statusBadge("running", "Connecting", "");
    else if (state.error) mode.outerHTML = statusBadge("failed", "Offline", "");
    else mode.outerHTML = statusBadge("passed", "Live data", "");
  }

  const navDot = document.getElementById("nav-status-dot");
  const navStatus = document.getElementById("nav-status");
  if (navDot && navStatus) {
    if (window.CODEFORGE_DEMO) {
      navDot.className = "dot dot-warn";
      navStatus.textContent = "Sample workspace";
    } else if (state.error) {
      navDot.className = "dot dot-danger";
      navStatus.textContent = "Backend unavailable";
    } else if (state.loading) {
      navDot.className = "dot dot-running";
      navStatus.textContent = "Connecting to API";
    } else {
      navDot.className = "dot dot-ok";
      navStatus.textContent = "Backend connected";
    }
  }

  const demoBanner = document.getElementById("demo-banner");
  if (demoBanner) demoBanner.hidden = !window.CODEFORGE_DEMO;

  const statusText = document.getElementById("status-text");
  if (statusText) statusText.textContent = state.message || (state.loading ? "Loading workspace state" : state.error ? "Backend unavailable" : `${route.title} ready`);
  const mark = document.querySelector(".status-mark");
  if (mark) mark.style.background = state.error ? "var(--danger)" : state.loading ? "var(--gold-light)" : "var(--success)";
  syncRepositorySelect();
}

function loadingView() {
  return `${pageHead("Loading workspace", "Reading repository identity, tasks, reports, and runtime state from the API.")}
    <div class="stack-lg">
      <div class="stat-strip">${[1, 2, 3, 4, 5].map(() => `<div class="stat"><div class="skeleton skeleton-line is-short"></div><div class="skeleton skeleton-line"></div></div>`).join("")}</div>
      <div class="split-main">
        <div class="stack">${[1, 2, 3].map(() => `<div class="panel"><div class="panel-body"><div class="skeleton skeleton-card"></div></div></div>`).join("")}</div>
        <div class="stack">${[1, 2].map(() => `<div class="panel"><div class="panel-body"><div class="skeleton skeleton-card"></div></div></div>`).join("")}</div>
      </div>
    </div>`;
}

function errorView() {
  return `${pageHead("Backend unavailable", "The interface is refusing to render unsupported state because the API could not be reached.")}
    <div class="stack">
      ${callout("error", `<strong>${esc(state.error)}</strong><p>No numbers, statuses, or execution evidence have been substituted.</p>`, "warning")}
      <div><button class="btn btn-primary" type="button" data-action="retry">${icon("refresh")} Retry connection</button></div>
    </div>`;
}

function viewFor(route) {
  return (VIEWS[route] || VIEWS.dashboard)();
}

function enhanceTables(root = document) {
  root.querySelectorAll("table.data-table").forEach((table) => {
    const headers = Array.from(table.querySelectorAll("thead th")).map((th) => th.textContent.trim());
    table.querySelectorAll("tbody tr").forEach((row) => {
      Array.from(row.children).forEach((cell, index) => {
        if (cell.tagName !== "TD" || cell.hasAttribute("colspan") || cell.hasAttribute("data-label")) return;
        const label = headers[index] || "";
        if (label) cell.dataset.label = label;
      });
    });
  });
}

function render() {
  renderShell();
  const main = document.getElementById("main-content");
  if (!main) return;
  const focused = document.activeElement?.closest?.("[data-bind]");
  const focusBinding = focused?.dataset.bind || null;
  const focusValue = focused?.value;
  const selectionStart = focused?.selectionStart ?? null;
  const selectionEnd = focused?.selectionEnd ?? null;
  main.setAttribute("aria-busy", state.loading ? "true" : "false");
  if (state.loading) main.innerHTML = loadingView();
  else if (state.error) main.innerHTML = errorView();
  else {
    main.innerHTML = viewFor(state.route);
    const header = main.querySelector(".page-head");
    const banners = endpointBanners();
    if (header && banners) header.insertAdjacentHTML("afterend", `<div class="stack-sm">${banners}</div>`);
  }
  hydrateIcons(main);
  enhanceTables(main);
  restoreBindings(main, focusBinding, focusValue, selectionStart, selectionEnd);
  mountAnalyticsCharts();
}

function bindValue(binding) {
  const map = {
    query: state.query,
    category: state.category,
    "task-query": state.taskQuery,
    "task-status": state.taskStatus,
    "task-quality": state.taskQuality,
    "task-sort": state.taskSort,
    "exec-query": state.executionQuery,
    "exec-status": state.executionStatus,
  };
  return map[binding];
}

// Filters re-render the whole view; without this the controls would forget what the user picked.
function restoreBindings(main, focusBinding, focusValue, selectionStart, selectionEnd) {
  main.querySelectorAll("[data-bind]").forEach((control) => {
    const value = bindValue(control.dataset.bind);
    if (value !== undefined) control.value = value;
  });
  if (!focusBinding) return;
  const next = main.querySelector(`[data-bind="${focusBinding}"]`);
  if (!next) return;
  if (focusValue !== undefined) next.value = focusValue;
  next.focus({ preventScroll: true });
  if (selectionStart !== null && next.setSelectionRange) next.setSelectionRange(selectionStart, selectionEnd);
}

function routeFromHash() {
  const route = window.location.hash.replace(/^#\/?/, "").split("?")[0];
  return ROUTES[route] ? route : "dashboard";
}

function navigate(route) {
  if (!ROUTES[route]) route = "dashboard";
  if (window.location.hash === `#/${route}`) {
    state.route = route;
    render();
  } else {
    window.location.hash = `#/${route}`;
  }
  closeSidebar();
}

function closeSidebar() {
  document.body.classList.remove("sidebar-open");
}

function syncSidebarToggle() {
  const collapsed = document.body.classList.contains("sidebar-collapsed");
  document.querySelectorAll('.sidebar-toggle').forEach((button) => {
    button.setAttribute("aria-label", collapsed ? "Expand navigation" : "Collapse navigation");
    button.setAttribute("title", collapsed ? "Expand navigation" : "Collapse navigation");
    button.setAttribute("aria-expanded", collapsed ? "false" : "true");
  });
}
function commandItems() {
  const query = state.commandQuery.trim().toLowerCase();
  const matches = (value) => !query || String(value || "").toLowerCase().includes(query);
  const routeItems = Object.entries(ROUTES)
    .filter(([id, route]) => matches(id) || matches(route.title) || matches(route.group) || matches(route.subtitle))
    .map(([id, route]) => ({ kind: "route", id, title: route.title, subtitle: route.subtitle, meta: route.group, icon: route.icon, route: id }));
  const taskItems = activeTasks()
    .filter((task) => matches(task.title) || matches(task.id) || matches(task.category) || matches(task.status) || matches(task.repository_id))
    .slice(0, query ? 12 : 6)
    .map((task) => ({ kind: "task", id: task.id, title: task.title, subtitle: `${task.id} · ${task.category || "uncategorised"}`, meta: statusLabel(task.status), icon: "file", taskId: task.id }));
  const actionItems = query ? [] : [{ kind: "action", id: "refresh", title: "Refresh workspace", subtitle: "Re-read API collections and selected task evidence", meta: "Action", icon: "refresh", action: "refresh" }];
  return [...routeItems, ...actionItems, ...taskItems];
}

function renderCommandResults() {
  const root = document.getElementById("command-results");
  if (!root) return;
  const items = commandItems();
  if (!items.length) {
    root.innerHTML = `<div class="command-empty">No page, task, or identifier matches “${esc(state.commandQuery)}”.</div>`;
    return;
  }
  if (state.commandIndex >= items.length) state.commandIndex = 0;
  const groups = [
    { key: "route", label: "Pages" },
    { key: "action", label: "Actions" },
    { key: "task", label: "Tasks in workspace" },
  ];
  root.innerHTML = groups.map((group) => {
    const groupItems = items.map((item, index) => ({ ...item, index })).filter((item) => item.kind === group.key);
    if (!groupItems.length) return "";
    return `<div class="command-group-label">${group.label}</div>${groupItems.map((item) => {
      const action = item.kind === "route" ? "palette-route" : item.kind === "task" ? "palette-task" : "palette-action";
      return `<button class="command-item ${item.index === state.commandIndex ? "is-active" : ""}" type="button" data-action="${action}" ${item.route ? `data-route="${esc(item.route)}"` : ""} ${item.taskId ? `data-task-id="${esc(item.taskId)}"` : ""} ${item.action ? `data-command="${esc(item.action)}"` : ""} data-command-index="${item.index}">
        <span class="command-item-icon">${icon(item.icon || "file")}</span>
        <span class="command-item-copy"><strong>${esc(item.title)}</strong><small>${esc(item.subtitle)}</small></span>
        <span class="mono">${esc(item.meta)}</span>
      </button>`;
    }).join("")}`;
  }).join("");
}

function openCommand() {
  const dialog = document.getElementById("command-dialog");
  const input = document.getElementById("command-input");
  if (!dialog || !input) return;
  state.commandQuery = "";
  state.commandIndex = 0;
  input.value = "";
  renderCommandResults();
  if (!dialog.open) dialog.showModal();
  input.focus();
}

function closeCommand() {
  const dialog = document.getElementById("command-dialog");
  if (dialog?.open) dialog.close();
}

function moveCommand(direction) {
  const items = commandItems();
  if (!items.length) return;
  state.commandIndex = (state.commandIndex + direction + items.length) % items.length;
  renderCommandResults();
  document.querySelector(".command-item.is-active")?.scrollIntoView({ block: "nearest" });
}

function openLog(testId, phase = "reference") {
  const row = [...allReferenceRows(), ...baselineRows()].find((item) => item.id === testId);
  const task = currentTask();
  const dialog = document.getElementById("log-dialog");
  state.log = {
    testId,
    phase,
    title: row?.name || testId,
    meta: `${task?.id || "no task"} · ${phase} · ${row?.file || "saved test log"}`,
    raw: "",
    error: null,
  };
  renderLogDialog();
  if (dialog && !dialog.open) dialog.showModal();
  if (window.CODEFORGE_DEMO) {
    state.log.error = "Sample mode does not contain stored execution logs.";
    renderLogDialog();
    return;
  }
  loadLog();
}

async function loadLog() {
  const task = currentTask();
  if (!task || !state.log.testId) return;
  const content = document.getElementById("log-content");
  if (content) content.textContent = "Loading saved log…";
  try {
    const response = await fetch(`/api/tasks/${encodeURIComponent(task.id)}/logs/${encodeURIComponent(state.log.testId)}?phase=${encodeURIComponent(state.log.phase)}`, { headers: { Accept: "text/plain" } });
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    state.log.raw = await response.text();
    state.log.error = null;
  } catch (error) {
    state.log.error = error.message || "The saved log could not be loaded.";
  }
  renderLogDialog();
}

function classifyLogLine(line) {
  if (/(^|\s)(FAILED|ERROR|Traceback|AssertionError|Exception)(\s|:|$)/.test(line) || /^\s*E\s+/.test(line)) return "is-error";
  if (/warning|deprecation/i.test(line)) return "is-warn";
  if (/\bpassed\b/i.test(line)) return "is-pass";
  if (/^=+.*=+$/.test(line) || /^_{2,}/.test(line)) return "is-meta";
  return "is-dim";
}

function renderLogDialog() {
  const title = document.getElementById("log-title");
  const meta = document.getElementById("log-meta");
  const content = document.getElementById("log-content");
  if (title) title.textContent = state.log.title;
  if (meta) meta.textContent = state.log.meta;
  if (!content) return;
  if (state.log.error) {
    content.innerHTML = `<span class="log-line is-warn">${esc(state.log.error)}</span>`;
    return;
  }
  if (!state.log.raw) {
    content.textContent = "No log content loaded.";
    return;
  }
  content.innerHTML = state.log.raw.split(/\r?\n/).map((line) => `<span class="log-line ${classifyLogLine(line)}">${esc(line) || " "}</span>`).join("");
}

function closeLog() {
  const dialog = document.getElementById("log-dialog");
  if (dialog?.open) dialog.close();
}

async function copyText(text, successMessage = "Copied to clipboard") {
  if (!text) {
    setMessage("Nothing to copy", "warning");
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    setMessage(successMessage, "ok");
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try { document.execCommand("copy"); setMessage(successMessage, "ok"); }
    catch { setMessage("Clipboard access was denied", "error"); }
    area.remove();
  }
}
function taskStatusDistribution(rows) {
  const source = { validated: 0, failed: 0, generated: 0, draft: 0 };
  rows.forEach((task) => { if (source[task.status] !== undefined) source[task.status] += 1; });
  return [
    { label: "Validated", value: source.validated, status: "validated", tone: "success" },
    { label: "Failed", value: source.failed, status: "failed", tone: "danger" },
    { label: "Generated", value: source.generated, status: "generated", tone: "info" },
    { label: "Draft", value: source.draft, status: "draft", tone: "muted" },
  ];
}

function qualityDistribution(rows) {
  const counts = { strong: 0, weak: 0, rejected: 0, not_assessed: 0 };
  rows.forEach((task) => {
    const value = task.quality?.classification || "not_assessed";
    counts[value] = (counts[value] || 0) + 1;
  });
  return [
    { label: "Strong", value: counts.strong, status: "strong", tone: "success" },
    { label: "Weak", value: counts.weak, status: "weak", tone: "warning" },
    { label: "Rejected", value: counts.rejected, status: "rejected", tone: "danger" },
    { label: "Not assessed", value: counts.not_assessed, status: "not_assessed", tone: "muted" },
  ];
}

function executionDistribution(rows) {
  const counts = { passed: 0, failed: 0, timeout: 0, infrastructure_error: 0, not_run: 0, skipped: 0 };
  rows.forEach((task) => {
    const value = executionStatus(task);
    counts[value] = (counts[value] || 0) + 1;
  });
  return [
    { label: "Passed", value: counts.passed, status: "passed", tone: "success" },
    { label: "Failed", value: counts.failed, status: "failed", tone: "danger" },
    { label: "Timed out", value: counts.timeout, status: "timeout", tone: "warning" },
    { label: "Infrastructure", value: counts.infrastructure_error, status: "infrastructure_error", tone: "infra" },
    { label: "Not run", value: counts.not_run, status: "not_run", tone: "muted" },
  ];
}

const ANALYTICS_RANGES = [7, 30, 90];
const DAY_MS = 86400000;

function utcDayStart(value) {
  if (!value) return null;
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  return Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate());
}

function shortDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleDateString("en-GB", { timeZone: "UTC", day: "numeric", month: "short" });
}

function taskGenerationSeries(rows, days) {
  const today = utcDayStart(new Date());
  if (today === null) return [];
  const buckets = new Map();
  for (let stamp = today - (days - 1) * DAY_MS; stamp <= today; stamp += DAY_MS) {
    buckets.set(new Date(stamp).toISOString().slice(0, 10), 0);
  }
  rows.forEach((task) => {
    const day = utcDayStart(task.generated_at);
    if (day === null) return;
    const key = new Date(day).toISOString().slice(0, 10);
    if (buckets.has(key)) buckets.set(key, buckets.get(key) + 1);
  });
  return Array.from(buckets, ([date, count]) => ({ date, count }));
}

function axisTicks(maxValue) {
  const max = Math.max(Number(maxValue) || 0, 1);
  const steps = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000];
  const step = steps.find((candidate) => candidate >= max / 4) || Math.ceil(max / 4000) * 1000;
  const top = Math.ceil(max / step) * step;
  const ticks = [];
  for (let value = 0; value <= top; value += step) ticks.push(value);
  return ticks;
}

function xLabelIndices(length, limit) {
  if (length <= limit) return Array.from({ length }, (_, index) => index);
  const indices = new Set([0, length - 1]);
  for (let slot = 1; slot < limit - 1; slot += 1) {
    indices.add(Math.round((slot * (length - 1)) / (limit - 1)));
  }
  return Array.from(indices).sort((a, b) => a - b);
}

function generationLineChart(rows, days, width) {
  const series = taskGenerationSeries(rows, days);
  const total = series.reduce((sum, point) => sum + point.count, 0);
  const missing = rows.filter((task) => utcDayStart(task.generated_at) === null).length;

  if (!rows.length) {
    if (state.endpointErrors.some((message) => message.startsWith("tasks:"))) {
      return `<div class="chart-empty"><span class="chart-empty-title">Task records could not be loaded</span><span class="chart-empty-copy">The tasks endpoint failed, so generation activity is unavailable. Other dashboard sections may still be usable.</span><button class="btn btn-small" data-action="refresh">${icon("refresh")} Retry</button></div>`;
    }
    return emptyState("No generation activity", "No task records exist yet. Generate tasks from discovery candidates to populate this chart.", "layers");
  }

  if (!total) {
    const copy = missing
      ? `${missing} task record${missing === 1 ? "" : "s"} have no usable generation timestamp.`
      : "No tasks fall inside this window. Widen the range to check earlier records.";
    const widen = days < 90 ? `<button class="btn btn-small" data-action="analytics-range" data-range="90">${icon("arrowRight")} Show 90 days</button>` : "";
    return `<div class="chart-empty"><span class="chart-empty-title">No tasks generated in the last ${days} days</span><span class="chart-empty-copy">${esc(copy)}</span>${widen}</div>`;
  }

  const height = width < 480 ? 192 : 222;
  const pad = { top: 18, right: 14, bottom: 30, left: 34 };
  const plotWidth = Math.max(10, width - pad.left - pad.right);
  const plotHeight = height - pad.top - pad.bottom;
  const ticks = axisTicks(Math.max(...series.map((point) => point.count)));
  const yMax = ticks[ticks.length - 1] || 1;
  const xFor = (index) => pad.left + (series.length <= 1 ? plotWidth / 2 : (plotWidth * index) / (series.length - 1));
  const yFor = (value) => pad.top + plotHeight - (value / yMax) * plotHeight;
  const points = series.map((point, index) => ({ ...point, x: xFor(index), y: yFor(point.count) }));
  const linePath = points.map((point, index) => `${index ? "L" : "M"}${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(" ");
  const baseline = pad.top + plotHeight;
  const areaPath = `${linePath} L${points[points.length - 1].x.toFixed(1)} ${baseline} L${points[0].x.toFixed(1)} ${baseline} Z`;
  const peak = points.reduce((best, point) => (point.count >= best.count ? point : best), points[0]);
  const labelLimit = width < 480 ? 3 : days <= 7 ? 7 : 6;
  const labelIndices = xLabelIndices(series.length, labelLimit);

  const grid = ticks.map((tick) => {
    const y = yFor(tick);
    return `<line x1="${pad.left}" y1="${y}" x2="${(width - pad.right).toFixed(1)}" y2="${y}" class="chart-grid"/><text x="${pad.left - 7}" y="${(y + 3).toFixed(1)}" text-anchor="end" class="chart-axis">${tick}</text>`;
  }).join("");
  const xLabels = labelIndices.map((index) => {
    const point = points[index];
    const anchor = index === 0 ? "start" : index === points.length - 1 ? "end" : "middle";
    return `<text x="${point.x.toFixed(1)}" y="${height - 8}" text-anchor="${anchor}" class="chart-axis">${esc(shortDate(`${point.date}T00:00:00Z`))}</text>`;
  }).join("");
  const dots = points.filter((point) => point.count > 0).map((point) => {
    const isPeak = point === peak;
    const label = `${shortDate(`${point.date}T00:00:00Z`)}: ${point.count} task${point.count === 1 ? "" : "s"} generated`;
    return `<circle cx="${point.x.toFixed(1)}" cy="${point.y.toFixed(1)}" r="${isPeak ? 4 : 2.6}" class="chart-point${isPeak ? " is-peak" : ""}" tabindex="0" role="img" aria-label="${esc(label)}"><title>${esc(label)}</title></circle>`;
  }).join("");
  const peakLabel = `<text x="${Math.min(Math.max(peak.x, pad.left + 8), width - pad.right - 8).toFixed(1)}" y="${(peak.y - 8).toFixed(1)}" text-anchor="middle" class="chart-peak-label">${peak.count}</text>`;
  const summary = `Task generation per day for the last ${days} days. ${total} task${total === 1 ? "" : "s"} recorded.`;
  const caption = `${total} task${total === 1 ? "" : "s"} in this window · grouped by UTC day${missing ? ` · ${missing} without a timestamp excluded` : ""}`;

  return `<figure class="chart-figure">
    <svg class="chart-svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" role="img" aria-label="${esc(summary)}">
      <g aria-hidden="true">${grid}</g>
      <path d="${areaPath}" class="chart-area" aria-hidden="true"></path>
      <path d="${linePath}" class="chart-line" aria-hidden="true"></path>
      <g>${dots}${peakLabel}</g>
      <g aria-hidden="true">${xLabels}<text x="${pad.left}" y="${pad.top - 5}" class="chart-unit">tasks / day</text></g>
    </svg>
    <figcaption class="chart-caption">${esc(caption)}</figcaption>
  </figure>`;
}

function taskStatusSlices(rows) {
  const counts = { validated: 0, failed: 0, pending: 0, other: 0 };
  rows.forEach((task) => {
    if (task.status === "validated") counts.validated += 1;
    else if (task.status === "failed") counts.failed += 1;
    else if (task.status === "generated" || task.status === "draft") counts.pending += 1;
    else counts.other += 1;
  });
  return [
    { label: "Validated", hint: "Tasks with stored status validated.", value: counts.validated, tone: "success" },
    { label: "Failed", hint: "Tasks with stored status failed.", value: counts.failed, tone: "danger" },
    { label: "Pending", hint: "Tasks with stored status generated or draft.", value: counts.pending, tone: "info" },
    { label: "Other", hint: "Tasks with any other stored status.", value: counts.other, tone: "muted" },
  ];
}

function taskStatusDonut(rows) {
  if (!rows.length) return emptyState("No status data", "No task records are available, so statuses cannot be counted.", "layers");
  const slices = taskStatusSlices(rows);
  const total = slices.reduce((sum, slice) => sum + slice.value, 0);
  const radius = 62;
  const circumference = 2 * Math.PI * radius;
  const visible = slices.filter((slice) => slice.value > 0);
  let offset = 0;
  const arcs = visible.map((slice) => {
    const length = (slice.value / total) * circumference;
    const gap = visible.length > 1 ? Math.min(2.4, length / 3) : 0;
    const dash = Math.max(0.6, length - gap);
    const description = `${slice.label}: ${slice.value} task${slice.value === 1 ? "" : "s"} (${Math.round((slice.value / total) * 100)}%)`;
    const arc = `<circle cx="84" cy="84" r="${radius}" class="donut-seg is-${slice.tone}" stroke-dasharray="${dash.toFixed(2)} ${circumference.toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" tabindex="0" role="img" aria-label="${esc(description)}"><title>${esc(description)}</title></circle>`;
    offset += length;
    return arc;
  }).join("");
  const legend = slices.map((slice) => {
    const percent = total ? Math.round((slice.value / total) * 100) : 0;
    return `<li class="donut-legend-row" title="${esc(slice.hint)}"><span class="donut-swatch is-${slice.tone}" aria-hidden="true"></span><span class="donut-legend-label">${esc(slice.label)}</span><span class="donut-legend-value">${slice.value}<span class="donut-legend-pct">${percent}%</span></span></li>`;
  }).join("");

  return `<div class="donut-wrap">
    <figure class="donut-figure">
      <svg class="donut-svg" viewBox="0 0 168 168" role="img" aria-label="${esc(`Task status distribution. ${total} generated task${total === 1 ? "" : "s"}: ${slices.map((slice) => `${slice.label} ${slice.value}`).join(", ")}.`)}">
        <circle cx="84" cy="84" r="${radius}" class="donut-track"></circle>
        <g transform="rotate(-90 84 84)">${arcs}</g>
        <text x="84" y="81" text-anchor="middle" class="donut-value">${total}</text>
        <text x="84" y="98" text-anchor="middle" class="donut-label">Generated</text>
      </svg>
    </figure>
    <ul class="donut-legend">${legend}</ul>
  </div>`;
}

function performanceMetrics(rows) {
  if (!rows.length) {
    const labels = ["Total generated", "Successfully validated", "Failed validations", "Completed test runs"];
    return `<div class="metric-grid">${labels.map((label) => `<div class="metric-cell is-empty" title="No task records are available."><span class="metric-label">${esc(label)}</span><span class="metric-value">—</span><span class="metric-note">No data available</span></div>`).join("")}</div>`;
  }
  const ids = new Set(rows.map((task) => task.id));
  const completedRuns = reports().filter((record) => {
    const run = record.body?.tests?.execution;
    if (!ids.has(record.task_id) || !run?.finished_at) return false;
    return !Number.isNaN(new Date(run.finished_at).getTime());
  }).length;
  const validated = rows.filter((task) => task.status === "validated").length;
  const failed = rows.filter((task) => task.status === "failed").length;
  const share = (value) => `${Math.round((value / rows.length) * 100)}% of generated tasks`;
  const cells = [
    { label: "Total generated", value: rows.length, note: `${rows.length} task record${rows.length === 1 ? "" : "s"} in workspace`, title: "Count of task records returned by GET /api/tasks for the active repository." },
    { label: "Successfully validated", value: validated, note: share(validated), title: "Tasks whose stored status is validated." },
    { label: "Failed validations", value: failed, note: share(failed), title: "Tasks whose stored status is failed." },
    { label: "Completed test runs", value: completedRuns, note: completedRuns ? "Report snapshots with a finish time" : "No test-run timestamps recorded", title: "Stored reports whose tests.execution has finished_at, scoped to workspace task IDs." },
  ];
  return `<div class="metric-grid">${cells.map((cell) => `<div class="metric-cell" title="${esc(cell.title)}"><span class="metric-label">${esc(cell.label)}</span><span class="metric-value">${cell.value}</span><span class="metric-note">${esc(cell.note)}</span></div>`).join("")}</div>`;
}

function mountAnalyticsCharts() {
  if (state.route !== "dashboard") return;
  const host = document.getElementById("activity-chart");
  if (!host) return;
  const width = Math.max(220, Math.floor(host.clientWidth || 0) || 320);
  host.innerHTML = generationLineChart(activeTasks(), state.analyticsRange, width);
}

function executionHealthPanel(task) {
  const tests = testData();
  const execution = tests.execution;
  const referenceCounts = rowCounts(allReferenceRows());
  const baselineCounts = rowCounts(baselineRows());
  if (!task) {
    return `<section class="panel"><div class="panel-head"><h2>Execution health</h2></div>${emptyState("No task selected", "Generate a task before a reference or baseline run can be recorded.", "pulse")}</section>`;
  }
  if (state.detailLoading || state.referenceLoading) {
    return `<section class="panel"><div class="panel-head"><h2>Execution health</h2></div><div class="panel-body"><div class="skeleton skeleton-card"></div></div></section>`;
  }
  const body = execution
    ? `<div class="exec-status-line">${statusBadge(execution.status, `Test run ${statusLabel(execution.status).toLowerCase()}`, "badge-lg")}${validationBadge()}</div>
      <div class="meta-line"><span>${esc(formatTimestamp(execution.started_at))}</span><span class="sep">→</span><span>${esc(formatTimestamp(execution.finished_at))}</span><span class="sep">·</span><span>${esc(formatDuration(durationBetween(execution.started_at, execution.finished_at)))}</span></div>
      <div class="run-columns" style="margin-top:12px">
        <div class="run-card"><div class="run-card-head"><h3>Reference</h3>${statusBadge(aggregateRowStatus(allReferenceRows()))}</div><div class="run-numbers"><div class="run-number"><span>Passed</span><strong>${referenceCounts.passed}</strong></div><div class="run-number"><span>Failed</span><strong>${referenceCounts.failed}</strong></div><div class="run-number"><span>Total</span><strong>${referenceCounts.total}</strong></div></div></div>
        <div class="run-card"><div class="run-card-head"><h3>Baseline control</h3>${statusBadge(aggregateRowStatus(baselineRows()))}</div><div class="run-numbers"><div class="run-number"><span>Passed</span><strong>${baselineCounts.passed}</strong></div><div class="run-number"><span>Failed</span><strong>${baselineCounts.failed}</strong></div><div class="run-number"><span>Total</span><strong>${baselineCounts.total}</strong></div></div></div>
      </div>
      ${execution.security_note ? callout("info", esc(execution.security_note), "shield") : ""}
      <div class="panel-foot" style="margin:14px -16px -16px"><button class="btn btn-small" data-action="open-execution" data-task-id="${esc(task.id)}">${icon("pulse")} Open execution monitoring</button></div>`
    : `<div class="exec-status-line">${statusBadge(executionStatus(task))}${validationBadge()}</div>${emptyState("No local execution recorded", "The task has not produced reference or baseline test evidence. No run status has been inferred.", "pulse", `<button class="btn btn-small" data-action="go" data-route="tests">${icon("flask")} Open test plan</button>`)}`;
  return `<section class="panel"><div class="panel-head"><div><h2>Execution health</h2><p>${esc(task.title)}</p></div><div class="panel-head-actions"><button class="btn btn-small" data-action="go" data-route="execution">${icon("arrowRight")} Monitor</button></div></div><div class="panel-body">${body}</div></section>`;
}

function repositoryPanel() {
  const repo = activeRepository();
  if (!repo) return `<section class="panel"><div class="panel-head"><h2>Repository</h2></div>${emptyState("No repository registered", "Add an allowed HTTPS repository to start discovery.", "repo", `<button class="btn btn-small" data-action="go" data-route="repositories">${icon("repo")} Open repositories</button>`)}</section>`;
  const analysis = repo.analysis || {};
  return `<section class="panel"><div class="panel-head"><div><h2>Repository identity</h2><p>${esc(repo.url || "")}</p></div>${statusBadge(repo.analysis_status)}</div><div class="panel-body">${detailsGrid([
    ["Name", esc(repo.name || repo.id), true],
    ["Language", esc(repo.language || "not recorded")],
    ["Baseline commit", esc(shortSha(repo.baseline_commit)), true],
    ["Checked", esc(formatTimestamp(repo.checked_at))],
    ["Modules", esc(analysis.module_count ?? "—")],
    ["Test command", esc(analysis.test_command || "not recorded"), true],
  ])}</div><div class="panel-foot"><button class="btn btn-small" data-action="go" data-route="repositories">${icon("repo")} Repository details</button></div></section>`;
}

function readinessBadge(value, detail = "") {
  if (value === true) return statusBadge("passed", "Available");
  if (value === false) return statusBadge("not_run", "Unavailable");
  return statusBadge("not_assessed", "Unknown");
}

function systemReadinessPanel() {
  const meta = state.meta;
  const runtime = meta?.runtime || {};
  const capabilities = meta?.capabilities || {};
  const rows = [
    ["Harbor CLI", readinessBadge(runtime.cli_installed, runtime.cli_version), runtime.cli_version || "not installed"],
    ["Version match", readinessBadge(runtime.version_matches), runtime.required_version ? `required ${runtime.required_version}` : "no requirement recorded"],
    ["Docker daemon", readinessBadge(runtime.docker_ready), runtime.docker_ready ? "reachable" : runtime.docker_installed === false ? "not installed" : "not reachable"],
    ["Harbor lint", readinessBadge(capabilities.harbor_lint), "package lint"],
    ["Local test execution", readinessBadge(capabilities.local_test_execution_enabled), "arbitrary repository code"],
    ["Harbor execution", readinessBadge(capabilities.harbor_execution), "Oracle trial"],
  ];
  return `<section class="panel"><div class="panel-head"><div><h2>System readiness</h2><p>Runtime capabilities reported by the API.</p></div></div><div class="panel-body">${simpleList(rows.map(([label, badge, detail]) => ({ text: label, aside: badge })))}</div><div class="panel-foot"><span class="panel-note">${esc(runtime.docker_ready ? "Execution services are reachable." : "Disabled capabilities are not presented as ready.")}</span></div></section>`;
}

function reportsTable(rows, limit = 6) {
  const visible = rows.slice(0, limit);
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Status</th><th>Generated</th><th>Action</th></tr></thead><tbody>${visible.length ? visible.map((record) => `<tr><td><span class="primary-cell">${esc(record.task_id)}</span></td><td>${statusBadge(record.status)}</td><td class="nowrap">${esc(formatTimestamp(record.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="select-report" data-task-id="${esc(record.task_id)}">${icon("report")} Open</button></td></tr>`).join("") : `<tr><td colspan="4" class="cell-empty">${emptyState("No reports", "Run validation to create the first JSON report.", "report")}</td></tr>`}</tbody></table></div>`;
}

function recentExecutionTable(rows) {
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Reference-tests gate</th><th>Validation</th><th>Quality</th><th>Generated</th><th>Action</th></tr></thead><tbody>${rows.map((task) => `<tr><td><div class="primary-cell">${esc(task.title)}</div><div class="small dim mono">${esc(task.id)}</div></td><td>${statusBadge(executionStatus(task))}</td><td>${statusBadge(task.status)}</td><td>${qualityBadge(task)}</td><td class="nowrap">${esc(formatTimestamp(task.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="open-execution" data-task-id="${esc(task.id)}">${icon("pulse")} Run detail</button></td></tr>`).join("")}</tbody></table></div>`;
}

function renderDashboard() {
  const allTasks = activeTasks();
  const allCandidates = candidates();
  const task = currentTask();
  const tests = testData();
  const execution = tests.execution;
  const gates = validationRows();
  const passedGates = gates.filter((gate) => gate.status === "passed").length;
  const recorded = allTasks.filter((item) => executionStatus(item) !== "not_run").length;
  const executionPassed = allTasks.filter((item) => executionStatus(item) === "passed").length;
  const failed = allTasks.filter((item) => item.status === "failed").length;
  const validated = allTasks.filter((item) => item.status === "validated").length;
  const strong = allTasks.filter((item) => item.quality?.classification === "strong").length;
  const recentReports = [...reports()].sort((a, b) => new Date(b.generated_at || 0) - new Date(a.generated_at || 0));
  const recentTasks = [...allTasks].sort((a, b) => new Date(b.generated_at || 0) - new Date(a.generated_at || 0)).slice(0, 5);
  const stages = computePipelineStages(task);
  const currentStage = stages.find((stage) => stage.isCurrent) || stages[0];

  return `${pageHead("Dashboard", "A live view of the active workspace. Counts, charts, and states are derived from stored records; unsupported states stay unclaimed.", `${taskPicker()}<button class="btn" data-action="go" data-route="pipeline">${icon("pipeline")} Pipeline</button><button class="btn btn-primary" data-action="run-validation" ${task ? "" : "disabled"}>${icon("play")} Run validation</button>`)}
    <div class="stack-lg">
      <div class="stat-strip">
        ${stat("Generated tasks", `${allTasks.length}`, `${validated} validated · ${failed} failed`)}
        ${stat("Reference-tests gate", `${executionPassed}<span class="muted small"> / ${recorded}</span>`, recorded ? `${recorded} gate verdict(s) recorded` : "No task has a reference-tests verdict", executionPassed === recorded && recorded ? "is-good" : "")}
        ${stat("Candidates", `${allCandidates.length}`, `${state.selected.size} selected for generation`)}
        ${stat("Validation gates", `${passedGates}<span class="muted small"> / 8</span>`, task ? shortSha(task.id) : "No task selected", passedGates === 8 ? "is-good" : failed ? "is-bad" : "")}
        ${stat("Reports", `${recentReports.length}`, recentReports[0] ? `Latest ${formatTimestamp(recentReports[0].generated_at)}` : "No report generated")}
      </div>

      <section class="panel analytics-activity">
        <div class="panel-head">
          <div><h2>Task generation activity</h2><p>Tasks created per UTC day from stored <span class="mono">generated_at</span> timestamps. Window: last ${state.analyticsRange} days.</p></div>
          <div class="panel-head-actions"><div class="segmented" role="group" aria-label="Generation activity window">${ANALYTICS_RANGES.map((days) => `<button type="button" data-action="analytics-range" data-range="${days}" aria-pressed="${state.analyticsRange === days}">${days}D</button>`).join("")}</div></div>
        </div>
        <div class="panel-body"><div class="chart-host" id="activity-chart"><div class="skeleton skeleton-chart" aria-hidden="true"></div></div></div>
      </section>

      <div class="grid-2 analytics-grid">
        <section class="panel">
          <div class="panel-head"><div><h2>Task status distribution</h2><p>Stored statuses, counted once per task. Generated tasks are the total in the centre.</p></div></div>
          <div class="panel-body">${taskStatusDonut(allTasks)}</div>
          <div class="panel-foot"><span class="panel-note">Validated + Failed + Pending + Other = Generated total. Pending covers the stored <span class="mono">generated</span> and <span class="mono">draft</span> states.</span></div>
        </section>
        <section class="panel">
          <div class="panel-head"><div><h2>Task performance overview</h2><p>Real counts from task records and stored report evidence.</p></div></div>
          <div class="panel-body analytics-metrics-body">${performanceMetrics(allTasks)}</div>
          <div class="panel-foot"><span class="panel-note">Completed test runs use report snapshots with an execution finish timestamp, scoped to this workspace.</span></div>
        </section>
      </div>

      <div class="split-main">
        <div class="stack-lg">
          <section class="panel">
            <div class="panel-head"><div><h2>Lifecycle</h2><p>Repository to report. Select a stage to inspect its recorded evidence.</p></div><div class="panel-head-actions"><span class="badge badge-neutral">${esc(currentStage?.title || "No task")}</span><button class="btn btn-small" data-action="go" data-route="pipeline">${icon("arrowRight")} Open pipeline</button></div></div>
            <div class="panel-body-tight">${stages.map((stage) => `<div class="flex-between" style="padding:6px 0;border-bottom:1px solid var(--border)"><span class="cluster"><span class="mono faint">${String(stage.number).padStart(2, "0")}</span><span>${esc(stage.title)}</span></span>${statusBadge(stage.status, stage.statusLabel)}</div>`).join("")}</div>
          </section>

          <div class="grid-2">
            <section class="panel"><div class="panel-head"><div><h2>Task outcomes</h2><p>${allTasks.length} tasks in this workspace.</p></div></div><div class="panel-body">${barChart(taskStatusDistribution(allTasks), allTasks.length)}</div></section>
            <section class="panel"><div class="panel-head"><div><h2>Quality mix</h2><p>Classification from the stored quality assessment.</p></div></div><div class="panel-body">${barChart(qualityDistribution(allTasks), allTasks.length)}</div></section>
          </div>

          <section class="panel">
            <div class="panel-head"><div><h2>Reference-tests gate</h2><p>Gate 7 verdict per task. The raw test run and full validation are shown separately.</p></div><div class="panel-head-actions"><button class="btn btn-small" data-action="go" data-route="execution">${icon("pulse")} Execution</button></div></div>
            <div class="panel-body">${barChart(executionDistribution(allTasks), allTasks.length)}</div>
          </section>

          <section class="panel">
            <div class="panel-head"><div><h2>Recent tasks</h2><p>Newest generated records, including execution and validation state.</p></div><div class="panel-head-actions"><button class="btn btn-small" data-action="go" data-route="tasks">${icon("list")} Explorer</button></div></div>
            ${recentTasks.length ? recentExecutionTable(recentTasks) : emptyState("No tasks yet", "Select candidates in discovery and generate the first task.", "layers", `<button class="btn btn-small" data-action="go" data-route="discovery">${icon("sparkles")} Discover candidates</button>`)}
          </section>

          <section class="panel">
            <div class="panel-head"><div><h2>Recent reports</h2><p>Stored snapshots available for export.</p></div><div class="panel-head-actions"><button class="btn btn-small" data-action="go" data-route="reports">${icon("report")} All reports</button></div></div>
            ${reportsTable(recentReports)}
          </section>
        </div>

        <div class="stack-lg">
          ${executionHealthPanel(task)}
          ${repositoryPanel()}
          ${systemReadinessPanel()}
          <section class="panel">
            <div class="panel-head"><div><h2>Recent evidence</h2><p>Actual timestamps only.</p></div></div>
            <div class="panel-body">${simpleList([
              execution?.started_at ? { text: "Reference execution started", aside: `<span class="mono small">${esc(formatTimestamp(execution.started_at))}</span>` } : null,
              execution?.finished_at ? { text: "Reference execution finished", aside: `<span class="mono small">${esc(formatTimestamp(execution.finished_at))}</span>` } : null,
              recentReports[0]?.generated_at ? { text: "Latest report generated", aside: `<span class="mono small">${esc(formatTimestamp(recentReports[0].generated_at))}</span>` } : null,
              packageFor(task?.id)?.generated_at ? { text: "Harbor package generated", aside: `<span class="mono small">${esc(formatTimestamp(packageFor(task?.id).generated_at))}</span>` } : null,
            ].filter(Boolean))}</div>
          </section>
        </div>
      </div>
    </div>`;
}
function statusClass(status) {
  if (status === "failed") return "is-failed";
  if (status === "running") return "is-running";
  if (status === "blocked") return "is-blocked";
  return "";
}

function pipelineStatusLabel(status) {
  if (status === "blocked") return "Blocked";
  if (status === "sample") return "Sample evidence";
  if (status === "not_run") return "Not run";
  return statusLabel(status);
}

function computePipelineStages(task) {
  const repo = repositories().find((item) => item.id === task?.repository_id) || activeRepository();
  const gate = (id) => gateById(id);
  const tests = testData();
  const execution = tests.execution;
  const packageRecord = packageFor(task?.id);
  const reportRecord = reportFor(task?.id);
  const reference = currentReference();
  const overallValidation = validationStatus();

  let repoStatus = "not_run";
  if (repo) {
    if (repo.analysis_status === "analyzed") repoStatus = "passed";
    else if (repo.analysis_status === "failed") repoStatus = "failed";
    else if (repo.analysis_status === "analyzing") repoStatus = "running";
    else if (repo.analysis_status === "sample_analyzed" || repo.analysis_status === "analyzing_sample" || repo.source === "sample") repoStatus = "sample";
  }

  const specGate = gate("task_specification");
  const referenceGateIds = ["reference_artifacts", "solution_patch", "test_patch", "evidence_reconstruction", "test_plan"];
  const referenceStatus = aggregateGateStatus(referenceGateIds.map(gate));
  const execStatus = execution?.status || (task?.execution_status && task.execution_status !== "not_run" ? task.execution_status : "not_run");
  const packageStatus = (() => {
    const gateStatus = gate("harbor_validation").status;
    if (gateStatus !== "not_run") return gateStatus;
    if (!packageRecord) return "not_run";
    if (packageRecord.lint_status === "failed" || packageRecord.execution_status === "failed" || packageRecord.execution_status === "timeout" || packageRecord.execution_status === "infrastructure_error") return "failed";
    if (packageRecord.execution_status === "passed") return "passed";
    return "not_run";
  })();
  const reportStatus = reportRecord?.status === "passed" ? "passed" : reportRecord?.status === "failed" ? "failed" : "not_run";

  const referenceRows = allReferenceRows();
  const controlRows = baselineRows();
  const referenceCounts = rowCounts(referenceRows);
  const controlCounts = rowCounts(controlRows);
  const controlExpectedFailure = controlRows.length > 0 && controlRows.every((row) => row.status === "failed");
  const controlNonDiscriminating = controlRows.length > 0 && controlRows.some((row) => row.status === "passed");
  const failedGates = validationRows().filter((row) => row.status === "failed");

  const stages = [
    {
      id: "repository",
      number: 1,
      title: "Repository inspection",
      status: repoStatus,
      meta: repo ? `${repo.name} · ${shortSha(repo.baseline_commit)}` : "No repository registered",
      explainer: "The pinned checkout and analysis record that every candidate and task is measured against.",
      gateIds: [],
      facts: [
        ["Repository", repo ? esc(repo.name || repo.id) : "not recorded", true],
        ["Analysis status", repo ? statusBadge(repo.analysis_status) : statusBadge("not_run")],
        ["Baseline commit", repo ? esc(shortSha(repo.baseline_commit)) : "not pinned", true],
        ["Source modules", repo ? esc(repo.analysis?.source_module_count ?? "—") : "—"],
        ["Test command", repo ? esc(repo.analysis?.test_command || "not recorded") : "not recorded", true],
        ["Checked at", repo ? esc(formatTimestamp(repo.checked_at)) : "not recorded"],
      ],
    },
    {
      id: "specification",
      number: 2,
      title: "Task specification",
      status: specGate.status,
      meta: task ? `${countLabel(task.requirements?.length || 0, "requirement")} · ${countLabel(task.acceptance_criteria?.length || 0, "criterion", "criteria")}` : "No task selected",
      explainer: "The task instruction, requirements, acceptance criteria, and pinned evidence identity.",
      gateIds: ["task_specification"],
      facts: [
        ["Task", task ? esc(task.title) : "No task selected"],
        ["Task status", task ? statusBadge(task.status) : statusBadge("not_run")],
        ["Category", task ? esc(task.category || "not recorded") : "not recorded"],
        ["Difficulty", task ? esc(task.difficulty || "not recorded") : "not recorded"],
        ["Generated at", task ? esc(formatTimestamp(task.generated_at)) : "not recorded"],
        ["Quality", task ? qualityBadge(task) : "not assessed"],
      ],
    },
    {
      id: "reference",
      number: 3,
      title: "Reference implementation",
      status: referenceStatus,
      meta: reference ? `${countLabel(reference.changed_files?.length || 0, "changed file")} · ${countLabel(reference.checks?.length || 0, "check")}` : "Reference not extracted",
      explainer: "The stored solution and test patches, verified against the baseline tree and the evidence commit.",
      gateIds: referenceGateIds,
      facts: [
        ["Reference prepared", reference ? esc(formatTimestamp(reference.prepared_at)) : "not recorded"],
        ["Changed files", reference ? esc(reference.changed_files?.join(", ") || "none") : "not recorded", true],
        ["Test files", reference ? esc(reference.test_files?.join(", ") || "none") : "not recorded", true],
        ["Checks", reference ? `${reference.checks?.filter((check) => check.passed).length || 0}/${reference.checks?.length || 0} passed` : "not recorded"],
        ["Patch characters", reference?.patch ? esc(reference.patch.length) : "not recorded"],
        ["Artifacts", reference?.artifacts?.solution_patch ? esc(reference.artifacts.solution_patch) : "not recorded", true],
      ],
    },
    {
      id: "execution",
      number: 4,
      title: "Execution orchestration",
      status: execStatus,
      meta: execution ? `reference ${referenceCounts.passed}/${referenceCounts.total} · baseline ${controlCounts.failed} failed` : "No execution recorded",
      explainer: "Reference and baseline branches execute in parallel. A baseline pass is kept visible as a non-discriminating control; it is not rewritten as an execution failure.",
      gateIds: ["reference_tests"],
      branches: {
        reference: { status: execution?.status || aggregateRowStatus(referenceRows), counts: referenceCounts, rows: referenceRows },
        baseline: { status: aggregateRowStatus(controlRows), counts: controlCounts, rows: controlRows, expected: controlExpectedFailure, nonDiscriminating: controlNonDiscriminating },
      },
      facts: [
        ["Execution status", execution ? statusBadge(execution.status) : statusBadge("not_run")],
        ["Execution mode", execution ? esc(execution.execution_mode || "not recorded") : "not recorded", true],
        ["Run window", execution ? `${esc(formatTimestamp(execution.started_at))} → ${esc(formatTimestamp(execution.finished_at))}` : "not recorded"],
        ["Duration", execution ? esc(formatDuration(durationBetween(execution.started_at, execution.finished_at))) : "not recorded"],
        ["Reference rows", `${referenceCounts.passed} passed · ${referenceCounts.failed} failed · ${referenceCounts.total} total`],
        ["Baseline control", `${controlCounts.passed} passed · ${controlCounts.failed} failed · ${controlCounts.total} total`],
      ],
    },
    {
      id: "validation",
      number: 5,
      title: "Validation & comparison",
      status: overallValidation,
      meta: failedGates.length ? `${failedGates.length} failed gate(s)` : `${validationRows().filter((row) => row.status === "passed").length}/8 gates passed`,
      explainer: "The eight-gate snapshot compares the reference and baseline evidence. Execution can pass while validation fails, for example when a baseline control passes.",
      gateIds: ["task_specification", "reference_tests", "harbor_validation"],
      facts: [
        ["Validation status", statusBadge(overallValidation, overallValidation === "not_run" ? "Validation not run" : `Validation ${statusLabel(overallValidation).toLowerCase()}`)],
        ["Passed gates", `${validationRows().filter((row) => row.status === "passed").length} of 8`],
        ["Failed gates", failedGates.length ? esc(failedGates.map((row) => row.title).join(", ")) : "none recorded"],
        ["Non-discriminating", controlNonDiscriminating ? "baseline control passed" : "none detected in stored rows"],
        ["Task status", task ? statusBadge(task.status) : statusBadge("not_run")],
        ["Snapshot source", state.data?.validation?.source ? esc(state.data.validation.source) : "not recorded", true],
      ],
    },
    {
      id: "package",
      number: 6,
      title: "Package generation",
      status: packageStatus,
      meta: packageRecord ? `${packageRecord.lint_status || "not linted"} · ${packageRecord.execution_status || "not run"}` : "No Harbor package",
      explainer: "The Harbor package tree and the lint/trial records attached to it. The package record is the live source; a report may hold an older snapshot.",
      gateIds: ["harbor_validation"],
      facts: [
        ["Package", packageRecord ? esc(packageRecord.name || packageRecord.task_id) : "not generated", true],
        ["Package hash", packageRecord?.package_hash ? esc(shortSha(packageRecord.package_hash)) : "not recorded", true],
        ["Generated at", packageRecord ? esc(formatTimestamp(packageRecord.generated_at)) : "not recorded"],
        ["Lint", packageRecord ? statusBadge(packageRecord.lint_status || "not_run", packageRecord.lint_status ? `Lint ${statusLabel(packageRecord.lint_status).toLowerCase()}` : "Not linted") : statusBadge("not_run")],
        ["Trial", packageRecord ? statusBadge(packageRecord.execution_status || "not_run") : statusBadge("not_run")],
        ["Reward", packageRecord?.reward !== null && packageRecord?.reward !== undefined ? esc(packageRecord.reward) : "not recorded", true],
      ],
    },
    {
      id: "report",
      number: 7,
      title: "Final report",
      status: reportStatus,
      meta: reportRecord ? `${reportRecord.status || "recorded"} · ${formatTimestamp(reportRecord.generated_at)}` : "No report generated",
      explainer: "The stored machine-readable report. Exporting it does not create new evidence.",
      gateIds: [],
      facts: [
        ["Report status", reportRecord ? statusBadge(reportRecord.status) : statusBadge("not_run")],
        ["Generated at", reportRecord ? esc(formatTimestamp(reportRecord.generated_at)) : "not recorded"],
        ["Path", reportRecord?.path ? esc(reportRecord.path) : "not recorded", true],
        ["Download", reportRecord ? `<a href="${esc(reportDownloadUrl(reportRecord))}" download>JSON snapshot</a>` : "not available"],
        ["Schema", reportRecord?.body?.report_schema_version ? esc(reportRecord.body.report_schema_version) : "not recorded", true],
        ["Harbor snapshots", reportRecord?.body?.harbor_packages?.length ? esc(reportRecord.body.harbor_packages.length) : "not recorded"],
      ],
    },
  ];

  let halted = false;
  stages.forEach((stage) => {
    if (stage.status === "not_run" && halted) stage.status = "blocked";
    if (stage.status === "failed") halted = true;
    stage.statusLabel = pipelineStatusLabel(stage.status);
  });
  const current = stages.find((stage) => stage.status === "running") || stages.find((stage) => stage.status === "failed") || stages.find((stage) => stage.status === "not_run" || stage.status === "blocked") || stages[stages.length - 1];
  stages.forEach((stage) => { stage.isCurrent = stage.id === current.id; });
  return stages;
}

function pipelineStageButton(stage) {
  return `<button class="stage ${statusClass(stage.status)} ${stage.isCurrent ? "is-current" : ""} ${state.pipelineStage === stage.id ? "is-selected" : ""}" type="button" data-action="pipeline-stage" data-stage="${esc(stage.id)}" aria-current="${stage.isCurrent ? "step" : "false"}">
    <span class="stage-index">${String(stage.number).padStart(2, "0")}</span>
    <span class="stage-title">${esc(stage.title)}</span>
    <span class="stage-meta">${esc(stage.meta)}</span>
    ${statusBadge(stage.status, stage.statusLabel)}
  </button>`;
}

function branchBoard(executionStage) {
  const branches = executionStage?.branches;
  const reference = branches?.reference;
  const baseline = branches?.baseline;
  const baselineNote = baseline?.expected
    ? "Failed as expected on the baseline."
    : baseline?.nonDiscriminating
      ? "Baseline passed: the control is non-discriminating."
      : baseline?.rows?.length
        ? "Inspect row status before trusting the comparison."
        : "No baseline rows recorded.";
  return `<div class="branch-board">
    <div class="branch-card"><h4>Reference path</h4><div class="branch-title">Solution applied</div><div class="branch-meta">${reference?.counts ? `${reference.counts.passed} passed · ${reference.counts.failed} failed · ${reference.counts.total} total` : "No reference rows recorded"}</div><div style="margin-top:7px">${statusBadge(reference?.status || "not_run")}</div></div>
    <div class="branch-join"><span>parallel</span></div>
    <div class="branch-card"><h4>Baseline control</h4><div class="branch-title">Unfixed tree</div><div class="branch-meta">${baselineNote}</div><div style="margin-top:7px">${statusBadge(baseline?.status || "not_run")}</div></div>
  </div>
  <div style="padding:0 16px 17px"><div class="branch-converge"><div><div class="branch-title">Converge at validation</div><div class="branch-meta">Both branches feed the eight-gate comparison; no branch is discarded.</div></div>${validationBadge()}</div></div>`;
}

function pipelineStageDetail(stage) {
  if (!stage) return emptyState("No stage selected", "Select a lifecycle stage to inspect its evidence.", "pipeline");
  const gateRows = stage.gateIds.map((id) => gateById(id)).filter((row) => row && row.id);
  return `<section class="panel"><div class="panel-head"><div><h2>${String(stage.number).padStart(2, "0")} · ${esc(stage.title)}</h2><p>${esc(stage.explainer)}</p></div>${statusBadge(stage.status, stage.statusLabel)}</div><div class="panel-body"><div class="stack">${detailsGrid(stage.facts)}${stage.id === "execution" ? `<div class="run-columns"><div class="run-card"><div class="run-card-head"><h3>Reference</h3>${statusBadge(stage.branches.reference.status)}</div><div class="run-numbers"><div class="run-number"><span>Passed</span><strong>${stage.branches.reference.counts.passed}</strong></div><div class="run-number"><span>Failed</span><strong>${stage.branches.reference.counts.failed}</strong></div><div class="run-number"><span>Total</span><strong>${stage.branches.reference.counts.total}</strong></div></div></div><div class="run-card"><div class="run-card-head"><h3>Baseline</h3>${statusBadge(stage.branches.baseline.status)}</div><div class="run-numbers"><div class="run-number"><span>Passed</span><strong>${stage.branches.baseline.counts.passed}</strong></div><div class="run-number"><span>Failed</span><strong>${stage.branches.baseline.counts.failed}</strong></div><div class="run-number"><span>Total</span><strong>${stage.branches.baseline.counts.total}</strong></div></div></div></div>` : ""}${gateRows.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Gate</th><th>Status</th><th>Detail</th><th>Duration</th><th>Recorded</th></tr></thead><tbody>${gateRows.map((row) => `<tr><td class="primary-cell">${esc(row.title || row.id)}</td><td>${statusBadge(row.status)}</td><td>${esc(row.detail || row.failure_reason || "No detail recorded")}</td><td class="nowrap">${esc(formatDuration(row.duration_ms))}</td><td class="nowrap">${esc(formatTimestamp(row.finished_at || row.started_at))}</td></tr>`).join("")}</tbody></table></div>` : ""}</div></div></section>`;
}

function gateEvidenceTable() {
  const rows = validationRows().length ? validationRows() : GATES;
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Gate</th><th>Status</th><th>Detail</th><th>Duration</th><th>Recorded</th></tr></thead><tbody>${rows.map((row) => `<tr><td><div class="primary-cell">${esc(row.title || humanize(row.id))}</div><div class="small dim mono">${esc(row.id)}</div></td><td>${statusBadge(row.status)}</td><td>${esc(row.detail || row.failure_reason || "No detail recorded")}</td><td class="nowrap">${esc(formatDuration(row.duration_ms))}</td><td class="nowrap">${esc(formatTimestamp(row.finished_at || row.started_at))}</td></tr>`).join("")}</tbody></table></div>`;
}

function renderPipeline() {
  const task = currentTask();
  const stages = computePipelineStages(task);
  const selected = stages.find((stage) => stage.id === state.pipelineStage) || stages.find((stage) => stage.isCurrent) || stages[0];
  const executionStage = stages.find((stage) => stage.id === "execution");
  return `${pageHead("Pipeline", "The existing lifecycle, drawn from stored records. Stage state is derived from repository, test, gate, package, and report evidence.", `${taskPicker()}<button class="btn" data-action="open-execution" ${task ? "" : "disabled"}>${icon("pulse")} Execution</button><button class="btn btn-primary" data-action="run-validation" ${task ? "" : "disabled"}>${icon("play")} Run validation</button>`)}
    <div class="stack-lg">
      <section class="panel">
        <div class="panel-head"><div><h2>Lifecycle canvas</h2><p>Select a stage to inspect the record behind its state.</p></div><div class="panel-head-actions">${statusKey()}</div></div>
        <div class="pipeline-track">${stages.map(pipelineStageButton).join("")}</div>
        ${branchBoard(executionStage)}
      </section>
      <div class="split-main">
        <div class="stack">${pipelineStageDetail(selected)}</div>
        <div class="stack">
          <section class="panel"><div class="panel-head"><div><h2>Validation gate evidence</h2><p>The eight gates are the only path to validated.</p></div></div>${gateEvidenceTable()}</section>
          ${callout("info", `<strong>No state is inferred.</strong> A stage with no stored evidence is labelled <span class="mono">not run</span>. A downstream stage after a failure is labelled <span class="mono">blocked</span>. Sample mode is labelled separately.`, "info")}
          <section class="panel"><div class="panel-head"><h2>Reference and baseline</h2></div><div class="panel-body">${executionStage?.branches ? `<div class="run-columns"><div class="run-card"><div class="run-card-head"><h3>Reference</h3>${statusBadge(executionStage.branches.reference.status)}</div><div class="small muted">${executionStage.branches.reference.counts.passed} passed / ${executionStage.branches.reference.counts.total}</div></div><div class="run-card"><div class="run-card-head"><h3>Baseline</h3>${statusBadge(executionStage.branches.baseline.status)}</div><div class="small muted">${executionStage.branches.baseline.counts.passed} passed / ${executionStage.branches.baseline.counts.total}</div></div></div>` : emptyState("No execution evidence", "No reference or baseline rows are stored for this task.", "pulse")}</div></section>
        </div>
      </div>
    </div>`;
}
function executionFilterRows(rows) {
  const query = state.executionQuery.trim().toLowerCase();
  const status = state.executionStatus;
  return rows.filter((task) => {
    if (!matchesText(task, query)) return false;
    if (status !== "all" && executionStatus(task) !== status) return false;
    return true;
  });
}

function matchesText(task, query) {
  if (!query) return true;
  const hay = [task.title, task.id, task.category, task.status, task.repository_id, executionStatus(task)].join(" ").toLowerCase();
  return hay.includes(query);
}

function executionHistory() {
  const allTasks = activeTasks();
  const filtered = executionFilterRows(allTasks);
  return `<section class="panel"><div class="panel-head"><div><h2>Execution history</h2><p>${filtered.length} of ${allTasks.length} task(s) match the filter.</p></div><div class="panel-head-actions">
    <label class="field"><span class="sr-only">Search executions</span><input type="search" placeholder="Search task, id, category, status…" data-bind="exec-query" aria-label="Search executions"></label>
    <label class="field"><span class="sr-only">Reference-tests gate</span><select data-bind="exec-status" aria-label="Reference-tests gate"><option value="all">All gate verdicts</option><option value="passed">Passed</option><option value="failed">Failed</option><option value="timeout">Timed out</option><option value="infrastructure_error">Infrastructure error</option><option value="not_run">Not run</option></select></label>
  </div></div>
  <div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Task status</th><th>Quality</th><th>Reference-tests gate</th><th>Generated</th><th>Action</th></tr></thead><tbody>${filtered.length ? filtered.map((task) => `<tr class="${state.taskId === task.id ? "is-selected" : ""}"><td><div class="primary-cell">${esc(task.title)}</div><div class="small dim mono">${esc(task.id)}</div></td><td>${statusBadge(task.status)}</td><td>${qualityBadge(task)}</td><td>${statusBadge(executionStatus(task))}</td><td class="nowrap">${esc(formatTimestamp(task.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="inspect-execution" data-task-id="${esc(task.id)}">${icon("pulse")} Inspect</button></td></tr>`).join("") : `<tr><td colspan="6">${emptyState("No executions match", "Adjust the search or status filter.", "pulse")}</td></tr>`}</tbody></table></div></section>`;
}

function comparisonTable(task) {
  const tests = testData();
  const referenceRows = allReferenceRows();
  const baselineRows_ = baselineRows();
  const baselineById = new Map(baselineRows_.map((row) => [row.id, row]));
  const rows = referenceRows.map((ref) => {
    const baseline = baselineById.get(ref.id);
    const isDiscriminating = baseline?.status === "failed" && ref.status === "passed";
    const isNonDiscriminating = baseline?.status === "passed" && ref.status === "passed";
    const isMissing = !baseline;
    const outcome = isDiscriminating
      ? { label: "Discriminating", tone: "success", note: "Baseline failed as expected" }
      : isNonDiscriminating
        ? { label: "Non-discriminating", tone: "danger", note: "Baseline passed; gate will fail" }
        : isMissing
          ? { label: "No baseline row", tone: "muted", note: "Missing baseline evidence" }
          : { label: "Other", tone: "muted", note: `${ref.status} vs ${baseline?.status || "—"}` };
    return `<tr class="${isNonDiscriminating ? "comparison-row is-different" : ""}"><td><div class="primary-cell">${esc(ref.name)}</div><div class="small dim mono">${esc(ref.file)}</div></td><td>${statusBadge(ref.status)}</td><td>${esc(ref.duration_ms)} ms</td><td>${esc(ref.exit_code ?? "—")}</td><td>${statusBadge(baseline?.status || "not_run")}</td><td>${esc(baseline?.duration_ms ?? "—")} ms</td><td>${esc(baseline?.exit_code ?? "—")}</td><td><span class="comparison-outcome ${outcome.tone}">${icon(statusIcon(outcome.tone === "success" ? "passed" : outcome.tone === "danger" ? "failed" : "info"))}${esc(outcome.label)}</span><span class="small dim"> ${esc(outcome.note)}</span></td><td>${ref.log_path ? `<button class="log-button" data-action="open-log" data-test-id="${esc(ref.id)}" data-phase="reference">${icon("log")} Log</button>` : `<span class="log-none">no log</span>`}</td></tr>`;
  });
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Test</th><th>Ref status</th><th>Ref dur</th><th>Ref code</th><th>Baseline status</th><th>Baseline dur</th><th>Baseline code</th><th>Comparison</th><th>Evidence</th></tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
}

function failureDetails(task) {
  const validation = state.data?.validation;
  const failedGates = validationRows().filter((gate) => gate.status === "failed");
  const referenceRows = allReferenceRows().filter((row) => row.status === "failed");
  const baselineRows_ = baselineRows().filter((row) => row.status === "passed");
  const infraRows = [...allReferenceRows(), ...baselineRows()].filter((row) => ["timeout", "infrastructure_error"].includes(row.status));
  if (!failedGates.length && !referenceRows.length && !baselineRows_.length && !infraRows.length) {
    return emptyState("No failures recorded", "All stored rows are passed or not run. Validation may still fail due to gate logic.", "shield");
  }
  return `<div class="stack-sm">
    ${failedGates.length ? `<section class="panel"><div class="panel-head"><h2>Failed validation gates</h2></div><div class="panel-body">${failedGates.map((gate) => `<div class="failure-card"><h4>${esc(gate.title)}</h4><p>${esc(gate.detail || gate.failure_reason || "No detail recorded")}</p></div>`).join("")}</div></section>` : ""}
    ${referenceRows.length ? `<section class="panel"><div class="panel-head"><h2>Failed reference rows</h2></div><div class="panel-body">${referenceRows.map((row) => `<div class="failure-card"><h4>${esc(row.name)}</h4><p>${esc(row.failure_reason || "Assertion failure")}</p><p class="mono small">${esc(row.file)} · exit ${row.exit_code ?? "—"} · ${esc(formatDuration(row.duration_ms))}</p>${row.log_path ? `<button class="log-button" data-action="open-log" data-test-id="${esc(row.id)}" data-phase="reference">${icon("log")} View saved log</button>` : ""}</div>`).join("")}</div></section>` : ""}
    ${baselineRows_.length ? `<section class="panel"><div class="panel-head"><h2>Non-discriminating baseline controls</h2></div><div class="panel-body">${baselineRows_.map((row) => `<div class="failure-card"><h4>${esc(row.name)}</h4><p>This baseline row passed, meaning the test does not detect the missing behaviour on the unfixed code.</p><p class="mono small">${esc(row.file)} · exit ${row.exit_code ?? "—"} · ${esc(formatDuration(row.duration_ms))}</p>${row.log_path ? `<button class="log-button" data-action="open-log" data-test-id="${esc(row.id)}" data-phase="baseline">${icon("log")} View saved log</button>` : ""}</div>`).join("")}</div></section>` : ""}
    ${infraRows.length ? `<section class="panel"><div class="panel-head"><h2>Infrastructure & timeout rows</h2></div><div class="panel-body">${infraRows.map((row) => `<div class="failure-card"><h4>${esc(row.name)}</h4><p>${esc(row.status === "timeout" ? "The test timed out." : "The test runner encountered an environment error.")}</p><p class="mono small">${esc(row.file)} · exit ${row.exit_code ?? "—"} · ${esc(formatDuration(row.duration_ms))}</p>${row.log_path ? `<button class="log-button" data-action="open-log" data-test-id="${esc(row.id)}" data-phase="${row.category === "baseline" ? "baseline" : "reference"}">${icon("log")} View saved log</button>` : ""}</div>`).join("")}</div></section>` : ""}
  </div>`;
}

function executionTimeline(task) {
  const events = [];
  const tests = testData();
  const execution = tests.execution;
  const packageRecord = packageFor(task?.id);
  const reportRecord = reportFor(task?.id);
  const reference = currentReference();
  const validation = state.data?.validation;

  if (execution?.started_at) events.push({ id: "exec-start", label: "Reference execution started", time: execution.started_at, status: "running", detail: `mode ${execution.execution_mode || "local"}` });
  if (tests.baseline) {
    tests.baseline.forEach((row) => { if (row.executed_at) events.push({ id: `baseline-${row.id}`, label: `Baseline ${row.name}`, time: row.executed_at, status: row.status, detail: `exit ${row.exit_code ?? "—"}` }); });
  }
  tests.feature.forEach((row) => { if (row.executed_at) events.push({ id: `ref-${row.id}`, label: `Reference ${row.name}`, time: row.executed_at, status: row.status, detail: `exit ${row.exit_code ?? "—"}` }); });
  tests.regression.forEach((row) => { if (row.executed_at) events.push({ id: `reg-${row.id}`, label: `Regression ${row.name}`, time: row.executed_at, status: row.status, detail: `exit ${row.exit_code ?? "—"}` }); });
  if (execution?.finished_at) events.push({ id: "exec-finish", label: "Reference execution finished", time: execution.finished_at, status: execution.status, detail: `duration ${formatDuration(durationBetween(execution.started_at, execution.finished_at))}` });
  if (validation?.items) {
    validation.items.forEach((gate) => { if (gate.finished_at) events.push({ id: `gate-${gate.id}`, label: `Gate ${gate.title}`, time: gate.finished_at, status: gate.status, detail: gate.detail }); });
  }
  if (reference?.prepared_at) events.push({ id: "ref-prep", label: "Reference prepared", time: reference.prepared_at, status: "passed", detail: "solution and test patches verified" });
  if (packageRecord?.generated_at) events.push({ id: "pkg-gen", label: "Harbor package generated", time: packageRecord.generated_at, status: packageRecord.lint_status, detail: `hash ${shortSha(packageRecord.package_hash)}` });
  if (packageRecord?.linted_at) events.push({ id: "pkg-lint", label: "Harbor lint completed", time: packageRecord.linted_at, status: packageRecord.lint_status, detail: packageRecord.lint_detail });
  if (packageRecord?.executed_at) events.push({ id: "pkg-run", label: "Harbor trial completed", time: packageRecord.executed_at, status: packageRecord.execution_status, detail: `reward ${packageRecord.reward ?? "not recorded"}` });
  if (reportRecord?.generated_at) events.push({ id: "report", label: "Report generated", time: reportRecord.generated_at, status: reportRecord.status, detail: `schema ${reportRecord.body?.report_schema_version || "?"}` });

  events.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());
  const unique = [];
  const seen = new Set();
  events.forEach((event) => { const key = `${event.label}|${event.time}`; if (!seen.has(key)) { seen.add(key); unique.push(event); } });

  if (!unique.length) return emptyState("No timeline events", "No execution, gate, or package timestamps are stored for this task.", "clock");

  return `<section class="panel"><div class="panel-head"><div><h2>Event timeline</h2><p>Actual timestamps only. No inferred queued/running states.</p></div></div><div class="panel-body"><ol class="timeline">${unique.map((event) => `<li class="timeline-item ${statusClass(event.status)}"><span class="timeline-marker">${icon(statusIcon(event.status))}</span><div class="timeline-copy"><strong>${esc(event.label)}</strong><span>${esc(event.detail)}</span></div><span class="timeline-time">${esc(formatTime(event.time))}<span>${esc(formatDay(event.time))}</span></span></li>`).join("")}</ol></div></section>`;
}

function executionMetadata(task) {
  const packageRecord = packageFor(task?.id);
  const reportRecord = reportFor(task?.id);
  return `<section class="panel"><div class="panel-head"><div><h2>Metadata</h2><p>Stored identifiers, hashes, and environment fields.</p></div></div><div class="panel-body">${detailsGrid([
    ["Task", task ? esc(task.id) : "not selected", true],
    ["Category", task ? esc(task.category) : "—"],
    ["Difficulty", task ? esc(task.difficulty) : "—"],
    ["Baseline commit", task ? esc(shortSha(task.baseline_commit)) : "—", true],
    ["Evidence commit", task ? esc(shortSha(task.evidence_commit)) : "—", true],
    ["Quality", task ? qualityBadge(task) : "not assessed"],
    ["Reference-tests gate", task ? statusBadge(executionStatus(task)) : statusBadge("not_run")],
    ["Execution mode", testData().execution?.execution_mode || "not recorded", true],
    ["Package hash", packageRecord?.package_hash ? esc(shortSha(packageRecord.package_hash)) : "not recorded", true],
    ["Package path", packageRecord?.package_path || "not recorded", true],
    ["Combined patch SHA", packageRecord?.combined_patch_sha256 ? esc(shortSha(packageRecord.combined_patch_sha256)) : "not recorded", true],
    ["Verification targets", packageRecord?.verification_targets?.join(", ") || "none recorded"],
    ["Execution env", packageRecord?.execution_environment || "not recorded", true],
    ["Run id", packageRecord?.run_id || "not recorded", true],
    ["Security note", testData().execution?.security_note || "not recorded"],
    ["Report generated", reportRecord ? esc(formatTimestamp(reportRecord.generated_at)) : "not recorded"],
    ["Report path", reportRecord?.path || "not recorded", true],
    ["Report download", reportRecord ? `<a href="${esc(reportDownloadUrl(reportRecord))}" download>JSON</a>` : "not available"],
  ])}</div></section>`;
}

function renderExecution() {
  const task = currentTask();
  if (!task) {
    return `${pageHead("Execution", "Select a task to inspect its reference run, baseline control, validation evidence, and metadata.", `${taskPicker()}`)}`;
  }
  const tests = testData();
  const execution = tests.execution;
  const referenceRows = allReferenceRows();
  const baselineRows_ = baselineRows();
  const referenceCounts = rowCounts(referenceRows);
  const baselineCounts = rowCounts(baselineRows_);

  const latestLogRow = [...referenceRows, ...baselineRows_].find((row) => row.log_path);
  const logAction = latestLogRow
    ? `<button class="btn btn-primary" data-action="open-log" data-test-id="${esc(latestLogRow.id)}" data-phase="${latestLogRow.category === "baseline" ? "baseline" : "reference"}">${icon("log")} Latest saved log</button>`
    : `<button class="btn btn-primary" data-action="open-log" disabled>${icon("log")} No saved logs</button>`;
  const refGate = gateById("reference_tests");
  // A passing test process can still fail Gate 7 when the same tests pass on the unfixed baseline.
  const gateMismatch = execution?.status === "passed" && refGate.status === "failed";
  return `${pageHead("Execution", `Reference and baseline evidence for ${esc(task.title)}. Every row, gate, and timestamp comes from stored records.`, `${taskPicker()}${logAction}`)}
    <div class="stack-lg">
      <div class="exec-layout">
        <div class="exec-main">
          <section class="panel">
            <div class="panel-head"><div><h2>What executed?</h2><p>${esc(task.title)}</p></div>${execution ? statusBadge(execution.status, `Test run ${statusLabel(execution.status).toLowerCase()}`, "badge-lg") : statusBadge("not_run", "No test run recorded", "badge-lg")}</div>
            <div class="panel-body">
              ${detailsGrid([
                ["Test run status", execution ? statusBadge(execution.status) : statusBadge("not_run")],
                ["Reference-tests gate", statusBadge(executionStatus(task))],
                ["Execution mode", execution ? esc(execution.execution_mode || "not recorded") : "not recorded", true],
                ["Run window", execution ? `${esc(formatTimestamp(execution.started_at))} → ${esc(formatTimestamp(execution.finished_at))}` : "not recorded"],
                ["Duration", execution ? esc(formatDuration(durationBetween(execution.started_at, execution.finished_at))) : "not recorded"],
                ["Reference summary", execution ? `${referenceCounts.passed}/${referenceCounts.total} passed` : "not recorded"],
                ["Baseline control", execution ? `${baselineCounts.passed}/${baselineCounts.total} passed (expected failures: ${baselineCounts.failed})` : "not recorded"],
                ["Security note", execution?.security_note || "not recorded"],
              ])}
              ${gateMismatch ? callout("warning", `<strong>The test process passed, but Gate 7 failed.</strong><p>${esc(refGate.detail || "This gate compares the reference run with the unfixed baseline.")}</p>`, "warning") : ""}
            </div>
          </section>

          ${comparisonTable(task)}

          ${failureDetails(task)}
        </div>

        <div class="exec-rail">
          ${executionTimeline(task)}
          ${executionMetadata(task)}
        </div>
      </div>
      ${executionHistory()}
    </div>`;
}
function filteredTasks() {
  const all = tasks();
  const query = state.taskQuery.trim().toLowerCase();
  const statusFilter = state.taskStatus;
  const qualityFilter = state.taskQuality;
  return all.filter((task) => {
    const hay = [task.title, task.id, task.category, task.status, task.repository_id].join(" ").toLowerCase();
    if (query && !hay.includes(query)) return false;
    if (statusFilter !== "all" && task.status !== statusFilter) return false;
    if (qualityFilter !== "all" && (task.quality?.classification || "not_assessed") !== qualityFilter) return false;
    return true;
  }).sort((a, b) => {
    if (state.taskSort === "generated_asc") return new Date(a.generated_at || 0) - new Date(b.generated_at || 0);
    if (state.taskSort === "generated_desc") return new Date(b.generated_at || 0) - new Date(a.generated_at || 0);
    if (state.taskSort === "title") return a.title.localeCompare(b.title);
    if (state.taskSort === "status") return a.status.localeCompare(b.status);
    return 0;
  });
}

function taskExplorerToolbar() {
  const all = tasks();
  const statusOptions = [...new Set(all.map((t) => t.status))].filter(Boolean).sort();
  const qualityOptions = ["strong", "weak", "rejected", "not_assessed"];
  return `<div class="toolbar" style="flex-wrap:wrap; gap:8px; align-items:flex-end;">
    <div class="field is-wide"><label>Search</label><input type="search" placeholder="Task title, id, category…" data-bind="task-query" aria-label="Search tasks"></div>
    <div class="field"><label>Status</label><select data-bind="task-status" aria-label="Task status"><option value="all">All</option>${statusOptions.map((s) => `<option value="${esc(s)}">${esc(statusLabel(s))}</option>`).join("")}</select></div>
    <div class="field"><label>Quality</label><select data-bind="task-quality" aria-label="Task quality"><option value="all">All</option>${qualityOptions.map((q) => `<option value="${esc(q)}">${esc(statusLabel(q))}</option>`).join("")}</select></div>
    <div class="field"><label>Sort</label><select data-bind="task-sort" aria-label="Sort tasks"><option value="generated_desc">Newest</option><option value="generated_asc">Oldest</option><option value="title">Title</option><option value="status">Status</option></select></div>
    <div class="toolbar-spacer"></div>
    <span class="badge badge-neutral">${filteredTasks().length} of ${all.length}</span>
  </div>`;
}

function taskListRows() {
  const rows = filteredTasks();
  if (!rows.length) return `<tr><td colspan="7" class="cell-empty">${emptyState("No tasks match", "Adjust the search or filters.", "list")}</td></tr>`;
  return rows.map((task) => `<tr class="${state.taskId === task.id ? "is-selected" : ""}" data-action="select-task" data-task-id="${esc(task.id)}" tabindex="0"><td class="primary-cell"><button class="link-btn" data-action="select-task" data-task-id="${esc(task.id)}">${esc(task.title)}</button></td><td>${esc(task.repository_id)}</td><td>${statusBadge(task.status)}</td><td>${qualityBadge(task)}</td><td>${statusBadge(executionStatus(task))}</td><td class="nowrap">${esc(formatTimestamp(task.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="select-task" data-task-id="${esc(task.id)}">${icon("pulse")} Detail</button></td></tr>`).join("");
}

function taskDetailPanel(task) {
  if (!task) return `<div class="panel"><div class="panel-body">${emptyState("No task selected", "Click a task in the table to inspect its evidence.", "list")}</div></div>`;
  const tests = state.data?.tests;
  const validation = state.data?.validation;
  const reference = state.reference;
  const packageRecord = packageFor(task.id);
  const reportRecord = reportFor(task.id);
  return `<div class="panel"><div class="panel-head"><div><h2>${esc(task.title)}</h2><p class="mono small">${esc(task.id)}</p></div>${statusBadge(task.status)}${qualityBadge(task)}</div><div class="panel-body">${detailsGrid([
    ["Repository", esc(task.repository_id), true],
    ["Category", esc(task.category || "not recorded")],
    ["Difficulty", esc(task.difficulty || "not recorded")],
    ["Status", statusBadge(task.status)],
    ["Quality", qualityBadge(task)],
    ["Reference-tests gate", statusBadge(executionStatus(task))],
    ["Baseline commit", esc(shortSha(task.baseline_commit)), true],
    ["Evidence commit", esc(shortSha(task.evidence_commit)), true],
    ["Generated", esc(formatTimestamp(task.generated_at))],
    ["Requirements", countLabel(task.requirements?.length || 0, "requirement")],
    ["Acceptance criteria", countLabel(task.acceptance_criteria?.length || 0, "criterion", "criteria")],
    ["Changed files", countLabel(task.changed_files?.length || 0, "file")],
    ["Test files", countLabel(task.test_files?.length || 0, "file")],
    ["Reference extracted", reference ? esc(formatTimestamp(reference.prepared_at)) : "not extracted"],
    ["Validation gates", validation?.items ? `${validation.items.filter((g) => g.status === "passed").length}/8` : "not run"],
    ["Harbor package", packageRecord ? statusBadge(packageRecord.lint_status || "not_run") : statusBadge("not_run")],
    ["Report", reportRecord ? statusBadge(reportRecord.status) : statusBadge("not_run")],
  ])}
    <div class="callout callout-info" style="margin-top:12px"><strong>Requirements</strong><ul>${(task.requirements || []).map((req) => `<li>${esc(req)}</li>`).join("")}</ul></div>
    <div class="callout callout-info" style="margin-top:8px"><strong>Acceptance criteria</strong><ul>${(task.acceptance_criteria || []).map((crit) => `<li>${esc(crit)}</li>`).join("")}</ul></div>
    <div class="cluster" style="margin-top:12px">
      <button class="btn btn-primary" data-action="inspect-task" data-task-id="${esc(task.id)}">${icon("code")} Reference</button>
      <button class="btn" data-action="open-execution" data-task-id="${esc(task.id)}">${icon("pulse")} Execution</button>
      <button class="btn" data-action="go" data-route="tests">${icon("flask")} Test plans</button>
      <button class="btn" data-action="go" data-route="harbor">${icon("package")} Harbor</button>
    </div>
  </div></div>`;
}

function renderTasks() {
  const rows = taskListRows();
  return `${pageHead("Task explorer", "Search, filter, and sort every generated task. Select a row to inspect its evidence.", `${taskExplorerToolbar()}`)}
    <div class="split-main">
      <div class="stack">
        <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Repository</th><th>Status</th><th>Quality</th><th>Ref-tests gate</th><th>Generated</th><th>Action</th></tr></thead><tbody id="task-rows">${rows}</tbody></table></div></div>
      </div>
      <div class="stack" id="task-detail">${taskDetailPanel(currentTask())}</div>
    </div>`;
}
function generationWorkspace() {
  const task = currentTask();
  const selectedIds = Array.from(state.selected);
  const selectedList = candidates().filter((c) => selectedIds.includes(c.id));
  const allTasks = activeTasks();
  const canGenerate = state.meta?.capabilities?.task_generation && selectedList.length > 0;
  return `${pageHead("Task factory", "Generate tasks from the selected candidate queue. Each candidate is converted to a task package with requirements, acceptance criteria, and extracted test targets.", `${taskPicker()}<button class="btn btn-primary" data-action="generate" ${canGenerate ? "" : "disabled"}>${icon("play")} Generate tasks</button>`)}
    <div class="workspace-layout">
      <div class="workspace-panel">
        <section class="panel"><div class="panel-head"><h2>Repository context</h2></div><div class="panel-body">${repositoryPanel()}</section>
        <section class="panel"><div class="panel-head"><h2>Generation queue</h2><p>${selectedList.length} candidate(s) selected.</p></div><div class="panel-body">${selectedList.length ? simpleList(selectedList.map((candidate) => ({ text: candidate.title, aside: statusBadge(candidate.selection_state) }))) : emptyState("No candidates selected", "Select candidates in discovery to enable generation.", "sparkles")}</div></section>
        <section class="panel"><div class="panel-head"><h2>Existing tasks</h2></div><div class="panel-body">${allTasks.length ? `<ul class="list is-compact">${allTasks.map((t) => `<li><span class="list-copy"><strong>${esc(t.title)}</strong><span class="small dim">${esc(t.id)}</span></span><span class="list-aside">${statusBadge(t.status)}${qualityBadge(t)}</span></li>`).join("")}</ul>` : emptyState("No tasks generated", "Generate the first task from the queue.", "layers")}</div></section>
      </div>

      <div class="workspace-panel">
        <section class="panel"><div class="panel-head"><h2>Generated tasks</h2></div><div class="panel-body"><div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Status</th><th>Quality</th><th>Ref-tests gate</th><th>Generated</th></tr></thead><tbody>${allTasks.map((t) => `<tr class="${task?.id === t.id ? "is-selected" : ""}"><td class="primary-cell">${esc(t.title)}</td><td>${statusBadge(t.status)}</td><td>${qualityBadge(t)}</td><td>${statusBadge(executionStatus(t))}</td><td class="nowrap">${esc(formatTimestamp(t.generated_at))}</td></tr>`).join("")}</tbody></table></div></div></section>
        ${task ? `<section class="panel"><div class="panel-head"><h2>Task specification</h2></div><div class="panel-body"><strong>Requirements</strong><ul>${(task.requirements || []).map((req) => `<li>${esc(req)}</li>`).join("")}</ul><strong>Acceptance criteria</strong><ul>${(task.acceptance_criteria || []).map((crit) => `<li>${esc(crit)}</li>`).join("")}</ul></div></section>` : emptyState("No task selected", "Select a task to preview its specification.", "file")}
      </div>

      <div class="workspace-panel">
        ${task ? `<section class="panel"><div class="panel-head"><h2>Acceptance</h2></div><div class="panel-body">${detailsGrid([
          ["Status", statusBadge(task.status)],
          ["Quality", qualityBadge(task)],
          ["Reference-tests gate", statusBadge(executionStatus(task))],
          ["Reference", state.reference ? statusBadge("passed", "Extracted") : statusBadge("not_run")],
          ["Validation", validationStatus() !== "not_run" ? statusBadge(validationStatus()) : statusBadge("not_run")],
          ["Harbor", packageFor(task.id) ? statusBadge(packageFor(task.id).lint_status || "not_run") : statusBadge("not_run")],
        ])}${task.constraints && task.constraints.length ? `<div style="margin-top:12px"><strong>Constraints</strong><ul>${task.constraints.map((c) => `<li>${esc(c)}</li>`).join("")}</ul></div>` : ""}</div></section>` : emptyState("No task selected", "Select a task to view acceptance state.", "shield")}
        ${task ? `<section class="panel"><div class="panel-head"><h2>Instruction</h2></div><div class="panel-body"><p>${esc(task.instruction || "No instruction recorded.")}</p>${task.technical_context && task.technical_context.length ? `<div style="margin-top:8px"><strong>Technical context</strong><ul>${task.technical_context.map((ctx) => `<li>${esc(ctx)}</li>`).join("")}</ul></div>` : ""}</div></section>` : ""}
      </div>
    </div>`;
}
function discoveryTable() {
  const all = candidates();
  const filtered = all.filter((candidate) => {
    const hay = [candidate.title, candidate.id, candidate.category, candidate.summary].join(" ").toLowerCase();
    if (state.query && !hay.includes(state.query.toLowerCase())) return false;
    if (state.category !== "all" && candidate.category !== state.category) return false;
    return true;
  });
  if (!filtered.length) return `<tr><td colspan="7" class="cell-empty">${emptyState("No candidates match", "Adjust the search or category.", "sparkles")}</td></tr>`;
  return filtered.map((candidate) => `<tr class="${state.selected.has(candidate.id) ? "is-selected" : ""}"><td><input type="checkbox" ${state.selected.has(candidate.id) ? "checked" : ""} data-action="toggle-selection" data-id="${esc(candidate.id)}" aria-label="Select ${esc(candidate.title)}"></td><td class="primary-cell">${esc(candidate.title)}</td><td>${esc(candidate.category)}</td><td>${esc(candidate.difficulty)}</td><td class="mono small">${esc(candidate.id)}</td><td>${statusBadge(candidate.selection_state)}</td><td class="actions-cell"><button class="btn btn-small" data-action="inspect-candidate" data-id="${esc(candidate.id)}">${icon("eye")} Detail</button></td></tr>`).join("");
}

function candidateDetail(candidate) {
  if (!candidate) return `<div class="panel"><div class="panel-body">${emptyState("No candidate selected", "Click a row to inspect its evidence.", "sparkles")}</div></div>`;
  return `<div class="panel"><div class="panel-head"><div><h2>${esc(candidate.title)}</h2><p class="mono small">${esc(candidate.id)}</p></div>${statusBadge(candidate.selection_state)}</div><div class="panel-body">${detailsGrid([
    ["Repository", esc(candidate.repository_id), true],
    ["Category", esc(candidate.category)],
    ["Difficulty", esc(candidate.difficulty)],
    ["Selection", statusBadge(candidate.selection_state)],
    ["Evidence commit", esc(shortSha(candidate.evidence_commit)), true],
    ["Baseline commit", esc(shortSha(candidate.base_commit)), true],
    ["Duplicate of", candidate.duplicate_of ? esc(shortSha(candidate.duplicate_of)) : "unique", true],
    ["Source files", candidate.evidence?.source_files?.join(", ") || "not recorded"],
    ["Test files", candidate.evidence?.test_files?.join(", ") || "not recorded"],
    ["Source churn", esc(candidate.evidence?.source_churn ?? "—")],
    ["Test churn", esc(candidate.evidence?.test_churn ?? "—")],
    ["Commit date", esc(formatTimestamp(candidate.evidence?.commit_date))],
  ])}
    ${checkList(candidate.checks, "No structural checks recorded.")}
    <div class="cluster" style="margin-top:12px"><button class="btn ${state.selected.has(candidate.id) ? "btn-quiet" : "btn-primary"}" data-action="toggle-selection" data-id="${esc(candidate.id)}">${state.selected.has(candidate.id) ? `${icon("x")} Deselect` : `${icon("check")} Select`}</button></div>
  </div></div>`;
}

function renderDiscovery() {
  const categories = [...new Set(candidates().map((c) => c.category).filter(Boolean))].sort();
  return `${pageHead("Task discovery", "Evidence-backed candidates from repository history. Select candidates to add them to the generation queue.", `
    <div class="toolbar">
      <div class="field is-wide"><label>Search</label><input type="search" placeholder="Candidate title, id, summary…" data-bind="query" aria-label="Search candidates"></div>
      <div class="field"><label>Category</label><select data-bind="category" aria-label="Candidate category"><option value="all">All categories</option>${categories.map((cat) => `<option value="${esc(cat)}">${esc(cat)}</option>`).join("")}</select></div>
      <div class="toolbar-spacer"></div>
      <button class="btn btn-primary" data-action="discover" ${!state.meta?.capabilities?.discovery ? "disabled" : ""}>${icon("refresh")} Discover candidates</button>
      <button class="btn" data-action="go" data-route="generation">${icon("layers")} Task factory</button>
    </div>
  `)}
    <div class="split-main">
      <div class="stack">
        <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th style="width:36px"></th><th>Candidate</th><th>Category</th><th>Difficulty</th><th>ID</th><th>State</th><th>Action</th></tr></thead><tbody>${discoveryTable()}</tbody></table></div></div>
      </div>
      <div class="stack" id="candidate-detail">${candidateDetail(selectedCandidate())}</div>
    </div>`;
}
function renderRepositories() {
  const repoList = repositories();
  const repo = activeRepository();
  return `${pageHead("Repositories", "Register and analyze an allowed HTTPS repository. The pinned checkout becomes the baseline for every candidate and task.", `
    <button class="btn btn-primary" data-action="go" data-route="discovery">${icon("sparkles")} Task discovery</button>
    <button class="btn" data-action="go" data-route="generation">${icon("layers")} Task factory</button>
  `)}
    <div class="split-main">
      <div class="stack">
        <section class="panel"><div class="panel-head"><h2>Register repository</h2></div><div class="panel-body">
          <form onsubmit="event.preventDefault();">
            <div class="form-row"><div class="field is-wide"><label for="repo-url">HTTPS URL</label><input type="url" id="repo-url" placeholder="https://github.com/owner/repo" aria-label="Repository URL" ${window.CODEFORGE_DEMO ? "disabled" : ""}></div></div>
            <div class="form-message" id="repo-message"></div>
            <div style="margin-top:8px"><button class="btn btn-primary" type="submit" data-action="register-repo" ${window.CODEFORGE_DEMO ? "disabled" : ""}>${icon("plus")} Register</button>${window.CODEFORGE_DEMO ? `<span class="muted small">Disabled in sample mode</span>` : ""}</div>
          </form>
        </div></section>
        <section class="panel"><div class="panel-head"><h2>Repository record</h2></div><div class="panel-body">${repo ? detailsGrid([
          ["Name", esc(repo.name), true],
          ["URL", esc(repo.url), true],
          ["Language", esc(repo.language || "not recorded")],
          ["Analysis status", statusBadge(repo.analysis_status)],
          ["Baseline commit", esc(shortSha(repo.baseline_commit)), true],
          ["Source directories", (repo.source_dirs || []).join(", ") || "not recorded"],
          ["Test directories", (repo.test_dirs || []).join(", ") || "not recorded"],
          ["Module count", esc(repo.analysis?.module_count ?? "—")],
          ["Test command", esc(repo.analysis?.test_command || "not recorded"), true],
          ["Syntax errors", repo.analysis?.syntax_errors?.length ? repo.analysis.syntax_errors.join(", ") : "none"],
          ["Checked at", esc(formatTimestamp(repo.checked_at))],
          ["Local path", esc(repo.local_path || "not recorded"), true],
        ]) : emptyState("No repository registered", "Register an allowed HTTPS repository to begin analysis.", "repo")}</div></section>
      </div>
      <div class="stack">
        <section class="panel"><div class="panel-head"><h2>All repositories</h2></div><div class="panel-body"><div class="table-wrap"><table class="data-table"><thead><tr><th>Name</th><th>Status</th><th>Baseline</th><th>Language</th><th>Checked</th></tr></thead><tbody>${repoList.map((item) => `<tr><td class="primary-cell">${esc(item.name)}</td><td>${statusBadge(item.analysis_status)}</td><td class="mono small">${esc(shortSha(item.baseline_commit))}</td><td>${esc(item.language || "—")}</td><td class="nowrap">${esc(formatTimestamp(item.checked_at))}</td></tr>`).join("")}</tbody></table></div></div></section>
      </div>
    </div>`;
}
function renderSolution() {
  const task = currentTask();
  const reference = currentReference();
  if (!task) return `${pageHead("Reference", "Select a task to view its extracted solution and test patches.", `${taskPicker()}`)}`;
  if (!reference) {
    return `${pageHead("Reference", `No reference extracted for ${esc(task.title)}.`, `${taskPicker()}<button class="btn btn-primary" data-action="extract-reference" ${state.meta?.capabilities?.reference_solutions ? "" : "disabled"}>${icon("play")} Extract reference</button>${state.referenceError ? callout("error", esc(state.referenceError), "warning") : ""}`)}`;
  }
  const tests = reference.tests || { feature: [], regression: [], negative: [], diagnostics: {} };
  return `${pageHead("Reference", `Solution and test evidence for ${esc(task.title)}.`, `${taskPicker()}<button class="btn" data-action="extract-reference" ${state.meta?.capabilities?.reference_solutions ? "" : "disabled"}>${icon("refresh")} Re-extract</button><button class="btn" data-action="go" data-route="tests">${icon("flask")} Test plans</button>`)}
    <div class="split-main">
      <div class="stack">
        <section class="panel"><div class="panel-head"><div><h2>Implementation patch</h2></div><div class="panel-head-actions">${statusBadge(reference.checks?.filter((c) => c.passed).length === reference.checks?.length ? "passed" : "failed", "Extraction checks")}</div></div><div class="panel-body">${patchBlock(reference.patch)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Extraction checks</h2></div><div class="panel-body">${checkList(reference.checks)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Changed files</h2></div><div class="panel-body">${simpleList((reference.changed_files || []).map((file) => ({ text: file, aside: icon("file") })))}</div></section>
      </div>
      <div class="stack">
        <section class="panel"><div class="panel-head"><h2>Test plan summary</h2></div><div class="panel-body"><div class="grid-2">${["feature", "regression", "negative"].map((category) => `<div class="run-card"><div class="run-card-head"><h3>${category.charAt(0).toUpperCase() + category.slice(1)}</h3>${statusBadge(aggregateRowStatus(tests[category] || []))}</div><div class="run-numbers"><div class="run-number"><span>Total</span><strong>${(tests[category] || []).length}</strong></div><div class="run-number"><span>Passed</span><strong>${rowCounts(tests[category] || []).passed}</strong></div><div class="run-number"><span>Failed</span><strong>${rowCounts(tests[category] || []).failed}</strong></div></div></div>`).join("")}</div></div></section>
        <section class="panel"><div class="panel-head"><h2>Test files</h2></div><div class="panel-body">${simpleList((reference.test_files || []).map((file) => ({ text: file, aside: icon("file") })))}</div></section>
        <section class="panel"><div class="panel-head"><h2>Diagnostics</h2></div><div class="panel-body">${detailsGrid(Object.entries(tests.diagnostics || {}).map(([key, value]) => [key, countLabel(value?.length || 0, "item")]))}</div></section>
      </div>
    </div>`;
}
function testTabs() {
  return `<div class="tabs" role="tablist">${["feature", "regression", "negative", "baseline"].map((tab) => {
    const rows = testRows(tab);
    const counts = rowCounts(rows);
    return `<button role="tab" class="tab ${state.testTab === tab ? "is-active" : ""}" data-action="tab" data-tab="${tab}" aria-selected="${state.testTab === tab}">${tab.charAt(0).toUpperCase() + tab.slice(1)} ${counts.total ? `(${counts.passed}/${counts.total})` : ""}</button>`;
  }).join("")}</div>`;
}

function testTable(category) {
  const rows = testRows(category);
  if (!rows.length) return emptyState(`No ${category} tests`, "Extract the reference to populate the test plan.", "flask");
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>Test</th><th>Behaviour</th><th>Expected</th><th>Status</th><th>Duration</th><th>Exit</th><th>Failure</th><th>Evidence</th></tr></thead><tbody>${rows.map((row) => `<tr><td><div class="primary-cell">${esc(row.name)}</div><div class="small dim mono">${esc(row.file)}</div></td><td>${esc(row.class_name || "—")}</td><td>${esc(row.expected || "—")}</td><td>${statusBadge(row.status)}</td><td class="nowrap">${esc(formatDuration(row.duration_ms))}</td><td class="num">${esc(row.exit_code ?? "—")}</td><td>${esc(row.failure_reason || "—")}</td><td>${row.log_path ? `<button class="log-button" data-action="open-log" data-test-id="${esc(row.id)}" data-phase="${category === "baseline" ? "baseline" : "reference"}">${icon("log")} Log</button>` : `<span class="log-none">no log</span>`}</td></tr>`).join("")}</tbody></table></div>`;
}

function executionSummary() {
  const execution = testData().execution;
  if (!execution) return emptyState("No local execution recorded", "Run the reference tests to record execution evidence.", "pulse");
  const counts = execution.summary;
  return `<section class="panel"><div class="panel-head"><div><h2>Execution summary</h2><p>${execution.execution_mode || "local"} run</p></div>${statusBadge(execution.status)}</div><div class="panel-body"><div class="exec-summary"><div class="exec-summary-cell"><span>Total</span><strong>${counts.total}</strong></div><div class="exec-summary-cell"><span>Passed</span><strong>${counts.passed}</strong></div><div class="exec-summary-cell"><span>Failed</span><strong>${counts.failed}</strong></div><div class="exec-summary-cell"><span>Timeout</span><strong>${counts.timeout}</strong></div></div><div class="meta-line"><span>${esc(formatTimestamp(execution.started_at))}</span><span class="sep">→</span><span>${esc(formatTimestamp(execution.finished_at))}</span><span class="sep">·</span><span>${esc(formatDuration(durationBetween(execution.started_at, execution.finished_at)))}</span></div>${execution.security_note ? callout("info", esc(execution.security_note), "shield") : ""}</div></section>`;
}

function baselineComparison() {
  const tests = testData();
  if (!tests.baseline || !tests.baseline.length) return emptyState("No baseline evidence", "Baseline rows appear after a reference test run captures the unfixed tree.", "target");
  const reference = allReferenceRows();
  const baseline = baselineRows();
  const baselineById = new Map(baseline.map((row) => [row.id, row]));
  const rows = reference.map((ref) => {
    const base = baselineById.get(ref.id);
    const isDiscriminating = base?.status === "failed" && ref.status === "passed";
    const isNonDiscriminating = base?.status === "passed" && ref.status === "passed";
    const outcome = isDiscriminating ? { label: "Discriminating", tone: "success" } : isNonDiscriminating ? { label: "Non-discriminating", tone: "danger" } : base ? { label: "Mixed", tone: "warning" } : { label: "No baseline row", tone: "muted" };
    return `<tr class="${isNonDiscriminating ? "comparison-row is-different" : ""}"><td class="primary-cell">${esc(ref.name)}</td><td>${statusBadge(ref.status)}</td><td>${esc(ref.duration_ms)} ms</td><td>${statusBadge(base?.status || "not_run")}</td><td>${esc(base?.duration_ms ?? "—")} ms</td><td><span class="comparison-outcome ${outcome.tone}">${icon(statusIcon(outcome.tone === "success" ? "passed" : outcome.tone === "danger" ? "failed" : "info"))}${esc(outcome.label)}</span></td></tr>`;
  });
  return `<section class="panel"><div class="panel-head"><h2>Baseline comparison</h2></div><div class="panel-body"><div class="table-wrap"><table class="data-table"><thead><tr><th>Test</th><th>Reference</th><th>Duration</th><th>Baseline</th><th>Duration</th><th>Comparison</th></tr></thead><tbody>${rows.join("")}</tbody></table></div></div></section>`;
}

function renderTests() {
  const task = currentTask();
  if (!task) return `${pageHead("Test plans", "Select a task to view its feature, regression, negative, and baseline test evidence.", `${taskPicker()}`)}`;
  const executionEnabled = state.meta?.capabilities?.local_test_execution_enabled;
  return `${pageHead("Test plans", `Feature, regression, negative, and baseline evidence for ${esc(task.title)}.`, `${taskPicker()}<button class="btn btn-primary" data-action="execute-tests" ${executionEnabled && state.reference ? "" : "disabled"}>${icon("play")} Run reference tests</button>`)}
    <div class="stack-lg">
      ${executionSummary()}
      ${testTabs()}
      <div class="panel"><div class="panel-body">${testTable(state.testTab)}</div></div>
      ${state.testTab !== "baseline" ? baselineComparison() : ""}
      <section class="panel"><div class="panel-head"><h2>Actions</h2></div><div class="panel-body"><div class="cluster"><button class="btn" data-action="run-validation" ${state.meta?.capabilities?.eight_gate_validation ? "" : "disabled"}>${icon("play")} Run eight-gate validation</button><button class="btn" data-action="go" data-route="harbor">${icon("package")} Open Harbor package</button></div></div></section>
    </div>`;
}
function packageCard(pkg) {
  const task = tasks().find((t) => t.id === pkg.task_id);
  return `<div class="panel"><div class="panel-head"><div><h2>${esc(pkg.name || pkg.task_id)}</h2><p class="mono small">${esc(pkg.task_id)}</p></div>${statusBadge(pkg.lint_status || "not_run")}${statusBadge(pkg.execution_status || "not_run")}</div><div class="panel-body">${detailsGrid([
    ["Package hash", esc(shortSha(pkg.package_hash)), true],
    ["Generated", esc(formatTimestamp(pkg.generated_at))],
    ["Lint", statusBadge(pkg.lint_status || "not_run")],
    ["Trial", statusBadge(pkg.execution_status || "not_run")],
    ["Reward", pkg.reward !== null && pkg.reward !== undefined ? esc(pkg.reward) : "not recorded", true],
    ["Verification targets", pkg.verification_targets?.join(", ") || "none recorded"],
    ["Execution env", pkg.execution_environment || "not recorded", true],
    ["Run id", pkg.run_id || "not recorded", true],
  ])}
    ${pkg.lint_findings && pkg.lint_findings.length ? `<div style="margin-top:8px"><strong>Lint findings</strong><ul>${pkg.lint_findings.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></div>` : pkg.lint_detail ? `<p class="panel-note">${esc(pkg.lint_detail)}</p>` : ""}
    ${pkg.logs && pkg.logs.length ? `<div style="margin-top:8px"><strong>Logs</strong><ul>${pkg.logs.map((log) => `<li class="mono small">${esc(log)}</li>`).join("")}</ul></div>` : ""}
    <div class="cluster" style="margin-top:12px"><button class="btn" data-action="copy" data-value="${esc(`harbor verify ${pkg.package_hash}`)}">${icon("copy")} Copy verify command</button></div>
  </div></div>`;
}

function renderHarbor() {
  const task = currentTask();
  const pkg = packageFor(task?.id);
  const allPackages = packages();
  return `${pageHead("Harbor", "Package identity, lint findings, and trial outcomes. The package record is the live source; reports may hold older snapshots.", `${taskPicker()}`)}
    <div class="stack-lg">
      <div class="panel"><div class="panel-head"><h2>Workspace packages</h2></div><div class="panel-body"><div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Package</th><th>Hash</th><th>Lint</th><th>Trial</th><th>Reward</th><th>Generated</th><th>Actions</th></tr></thead><tbody>${allPackages.map((pkg) => `<tr><td class="primary-cell">${esc(pkg.task_id)}</td><td>${esc(pkg.name)}</td><td class="mono small">${esc(shortSha(pkg.package_hash))}</td><td>${statusBadge(pkg.lint_status || "not_run")}</td><td>${statusBadge(pkg.execution_status || "not_run")}</td><td class="num">${esc(pkg.reward ?? "—")}</td><td class="nowrap">${esc(formatTimestamp(pkg.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="copy" data-value="${esc(`harbor verify ${pkg.package_hash}`)}">${icon("copy")} Verify</button></td></tr>`).join("")}</tbody></table></div></div></div>
      ${pkg ? packageCard(pkg) : emptyState("No package for selected task", "Generate a Harbor package from the reference evidence.", "package")}
    </div>`;
}
function reportDetail(record) {
  if (!record) return `<div class="panel"><div class="panel-body">${emptyState("No report selected", "Select a report from the table to preview its contents.", "report")}</div></div>`;
  const body = reportBody(record);
  if (!body) return `<div class="panel"><div class="panel-body">${emptyState("Report body unavailable", "The stored report could not be loaded.", "warning")}</div></div>`;
  const task = body.task;
  const validation = body.validation;
  const harborPackages = body.harbor_packages || [];
  return `<div class="panel"><div class="panel-head"><div><h2>${esc(record.task_id)}</h2><p class="mono small">${esc(formatTimestamp(record.generated_at))}</p></div>${statusBadge(record.status)}${statusBadge(body.report_schema_version ? `schema v${body.report_schema_version}` : "no schema")}</div><div class="panel-body is-tall">${detailsGrid([
    ["Task", task ? esc(task.title) : "not recorded"],
    ["Task status", task ? statusBadge(task.status) : "not recorded"],
    ["Repository", body.repository ? esc(body.repository.name) : "not recorded"],
    ["Candidate", body.candidate ? esc(body.candidate.title) : "not recorded"],
    ["Validation status", validation ? statusBadge(validation.status) : "not recorded"],
    ["Passed gates", validation?.items ? `${validation.items.filter((g) => g.status === "passed").length}/8` : "not run"],
    ["Harbor packages", harborPackages.length ? esc(harborPackages.length) : "none recorded"],
    ["Execution summary", body.execution_summary ? statusBadge(body.execution_summary.status) : "not recorded"],
  ])}
    ${validation?.items ? `<div style="margin-top:12px"><strong>Gate evidence</strong>${gateEvidenceTable()}</div>` : ""}
    ${harborPackages.length ? `<div style="margin-top:12px"><strong>Harbor snapshots</strong><ul>${harborPackages.map((p) => `<li>${esc(p.name)} · ${statusBadge(p.lint_status)} · ${statusBadge(p.execution_status)} · reward ${p.reward ?? "—"}</li>`).join("")}</ul></div>` : ""}
  </div><div class="panel-foot"><button class="btn btn-small" data-action="export" data-format="json" data-task-id="${esc(record.task_id)}">${icon("download")} Export JSON</button><button class="btn btn-small" data-action="export" data-format="csv" data-task-id="${esc(record.task_id)}">${icon("download")} Export CSV</button></div></div>`;
}

function renderReports() {
  const all = reports();
  return `${pageHead("Reports", "Stored machine-readable snapshots. Exporting a report does not create new evidence.", ``)}
    <div class="split-main">
      <div class="stack">
        <div class="panel"><div class="panel-head"><h2>Reports</h2></div><div class="panel-body"><div class="table-wrap"><table class="data-table"><thead><tr><th>Task</th><th>Status</th><th>Generated</th><th>Action</th></tr></thead><tbody>${all.map((record) => `<tr><td class="primary-cell">${esc(record.task_id)}</td><td>${statusBadge(record.status)}</td><td class="nowrap">${esc(formatTimestamp(record.generated_at))}</td><td class="actions-cell"><button class="btn btn-small" data-action="select-report" data-task-id="${esc(record.task_id)}">${icon("report")} Open</button></td></tr>`).join("")}</tbody></table></div></div></div>
      </div>
      <div class="stack" id="report-detail">${reportDetail(reportFor(state.reportId) || all[0] || null)}</div>
    </div>`;
}
const VIEWS = {
  dashboard: renderDashboard,
  pipeline: renderPipeline,
  execution: renderExecution,
  repositories: renderRepositories,
  discovery: renderDiscovery,
  generation: generationWorkspace,
  tasks: renderTasks,
  solution: renderSolution,
  tests: renderTests,
  harbor: renderHarbor,
  reports: renderReports,
};

function handleAction(event) {
  // Sidebar links navigate on their own via the hash; the drawer just needs to get out of the way.
  if (event.target.closest("#sidebar a")) closeSidebar();
  const target = event.target.closest("[data-action]");
  if (!target) return;
  if (target.disabled || target.getAttribute("aria-disabled") === "true") return;

  const action = target.dataset.action;

  switch (action) {
    case "go":
      navigate(target.dataset.route);
      break;
    case "tab":
      state.testTab = target.dataset.tab;
      render();
      break;
    case "analytics-range": {
      const range = Number(target.dataset.range);
      state.analyticsRange = ANALYTICS_RANGES.includes(range) ? range : 7;
      render();
      document.querySelector(`.analytics-activity .segmented button[data-range="${state.analyticsRange}"]`)?.focus();
      break;
    }
    case "inspect-task":
      state.taskId = target.dataset.taskId;
      state.reference = null;
      state.referenceError = null;
      state.detailErrors = [];
      navigate("solution");
      break;
    case "select-task":
      chooseTask(target.dataset.taskId);
      break;
    case "open-execution":
      chooseTask(target.dataset.taskId);
      navigate("execution");
      break;
    case "inspect-execution":
      chooseTask(target.dataset.taskId);
      break;
    case "pipeline-stage":
      state.pipelineStage = target.dataset.stage;
      render();
      break;
    case "extract-reference":
      if (!state.taskId) return;
      setMessage("Extracting reference…", "running");
      api(`/api/tasks/${encodeURIComponent(state.taskId)}/reference`, { method: "POST" })
        .then(async () => {
          await loadTaskDetails(state.taskId);
          setMessage("Reference extracted", "ok");
          render();
        })
        .catch((error) => {
          state.referenceError = error.message || "Reference extraction failed.";
          setMessage("Reference extraction failed", "error");
          render();
        });
      break;
    case "retry":
      load();
      break;
    case "export":
      downloadReport(target.dataset.taskId, target.dataset.format);
      break;
    case "copy":
      copyText(target.dataset.value);
      break;
    case "discover":
      setMessage("Discovering candidates…", "running");
      api("/api/discovery", { method: "POST", body: JSON.stringify({ repository_id: state.repositoryId, limit: 25 }) })
        .then((data) => {
          state.data.candidates = data;
          state.selected = new Set();
          state.candidateId = data.items?.[0]?.id || null;
          setMessage(`Discovered ${data.items?.length || 0} candidates`, "ok");
          render();
        })
        .catch((error) => {
          setMessage(`Discovery failed: ${error.message}`, "error");
        });
      break;
    case "toggle-selection": {
      const id = target.dataset.id;
      if (state.selected.has(id)) state.selected.delete(id);
      else state.selected.add(id);
      render();
      break;
    }
    case "inspect-candidate":
      state.candidateId = target.dataset.id;
      render();
      break;
    case "generate": {
      const selectedIds = Array.from(state.selected);
      if (!selectedIds.length) return;
      setMessage("Generating tasks…", "running");
      api("/api/tasks/generate", { method: "POST", body: JSON.stringify({ repository_id: state.repositoryId, candidate_ids: selectedIds }) })
        .then((data) => {
          state.data.tasks = data;
          setMessage(`Generated ${data.items?.length || 0} task(s)`, "ok");
          const first = data.items?.[0];
          if (first) chooseTask(first.id);
        })
        .catch((error) => setMessage(`Generation failed: ${error.message}`, "error"));
      break;
    }
    case "execute-tests":
      if (!state.taskId) return;
      setMessage("Running reference tests…", "running");
      api(`/api/tasks/${encodeURIComponent(state.taskId)}/execute`, { method: "POST" })
        .then(async () => {
          await loadTaskDetails(state.taskId);
          setMessage("Reference tests completed", "ok");
          render();
        })
        .catch((error) => setMessage(`Test execution failed: ${error.message}`, "error"));
      break;
    case "run-validation":
      if (!state.taskId) return;
      setMessage("Running validation…", "running");
      api(`/api/validation/${encodeURIComponent(state.taskId)}/run`, { method: "POST" })
        .then(async (data) => {
          state.data.validation = data;
          await loadTaskDetails(state.taskId);
          setMessage(`Validation ${data.status}`, data.status === "passed" ? "ok" : "error");
          render();
        })
        .catch((error) => setMessage(`Validation failed: ${error.message}`, "error"));
      break;
    case "harbor-generate":
      if (!state.taskId) return;
      setMessage("Generating Harbor package…", "running");
      api(`/api/harbor/packages/${encodeURIComponent(state.taskId)}`, { method: "POST" })
        .then((data) => {
          state.data.packages = { items: packages().map((p) => (p.task_id === state.taskId ? data : p)) };
          setMessage("Harbor package generated", "ok");
          render();
        })
        .catch((error) => setMessage(`Package generation failed: ${error.message}`, "error"));
      break;
    case "harbor-lint":
      if (!state.taskId) return;
      setMessage("Running Harbor lint…", "running");
      api(`/api/harbor/packages/${encodeURIComponent(state.taskId)}/lint`, { method: "POST" })
        .then((data) => {
          state.data.packages = { items: packages().map((p) => (p.task_id === state.taskId ? data : p)) };
          setMessage(`Harbor lint ${data.lint_status}`, data.lint_status === "passed" ? "ok" : "error");
          render();
        })
        .catch((error) => setMessage(`Lint failed: ${error.message}`, "error"));
      break;
    case "harbor-run":
      if (!state.taskId) return;
      setMessage("Running Harbor trial…", "running");
      api(`/api/harbor/packages/${encodeURIComponent(state.taskId)}/run`, { method: "POST" })
        .then((data) => {
          state.data.packages = { items: packages().map((p) => (p.task_id === state.taskId ? data : p)) };
          setMessage(`Harbor trial ${data.execution_status}`, data.execution_status === "passed" ? "ok" : "error");
          render();
        })
        .catch((error) => setMessage(`Trial failed: ${error.message}`, "error"));
      break;
    case "register-repo": {
      const url = document.getElementById("repo-url")?.value?.trim();
      if (!url) return;
      const msg = document.getElementById("repo-message");
      msg.textContent = "";
      msg.className = "form-message";
      setMessage("Registering repository…", "running");
      api("/api/repositories", { method: "POST", body: JSON.stringify({ url }) })
        .then((data) => {
          state.data.repositories = data;
          state.repositoryId = data.items?.[0]?.id || null;
          setMessage("Repository registered", "ok");
          load();
        })
        .catch((error) => {
          msg.textContent = error.message || "Registration failed";
          msg.className = "form-message is-error";
          setMessage("Registration failed", "error");
        });
      break;
    }
    case "select-report":
      state.reportId = target.dataset.taskId;
      render();
      break;
    case "palette-route":
      navigate(target.dataset.route);
      closeCommand();
      break;
    case "palette-task":
      chooseTask(target.dataset.taskId);
      navigate("tasks");
      closeCommand();
      break;
    case "palette-action":
      if (target.dataset.command === "refresh") load();
      closeCommand();
      break;
    case "open-command":
      openCommand();
      break;
    case "close-command":
      closeCommand();
      break;
    case "toggle-sidebar":
      if (window.matchMedia("(max-width: 980px)").matches) {
        document.body.classList.toggle("sidebar-open");
      } else {
        const collapsed = document.body.classList.toggle("sidebar-collapsed");
        localStorage.setItem("codeforge:sidebar-collapsed", collapsed ? "1" : "0");
        syncSidebarToggle();
        setTimeout(mountAnalyticsCharts, 220);
      }
      break;
    case "open-log":
      openLog(target.dataset.testId, target.dataset.phase || "reference");
      break;
    case "close-log":
      closeLog();
      break;
    case "copy-log":
      copyText(state.log.raw, "Log copied to clipboard");
      break;
    case "refresh":
      load();
      break;
  }
}

function handleInput(event) {
  const target = event.target.closest("[data-bind]");
  if (!target) return;
  const binding = target.dataset.bind;
  if (binding === "query") state.query = target.value;
  else if (binding === "category") state.category = target.value;
  else if (binding === "task-query") state.taskQuery = target.value;
  else if (binding === "task-status") state.taskStatus = target.value;
  else if (binding === "task-quality") state.taskQuality = target.value;
  else if (binding === "task-sort") state.taskSort = target.value;
  else if (binding === "exec-query") state.executionQuery = target.value;
  else if (binding === "exec-status") state.executionStatus = target.value;
  else if (binding === "repo-url") return;
  render();
}

function handleChange(event) {
  const target = event.target;
  if (target.id === "repository-select") {
    state.repositoryId = target.value;
    if (!window.CODEFORGE_DEMO) {
      state.candidateId = null;
      state.taskId = null;
      state.selected = new Set();
      load();
    }
    render();
    return;
  }
  if (target.id === "task-select") {
    chooseTask(target.value);
  }
}

function handleKeydown(event) {
  if (event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    const dialog = document.getElementById("command-dialog");
    if (dialog?.open) closeCommand();
    else openCommand();
    return;
  }
  if (event.key === "Escape") {
    closeCommand();
    closeLog();
    closeSidebar();
    return;
  }
  const commandDialog = document.getElementById("command-dialog");
  if (commandDialog?.open) {
    if (event.key === "ArrowDown") { event.preventDefault(); moveCommand(1); }
    else if (event.key === "ArrowUp") { event.preventDefault(); moveCommand(-1); }
    else if (event.key === "Enter") {
      event.preventDefault();
      const active = commandDialog.querySelector(".command-item.is-active");
      if (active) active.click();
    }
  }
}

function init() {
  hydrateIcons();
  state.route = routeFromHash();
  if (localStorage.getItem("codeforge:sidebar-collapsed") === "1") document.body.classList.add("sidebar-collapsed");
  syncSidebarToggle();
  // Rail mode hides the visible nav text, so keep an accessible name on every link.
  document.querySelectorAll("#primary-nav a[data-route]").forEach((link) => {
    const label = link.textContent.trim();
    if (!label) return;
    link.setAttribute("aria-label", label);
    link.title = label;
  });
  window.addEventListener("hashchange", () => {
    state.route = routeFromHash();
    render();
  });
  let chartResizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(chartResizeTimer);
    chartResizeTimer = setTimeout(mountAnalyticsCharts, 140);
  });
  document.body.addEventListener("click", handleAction);
  document.body.addEventListener("input", handleInput);
  document.body.addEventListener("change", handleChange);
  document.body.addEventListener("keydown", handleKeydown);

  const commandDialog = document.getElementById("command-dialog");
  // A click landing on the <dialog> itself is the backdrop; clicks inside .command-box bubble from children.
  commandDialog?.addEventListener("click", (event) => {
    if (event.target === commandDialog) closeCommand();
  });
  commandDialog?.addEventListener("close", () => {
    state.commandQuery = "";
    state.commandIndex = 0;
  });
  document.getElementById("command-input")?.addEventListener("input", (event) => {
    state.commandQuery = event.target.value;
    state.commandIndex = 0;
    renderCommandResults();
  });

  const logDialog = document.getElementById("log-dialog");
  logDialog?.addEventListener("click", (event) => {
    if (event.target === logDialog) closeLog();
  });

  load();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
