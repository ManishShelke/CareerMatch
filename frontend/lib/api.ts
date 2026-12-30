import type {
  AuthResponse,
  BestMatchResponse,
  CandidateProfile,
  CareerRoadmap,
  DashboardOverview,
  DefaultATSSource,
  GapAnalysisResponse,
  Job,
  JobDiscoverResponse,
  JobMatch,
  JobSourceRun,
  MatchCompareResponse,
  PaginatedResponse,
  Resume,
  ResumeAnalysis,
  SavedJob,
  User,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("careermatch_token");
}

export function setStoredToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem("careermatch_token", token);
  } else {
    window.localStorage.removeItem("careermatch_token");
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers || {});
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      "Could not reach the CareerMatch AI backend. Make sure the API server is running.",
      0
    );
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail) && errBody.detail[0]?.msg) {
        detail = errBody.detail[0].msg;
      }
    } catch {
      // Ignore JSON parse failure
    }
    throw new ApiError(detail, response.status);
  }

  return (await response.json()) as T;
}

export const api = {
  // Auth
  register: (body: { email: string; password: string; full_name?: string }) =>
    request<AuthResponse>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => request<{ message: string }>("/auth/logout", { method: "POST" }),
  me: () => request<User>("/auth/me"),
  requestPasswordReset: (email: string) =>
    request<{ message: string; email_sent: boolean; dev_reset_token?: string | null }>(
      "/auth/password-reset/request",
      { method: "POST", body: JSON.stringify({ email }) }
    ),
  confirmPasswordReset: (token: string, new_password: string) =>
    request<{ message: string }>("/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify({ token, new_password }),
    }),
  deleteAccount: () => request<{ message: string }>("/auth/account", { method: "DELETE" }),

  // Profile & Resumes
  getProfile: () => request<CandidateProfile>("/profile"),
  updateProfile: (body: Record<string, unknown>) =>
    request<CandidateProfile>("/profile", { method: "PATCH", body: JSON.stringify(body) }),
  listResumes: () => request<Resume[]>("/resumes"),
  getResume: (id: number) => request<Resume>(`/resumes/${id}`),
  uploadResume: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Resume>("/resumes/upload", { method: "POST", body: form });
  },
  analyzeResume: (id: number) =>
    request<ResumeAnalysis>(`/resumes/${id}/analyze`, { method: "POST" }),
  patchResumeProfile: (id: number, body: Record<string, unknown>) =>
    request<CandidateProfile>(`/resumes/${id}/profile`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  deleteResume: (id: number) =>
    request<{ message: string }>(`/resumes/${id}`, { method: "DELETE" }),
  resumeFileUrl: (id: number) => `${API_BASE}/resumes/${id}/file`,

  // Jobs & Discovery
  searchJobs: (body: Record<string, unknown>) =>
    request<PaginatedResponse<Job>>("/jobs/search", { method: "POST", body: JSON.stringify(body) }),
  listJobs: (params = "") => request<PaginatedResponse<Job>>(`/jobs${params}`),
  getJob: (id: number) => request<Job>(`/jobs/${id}`),
  discoverJobs: (body: Record<string, unknown>) =>
    request<JobDiscoverResponse>("/jobs/discover", { method: "POST", body: JSON.stringify(body) }),
  refreshJobs: (runDiscovery = true) =>
    request<{ active_jobs: number; marked_stale: number; marked_expired: number; message: string; discovery?: JobDiscoverResponse }>(
      `/jobs/refresh?run_discovery=${runDiscovery}`,
      { method: "POST" }
    ),
  getDefaultSources: () => request<DefaultATSSource[]>("/jobs/sources/default"),
  getSourceRuns: (limit = 20) => request<JobSourceRun[]>(`/jobs/sources/runs?limit=${limit}`),

  // Matches
  generateMatches: (forceRefresh = true) =>
    request<{ matches_computed: number; total_active_jobs: number; semantic_method: string; top_score?: number | null; message: string }>(
      "/matches/generate",
      { method: "POST", body: JSON.stringify({ force_refresh: forceRefresh }) }
    ),
  listMatches: (minScore = 0, sortBy = "score") =>
    request<JobMatch[]>(`/matches?min_score=${minScore}&sort_by=${sortBy}`),
  getBestMatch: () => request<BestMatchResponse>("/matches/best"),
  getMatchExplanation: (jobId: number) => request<JobMatch>(`/matches/${jobId}/explanation`),
  compareJobs: (jobIds: number[]) =>
    request<MatchCompareResponse>("/matches/compare", {
      method: "POST",
      body: JSON.stringify({ job_ids: jobIds }),
    }),

  // Career
  gapAnalysis: (body: { target_role?: string; job_ids?: number[] }) =>
    request<GapAnalysisResponse>("/career/gap-analysis", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  createRoadmap: (body: { target_role?: string; hours_per_week?: number; use_llm?: boolean }) =>
    request<CareerRoadmap>("/career/roadmap", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  getRoadmaps: () => request<CareerRoadmap[]>("/career/roadmap"),

  // Saved Jobs
  saveJob: (jobId: number, notes?: string) =>
    request<SavedJob>("/saved-jobs", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, notes }),
    }),
  listSavedJobs: () => request<SavedJob[]>("/saved-jobs"),
  deleteSavedJob: (id: number) =>
    request<{ message: string }>(`/saved-jobs/${id}`, { method: "DELETE" }),

  // Dashboard
  getDashboardOverview: () => request<DashboardOverview>("/dashboard/overview"),
};
