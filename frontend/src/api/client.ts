import type {
  ApiEnvelope,
  ApiError,
  PatchRecord,
  ScanSummary,
  StoredScan,
  VulnerabilityReport
} from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://127.0.0.1:8000";

export class ApiRequestError extends Error {
  code: string;
  detail: Record<string, unknown> | null;
  httpStatus: number;

  constructor(error: ApiError, httpStatus: number) {
    super(error.message);
    this.code = error.code;
    this.detail = error.detail;
    this.httpStatus = httpStatus;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {})
      }
    });
  } catch {
    throw new ApiRequestError(
      {
        code: "network_unreachable",
        message: `Could not reach the PatchGuard API at ${API_BASE}. Confirm the backend is running.`,
        detail: null
      },
      0
    );
  }

  let envelope: ApiEnvelope<T>;
  try {
    envelope = await response.json();
  } catch {
    throw new ApiRequestError(
      { code: "invalid_response", message: "The API returned a response that could not be parsed.", detail: null },
      response.status
    );
  }

  if (!envelope.ok || envelope.data === null) {
    throw new ApiRequestError(
      envelope.error ?? { code: "unknown_error", message: "The request failed for an unknown reason.", detail: null },
      response.status
    );
  }

  return envelope.data;
}

export function runScan(repoUrl: string): Promise<ScanSummary> {
  return request<ScanSummary>("/api/scan", {
    method: "POST",
    body: JSON.stringify({ repo_url: repoUrl })
  });
}

export function getScan(scanId: string): Promise<StoredScan> {
  return request<StoredScan>(`/api/scan/${encodeURIComponent(scanId)}`);
}

export function getVulnerabilities(scanId: string): Promise<VulnerabilityReport> {
  return request<VulnerabilityReport>(`/api/scan/${encodeURIComponent(scanId)}/vulnerabilities`);
}

export function createPatch(scanId: string, cveId: string): Promise<PatchRecord> {
  return request<PatchRecord>(`/api/scan/${encodeURIComponent(scanId)}/patch/${encodeURIComponent(cveId)}`, {
    method: "POST"
  });
}

export function getPatch(scanId: string, patchId: string): Promise<PatchRecord> {
  return request<PatchRecord>(`/api/scan/${encodeURIComponent(scanId)}/patch/${encodeURIComponent(patchId)}`);
}

export function verifyPatch(scanId: string, patchId: string): Promise<PatchRecord> {
  return request<PatchRecord>(`/api/scan/${encodeURIComponent(scanId)}/patch/${encodeURIComponent(patchId)}/verify`, {
    method: "POST"
  });
}

export function openPullRequest(scanId: string, patchId: string): Promise<PatchRecord> {
  return request<PatchRecord>(`/api/scan/${encodeURIComponent(scanId)}/patch/${encodeURIComponent(patchId)}/open-pr`, {
    method: "POST"
  });
}
