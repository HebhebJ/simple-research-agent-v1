import { useState } from "react";
import StatusChip from "../ui/StatusChip";
import {
  eventSummary,
  eventTone,
  formatTime,
  safeJson,
  statusClass,
} from "../../lib/formatters";

export default function TimelinePanel({
  filter,
  eventType,
  eventTypes,
  status,
  streamState,
  autoScroll,
  filteredEvents,
  allEventCount,
  loadingRun,
  timelineRef,
  onFilterChange,
  onEventTypeChange,
  onAutoScrollChange,
}) {
  const [expandedEvents, setExpandedEvents] = useState(() => new Set());

  function toggleEvent(sequence) {
    setExpandedEvents((prev) => {
      const next = new Set(prev);
      if (next.has(sequence)) next.delete(sequence);
      else next.add(sequence);
      return next;
    });
  }

  return (
    <section className="panel timeline">
      <div className="panel-title">Timeline</div>
      <div className="timeline-head">
        <input
          value={filter}
          onChange={(event) => onFilterChange(event.target.value)}
          placeholder="Filter events..."
        />
        <select value={eventType} onChange={(event) => onEventTypeChange(event.target.value)}>
          {eventTypes.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
        <StatusChip tone={statusClass(status || "queued")}>{status || "idle"}</StatusChip>
        <small>stream: {streamState}</small>
        <label className="check compact">
          <input
            type="checkbox"
            checked={autoScroll}
            onChange={(event) => onAutoScrollChange(event.target.checked)}
          />
          Auto-scroll
        </label>
        <small>
          showing {filteredEvents.length}/{allEventCount}
        </small>
      </div>
      <div className="timeline-list" ref={timelineRef}>
        {loadingRun && <div className="empty">Loading run events...</div>}
        {filteredEvents.map((event) => (
          <article
            key={event.sequence}
            className={`event-card clickable ${expandedEvents.has(event.sequence) ? "expanded" : ""}`}
            onClick={() => toggleEvent(event.sequence)}
          >
            <div className="row">
              <StatusChip tone={eventTone(event.type, event.data)}>{event.type}</StatusChip>
              <small>#{event.sequence}</small>
            </div>
            <p className="event-summary">{eventSummary(event)}</p>
            <small className="event-meta">
              {formatTime(event.timestamp)} | {expandedEvents.has(event.sequence) ? "click to collapse" : "click for raw payload"}
            </small>
            {expandedEvents.has(event.sequence) && (
              <div className="raw-inline" onClick={(clickEvent) => clickEvent.stopPropagation()}>
                <pre>{safeJson(event.data)}</pre>
              </div>
            )}
          </article>
        ))}
        {filteredEvents.length === 0 && <div className="empty">No events yet.</div>}
      </div>
    </section>
  );
}
