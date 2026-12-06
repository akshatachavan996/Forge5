import type { PipelineRun } from "../types";

interface Props {
  runs: PipelineRun[];
  selectedRun: PipelineRun | null;
  onSelectRun: (runId: number) => void;
}

function runPillClass(status: string): string {
  if (status === "passed") return "badge badge-ok";
  if (status === "failed") return "badge badge-fail";
  if (status === "running") return "badge badge-cyan";
  return "badge badge-warn";
}

export function RunLogsPanel({ runs, selectedRun, onSelectRun }: Props) {
  return (
    <section className="panel">
      <div className="section-header">
        <div>
          <h2>Pipeline Runs &amp; Real-Time Logs</h2>
          <p>Persisted in SQLite with exact exit codes, timestamps, and captured stdout/stderr</p>
        </div>
        <span className="badge">{runs.length} recorded runs</span>
      </div>

      <div className="runs-layout">
        <div className="run-list">
          {runs.length === 0 ? (
            <div className="run-item">
              <div className="run-item-top">
                <span>No runs yet</span>
              </div>
              <div className="run-item-meta">
                Trigger Inspect, Package, or Validate above to record a run in SQLite.
              </div>
            </div>
          ) : (
            runs.map((run) => (
              <button
                key={run.id}
                type="button"
                className={`run-item ${selectedRun?.id === run.id ? "selected" : ""}`}
                onClick={() => onSelectRun(run.id)}
              >
                <div className="run-item-top">
                  <span className="mono">
                    #{run.id} · {run.stage}
                  </span>
                  <span className={runPillClass(run.status)}>{run.status.toUpperCase()}</span>
                </div>
                <div className="run-item-meta">
                  {run.duration_ms !== null ? `${run.duration_ms} ms` : "in progress"} ·{" "}
                  {new Date(run.started_at).toLocaleTimeString()}
                </div>
              </button>
            ))
          )}
        </div>

        <div className="terminal-box">
          <div className="terminal-head">
            <span className="mono">
              {selectedRun
                ? `run #${selectedRun.id} | ${selectedRun.command}`
                : "No pipeline run selected"}
            </span>
            <span className="mono">
              {selectedRun
                ? `exit=${selectedRun.exit_code ?? "pending"}`
                : "waiting"}
            </span>
          </div>
          <pre className="terminal-log">
            {selectedRun
              ? selectedRun.logs || "(No output captured)"
              : "Trigger any pipeline stage to inspect live command logs here."}
          </pre>
        </div>
      </div>
    </section>
  );
}
