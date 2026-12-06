import type { DashboardData } from "../types";

interface Props {
  data: DashboardData | null;
  activeAction: string | null;
  includeBuilds: boolean;
  onToggleBuilds: (val: boolean) => void;
  onRunStage: (stage: "inspect" | "package" | "validate" | "all") => void;
}

type NodeState = "idle" | "running" | "passed" | "failed";

function pillClass(state: NodeState): string {
  if (state === "running") return "badge badge-cyan";
  if (state === "passed") return "badge badge-ok";
  if (state === "failed") return "badge badge-fail";
  return "badge";
}

function pillText(state: NodeState): string {
  if (state === "running") return "RUNNING";
  if (state === "passed") return "VERIFIED";
  if (state === "failed") return "FAILED";
  return "READY";
}

export function PipelineDiagram({
  data,
  activeAction,
  includeBuilds,
  onToggleBuilds,
  onRunStage,
}: Props) {
  const isBusy = activeAction !== null;

  const setupState: NodeState =
    activeAction === "all"
      ? "running"
      : data?.health?.repository_pinned
        ? "passed"
        : data
          ? "failed"
          : "idle";

  const inspectState: NodeState =
    activeAction === "inspect" || activeAction === "all"
      ? "running"
      : data?.repository_analysis?.counts?.headers && data?.novelty_screening?.scanned_file_count
        ? "passed"
        : "idle";

  const packageState: NodeState =
    activeAction === "package" || activeAction === "all"
      ? "running"
      : data
        ? data.metrics.tasks_packaged === data.metrics.tasks_total
          ? "passed"
          : "idle"
        : "idle";

  const validateStatus = data?.validation_status?.patch_validation?.status;
  const buildStatus = data?.validation_status?.isolated_builds?.status;
  const validateState: NodeState =
    activeAction === "validate" || activeAction === "all"
      ? "running"
      : validateStatus === "failed" || buildStatus === "failed"
        ? "failed"
        : validateStatus === "passed"
          ? "passed"
          : "idle";

  const nodes: Array<{
    step: string;
    title: string;
    detail: string;
    state: NodeState;
  }> = [
    {
      step: "01 · SETUP",
      title: "Pinned Submodule",
      detail: data?.health?.repository_pinned
        ? `vendor/jsoncpp @ ${data.health.base_commit.slice(0, 8)}`
        : data?.health?.repository_error || "Verifies pinned JsonCpp commit",
      state: setupState,
    },
    {
      step: "02 · INSPECT",
      title: "Analyze & Screen",
      detail: data?.novelty_screening?.scanned_file_count
        ? `${data.repository_analysis?.counts?.headers ?? 0} headers · ${data.novelty_screening.scanned_file_count} files scanned`
        : "Run inspect to analyze API & novelty",
      state: inspectState,
    },
    {
      step: "03 · PACKAGE",
      title: "Task Bundles",
      detail: data
        ? `${data.metrics.tasks_packaged}/${data.metrics.tasks_total} packaged · ${data.metrics.total_patch_bytes.toLocaleString()} B`
        : "Verify task manifests & patches",
      state: packageState,
    },
    {
      step: "04 · VALIDATE",
      title: "Isolated Checks",
      detail:
        validateStatus === "passed"
          ? `Patches ${data?.validation_status.patch_validation.passed_count}/5 · Builds: ${buildStatus}`
          : validateStatus === "failed"
            ? "Validation failure detected — check logs"
            : "Apply patches & verify logs cleanly",
      state: validateState,
    },
  ];

  return (
    <section className="panel pipeline-panel">
      <div className="section-header">
        <div>
          <h2>Animated Forge5 Factory Pipeline</h2>
          <p>Live 2D workflow driven by actual backend subprocess runs and SQLite history</p>
        </div>

        <div className="pipeline-actions">
          <label className="toggle-build">
            <input
              type="checkbox"
              checked={includeBuilds}
              onChange={(e) => onToggleBuilds(e.target.checked)}
              disabled={isBusy}
            />
            Include CMake/CTest builds
          </label>
          <button
            className="btn-action"
            disabled={isBusy}
            onClick={() => onRunStage("inspect")}
          >
            {activeAction === "inspect" ? "Inspecting..." : "Run Inspect"}
          </button>
          <button
            className="btn-action"
            disabled={isBusy}
            onClick={() => onRunStage("package")}
          >
            {activeAction === "package" ? "Packaging..." : "Run Package"}
          </button>
          <button
            className="btn-action"
            disabled={isBusy}
            onClick={() => onRunStage("validate")}
          >
            {activeAction === "validate" ? "Validating..." : "Run Validate"}
          </button>
          <button
            className="btn-action btn-primary"
            disabled={isBusy}
            onClick={() => onRunStage("all")}
          >
            {activeAction === "all" ? "Executing All..." : "Run Full Pipeline"}
          </button>
        </div>
      </div>

      <div className="pipeline-stage-wrap">
        <svg className="pipeline-svg-bg" viewBox="0 0 1000 44" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="forgeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#8b5cf6" />
              <stop offset="50%" stopColor="#22d3ee" />
              <stop offset="100%" stopColor="#34d399" />
            </linearGradient>
          </defs>
          <path d="M 110 22 L 890 22" className="flow-path" />
          <path
            d="M 110 22 L 890 22"
            className={`flow-energy ${isBusy ? "active" : ""}`}
          />
          <circle cx="110" cy="22" r="5" fill="#8b5cf6" />
          <circle cx="370" cy="22" r="5" fill="#6366f1" />
          <circle cx="630" cy="22" r="5" fill="#06b6d4" />
          <circle cx="890" cy="22" r="5" fill="#34d399" />
        </svg>

        <div className="pipeline-nodes">
          {nodes.map((node) => (
            <div key={node.step} className={`pipeline-node node-${node.state}`}>
              <div className="node-top">
                <span className="node-step">{node.step}</span>
                <span className={pillClass(node.state)}>
                  {node.state === "running" && <span className="pulse-dot" />}
                  {pillText(node.state)}
                </span>
              </div>
              <h3 className="node-title">{node.title}</h3>
              <p className="node-sub">{node.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
