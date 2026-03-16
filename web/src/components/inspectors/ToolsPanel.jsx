import StatusChip from "../ui/StatusChip";
import { formatTime, short } from "../../lib/formatters";

export default function ToolsPanel({ recentToolResults }) {
  return (
    <>
      <div className="panel-title">Tools</div>
      <div className="tool-list">
        {recentToolResults.length === 0 && <div className="empty">No tool results yet.</div>}
        {recentToolResults.map((event) => (
          <article className="tool-item" key={event.sequence}>
            <div className="row">
              <strong>{event.data?.tool_name || "tool"}</strong>
              <StatusChip tone={event.data?.success ? "ok" : "bad"}>
                {event.data?.success ? "success" : "failed"}
              </StatusChip>
            </div>
            <small>
              step {event.data?.step || "-"} | {formatTime(event.timestamp)}
            </small>
            {event.data?.error ? (
              <p className="tool-error">{short(event.data.error, 180)}</p>
            ) : (
              <p className="tool-text">
                {short(
                  event.data?.result?.title ||
                    event.data?.result?.summary ||
                    event.data?.result?.query ||
                    "Completed",
                  180,
                )}
              </p>
            )}
          </article>
        ))}
      </div>
    </>
  );
}
