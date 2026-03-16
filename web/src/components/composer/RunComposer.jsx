export default function RunComposer({
  query,
  maxSteps,
  debug,
  creating,
  onQueryChange,
  onMaxStepsChange,
  onDebugChange,
  onStart,
}) {
  return (
    <section className="composer">
      <textarea
        value={query}
        onChange={(event) => onQueryChange(event.target.value)}
        onKeyDown={(event) => {
          if ((event.ctrlKey || event.metaKey) && event.key === "Enter") onStart();
        }}
        placeholder="Enter a research request..."
      />
      <div className="composer-controls">
        <label className="field">
          <span>Max steps</span>
          <input
            type="number"
            min="1"
            max="30"
            value={maxSteps}
            onChange={(event) => onMaxStepsChange(event.target.value)}
          />
        </label>
        <label className="check field check-field">
          <input
            type="checkbox"
            checked={debug}
            onChange={(event) => onDebugChange(event.target.checked)}
          />
          <span>Debug mode</span>
        </label>
        <button disabled={creating} onClick={onStart}>
          {creating ? "Starting..." : "Start Run"}
        </button>
        <small className="hint">Ctrl/Cmd + Enter to run</small>
      </div>
    </section>
  );
}
