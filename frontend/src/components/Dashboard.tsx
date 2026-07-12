import { useEffect, useState } from "react";

import { api } from "../api";
import type { Job, JobStatus, Stats } from "../types";
import JobForm from "./JobForm";
import JobList from "./JobList";

const STATUS_FILTERS: { value: JobStatus | ""; label: string }[] = [
  { value: "", label: "All" },
  { value: "pending", label: "Pending" },
  { value: "running", label: "Running" },
  { value: "success", label: "Success" },
  { value: "failed", label: "Failed" },
  { value: "paused", label: "Paused" },
];

export default function Dashboard() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<JobStatus | "">("");
  const [showForm, setShowForm] = useState(false);

  async function load() {
    const [jobsRes, statsRes] = await Promise.all([
      api.listJobs({ search: search || undefined, status: statusFilter || undefined }),
      api.getStats(),
    ]);
    setJobs(jobsRes.items);
    setStats(statsRes);
    setLoading(false);
  }

  useEffect(() => {
    load();
    const interval = setInterval(load, 3000);
    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold text-ink-100">Job Control</h1>
          <p className="text-sm text-ink-400 mt-0.5">
            Distributed scheduler · workers poll and claim due jobs via Postgres row locks
          </p>
        </div>
        <button onClick={() => setShowForm(true)} className="btn-primary">
          + New job
        </button>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="Total jobs" value={stats?.total_jobs} />
        <StatCard label="Running now" value={stats?.running_jobs} accent="running" />
        <StatCard label="Failed" value={stats?.failed_jobs} accent="failed" />
        <StatCard
          label="Success rate (24h)"
          value={
            stats?.success_rate_last_24h != null
              ? `${Math.round(stats.success_rate_last_24h * 100)}%`
              : "—"
          }
          accent="success"
        />
      </div>

      <div className="flex items-center gap-3 flex-wrap">
        <input
          className="input max-w-xs"
          placeholder="Search jobs…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="flex gap-1.5 flex-wrap">
          {STATUS_FILTERS.map((f) => (
            <button
              key={f.value}
              onClick={() => setStatusFilter(f.value)}
              className={`rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
                statusFilter === f.value
                  ? "bg-signal-running/15 text-signal-running"
                  : "text-ink-400 hover:text-ink-100 hover:bg-ink-800"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <JobList jobs={jobs} loading={loading} onChanged={load} />

      {showForm && (
        <JobForm
          onClose={() => setShowForm(false)}
          onCreated={() => {
            setShowForm(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: number | string | undefined;
  accent?: "running" | "failed" | "success";
}) {
  const accentClass =
    accent === "running"
      ? "text-signal-running"
      : accent === "failed"
        ? "text-signal-failed"
        : accent === "success"
          ? "text-signal-success"
          : "text-ink-100";

  return (
    <div className="panel px-4 py-3">
      <p className="text-xs uppercase tracking-wider text-ink-400 mb-1">{label}</p>
      <p className={`font-display text-2xl font-semibold ${accentClass}`}>{value ?? "—"}</p>
    </div>
  );
}
