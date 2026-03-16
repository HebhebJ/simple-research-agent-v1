import MetricCard from "../ui/MetricCard";
import { safeJson } from "../../lib/formatters";

export default function StatePanel({ currentMetrics, snapshot }) {
  return (
    <>
      <div className="panel-title">State</div>
      <div className="inspector-grid">
        <MetricCard label="Step" value={currentMetrics?.step || snapshot?.summary?.metrics?.step_count || 0} />
        <MetricCard label="Sources" value={currentMetrics?.source_count || 0} />
        <MetricCard label="Observations" value={currentMetrics?.observation_count || 0} />
        <MetricCard label="Failures" value={currentMetrics?.failure_count || 0} />
        <MetricCard label="High confidence" value={currentMetrics?.high_confidence_count || 0} />
        <MetricCard label="Low quality" value={currentMetrics?.low_quality_count || 0} />
      </div>
      <details className="raw-block">
        <summary>Raw state payload</summary>
        <pre>{safeJson(currentMetrics)}</pre>
      </details>
    </>
  );
}
