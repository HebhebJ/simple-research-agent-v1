export function formatTime(value) {
  if (!value) return "-";
  return new Date(value).toLocaleString();
}

export function formatDuration(ms) {
  if (!Number.isFinite(ms)) return "-";
  if (ms < 1000) return `${ms} ms`;
  const s = Math.floor(ms / 1000);
  const rem = ms % 1000;
  return `${s}.${String(rem).padStart(3, "0")} s`;
}

export function formatNumber(value) {
  if (!Number.isFinite(Number(value))) return "0";
  return Number(value).toLocaleString();
}

export function short(text, max = 180) {
  const value = String(text || "");
  if (value.length <= max) return value;
  return `${value.slice(0, max)}...`;
}

export function safeJson(value) {
  try {
    return JSON.stringify(value || {}, null, 2);
  } catch {
    return "{}";
  }
}

export function statusClass(status) {
  if (status === "completed") return "ok";
  if (status === "failed") return "bad";
  if (status === "running") return "live";
  return "wait";
}

export function eventTone(type, data) {
  if (type === "model.error") return "bad";
  if (type === "tool.completed" && data?.success === false) return "bad";
  if (type === "run.failed" || type === "run.terminated") return "bad";
  if (type === "run.completed" || type === "run.finish_requested") return "ok";
  if (type.includes("started") || type.includes("requested")) return "live";
  return "wait";
}

export function eventSummary(event) {
  const { type, data } = event;
  if (type === "step.started") return `Step ${data.step} of ${data.max_steps}`;
  if (type === "model.requested") return `Model call: ${data.model}`;
  if (type === "model.responded") {
    const action = data?.parsed_decision?.action || "unknown";
    return `Model responded with action "${action}" in ${formatDuration(data.duration_ms || 0)}`;
  }
  if (type === "model.error") return `Model error: ${short(data.error, 140)}`;
  if (type === "decision.made") {
    return `Decision: ${data.action}${data.tool_name ? ` -> ${data.tool_name}` : ""}`;
  }
  if (type === "tool.started") return `Tool start: ${data.tool_name}`;
  if (type === "tool.skipped") return `Tool skipped: ${data.tool_name} (${data.reason})`;
  if (type === "tool.completed") {
    if (data.success) return `Tool success: ${data.tool_name}`;
    return `Tool failed: ${data.tool_name} (${short(data.error, 90)})`;
  }
  if (type === "state.updated") {
    return `State: ${data.source_count || 0} sources, ${data.observation_count || 0} notes`;
  }
  if (type === "run.completed") return `Run complete in ${data.step_count} steps`;
  if (type === "run.finish_blocked") return "Finish blocked: evidence not sufficient";
  if (type === "run.terminated") return `Run terminated (${data.reason || "unknown"})`;
  if (type === "run.max_steps_reached") return "Run reached max steps";
  return type;
}
