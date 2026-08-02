import json
import logging
import re
import shutil
from pathlib import Path
from uuid import uuid4
import anthropic
import patch_ng
from app.config import Settings
from app.models import DependencyGraph, GraphNode, PatchRecord, StoredScan, VulnerabilityRecord
from app.services.process import ProcessError, run_command
from app.services.maven_adapter import MavenAdapter

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a security patch engineer. You will be given a CVE description and the source "
    "files of the affected npm package. Respond with ONLY a unified diff that fixes the "
    "vulnerability without changing the package's public API surface. Do not include any "
    "explanation, markdown fencing, or commentary outside the diff. If no safe patch is "
    "possible from the given source, respond with exactly: PATCH_NOT_POSSIBLE followed by a "
    "one-line reason. Every diff path must be rooted at node_modules/<package-name>/; patches "
    "that touch application files, package.json, lockfiles, or parent directories are invalid."
)

MAX_SOURCE_FILES = 6
MAX_SOURCE_BYTES = 20000


class PatchEngineError(RuntimeError):
    pass


async def generate_patch(scan: StoredScan, cve_id: str, settings: Settings) -> PatchRecord:
    node, vulnerability = find_vulnerability(scan.graph, cve_id)
    if node is None or vulnerability is None:
        raise PatchEngineError(f"CVE {cve_id} was not found on this scan")

    workspace_path = create_workspace(Path(scan.clone_path), settings)

    if scan.ecosystem == "Maven":
        return MavenAdapter().generate_patch(scan.scan_id, cve_id, node, vulnerability, workspace_path)

    if scan.ecosystem == "PyPI":
        record = try_pypi_bump(scan.scan_id, cve_id, node, vulnerability, workspace_path)
        if record is not None:
            return record
        return PatchRecord(
            patch_id=uuid4().hex,
            scan_id=scan.scan_id,
            cve_id=cve_id,
            package=node.name,
            version=node.version,
            node_id=node.id,
            depth=node.depth,
            method="pypi_bump",
            status="needs_manual_review",
            workspace_path=str(workspace_path),
            reason="No published fixed version could be safely written to requirements.txt",
        )

    if node.depth == 1:
        record = await try_deterministic_bump(scan.scan_id, cve_id, node, vulnerability, workspace_path)
        if record is not None:
            return record

    record = try_override_bump(scan.scan_id, cve_id, node, vulnerability, workspace_path)
    if record is not None:
        return record

    return await try_llm_backport(scan.scan_id, cve_id, node, vulnerability, workspace_path, settings)


def find_vulnerability(graph: DependencyGraph, cve_id: str) -> tuple[GraphNode | None, VulnerabilityRecord | None]:
    for node in graph.nodes:
        for vulnerability in node.vulnerabilities:
            if vulnerability.id == cve_id:
                return node, vulnerability
    return None, None


def create_workspace(clone_path: Path, settings: Settings) -> Path:
    workspace_id = uuid4().hex
    patch_workspace_root = settings.patchguard_workspace_dir / "patches"
    patch_workspace_root.mkdir(parents=True, exist_ok=True)
    workspace_path = patch_workspace_root / workspace_id
    shutil.copytree(clone_path, workspace_path, symlinks=True)
    return workspace_path


def extract_range_prefix(declared_range: str) -> str:
    stripped = declared_range.strip()
    if stripped.startswith("^"):
        return "^"
    if stripped.startswith("~"):
        return "~"
    return ""


async def semver_satisfies(version: str, declared_range: str, cwd: Path) -> bool:
    try:
        output = await run_command(["npx", "--yes", "semver", version, "-r", declared_range], cwd, 60)
    except ProcessError:
        return False
    return version in output.strip().splitlines()


async def try_deterministic_bump(
    scan_id: str,
    cve_id: str,
    node: GraphNode,
    vulnerability: VulnerabilityRecord,
    workspace_path: Path,
) -> PatchRecord | None:
    package_json_path = workspace_path / "package.json"
    if not package_json_path.exists():
        return None
    manifest = json.loads(package_json_path.read_text(encoding="utf-8"))
    dependencies = manifest.get("dependencies", {})
    declared_range = dependencies.get(node.name)
    if declared_range is None:
        return None

    for fixed_version in vulnerability.fixed_versions:
        if await semver_satisfies(fixed_version, declared_range, workspace_path):
            new_spec = f"{extract_range_prefix(declared_range)}{fixed_version}"
            dependencies[node.name] = new_spec
            manifest["dependencies"] = dependencies
            package_json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            logger.info(
                "deterministic patch applied",
                extra={"package": node.name, "old_spec": declared_range, "new_spec": new_spec},
            )
            return PatchRecord(
                patch_id=uuid4().hex,
                scan_id=scan_id,
                cve_id=cve_id,
                package=node.name,
                version=node.version,
                node_id=node.id,
                depth=node.depth,
                method="deterministic_bump",
                status="generated",
                workspace_path=str(workspace_path),
                old_version_spec=declared_range,
                new_version_spec=new_spec,
            )
    return None


