export type JobType = "http_request" | "shell_command" | "dummy";
export type ScheduleType = "once" | "interval" | "cron";
export type JobStatus =
  | "pending"
  | "queued"
  | "running"
  | "success"
  | "failed"
  | "paused"
  | "cancelled";
export type RunStatus = "running" | "success" | "failed" | "timeout";

export interface Job {
  id: string;
  name: string;
  description: string | null;
  job_type: JobType;
  payload: Record<string, unknown>;
  schedule_type: ScheduleType;
  schedule_value: string;
  status: JobStatus;
  enabled: boolean;
  max_retries: number;
  retry_count: number;
  timeout_seconds: number;
  next_run_at: string | null;
  last_run_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobListResponse {
  items: Job[];
  total: number;
  limit: number;
  offset: number;
}

export interface JobRun {
  id: string;
  job_id: string;
  attempt: number;
  status: RunStatus;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  output: string | null;
  error: string | null;
  worker_id: string | null;
}

export interface JobRunListResponse {
  items: JobRun[];
  total: number;
  limit: number;
  offset: number;
}

export interface Stats {
  total_jobs: number;
  enabled_jobs: number;
  paused_jobs: number;
  running_jobs: number;
  failed_jobs: number;
  runs_last_24h: number;
  success_rate_last_24h: number | null;
}

export interface JobCreatePayload {
  name: string;
  description?: string;
  job_type: JobType;
  payload: Record<string, unknown>;
  schedule_type: ScheduleType;
  schedule_value: string;
  max_retries: number;
  timeout_seconds: number;
  enabled: boolean;
}
