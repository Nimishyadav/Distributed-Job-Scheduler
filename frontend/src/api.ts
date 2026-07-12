import type {
  Job,
  JobCreatePayload,
  JobListResponse,
  JobRunListResponse,
  Stats,
} from "./types";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });

  if (!res.ok) {
    let detail: unknown;
    try {
      detail = (await res.json()).detail;
    } catch {
      detail = res.statusText;
    }
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  listJobs: (params: { search?: string; status?: string; limit?: number; offset?: number } = {}) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.status) qs.set("status", params.status);
    qs.set("limit", String(params.limit ?? 50));
    qs.set("offset", String(params.offset ?? 0));
    return request<JobListResponse>(`/jobs?${qs.toString()}`);
  },

  getJob: (id: string) => request<Job>(`/jobs/${id}`),

  createJob: (payload: JobCreatePayload) =>
    request<Job>(`/jobs`, { method: "POST", body: JSON.stringify(payload) }),

  updateJob: (id: string, payload: Partial<JobCreatePayload>) =>
    request<Job>(`/jobs/${id}`, { method: "PUT", body: JSON.stringify(payload) }),

  deleteJob: (id: string) => request<void>(`/jobs/${id}`, { method: "DELETE" }),

  pauseJob: (id: string) => request<Job>(`/jobs/${id}/pause`, { method: "POST" }),

  resumeJob: (id: string) => request<Job>(`/jobs/${id}/resume`, { method: "POST" }),

  triggerJob: (id: string) => request<Job>(`/jobs/${id}/trigger`, { method: "POST" }),

  getJobRuns: (id: string, limit = 30) =>
    request<JobRunListResponse>(`/jobs/${id}/runs?limit=${limit}`),

  getStats: () => request<Stats>(`/stats`),
};
