export type Severity = "critical" | "high" | "medium" | "low" | "unknown";

export interface ApiError {
  code: string;
  message: string;
  detail: Record<string, unknown> | null;
}

export interface ApiEnvelope<T> {
  ok: boolean;
  data: T | null;
  error: ApiError | null;
}

export interface LookupFailure {
  package: string;
  version: string;
  error: string;
}

export interface VulnerabilityRecord {
  id: string;
  package: string;
  version: string;
  summary: string;
  severity: Severity;
  severity_score: number | null;
  affected_ranges: string[];
  fixed_versions: string[];
  cve_ids: string[];
  known_exploited: boolean;
  kev_due_date: string | null;
  kev_required_action: string | null;
  node_id: string;
  depth: number;
  paths: string[][];
}

export interface GraphNode {
  id: string;
  name: string;
  version: string;
  depth: number;
  paths: string[][];
  ecosystem: "npm" | "PyPI" | "Maven";
  vulnerabilities: VulnerabilityRecord[];
}

export interface GraphEdge {
  source: string;
  target: string;
  type: "depends_on";
}

export interface DependencyGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface ScanSummary {
  scan_id: string;
  repo_url: string;
  node_count: number;
  edge_count: number;
  max_depth: number;
  ecosystem: "npm" | "PyPI" | "Maven";
  graph: DependencyGraph;
}

export interface StoredScan {
  scan_id: string;
  repo_url: string;
  clone_path: string;
  graph: DependencyGraph;
  node_count: number;
  edge_count: number;
  max_depth: number;
  ecosystem: "npm" | "PyPI" | "Maven";
}

export interface VulnerabilityReport {
  scan_id: string;
  score: number;
  vulnerability_count: number;
  vulnerabilities: VulnerabilityRecord[];
  lookup_failures: LookupFailure[];
}

export type PatchMethod = "deterministic_bump" | "override_bump" | "pypi_bump" | "maven_bump" | "llm_backport";

export type PatchStatus = "generated" | "verifying" | "passed" | "failed" | "needs_manual_review";

export type PrStatus = "not_attempted" | "opened" | "failed";

export interface PatchRecord {
  patch_id: string;
  scan_id: string;
  cve_id: string;
  package: string;
  version: string;
  node_id: string;
  depth: number;
  method: PatchMethod;
  status: PatchStatus;
  workspace_path: string;
  attempt: number;
  old_version_spec: string | null;
  new_version_spec: string | null;
  diff: string | null;
  reason: string | null;
  verification_command: string | null;
  verification_stdout: string | null;
  verification_stderr: string | null;
  pr_status: PrStatus;
  pr_url: string | null;
  pr_error: string | null;
}
