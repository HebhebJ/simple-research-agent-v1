import MetricCard from "../ui/MetricCard";
import { formatDuration, formatNumber } from "../../lib/formatters";

export default function RunTotalsPanel({ totals }) {
  return (
    <section className="panel totals-panel">
      <div className="panel-title">Run Totals</div>
      <div className="inspector-grid totals-grid">
        <MetricCard label="Total runtime" value={formatDuration(totals.runtimeMs)} />
        <MetricCard label="Total steps" value={formatNumber(totals.steps)} />
        <MetricCard label="Total failures" value={formatNumber(totals.failures)} />
        <MetricCard label="Total sources" value={formatNumber(totals.sources)} />
        <MetricCard label="Prompt tokens" value={formatNumber(totals.promptTokens)} />
        <MetricCard label="Completion tokens" value={formatNumber(totals.completionTokens)} />
        <MetricCard label="Total tokens" value={formatNumber(totals.totalTokens)} />
      </div>
    </section>
  );
}
