import { useState } from "react";

import { ApiError, api } from "../api";
import type { JobCreatePayload, JobType, ScheduleType } from "../types";

interface Props {
  onClose: () => void;
  onCreated: () => void;
}

const DEFAULT_ONCE = () => {
  const d = new Date(Date.now() + 5 * 60 * 1000);
  return d.toISOString().slice(0, 16);
};

export default function JobForm({ onClose, onCreated }: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [jobType, setJobType] = useState<JobType>("dummy");
  const [scheduleType, setScheduleType] = useState<ScheduleType>("interval");
  const [intervalSeconds, setIntervalSeconds] = useState("300");
  const [cronExpr, setCronExpr] = useState("*/5 * * * *");
  const [onceAt, setOnceAt] = useState(DEFAULT_ONCE());
  const [maxRetries, setMaxRetries] = useState(3);
  const [timeoutSeconds, setTimeoutSeconds] = useState(30);

  // job-type-specific payload fields
  const [url, setUrl] = useState("https://httpbin.org/get");
  const [method, setMethod] = useState("GET");
  const [command, setCommand] = useState("echo hello from the scheduler");
  const [durationSeconds, setDurationSeconds] = useState("1");
  const [failProbability, setFailProbability] = useState("0");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const scheduleValue =
    scheduleType === "interval" ? intervalSeconds : scheduleType === "cron" ? cronExpr : onceAt;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    let payload: Record<string, unknown> = {};
    if (jobType === "http_request") payload = { url, method };
    if (jobType === "shell_command") payload = { command };
    if (jobType === "dummy")
      payload = {
        duration_seconds: Number(durationSeconds),
        fail_probability: Number(failProbability),
      };

    const body: JobCreatePayload = {
      name,
      description: description || undefined,
      job_type: jobType,
      payload,
      schedule_type: scheduleType,
      schedule_value:
        scheduleType === "once" ? new Date(onceAt).toISOString() : scheduleValue,
      max_retries: maxRetries,
      timeout_seconds: timeoutSeconds,
      enabled: true,
    };

    setSubmitting(true);
    try {
      await api.createJob(body);
      onCreated();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail));
      } else {
        setError("Something went wrong creating the job.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-ink-950/70 backdrop-blur-sm py-10 px-4">
      <div className="panel w-full max-w-xl p-6 my-auto">
        <div className="flex items-center justify-between mb-5">
          <h2 className="font-display text-lg font-semibold text-ink-100">Schedule a new job</h2>
          <button onClick={onClose} className="text-ink-400 hover:text-ink-100 text-xl leading-none">
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label">Job name</label>
            <input
              className="input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. nightly-report-export"
              required
            />
          </div>

          <div>
            <label className="label">Description (optional)</label>
            <input
              className="input"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What does this job do?"
            />
          </div>

          <div>
            <label className="label">Job type</label>
            <div className="grid grid-cols-3 gap-2">
              {(["dummy", "http_request", "shell_command"] as JobType[]).map((t) => (
                <button
                  type="button"
                  key={t}
                  onClick={() => setJobType(t)}
                  className={`rounded-lg border px-3 py-2 text-xs font-mono transition-colors ${
                    jobType === t
                      ? "border-signal-running/60 bg-signal-running/10 text-signal-running"
                      : "border-ink-600 text-ink-300 hover:border-ink-500"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          {jobType === "http_request" && (
            <div className="grid grid-cols-[100px_1fr] gap-2">
              <div>
                <label className="label">Method</label>
                <select className="input" value={method} onChange={(e) => setMethod(e.target.value)}>
                  {["GET", "POST", "PUT", "DELETE"].map((m) => (
                    <option key={m}>{m}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">URL</label>
                <input className="input font-mono" value={url} onChange={(e) => setUrl(e.target.value)} required />
              </div>
            </div>
          )}

          {jobType === "shell_command" && (
            <div>
              <label className="label">Command</label>
              <input
                className="input font-mono"
                value={command}
                onChange={(e) => setCommand(e.target.value)}
                required
              />
            </div>
          )}

          {jobType === "dummy" && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="label">Simulated duration (s)</label>
                <input
                  className="input"
                  type="number"
                  min={0}
                  step={0.1}
                  value={durationSeconds}
                  onChange={(e) => setDurationSeconds(e.target.value)}
                />
              </div>
              <div>
                <label className="label">Fail probability (0–1)</label>
                <input
                  className="input"
                  type="number"
                  min={0}
                  max={1}
                  step={0.1}
                  value={failProbability}
                  onChange={(e) => setFailProbability(e.target.value)}
                />
              </div>
            </div>
          )}

          <div>
            <label className="label">Schedule</label>
            <div className="grid grid-cols-3 gap-2 mb-2">
              {(["interval", "cron", "once"] as ScheduleType[]).map((s) => (
                <button
                  type="button"
                  key={s}
                  onClick={() => setScheduleType(s)}
                  className={`rounded-lg border px-3 py-2 text-xs font-mono transition-colors ${
                    scheduleType === s
                      ? "border-signal-running/60 bg-signal-running/10 text-signal-running"
                      : "border-ink-600 text-ink-300 hover:border-ink-500"
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>

            {scheduleType === "interval" && (
              <input
                className="input font-mono"
                type="number"
                min={1}
                value={intervalSeconds}
                onChange={(e) => setIntervalSeconds(e.target.value)}
                placeholder="Seconds between runs"
              />
            )}
            {scheduleType === "cron" && (
              <input
                className="input font-mono"
                value={cronExpr}
                onChange={(e) => setCronExpr(e.target.value)}
                placeholder="* * * * *"
              />
            )}
            {scheduleType === "once" && (
              <input
                className="input font-mono"
                type="datetime-local"
                value={onceAt}
                onChange={(e) => setOnceAt(e.target.value)}
              />
            )}
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Max retries</label>
              <input
                className="input"
                type="number"
                min={0}
                max={20}
                value={maxRetries}
                onChange={(e) => setMaxRetries(Number(e.target.value))}
              />
            </div>
            <div>
              <label className="label">Timeout (s)</label>
              <input
                className="input"
                type="number"
                min={1}
                max={3600}
                value={timeoutSeconds}
                onChange={(e) => setTimeoutSeconds(Number(e.target.value))}
              />
            </div>
          </div>

          {error && (
            <div className="rounded-lg border border-signal-failed/30 bg-signal-failed/10 px-3 py-2 text-sm text-signal-failed">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="btn-ghost">
              Cancel
            </button>
            <button type="submit" disabled={submitting} className="btn-primary">
              {submitting ? "Scheduling…" : "Schedule job"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
