import type { TaskDetail } from "../types";

interface Props {
  task: TaskDetail | null;
  loading: boolean;
  onClose: () => void;
}

export function TaskModal({ task, loading, onClose }: Props) {
  if (!loading && !task) return null;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        {loading && !task ? (
          <p>Loading task package details...</p>
        ) : (
          task && (
            <>
              <div className="modal-head">
                <div>
                  <span className="task-id">
                    {task.id} · {task.folder} · {task.standard}
                  </span>
                  <h2 style={{ margin: "4px 0 4px" }}>{task.title}</h2>
                  <p style={{ margin: 0, color: "var(--text-muted)", fontSize: 12 }}>
                    Base commit: <span className="mono">{task.base_commit}</span>
                  </p>
                </div>
                <button type="button" className="btn-ghost" onClick={onClose}>
                  Close
                </button>
              </div>

              <div className="repo-meta-grid" style={{ marginBottom: 14 }}>
                <div className="repo-stat">
                  <strong>{task.patch_bytes.toLocaleString()} B</strong>
                  <span>{task.patch_path}</span>
                </div>
                <div className="repo-stat">
                  <strong>
                    {task.tests_passed ?? 0}/{task.expected_tests}
                  </strong>
                  <span>Recorded feature assertions</span>
                </div>
                <div className="repo-stat">
                  <strong>{task.build_status}</strong>
                  <span>CTest regression: {task.ctest_status}</span>
                </div>
              </div>

              <h3 style={{ fontSize: 13, color: "var(--cyan-bright)" }}>Changed Files</h3>
              <pre className="modal-pre">{task.changed_files.join("\n") || "None"}</pre>

              <h3 style={{ fontSize: 13, color: "var(--cyan-bright)" }}>Instruction</h3>
              <pre className="modal-pre">{task.instruction_md}</pre>

              <h3 style={{ fontSize: 13, color: "var(--cyan-bright)" }}>
                Reference Patch Preview ({task.patch_path})
              </h3>
              <pre className="modal-pre">{task.patch_preview}</pre>

              <h3 style={{ fontSize: 13, color: "var(--cyan-bright)" }}>
                SQLite Snapshot History
              </h3>
              <pre className="modal-pre">
                {task.recent_snapshots.length > 0
                  ? JSON.stringify(task.recent_snapshots, null, 2)
                  : "No persisted SQLite snapshots recorded yet. Run inspect/package/validate to persist."}
              </pre>
            </>
          )
        )}
      </div>
    </div>
  );
}
