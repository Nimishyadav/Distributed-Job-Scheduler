import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { api } from "../api";
import type { Job, JobRun } from "../types";
import RunPulseStrip from "./RunPulseStrip";
import StatusBadge from "./StatusBadge";

function formatDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function scheduleLabel(job: Job): string {
  if (job.schedule_type === "interval") return `every ${job.schedule_value} seconds`;
  if (job.schedule_type === "cron") return `cron · ${job.schedule_value}`;
  return `once · ${formatDate(job.schedule_value)}`;
}

export default function JobDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [job, setJob] = useState<Job | null>(null);
  const [runs, setRuns] = useState<JobRun[]>([]);
  const [expandedRun, setExpandedRun] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!id) return;
    const [jobData, runsData] = await Promise.all([api.getJob(id), api.getJobRuns(id, 25)]);
    setJob(jobData);
    setRuns(runsData.items);
    setLoading(false);
  }, [id]);

  useEffect(() => {
    load();
    const interval = setInterval(load, 3000);
    return () => clearInterval(interval);
  }, [load]);

  if (loading || !job) {
    return <div className="text-ink-400 font-mono text-sm p-10 text-center">loading job…</div>;
  }

  async function handleDelete() {
    if (!job) return;
    if (!confirm(`Delete job "${job.name}"? This also removes its run history.`)) return;
    await api.deleteJob(job.id);
    navigate("/");
  }

  return (
    <div className="space-y-6">
      <button onClick={() => navigate("/")} className="text-sm text-ink-400 hover:text-ink-100">
        ← back to jobs
      </button>

      <div className="panel p-6">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h1 className="font-display text-xl font-semibold text-ink-100">{job.name}</h1>
              <StatusBadge status={job.status} />
            </div>
            {job.description && <p className="text-sm text-ink-400">{job.description}</p>}
            <p className="text-xs text-ink-500 font-mono mt-1">id: {job.id}</p>
          </div>

          <div className="flex gap-2">
            <button onClick={() => api.triggerJob(job.id).then(load)} className="btn-ghost">
              Run now
            </button>
            {job.enabled ? (
              <button onClick={() => api.pauseJob(job.id).then(load)} className="btn-ghost">
                Pause
              </button>
            ) : (
              <button onClick={() => api.resumeJob(job.id).then(load)} className="btn-primary">
                Resume
              </button>
            )}
            <button onClick={handleDelete} className="btn-danger">
              Delete
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6 pt-6 border-t border-ink-700">
          <div>
            <p className="label mb-1">Type</p>
            <p className="font-mono text-sm text-ink-200">{job.job_type}</p>
          </div>
          <div>
            <p className="label mb-1">Schedule</p>
            <p className="font-mono text-sm text-ink-200">{scheduleLabel(job)}</p>
          </div>
          <div>
            <p className="label mb-1">Next run</p>
            <p className="font-mono text-sm text-ink-200">{formatDate(job.next_run_at)}</p>
          </div>
          <div>
            <p className="label mb-1">Last run</p>
            <p className="font-mono text-sm text-ink-200">{formatDate(job.last_run_at)}</p>
          </div>
          <div>
            <p className="label mb-1">Retries</p>
            <p className="font-mono text-sm text-ink-200">
              {job.retry_count} / {job.max_retries}
            </p>
          </div>
          <div>
            <p className="label mb-1">Timeout</p>
            <p className="font-mono text-sm text-ink-200">{job.timeout_seconds}s</p>
          </div>
          <div className="col-span-2">
            <p className="label mb-1">Payload</p>
            <p className="font-mono text-xs text-ink-300 truncate">{JSON.stringify(job.payload)}</p>
          </div>
        </div>

        <div className="mt-6 pt-6 border-t border-ink-700">
          <p className="label mb-2">Recent execution trace</p>
          <RunPulseStrip runs={runs} />
        </div>
      </div>

      <div>
        <h2 className="font-display text-sm font-semibold text-ink-200 mb-3 uppercase tracking-wide">
          Run history
        </h2>

        {runs.length === 0 ? (
          <div className="panel p-8 text-center text-sm text-ink-400">
            No runs yet — this job hasn't executed.
          </div>
        ) : (
          <div className="panel divide-y divide-ink-800">
            {runs.map((run) => (
              <div key={run.id}>
                <button
                  onClick={() => setExpandedRun(expandedRun === run.id ? null : run.id)}
                  className="w-full flex items-center justify-between gap-3 px-4 py-3 text-left hover:bg-ink-800/50 transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <StatusBadge status={run.status} />
                    <span className="text-xs font-mono text-ink-400">attempt {run.attempt}</span>
                    <span className="text-xs font-mono text-ink-500 truncate">
                      {formatDate(run.started_at)}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    {run.duration_ms != null && (
                      <span className="text-xs font-mono text-ink-500">{run.duration_ms}ms</span>
                    )}
                    <span className="text-xs font-mono text-ink-500">{run.worker_id ?? "—"}</span>
                    <span className="text-ink-500 text-xs">{expandedRun === run.id ? "−" : "+"}</span>
                  </div>
                </button>
                {expandedRun === run.id && (
                  <div className="px-4 pb-4 space-y-2">
                    {run.output && (
                      <pre className="bg-ink-950 border border-ink-700 rounded-lg p-3 text-xs text-ink-300 font-mono overflow-x-auto whitespace-pre-wrap">
                        {run.output}
                      </pre>
                    )}
                    {run.error && (
                      <pre className="bg-signal-failed/5 border border-signal-failed/30 rounded-lg p-3 text-xs text-signal-failed font-mono overflow-x-auto whitespace-pre-wrap">
                        {run.error}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
