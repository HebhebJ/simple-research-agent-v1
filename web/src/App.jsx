import { useEffect, useMemo, useRef, useState } from "react";
import RunComposer from "./components/composer/RunComposer";
import RunHistory from "./components/history/RunHistory";
import ModelPanel from "./components/inspectors/ModelPanel";
import StatePanel from "./components/inspectors/StatePanel";
import ToolsPanel from "./components/inspectors/ToolsPanel";
import HeaderBar from "./components/layout/HeaderBar";
import ReportPanel from "./components/report/ReportPanel";
import RunTotalsPanel from "./components/report/RunTotalsPanel";
import TimelinePanel from "./components/timeline/TimelinePanel";

const API_BASE = "";

function App() {
  const [query, setQuery] = useState("");
  const [maxSteps, setMaxSteps] = useState("6");
  const [debug, setDebug] = useState(false);
  const [runs, setRuns] = useState([]);
  const [activeRunId, setActiveRunId] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  const [events, setEvents] = useState([]);
  const [filter, setFilter] = useState("");
  const [eventType, setEventType] = useState("all");
  const [creating, setCreating] = useState(false);
  const [streamState, setStreamState] = useState("idle");
  const [autoScroll, setAutoScroll] = useState(true);
  const [loadingRuns, setLoadingRuns] = useState(false);
  const [loadingRun, setLoadingRun] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const sourceRef = useRef(null);
  const timelineRef = useRef(null);

  const isRunning = snapshot?.summary?.status === "running";

  async function loadRuns() {
    setLoadingRuns(true);
    try {
      const response = await fetch(`${API_BASE}/api/runs`);
      if (!response.ok) throw new Error(`Failed to load runs (${response.status})`);
      const payload = await response.json();
      setRuns(payload.runs || []);
      setErrorMessage("");
    } catch (error) {
      setErrorMessage(error.message || "Failed to load runs");
    } finally {
      setLoadingRuns(false);
    }
  }

  async function loadRun(runId) {
    setLoadingRun(true);
    try {
      const response = await fetch(`${API_BASE}/api/runs/${runId}`);
      if (!response.ok) throw new Error(`Failed to load run (${response.status})`);
      const payload = await response.json();
      setSnapshot(payload);
      setEvents(payload.events || []);
      setActiveRunId(runId);
      setErrorMessage("");
    } catch (error) {
      setErrorMessage(error.message || "Failed to load run");
    } finally {
      setLoadingRun(false);
    }
  }

  function closeStream() {
    if (sourceRef.current) {
      sourceRef.current.close();
      sourceRef.current = null;
    }
  }

  function openStream(runId) {
    closeStream();
    setStreamState("connecting");
    const source = new EventSource(`${API_BASE}/api/runs/${runId}/events`);
    source.onopen = () => setStreamState("connected");
    source.onmessage = (event) => {
      const next = JSON.parse(event.data);
      setEvents((prev) => {
        if (prev.some((item) => item.sequence === next.sequence)) return prev;
        return [...prev, next].sort((a, b) => a.sequence - b.sequence);
      });
      setSnapshot((prev) => {
        if (!prev) return prev;
        const merged = { ...prev };
        if (!merged.events) merged.events = [];
        if (!merged.events.some((item) => item.sequence === next.sequence)) {
          merged.events = [...merged.events, next];
        }
        return merged;
      });
      if (next.type === "run.completed" || next.type === "run.failed") {
        setStreamState("closed");
        loadRun(runId);
        loadRuns();
      }
    };
    source.onerror = () => {
      setStreamState("closed");
      closeStream();
    };
    sourceRef.current = source;
  }

  async function startRun() {
    if (!query.trim()) return;
    setCreating(true);
    try {
      const response = await fetch(`${API_BASE}/api/runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: query.trim(),
          max_steps: Number(maxSteps) || undefined,
          debug,
        }),
      });
      if (!response.ok) throw new Error(`Failed to start run (${response.status})`);
      const payload = await response.json();
      const run = payload.run;
      await loadRuns();
      await loadRun(run.run_id);
      openStream(run.run_id);
      setErrorMessage("");
      setFilter("");
      setEventType("all");
    } catch (error) {
      setErrorMessage(error.message || "Failed to start run");
    } finally {
      setCreating(false);
    }
  }

  function handleSelectRun(run) {
    loadRun(run.run_id);
    if (run.status === "running") {
      openStream(run.run_id);
    } else {
      closeStream();
      setStreamState("closed");
    }
  }

  useEffect(() => {
    loadRuns();
    return () => closeStream();
  }, []);

  useEffect(() => {
    if (!activeRunId) return;
    if (!isRunning) return;
    openStream(activeRunId);
  }, [activeRunId, isRunning]);

  const filteredEvents = useMemo(() => {
    const pattern = filter.trim().toLowerCase();
    return events.filter((event) => {
      if (eventType !== "all" && event.type !== eventType) return false;
      if (!pattern) return true;
      return JSON.stringify(event).toLowerCase().includes(pattern);
    });
  }, [events, filter, eventType]);

  const eventTypes = useMemo(
    () => ["all", ...new Set(events.map((event) => event.type))],
    [events],
  );

  const stateEvent = useMemo(
    () => [...events].reverse().find((event) => event.type === "state.updated") || null,
    [events],
  );

  const latestDecision = useMemo(
    () => [...events].reverse().find((event) => event.type === "decision.made") || null,
    [events],
  );

  const latestModelResponse = useMemo(
    () => [...events].reverse().find((event) => event.type === "model.responded") || null,
    [events],
  );

  const latestModelError = useMemo(
    () => [...events].reverse().find((event) => event.type === "model.error") || null,
    [events],
  );

  const recentToolResults = useMemo(
    () => [...events].filter((event) => event.type === "tool.completed").slice(-8).reverse(),
    [events],
  );

  const currentMetrics = stateEvent?.data || snapshot?.summary?.metrics || {};

  const runTotals = useMemo(() => {
    const summaryMetrics = snapshot?.summary?.metrics || {};
    const tokenUsage = currentMetrics?.token_usage || summaryMetrics?.token_usage || {};
    return {
      runtimeMs: summaryMetrics?.duration_ms || 0,
      steps: summaryMetrics?.step_count || currentMetrics?.step || 0,
      failures: summaryMetrics?.failure_count ?? currentMetrics?.failure_count ?? 0,
      sources: currentMetrics?.source_count || 0,
      promptTokens: tokenUsage?.prompt_tokens || 0,
      completionTokens: tokenUsage?.completion_tokens || 0,
      totalTokens: tokenUsage?.total_tokens || 0,
    };
  }, [snapshot, currentMetrics]);

  useEffect(() => {
    if (!autoScroll || !timelineRef.current) return;
    timelineRef.current.scrollTop = timelineRef.current.scrollHeight;
  }, [filteredEvents, autoScroll]);

  return (
    <div className="page">
      <HeaderBar
        status={snapshot?.summary?.status}
        activeRunId={activeRunId}
        eventCount={events.length}
        runCount={runs.length}
      />

      <RunComposer
        query={query}
        maxSteps={maxSteps}
        debug={debug}
        creating={creating}
        onQueryChange={setQuery}
        onMaxStepsChange={setMaxSteps}
        onDebugChange={setDebug}
        onStart={startRun}
      />

      {errorMessage && <div className="panel error-banner">{errorMessage}</div>}

      <RunTotalsPanel totals={runTotals} />

      <main className="layout">
        <RunHistory
          runs={runs}
          activeRunId={activeRunId}
          loadingRuns={loadingRuns}
          onSelectRun={handleSelectRun}
        />

        <TimelinePanel
          filter={filter}
          eventType={eventType}
          eventTypes={eventTypes}
          status={snapshot?.summary?.status}
          streamState={streamState}
          autoScroll={autoScroll}
          filteredEvents={filteredEvents}
          allEventCount={events.length}
          loadingRun={loadingRun}
          timelineRef={timelineRef}
          onFilterChange={setFilter}
          onEventTypeChange={setEventType}
          onAutoScrollChange={setAutoScroll}
        />

        <aside className="panel side">
          <ModelPanel
            latestDecision={latestDecision}
            latestModelResponse={latestModelResponse}
            latestModelError={latestModelError}
            currentMetrics={currentMetrics}
          />
          <ToolsPanel recentToolResults={recentToolResults} />
          <StatePanel currentMetrics={currentMetrics} snapshot={snapshot} />
        </aside>
      </main>

      <ReportPanel snapshot={snapshot} />
    </div>
  );
}

export default App;
