import { useNavigate } from "react-router-dom";

import { api } from "../api";
import type { Job } from "../types";
import StatusBadge from "./StatusBadge";

interface Props {
  jobs: Job[];
  loading: boolean;
  onChanged: () => void;
}

function formatRelative(iso: string | null): string {
  if (!iso) return "—";
  const target = new Date(iso).getTime();
  const now = Date.now();
  const diffMs = target - now;
  const abs = Math.abs(diffMs);
  const mins = Math.round(abs / 60000);

  const unit =
    mins < 60
      ? `${mins}m`
      : mins < 60 * 24
        ? `${Math.round(mins / 60)}h`
        : `${Math.round(mins / (60 * 24))}d`;

  return diffMs >= 0 ? `in ${unit}` : `${unit} ago`;
}

function scheduleLabel(job: Job): string {
  if (job.schedule_type === "interval") return `every ${job.schedule_value}s`;
  if (job.schedule_type === "cron") return job.schedule_value;
  return "once";
}

export default function JobList({ jobs, loading, onChanged }: Props) {
  const navigate = useNavigate();

  async function act(e: React.MouseEvent, fn: () => Promise<unknown>) {
    e.stopPropagation();
    await fn();
    onChanged();
  }

  if (loading) {
    return (
      <div className="panel p-10 text-center text-sm text-ink-400 font-mono">
        loading jobs…
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <div className="panel p-12 text-center">
        <p className="text-ink-200 font-medium mb-1">No jobs match yet</p>
        <p className="text-sm text-ink-400">
          Create a job to see it picked up by a worker here.
        </p>
      </div>
    );
  }

  return (
    <div className="panel overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-ink-700 text-left text-xs uppercase tracking-wider text-ink-400">
            <th className="px-4 py-3 font-medium">Job</th>
            <th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Schedule</th>
            <th className="px-4 py-3 font-medium">Status</th>
            <th className="px-4 py-3 font-medium">Next run</th>
            <th className="px-4 py-3 font-medium text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr
              key={job.id}
              onClick={() => navigate(`/jobs/${job.id}`)}
              className="border-b border-ink-800 last:border-0 hover:bg-ink-800/60 cursor-pointer transition-colors"
            >
              <td className="px-4 py-3">
                <div className="font-medium text-ink-100">{job.name}</div>
                {job.retry_count > 0 && (
                  <div className="text-xs text-signal-failed font-mono">
                    retry {job.retry_count}/{job.max_retries}
                  </div>
                )}
              </td>
              <td className="px-4 py-3 font-mono text-xs text-ink-300">{job.job_type}</td>
              <td className="px-4 py-3 font-mono text-xs text-ink-300">{scheduleLabel(job)}</td>
              <td className="px-4 py-3">
                <StatusBadge status={job.status} />
              </td>
              <td className="px-4 py-3 font-mono text-xs text-ink-400">
                {formatRelative(job.next_run_at)}
              </td>
              <td className="px-4 py-3">
                <div className="flex justify-end gap-1">
                  <button
                    onClick={(e) => act(e, () => api.triggerJob(job.id))}
                    className="btn-ghost !px-2 !py-1 text-xs"
                    title="Run now"
                  >
                    Run now
                  </button>
                  {job.enabled ? (
                    <button
                      onClick={(e) => act(e, () => api.pauseJob(job.id))}
                      className="btn-ghost !px-2 !py-1 text-xs"
                    >
                      Pause
                    </button>
                  ) : (
                    <button
                      onClick={(e) => act(e, () => api.resumeJob(job.id))}
                      className="btn-ghost !px-2 !py-1 text-xs"
                    >
                      Resume
                    </button>
                  )}
                  <button
                    onClick={(e) => act(e, () => api.deleteJob(job.id))}
                    className="btn-danger !px-2 !py-1 text-xs"
                  >
                    Delete
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
