import type { TaskSummary } from "../types";

interface Props {
  task: TaskSummary;
  onSelect: (taskId: string) => void;
}

function statusBadge(task: TaskSummary): { cls: string; label: string } {
  if (task.status === "verified") return { cls: "badge badge-ok", label: "VERIFIED" };
  if (task.status === "patch_validated") return { cls: "badge badge-cyan", label: "PATCH OK" };
  if (task.status === "packaged") return { cls: "badge badge-violet", label: "PACKAGED" };
  if (task.status === "failed" || task.status === "incomplete") {
    return { cls: "badge badge-fail", label: task.status.toUpperCase() };
  }
  return { cls: "badge badge-warn", label: task.status.toUpperCase() };
}

export function TaskCard({ task, onSelect }: Props) {
  const badge = statusBadge(task);
  const testSummary =
    task.tests_passed !== null && task.tests_failed !== null
      ? `${task.tests_passed}/${task.expected_tests} pass · ${task.tests_failed} fail`
      : "No log recorded";

  const buildLabel =
    task.build_status === "passed"
      ? "Build PASS"
      : task.build_status === "failed"
        ? "Build FAIL"
        : "Build not run";

  const patchLabel =
    task.patch_validated === true
      ? "Applied clean"
      : task.patch_validated === false
        ? "Patch failed"
        : "Not checked";

  return (
    <button
      type="button"
      className="task-card"
      onClick={() => onSelect(task.id)}
      title={`Inspect ${task.id} details and solution.patch`}
    >
      <div>
        <div className="task-head">
          <span className="task-id">{task.id}</span>
          <span className={badge.cls}>{badge.label}</span>
        </div>
        <h3 className="task-title">{task.title}</h3>
        <p className="task-standard">{task.standard}</p>
        <p className="task-desc">{task.description}</p>
      </div>

      <div className="task-meta">
        <div className="task-meta-row">
          <span>Tests</span>
          <span className="mono">{testSummary}</span>
        </div>
        <div className="task-meta-row">
          <span>Patch</span>
          <span className="mono">
            {patchLabel} ({task.patch_bytes.toLocaleString()} B)
          </span>
        </div>
        <div className="task-meta-row">
          <span>CMake / CTest</span>
          <span className="mono">
            {buildLabel} · {task.ctest_status}
          </span>
        </div>
      </div>
    </button>
  );
}
