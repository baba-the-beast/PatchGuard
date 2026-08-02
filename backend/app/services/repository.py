from pathlib import Path
import shutil
from urllib.parse import urlparse
from uuid import uuid4
from app.config import Settings
from app.services.process import run_command


class RepositoryError(ValueError):
    pass


def validate_repo_url(repo_url: str, settings: Settings) -> None:
    parsed = urlparse(repo_url)
    if parsed.scheme not in {"https", "http"}:
        raise RepositoryError("Repository URL must use http or https")
    if parsed.netloc not in settings.allowed_repo_hosts:
        raise RepositoryError(f"Repository host {parsed.netloc} is not allowed")
    if not parsed.path.endswith(".git") and len(parsed.path.strip("/").split("/")) < 2:
        raise RepositoryError("Repository URL must point to a GitHub repository")


async def clone_repository(repo_url: str, settings: Settings) -> tuple[str, Path]:
    scan_id = uuid4().hex
    clone_path = (settings.patchguard_workspace_dir / scan_id / "repo").resolve()
    clone_path.parent.mkdir(parents=True, exist_ok=True)
    local_path = Path(repo_url).expanduser()
    if local_path.is_absolute():
        if not settings.patchguard_allow_local_repos:
            raise RepositoryError("Local repository scanning is disabled")
        if not local_path.exists():
            raise RepositoryError("Local repository path does not exist")
        shutil.copytree(local_path, clone_path, ignore=shutil.ignore_patterns("node_modules", ".git"))
        return scan_id, clone_path
    validate_repo_url(repo_url, settings)
    await run_command(["git", "clone", "--depth", "1", repo_url, str(clone_path)], clone_path.parent, 180)
    return scan_id, clone_path
