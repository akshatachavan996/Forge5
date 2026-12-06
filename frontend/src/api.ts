import type { DashboardData, HealthStatus, PipelineRun, TaskDetail } from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

export function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(apiUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body?.detail) {
        detail = String(body.detail);
      }
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export const api = {
  getHealth: () => requestJson<HealthStatus>("/api/health"),
  getDashboard: () => requestJson<DashboardData>("/api/dashboard"),
  getTask: (taskId: string) => requestJson<TaskDetail>(`/api/tasks/${encodeURIComponent(taskId)}`),
  getRuns: (limit = 25) => requestJson<PipelineRun[]>(`/api/runs?limit=${limit}`),
  getRun: (runId: number) => requestJson<PipelineRun>(`/api/runs/${runId}`),
  runInspect: () => requestJson<PipelineRun>("/api/pipeline/inspect", { method: "POST" }),
  runPackage: () => requestJson<PipelineRun>("/api/pipeline/package", { method: "POST" }),
  runValidate: (includeBuilds: boolean) =>
    requestJson<PipelineRun>("/api/pipeline/validate", {
      method: "POST",
      body: JSON.stringify({ include_builds: includeBuilds }),
    }),
  runAll: (includeBuilds: boolean) =>
    requestJson<PipelineRun>("/api/pipeline/all", {
      method: "POST",
      body: JSON.stringify({ include_builds: includeBuilds }),
    }),
  fetchArtifactText: async (urlPath: string): Promise<string> => {
    const res = await fetch(apiUrl(urlPath));
    if (!res.ok) {
      throw new Error(`Failed to fetch artifact (${res.status})`);
    }
    return res.text();
  },
};
