import MetricCard from "../ui/MetricCard";
import { formatDuration, short } from "../../lib/formatters";

export default function ModelPanel({ latestDecision, latestModelResponse, latestModelError, currentMetrics }) {
  return (
    <>
      <div className="panel-title">Model</div>
      <div className="inspector">
        <div className="inspector-row">
          <small>Action</small>
          <strong>{latestDecision?.data?.action || "-"}</strong>
        </div>
        <div className="inspector-row">
          <small>Reason</small>
          <span>{short(latestDecision?.data?.reason || "-", 220)}</span>
        </div>
        <div className="inspector-grid">
          <MetricCard label="Duration" value={formatDuration(latestModelResponse?.data?.duration_ms || 0)} />
          <MetricCard
            label="Prompt tokens"
            value={
              latestModelResponse?.data?.usage?.prompt_tokens ??
              currentMetrics?.token_usage?.prompt_tokens ??
              0
            }
          />
          <MetricCard
            label="Completion tokens"
            value={
              latestModelResponse?.data?.usage?.completion_tokens ??
              currentMetrics?.token_usage?.completion_tokens ??
              0
            }
          />
          <MetricCard
            label="Total tokens"
            value={
              latestModelResponse?.data?.usage?.total_tokens ??
              currentMetrics?.token_usage?.total_tokens ??
              0
            }
          />
        </div>
        {latestModelError && (
          <div className="inspector-alert bad">
            <strong>Latest model error</strong>
            <p>{short(latestModelError.data?.error || "-", 260)}</p>
          </div>
        )}
      </div>
    </>
  );
}
