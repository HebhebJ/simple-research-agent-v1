import { useRef } from "react";
import ReactMarkdown from "react-markdown";
import { formatDuration, formatTime } from "../../lib/formatters";

export default function ReportPanel({ snapshot }) {
  const reportRef = useRef(null);
  const finalReport = snapshot?.artifacts?.final_report || "";

  function sanitizeFilename(value) {
    return String(value || "research-report")
      .toLowerCase()
      .replace(/[^a-z0-9-_]+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^-|-$/g, "")
      .slice(0, 80);
  }

  function downloadMarkdown() {
    if (!finalReport) return;
    const blob = new Blob([finalReport], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const name = sanitizeFilename(snapshot?.summary?.query || "research-report");
    const link = document.createElement("a");
    link.href = url;
    link.download = `${name}.md`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function printAsPdf() {
    if (!reportRef.current) return;
    const iframe = document.createElement("iframe");
    iframe.style.position = "fixed";
    iframe.style.right = "0";
    iframe.style.bottom = "0";
    iframe.style.width = "0";
    iframe.style.height = "0";
    iframe.style.border = "0";
    iframe.setAttribute("aria-hidden", "true");
    iframe.srcdoc = `
      <html>
        <head>
          <title>Research Report</title>
          <style>
            body { font-family: Arial, sans-serif; margin: 24px; line-height: 1.5; color: #111; }
            h1,h2,h3 { margin-top: 1.2em; }
            pre, code { background: #f2f4f7; border-radius: 6px; padding: 4px 6px; }
            pre { padding: 12px; overflow: auto; }
            a { color: #0d4f6f; }
          </style>
        </head>
        <body>${reportRef.current.innerHTML}</body>
      </html>
    `;
    document.body.appendChild(iframe);
    iframe.onload = () => {
      const win = iframe.contentWindow;
      if (!win) return;
      win.focus();
      win.print();
      setTimeout(() => {
        iframe.remove();
      }, 1200);
    };
  }

  return (
    <section className="panel report">
      <div className="panel-title">Final Report</div>
      <div className="report-actions">
        <button onClick={downloadMarkdown} disabled={!finalReport}>
          Download .md
        </button>
        <button onClick={printAsPdf} disabled={!finalReport}>
          Print / Save PDF
        </button>
      </div>
      <div className="report-meta">
        <span>Started: {formatTime(snapshot?.summary?.started_at)}</span>
        <span>Ended: {formatTime(snapshot?.summary?.ended_at)}</span>
        <span>Duration: {formatDuration(snapshot?.summary?.metrics?.duration_ms || 0)}</span>
      </div>
      <article className="markdown" ref={reportRef}>
        <ReactMarkdown>{finalReport || "_No report yet._"}</ReactMarkdown>
      </article>
    </section>
  );
}
