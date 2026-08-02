from typing import Any, Generic, Literal, TypeVar
from pydantic import BaseModel, Field


T = TypeVar("T")


class ApiError(BaseModel):
    code: str
    message: str
    detail: dict[str, Any] | None = None


class ApiEnvelope(BaseModel, Generic[T]):
    ok: bool
    data: T | None = None
    error: ApiError | None = None


class ScanRequest(BaseModel):
    repo_url: str = Field(min_length=1)


class LookupFailure(BaseModel):
    package: str
    version: str
    error: str


class VulnerabilityRecord(BaseModel):
    id: str
    package: str
    version: str
    summary: str
    severity: str
    severity_score: float | None = None
    affected_ranges: list[str] = Field(default_factory=list)
    fixed_versions: list[str] = Field(default_factory=list)
    cve_ids: list[str] = Field(default_factory=list)
    known_exploited: bool = False
    kev_due_date: str | None = None
    kev_required_action: str | None = None
    node_id: str
    depth: int
    paths: list[list[str]]


class GraphNode(BaseModel):
    id: str
    name: str
    version: str
    depth: int
    paths: list[list[str]]
    ecosystem: Literal["npm", "PyPI", "Maven"] = "npm"
    vulnerabilities: list[VulnerabilityRecord] = Field(default_factory=list)


class GraphEdge(BaseModel):
    source: str
    target: str
    type: Literal["depends_on"] = "depends_on"


class DependencyGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class ScanSummary(BaseModel):
    scan_id: str
    repo_url: str
    node_count: int
    edge_count: int
    max_depth: int
    ecosystem: Literal["npm", "PyPI", "Maven"] = "npm"
    graph: DependencyGraph


class StoredScan(BaseModel):
    scan_id: str
    repo_url: str
    clone_path: str
    graph: DependencyGraph
    node_count: int
    edge_count: int
    max_depth: int
    ecosystem: Literal["npm", "PyPI", "Maven"] = "npm"


class VulnerabilityReport(BaseModel):
    scan_id: str
    score: int
    vulnerability_count: int
    vulnerabilities: list[VulnerabilityRecord]
    lookup_failures: list[LookupFailure] = Field(default_factory=list)


class PatchRecord(BaseModel):
    patch_id: str
    scan_id: str
    cve_id: str
    package: str
    version: str
    node_id: str
    depth: int
    method: Literal["deterministic_bump", "override_bump", "pypi_bump", "maven_bump", "llm_backport"]
    status: Literal["generated", "verifying", "passed", "failed", "needs_manual_review"] = "generated"
    workspace_path: str
    attempt: int = 1
    old_version_spec: str | None = None
    new_version_spec: str | None = None
    diff: str | None = None
    reason: str | None = None
    verification_command: str | None = None
    verification_stdout: str | None = None
    verification_stderr: str | None = None
    pr_status: Literal["not_attempted", "opened", "failed"] = "not_attempted"
    pr_url: str | None = None
    pr_error: str | None = None


class NpmTreePackage(BaseModel):
    version: str | None = None
    dependencies: dict[str, "NpmTreePackage"] = Field(default_factory=dict)
    problems: list[str] = Field(default_factory=list)


NpmTreePackage.model_rebuild()
