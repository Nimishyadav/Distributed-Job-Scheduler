import type { JobStatus, RunStatus } from "../types";

const STYLES: Record<string, { dot: string; text: string; bg: string; label: string }> = {
  pending: { dot: "bg-signal-pending", text: "text-ink-300", bg: "bg-ink-700/50", label: "Pending" },
  queued: { dot: "bg-signal-queued", text: "text-signal-queued", bg: "bg-signal-queued/10", label: "Queued" },
  running: { dot: "bg-signal-running", text: "text-signal-running", bg: "bg-signal-running/10", label: "Running" },
  success: { dot: "bg-signal-success", text: "text-signal-success", bg: "bg-signal-success/10", label: "Success" },
  failed: { dot: "bg-signal-failed", text: "text-signal-failed", bg: "bg-signal-failed/10", label: "Failed" },
  timeout: { dot: "bg-signal-failed", text: "text-signal-failed", bg: "bg-signal-failed/10", label: "Timeout" },
  paused: { dot: "bg-signal-paused", text: "text-ink-300", bg: "bg-ink-700/50", label: "Paused" },
  cancelled: { dot: "bg-ink-500", text: "text-ink-400", bg: "bg-ink-700/50", label: "Cancelled" },
};

export default function StatusBadge({ status }: { status: JobStatus | RunStatus }) {
  const style = STYLES[status] ?? STYLES.pending;
  const isLive = status === "running" || status === "queued";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium font-mono ${style.bg} ${style.text}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot} ${isLive ? "animate-pulse-dot" : ""}`} />
      {style.label}
    </span>
  );
}