def try_pypi_bump(
    scan_id: str,
    cve_id: str,
    node: GraphNode,
    vulnerability: VulnerabilityRecord,
    workspace_path: Path,
) -> PatchRecord | None:
    if node.depth != 1 or not vulnerability.fixed_versions:
        return None
    requirements_path = workspace_path / "requirements.txt"
    if not requirements_path.exists():
        return None
    pattern = re.compile(rf"^(?P<name>{re.escape(node.name)})(?P<specifier>\s*(?:==|>=|~=|<=|!=|>|<).*)?$", re.IGNORECASE)
    lines = requirements_path.read_text(encoding="utf-8").splitlines()
    fixed_version = min(vulnerability.fixed_versions, key=version_sort_key)
    for index, line in enumerate(lines):
        match = pattern.match(line.strip())
        if match is None:
            continue
        previous_spec = match.group("specifier") or ""
        lines[index] = f"{match.group('name')}=={fixed_version}"
        requirements_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return PatchRecord(
            patch_id=uuid4().hex,
            scan_id=scan_id,
            cve_id=cve_id,
            package=node.name,
            version=node.version,
            node_id=node.id,
            depth=node.depth,
            method="pypi_bump",
            status="generated",
            workspace_path=str(workspace_path),
            old_version_spec=previous_spec.strip() or None,
            new_version_spec=f"=={fixed_version}",
        )
    return None


def try_override_bump(
    scan_id: str,
    cve_id: str,
    node: GraphNode,
    vulnerability: VulnerabilityRecord,
    workspace_path: Path,
) -> PatchRecord | None:
    if node.depth <= 1 or not vulnerability.fixed_versions:
        return None
    package_json_path = workspace_path / "package.json"
    if not package_json_path.exists():
        return None
    manifest = json.loads(package_json_path.read_text(encoding="utf-8"))
    overrides = manifest.setdefault("overrides", {})
    if not isinstance(overrides, dict):
        return None
    fixed_version = min(vulnerability.fixed_versions, key=version_sort_key)
    previous_override = overrides.get(node.name)
    overrides[node.name] = fixed_version
    package_json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    logger.info(
        "transitive override applied",
        extra={"package": node.name, "old_spec": previous_override, "new_spec": fixed_version},
    )
    return PatchRecord(
        patch_id=uuid4().hex,
        scan_id=scan_id,
        cve_id=cve_id,
        package=node.name,
        version=node.version,
        node_id=node.id,
        depth=node.depth,
        method="override_bump",
        status="generated",
        workspace_path=str(workspace_path),
        old_version_spec=str(previous_override) if previous_override is not None else None,
        new_version_spec=fixed_version,
    )


def version_sort_key(version: str) -> tuple[tuple[int, ...], str]:
    numeric, _, suffix = version.partition("-")
    parts = tuple(int(part) if part.isdigit() else 0 for part in numeric.split("."))
    return parts, suffix


def collect_source_snippets(package_dir: Path) -> list[tuple[str, str]]:
    if not package_dir.exists():
        return []
    snippets: list[tuple[str, str]] = []
    total_bytes = 0
    for path in sorted(package_dir.rglob("*.js")):
        relative_path = path.relative_to(package_dir)
        if "node_modules" in relative_path.parts or "test" in relative_path.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if total_bytes + len(content) > MAX_SOURCE_BYTES:
            continue
        snippets.append((str(relative_path), content))
        total_bytes += len(content)
        if len(snippets) >= MAX_SOURCE_FILES:
            break
    return snippets


def build_prompt(
    vulnerability: VulnerabilityRecord,
    source_files: list[tuple[str, str]],
    retry_context: tuple[str, str] | None = None,
) -> str:
    parts = [
        f"CVE: {vulnerability.id}",
        f"Package: {vulnerability.package}@{vulnerability.version}",
        f"Summary: {vulnerability.summary}",
        f"Affected ranges: {', '.join(vulnerability.affected_ranges) or 'unknown'}",
        f"Known fixed versions: {', '.join(vulnerability.fixed_versions) or 'none published'}",
        "",
        "Source files:",
    ]
    for relative_path, content in source_files:
        parts.append(f"--- node_modules/{vulnerability.package}/{relative_path} ---")
        parts.append(content)
    if retry_context is not None:
        previous_diff, failure_output = retry_context
        parts.extend(
            [
                "",
                "A previous attempt produced the following diff, which failed build/test verification:",
                "--- previous diff ---",
                previous_diff,
                "--- verification failure output ---",
                failure_output,
                "",
                "Produce a corrected unified diff that fixes the vulnerability and resolves this "
                "failure. Follow the same output rules as before.",
            ]
        )
    return "\n".join(parts)


def extract_response_text(response: anthropic.types.Message) -> str:
    return "".join(block.text for block in response.content if block.type == "text")


