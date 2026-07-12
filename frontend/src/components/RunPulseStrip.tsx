import type { JobRun } from "../types";

const COLORS: Record<string, string> = {
  success: "#3fb984",
  failed: "#f0555f",
  timeout: "#f0555f",
  running: "#f0b429",
};

/**
 * Renders the last N runs of a job as a heartbeat-style strip, oldest to
 * newest, left to right. Bar height encodes relative duration and color
 * encodes outcome — this is the job's own execution trace, not decoration.
 */
export default function RunPulseStrip({ runs, height = 28 }: { runs: JobRun[]; height?: number }) {
  if (runs.length === 0) {
    return (
      <div className="flex items-center h-7 text-xs text-ink-500 font-mono">
        no runs recorded yet
      </div>
    );
  }

  const chronological = [...runs].reverse();
  const durations = chronological.map((r) => r.duration_ms ?? 0);
  const maxDuration = Math.max(...durations, 1);

  return (
    <div className="flex items-end gap-[3px]" style={{ height }}>
      {chronological.map((run) => {
        const ratio = run.duration_ms ? Math.max(run.duration_ms / maxDuration, 0.12) : 0.3;
        const barHeight = Math.max(4, Math.round(ratio * height));
        return (
          <div
            key={run.id}
            title={`${run.status} · attempt ${run.attempt} · ${
              run.duration_ms != null ? `${run.duration_ms}ms` : "in progress"
            }`}
            className="w-[6px] rounded-sm transition-all"
            style={{
              height: barHeight,
              backgroundColor: COLORS[run.status] ?? "#5c6b7d",
              opacity: run.status === "running" ? 0.9 : 1,
            }}
          />
        );
      })}
    </div>
  );
}
