export default function StatusChip({ tone = "wait", children }) {
  return <span className={`status ${tone}`}>{children}</span>;
}