def apply_unified_diff(workspace_path: Path, diff_text: str) -> bool:
    if not is_package_scoped_diff(diff_text):
        return False
    patch_set = patch_ng.fromstring(diff_text.encode("utf-8"))
    if not patch_set:
        return False
    return bool(patch_set.apply(root=str(workspace_path)))


def is_package_scoped_diff(diff_text: str) -> bool:
    paths = [line[4:].strip() for line in diff_text.splitlines() if line.startswith(("--- ", "+++ "))]
    if not paths:
        return False
    for path in paths:
        normalized = path.removeprefix("a/").removeprefix("b/")
        if normalized == "/dev/null" or ".." in Path(normalized).parts or not normalized.startswith("node_modules/"):
            return False
    return True


def add_patch_package_support(workspace_path: Path) -> None:
    package_json_path = workspace_path / "package.json"
    manifest = json.loads(package_json_path.read_text(encoding="utf-8"))
    dev_dependencies = manifest.setdefault("devDependencies", {})
    if not isinstance(dev_dependencies, dict):
        raise PatchEngineError("package.json devDependencies must be an object")
    dev_dependencies.setdefault("patch-package", "^8.0.0")
    scripts = manifest.setdefault("scripts", {})
    if not isinstance(scripts, dict):
        raise PatchEngineError("package.json scripts must be an object")
    existing_postinstall = scripts.get("postinstall", "")
    if "patch-package" not in existing_postinstall:
        scripts["postinstall"] = f"{existing_postinstall} && patch-package" if existing_postinstall else "patch-package"
    package_json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


async def persist_backport(workspace_path: Path, package_name: str) -> None:
    await run_command(["npx", "--yes", "patch-package", package_name], workspace_path, 120)
    add_patch_package_support(workspace_path)


async def try_llm_backport(
    scan_id: str,
    cve_id: str,
    node: GraphNode,
    vulnerability: VulnerabilityRecord,
    workspace_path: Path,
    settings: Settings,
    attempt: int = 1,
    retry_context: tuple[str, str] | None = None,
) -> PatchRecord:
    base_kwargs = dict(
        patch_id=uuid4().hex,
        scan_id=scan_id,
        cve_id=cve_id,
        package=node.name,
        version=node.version,
        node_id=node.id,
        depth=node.depth,
        method="llm_backport",
        workspace_path=str(workspace_path),
        attempt=attempt,
    )

    if not settings.anthropic_api_key and not settings.gemini_api_key:
        return PatchRecord(
            **base_kwargs,
            status="needs_manual_review",
            reason="No LLM API key configured (ANTHROPIC_API_KEY or GEMINI_API_KEY required)",
        )

    package_dir = workspace_path / "node_modules" / node.name
    source_files = collect_source_snippets(package_dir)
    if not source_files:
        return PatchRecord(
            **base_kwargs,
            status="needs_manual_review",
            reason=f"No readable source files found under node_modules/{node.name}",
        )

    prompt = build_prompt(vulnerability, source_files, retry_context)
    
    if settings.gemini_api_key and GEMINI_AVAILABLE:
        text = await call_gemini_api(prompt, settings)
    elif settings.anthropic_api_key:
        text = await call_anthropic_api(prompt, settings)
    else:
        return PatchRecord(
            **base_kwargs,
            status="needs_manual_review",
            reason="google-generativeai package not installed. Run: pip install google-generativeai",
        )
    
    if not text:
        return PatchRecord(**base_kwargs, status="needs_manual_review", reason="LLM returned no output")

    if not text or text.startswith("PATCH_NOT_POSSIBLE"):
        reason = text or "LLM returned no output"
        return PatchRecord(**base_kwargs, status="needs_manual_review", reason=reason)

    try:
        applied = apply_unified_diff(workspace_path, text)
    except Exception as exc:
        logger.error("diff application raised", extra={"cve_id": cve_id, "error": str(exc)})
        return PatchRecord(**base_kwargs, status="needs_manual_review", reason=f"Diff failed to apply: {exc}", diff=text)

    if not applied:
        return PatchRecord(
            **base_kwargs,
            status="needs_manual_review",
            reason="Generated diff must only change files inside the vulnerable package",
            diff=text,
        )

    try:
        await persist_backport(workspace_path, node.name)
    except (PatchEngineError, ProcessError) as exc:
        return PatchRecord(
            **base_kwargs,
            status="needs_manual_review",
            reason=f"Backport could not be persisted as an npm patch: {exc}",
            diff=text,
        )

    return PatchRecord(**base_kwargs, status="generated", diff=text)


async def call_anthropic_api(prompt: str, settings: Settings) -> str:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    try:
        response = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return extract_response_text(response).strip()
    except anthropic.APIError as exc:
        logger.error("anthropic api call failed", extra={"error": str(exc)})
        return ""


async def call_gemini_api(prompt: str, settings: Settings) -> str:
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=SYSTEM_PROMPT
    )
    
    try:
        response = await model.generate_content_async(prompt)
        return response.text.strip()
    except Exception as exc:
        logger.error("gemini api call failed", extra={"error": str(exc)})
        return ""
