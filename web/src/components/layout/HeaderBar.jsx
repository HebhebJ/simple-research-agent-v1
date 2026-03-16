import StatusChip from "../ui/StatusChip";
import { statusClass } from "../../lib/formatters";

export default function HeaderBar({ status, activeRunId, eventCount, runCount }) {
  return (
    <header className="header">
      <h1>Research Console</h1>
      <p>Live run observability for model decisions, tool traces, and final artifacts.</p>
      <div className="header-metrics">
        <StatusChip tone={statusClass(status || "queued")}>{status || "idle"}</StatusChip>
        <small>{activeRunId ? `Run: ${activeRunId}` : "No active run selected"}</small>
        <small>{eventCount} events</small>
        <small>{runCount} saved runs</small>
      </div>
    </header>
  );
}
