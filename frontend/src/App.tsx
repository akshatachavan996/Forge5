import { useCallback, useEffect, useState } from "react";
import { api, apiUrl } from "./api";
import { ArtifactsPanel } from "./components/ArtifactsPanel";
import { PipelineDiagram } from "./components/PipelineDiagram";
import { RunLogsPanel } from "./components/RunLogsPanel";
import { TaskCard } from "./components/TaskCard";
import { TaskModal } from "./components/TaskModal";
import { ValidationPanel } from "./components/ValidationPanel";
import type { ArtifactItem, DashboardData, PipelineRun, TaskDetail } from "./types";

export function App() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [selectedRun, setSelectedRun] = useState<PipelineRun | null>(null);
  const [selectedTask, setSelectedTask] = useState<TaskDetail | null>(null);
  const [taskLoading, setTaskLoading] = useState(false);
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const [includeBuilds, setIncludeBuilds] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedCommit, setCopiedCommit] = useState(false);
  const [previewArtifact, setPreviewArtifact] = useState<{
    item: ArtifactItem;
    content: string;
  } | null>(null);

  const loadDashboard = useCallback(async (preserveSelection = true) => {
    try {
      const payload = await api.getDashboard();
      setData(payload);
      setError(null);
      if (payload.recent_runs.length > 0) {
        setSelectedRun((prev) => {
          if (preserveSelection && prev) {
            const updated = payload.recent_runs.find((r) => r.id === prev.id);
            if (updated) return updated;
          }
          return payload.recent_runs[0];
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach Forge5 backend API");
    }
  }, []);

  useEffect(() => {
    void loadDashboard(false);
    const timer = window.setInterval(() => {
      void loadDashboard(true);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [loadDashboard]);

  const handleRunStage = async (stage: "inspect" | "package" | "validate" | "all") => {
    setActiveAction(stage);
    setError(null);
    try {
      let run: PipelineRun;
      if (stage === "inspect") run = await api.runInspect();
      else if (stage === "package") run = await api.runPackage();
      else if (stage === "validate") run = await api.runValidate(includeBuilds);
      else run = await api.runAll(includeBuilds);

      setSelectedRun(run);
      await loadDashboard(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pipeline execution failed");
    } finally {
      setActiveAction(null);
    }
  };

  const handleSelectRun = async (runId: number) => {
    try {
      const detail = await api.getRun(runId);
      setSelectedRun(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load run logs");
    }
  };

  const handleSelectTask = async (taskId: string) => {
    setTaskLoading(true);
    try {
      const detail = await api.getTask(taskId);
      setSelectedTask(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to load task ${taskId}`);
    } finally {
      setTaskLoading(false);
    }
  };

  const handlePreviewArtifact = async (item: ArtifactItem) => {
    try {
      const content = await api.fetchArtifactText(item.url);
      setPreviewArtifact({ item, content });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to preview artifact");
    }
  };

  const handleCopyCommit = async () => {
    const commit = data?.health?.base_commit;
    if (!commit) return;
    try {
      await navigator.clipboard.writeText(commit);
      setCopiedCommit(true);
      window.setTimeout(() => setCopiedCommit(false), 1800);
    } catch {
      // clipboard unavailable
    }
  };

  const health = data?.health;
  const apiHealthy = health?.status === "ok";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">F5</div>
          <div className="brand-title">
            <strong>FORGE5 // CODING TASK FACTORY</strong>
            <span>JsonCpp Benchmark Synthesis, Patch Verification &amp; Build Telemetry</span>
          </div>
        </div>

        <div className="health-strip">
          <span className={`badge ${health ? (apiHealthy ? "badge-ok" : "badge-warn") : "badge-fail"}`}>
            <span className="pulse-dot" />
            API: {health ? health.status.toUpperCase() : "OFFLINE"}
          </span>
          <span className={`badge ${health?.database === "connected" ? "badge-cyan" : "badge-warn"}`}>
            SQLite: {health?.database || "unknown"}
          </span>
          <span className={`badge ${health?.cmake_available ? "badge-violet" : "badge-warn"}`}>
            CMake: {health?.cmake_available ? "ready" : "unavailable"}
          </span>
          <button type="button" className="btn-ghost" onClick={() => void loadDashboard(true)}>
            Refresh
          </button>
        </div>
      </header>

      {error && (
        <div className="error-banner">
          <strong>Backend notice:</strong> {error}
        </div>
      )}

      <section className="hero-grid">
        <div className="panel hero-panel">
          <div className="eyebrow">Evidence-Driven Task Factory · Innodata Challenge 01</div>
          <h1>
            Grounded C++ Tasks, <span>Verified End-to-End.</span>
          </h1>
          <p className="hero-subtitle">
            Every task package (F001–F005) targets the pinned JsonCpp upstream submodule,
            applies an isolated git diff onto a clean checkout, and records genuine build
            and regression test telemetry in SQLite without fabricated pass states.
          </p>
        </div>

        <div className="panel commit-card">
          <div>
            <div className="commit-label">
              <span>PINNED REPOSITORY ({health?.source_path || "vendor/jsoncpp"})</span>
              <span className={`badge ${health?.repository_pinned ? "badge-ok" : "badge-fail"}`}>
                {health?.repository_pinned ? "PIN VERIFIED" : "UNVERIFIED"}
              </span>
            </div>
            <div className="commit-hash-box" style={{ marginTop: 8 }}>
              <span>{health?.base_commit || "Connecting to API..."}</span>
              <button type="button" className="btn-ghost" onClick={() => void handleCopyCommit()}>
                {copiedCommit ? "Copied" : "Copy"}
              </button>
            </div>
          </div>

          <div className="repo-meta-grid">
            <div className="repo-stat">
              <strong>{data?.repository_analysis?.counts?.headers ?? "—"}</strong>
              <span>Public headers</span>
            </div>
            <div className="repo-stat">
              <strong>{data?.repository_analysis?.counts?.api_symbols ?? "—"}</strong>
              <span>API symbols</span>
            </div>
            <div className="repo-stat">
              <strong>{data?.novelty_screening?.scanned_file_count ?? "—"}</strong>
              <span>Novelty scanned</span>
            </div>
          </div>
        </div>
      </section>

      <section className="metrics-grid">
        <div className="metric-card">
          <div className="metric-label">Task Packages Ready</div>
          <div className="metric-value">
            {data ? `${data.metrics.tasks_packaged}/${data.metrics.tasks_total}` : "—"}
          </div>
          <div className="metric-sub">F001–F005 structure &amp; manifests</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Patches Validated</div>
          <div className="metric-value">
            {data ? `${data.metrics.patches_validated}/${data.metrics.tasks_total}` : "—"}
          </div>
          <div className="metric-sub">Isolated git apply --check</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Recorded Assertions</div>
          <div className="metric-value">
            {data ? `${data.metrics.tests_passed} pass` : "—"}
          </div>
          <div className="metric-sub">
            {data ? `${data.metrics.tests_failed} failed across task logs` : "Awaiting API"}
          </div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Persisted Runs</div>
          <div className="metric-value">{data ? data.metrics.total_runs : "—"}</div>
          <div className="metric-sub">
            {data ? `${data.metrics.total_patch_bytes.toLocaleString()} total patch bytes` : "SQLite"}
          </div>
        </div>
      </section>

      <PipelineDiagram
        data={data}
        activeAction={activeAction}
        includeBuilds={includeBuilds}
        onToggleBuilds={setIncludeBuilds}
        onRunStage={handleRunStage}
      />

      <section style={{ marginBottom: 22 }}>
        <div className="section-header">
          <div>
            <h2>Task Packages (F001–F005)</h2>
            <p>Click any task card to inspect instructions, diff preview, and SQLite snapshots</p>
          </div>
        </div>
        <div className="tasks-grid">
          {(data?.tasks || []).map((task) => (
            <TaskCard key={task.id} task={task} onSelect={handleSelectTask} />
          ))}
        </div>
      </section>

      <section className="lower-grid">
        <RunLogsPanel
          runs={data?.recent_runs || []}
          selectedRun={selectedRun}
          onSelectRun={handleSelectRun}
        />
        <div className="side-stack">
          <ValidationPanel validation={data?.validation_status || null} />
          <ArtifactsPanel
            artifacts={data?.artifacts || []}
            onPreview={handlePreviewArtifact}
          />
        </div>
      </section>

      <TaskModal
        task={selectedTask}
        loading={taskLoading}
        onClose={() => setSelectedTask(null)}
      />

      {previewArtifact && (
        <div className="modal-backdrop" onClick={() => setPreviewArtifact(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-head">
              <div>
                <span className="task-id">{previewArtifact.item.path}</span>
                <h2 style={{ margin: "4px 0 0" }}>{previewArtifact.item.name}</h2>
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <a
                  className="btn-ghost"
                  href={apiUrl(previewArtifact.item.url)}
                  target="_blank"
                  rel="noreferrer"
                  style={{ textDecoration: "none" }}
                >
                  Open Raw
                </a>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setPreviewArtifact(null)}
                >
                  Close
                </button>
              </div>
            </div>
            <pre className="modal-pre" style={{ maxHeight: "65vh" }}>
              {previewArtifact.content}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
