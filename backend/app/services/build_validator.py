import json
import logging
import os
import sys
from pathlib import Path
from app.config import Settings
from app.models import PatchRecord, StoredScan
from app.services.patch_engine import create_workspace, find_vulnerability, try_llm_backport
from app.services.process import ProcessError, run_command
from app.services.maven_adapter import MavenAdapter


logger = logging.getLogger(__name__)

MAX_OUTPUT_CHARS = 4000
MAX_TOTAL_ATTEMPTS = 2
TERMINAL_STATUSES = {"passed", "failed", "needs_manual_review"}


def truncate(text: str) -> str:
    return text[-MAX_OUTPUT_CHARS:]


def determine_verification_command(workspace_path: Path) -> list[str] | None:
    package_json_path = workspace_path / "package.json"
    manifest = json.loads(package_json_path.read_text(encoding="utf-8"))
    scripts = manifest.get("scripts", {})
    if "test" in scripts:
        return ["npm", "test"]
    if "build" in scripts:
        return ["npm", "run", "build"]
    return None


def python_executable(venv_path: Path) -> Path:
    return venv_path / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


async def run_python_verification(workspace_path: Path) -> tuple[bool, str, str, str]:
    venv_path = workspace_path / ".patchguard-venv"
    try:
        await run_command([sys.executable, "-m", "venv", str(venv_path)], workspace_path, 90)
        interpreter = python_executable(venv_path)
        await run_command([str(interpreter), "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt"], workspace_path, 240)
    except ProcessError as exc:
        return False, "python dependency install", exc.stdout, exc.stderr
    if (workspace_path / "tests").exists() or (workspace_path / "pytest.ini").exists() or (workspace_path / "pyproject.toml").exists():
        try:
            stdout = await run_command([str(interpreter), "-m", "pytest"], workspace_path, 180)
            return True, "python -m pytest", stdout, ""
        except ProcessError as exc:
            return False, "python -m pytest", exc.stdout, exc.stderr
    return True, "python dependency install", "Python dependencies installed successfully", ""


async def run_verification(workspace_path: Path, ecosystem: str) -> tuple[bool, str, str, str]:
    if ecosystem == "Maven":
        return await MavenAdapter().verify(workspace_path)
    if ecosystem == "PyPI":
        return await run_python_verification(workspace_path)
    try:
        await run_command(["npm", "install"], workspace_path, 180)
    except ProcessError as exc:
        return False, "npm install", exc.stdout, exc.stderr

    command = determine_verification_command(workspace_path)
    if command is None:
        return True, "npm install", "no test or build script defined; npm install succeeded", ""

    try:
        stdout = await run_command(command, workspace_path, 180)
        return True, " ".join(command), stdout, ""
    except ProcessError as exc:
        return False, " ".join(command), exc.stdout, exc.stderr


async def verify_patch(scan: StoredScan, patch: PatchRecord, settings: Settings) -> PatchRecord:
    if patch.status in TERMINAL_STATUSES:
        return patch

    patch.status = "verifying"
    passed, command, stdout, stderr = await run_verification(Path(patch.workspace_path), scan.ecosystem)
    patch.verification_command = command
    patch.verification_stdout = truncate(stdout)
    patch.verification_stderr = truncate(stderr)

    if passed:
        patch.status = "passed"
        return patch

    if patch.method == "llm_backport" and patch.attempt < MAX_TOTAL_ATTEMPTS and patch.diff:
        retried = await retry_llm_backport(scan, patch, stdout, stderr, settings)
        if retried is not None:
            return await verify_patch(scan, retried, settings)

    patch.status = "needs_manual_review" if patch.method == "llm_backport" else "failed"
    return patch


async def retry_llm_backport(
    scan: StoredScan,
    patch: PatchRecord,
    failure_stdout: str,
    failure_stderr: str,
    settings: Settings,
) -> PatchRecord | None:
    node, vulnerability = find_vulnerability(scan.graph, patch.cve_id)
    if node is None or vulnerability is None:
        return None

    fresh_workspace = create_workspace(Path(scan.clone_path), settings)
    failure_output = f"stdout:\n{truncate(failure_stdout)}\n\nstderr:\n{truncate(failure_stderr)}"
    retried = await try_llm_backport(
        scan.scan_id,
        patch.cve_id,
        node,
        vulnerability,
        fresh_workspace,
        settings,
        attempt=patch.attempt + 1,
        retry_context=(patch.diff or "", failure_output),
    )
    retried.patch_id = patch.patch_id
    logger.info(
        "retrying llm backport after verification failure",
        extra={"cve_id": patch.cve_id, "attempt": retried.attempt, "status": retried.status},
    )
    return retried
