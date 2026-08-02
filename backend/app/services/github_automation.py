import logging
from pathlib import Path
import anthropic
from github import Auth, Github
from github.GithubException import GithubException
from app.config import Settings
from app.models import PatchRecord, StoredScan, VulnerabilityRecord
from app.services.patch_engine import find_vulnerability
from app.services.process import ProcessError, run_command
from app.services.vulnerability_intelligence import calculate_security_score

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


logger = logging.getLogger(__name__)

DESCRIPTION_SYSTEM_PROMPT = (
    "You write concise, professional GitHub pull request descriptions for automated security "
    "patches. Given structured facts about a CVE fix, produce a PR body in Markdown with short "
    "sections: Summary, Vulnerability, Fix, Verification. Do not invent facts not given to you. "
    "Do not include any commentary outside the PR body itself."
)


class GitHubAutomationError(RuntimeError):
    pass


def compute_security_scores(scan: StoredScan, cve_id: str) -> tuple[int, int]:
    all_vulnerabilities: list[VulnerabilityRecord] = [
        vulnerability for node in scan.graph.nodes for vulnerability in node.vulnerabilities
    ]
    before_score = calculate_security_score(all_vulnerabilities)
    after_vulnerabilities = [vulnerability for vulnerability in all_vulnerabilities if vulnerability.id != cve_id]
    after_score = calculate_security_score(after_vulnerabilities)
    return before_score, after_score


def fallback_pr_description(
    patch: PatchRecord,
    vulnerability: VulnerabilityRecord | None,
    before_score: int,
    after_score: int,
) -> str:
    severity = vulnerability.severity if vulnerability else "unknown"
    summary = vulnerability.summary if vulnerability else "No summary available"
    change_line = (
        f"Bumped `{patch.package}` from `{patch.old_version_spec}` to `{patch.new_version_spec}`"
        if patch.method == "deterministic_bump"
        else f"Applied an LLM-generated backport patch to `{patch.package}@{patch.version}`"
    )
    return "\n".join(
        [
            "## Summary",
            f"Automated PatchGuard fix for {patch.cve_id} in `{patch.package}` (dependency depth {patch.depth}).",
            "",
            "## Vulnerability",
            f"- CVE: {patch.cve_id}",
            f"- Severity: {severity}",
            f"- Package: {patch.package}@{patch.version}",
            f"- Details: {summary}",
            "",
            "## Fix",
            f"- {change_line}",
            f"- Security Score: {before_score} -> {after_score}",
            "",
            "## Verification",
            f"- Command: `{patch.verification_command}`",
            f"- Result: {patch.status}",
        ]
    )


async def build_pr_description(
    scan: StoredScan,
    patch: PatchRecord,
    vulnerability: VulnerabilityRecord | None,
    before_score: int,
    after_score: int,
    settings: Settings,
) -> str:
    fallback = fallback_pr_description(patch, vulnerability, before_score, after_score)
    if not settings.anthropic_api_key and not settings.gemini_api_key:
        return fallback

    facts = fallback
    
    if settings.gemini_api_key and GEMINI_AVAILABLE:
        text = await call_gemini_for_pr(facts, settings)
    elif settings.anthropic_api_key:
        text = await call_anthropic_for_pr(facts, settings)
    else:
        return fallback
    
    return text or fallback


async def call_anthropic_for_pr(facts: str, settings: Settings) -> str:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    try:
        response = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1024,
            system=DESCRIPTION_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": facts}],
        )
        return "".join(block.text for block in response.content if block.type == "text").strip()
    except anthropic.APIError as exc:
        logger.error("pr description generation failed", extra={"error": str(exc)})
        return ""


async def call_gemini_for_pr(facts: str, settings: Settings) -> str:
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=DESCRIPTION_SYSTEM_PROMPT
    )
    
    try:
        response = await model.generate_content_async(facts)
        return response.text.strip()
    except Exception as exc:
        logger.error("gemini pr description failed", extra={"error": str(exc)})
        return ""


def branch_name_for(patch: PatchRecord) -> str:
    safe_cve = patch.cve_id.lower().replace("_", "-")
    return f"patchguard/{safe_cve}-{patch.patch_id[:8]}"


async def push_patch_branch(workspace_path: Path, branch_name: str, patch: PatchRecord, settings: Settings) -> None:
    git_dir = workspace_path / ".git"
    if not git_dir.exists():
        raise GitHubAutomationError(
            "The patch workspace has no .git directory. PR automation requires the original "
            "scan to have been a real git clone of a GitHub repository."
        )
    commit_message = f"PatchGuard: fix {patch.cve_id} in {patch.package}@{patch.version}"
    try:
        await run_command(["git", "checkout", "-b", branch_name], workspace_path, 30)
        await run_command(["git", "add", "-A"], workspace_path, 30)
        staged_changes = await run_command(["git", "status", "--porcelain"], workspace_path, 30)
        if not staged_changes.strip():
            raise GitHubAutomationError("The generated patch did not produce any commit-ready files")
        await run_command(
            [
                "git",
                "-c", "user.email=patchguard-bot@users.noreply.github.com",
                "-c", "user.name=PatchGuard Bot",
                "commit", "-m", commit_message,
            ],
            workspace_path,
            30,
        )
        push_url = f"https://x-access-token:{settings.github_token}@github.com/{settings.github_repo_owner}/{settings.github_repo_name}.git"
        await run_command(["git", "push", push_url, branch_name], workspace_path, 60)
    except ProcessError as exc:
        raise GitHubAutomationError(f"{exc.command[0]} failed: {exc.stderr[-2000:] or exc.stdout[-2000:]}") from exc


async def open_pull_request(scan: StoredScan, patch: PatchRecord, settings: Settings) -> PatchRecord:
    if patch.status != "passed":
        raise GitHubAutomationError("Only a patch with verification status 'passed' can be opened as a PR")

    if not settings.github_token or not settings.github_repo_owner or not settings.github_repo_name:
        patch.pr_status = "failed"
        patch.pr_error = "GitHub is not configured (github_token/github_repo_owner/github_repo_name missing)"
        return patch

    branch_name = branch_name_for(patch)
    workspace_path = Path(patch.workspace_path)

    try:
        await push_patch_branch(workspace_path, branch_name, patch, settings)

        auth = Auth.Token(settings.github_token)
        client = Github(auth=auth)
        repo = client.get_repo(f"{settings.github_repo_owner}/{settings.github_repo_name}")

        node, vulnerability = find_vulnerability(scan.graph, patch.cve_id)
        before_score, after_score = compute_security_scores(scan, patch.cve_id)
        description = await build_pr_description(scan, patch, vulnerability, before_score, after_score, settings)

        pull_request = repo.create_pull(
            base=repo.default_branch,
            head=branch_name,
            title=f"PatchGuard: fix {patch.cve_id} in {patch.package}",
            body=description,
        )

        patch.pr_status = "opened"
        patch.pr_url = pull_request.html_url
        patch.pr_error = None
        return patch
    except GitHubAutomationError as exc:
        patch.pr_status = "failed"
        patch.pr_error = str(exc)
        return patch
    except GithubException as exc:
        logger.error("github api call failed", extra={"cve_id": patch.cve_id, "error": str(exc)})
        patch.pr_status = "failed"
        patch.pr_error = f"GitHub API error: {exc.data.get('message', str(exc)) if exc.data else str(exc)}"
        return patch
