import StatusChip from "../ui/StatusChip";
import { formatTime, statusClass } from "../../lib/formatters";

export default function RunHistory({ runs, activeRunId, loadingRuns, onSelectRun }) {
  return (
    <aside className="panel history">
      <div className="panel-title">Run History</div>
      <div className="history-list">
        {loadingRuns && <div className="empty">Loading runs...</div>}
        {!loadingRuns && runs.length === 0 && <div className="empty">No runs yet.</div>}
        {runs.map((run) => (
          <button
            key={run.run_id}
            className={`run-item ${run.run_id === activeRunId ? "active" : ""}`}
            onClick={() => onSelectRun(run)}
          >
            <div className="row">
              <StatusChip tone={statusClass(run.status)}>{run.status}</StatusChip>
              <small>{run.metrics?.step_count || 0} steps</small>
            </div>
            <strong>{run.query}</strong>
            <small>{formatTime(run.created_at)}</small>
          </button>
        ))}
      </div>
    </aside>
  );
}
