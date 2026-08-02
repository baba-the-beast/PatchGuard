import logging
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from app.config import get_settings
from app.models import ApiEnvelope, ApiError, PatchRecord
from app.services.build_validator import verify_patch
from app.services.github_automation import GitHubAutomationError, open_pull_request
from app.services.patch_engine import PatchEngineError, generate_patch
from app.services.process import ProcessError
from app.services.storage import PatchStore, ScanStore


logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/scan/{scan_id}/patch/{cve_id}", response_model=ApiEnvelope[PatchRecord])
async def create_patch(scan_id: str, cve_id: str) -> ApiEnvelope[PatchRecord] | JSONResponse:
    settings = get_settings()
    scan_store = ScanStore(settings.patchguard_data_dir)
    patch_store = PatchStore(settings.patchguard_data_dir / "patches")
    try:
        scan = scan_store.load_scan(scan_id)
    except FileNotFoundError:
        return error_response("scan_not_found", "Scan was not found", status.HTTP_404_NOT_FOUND)
    try:
        patch = await generate_patch(scan, cve_id, settings)
        patch_store.save_patch(patch)
        return ApiEnvelope(ok=True, data=patch)
    except PatchEngineError as exc:
        return error_response("cve_not_found", str(exc), status.HTTP_404_NOT_FOUND)
    except ProcessError as exc:
        return error_response(
            "command_failed",
            str(exc),
            status.HTTP_502_BAD_GATEWAY,
            {"command": exc.command, "stdout": exc.stdout[-4000:], "stderr": exc.stderr[-4000:]},
        )
    except Exception as exc:
        logger.exception("patch generation failed")
        return error_response("patch_failed", str(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)


@router.get("/scan/{scan_id}/patch/{patch_id}", response_model=ApiEnvelope[PatchRecord])
async def get_patch(scan_id: str, patch_id: str) -> ApiEnvelope[PatchRecord] | JSONResponse:
    settings = get_settings()
    patch_store = PatchStore(settings.patchguard_data_dir / "patches")
    try:
        patch = patch_store.load_patch(patch_id)
    except FileNotFoundError:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    if patch.scan_id != scan_id:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    return ApiEnvelope(ok=True, data=patch)


@router.post("/scan/{scan_id}/patch/{patch_id}/verify", response_model=ApiEnvelope[PatchRecord])
async def get_patch_status(scan_id: str, patch_id: str) -> ApiEnvelope[PatchRecord] | JSONResponse:
    settings = get_settings()
    scan_store = ScanStore(settings.patchguard_data_dir)
    patch_store = PatchStore(settings.patchguard_data_dir / "patches")
    try:
        scan = scan_store.load_scan(scan_id)
    except FileNotFoundError:
        return error_response("scan_not_found", "Scan was not found", status.HTTP_404_NOT_FOUND)
    try:
        patch = patch_store.load_patch(patch_id)
    except FileNotFoundError:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    if patch.scan_id != scan_id:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    try:
        verified = await verify_patch(scan, patch, settings)
        patch_store.save_patch(verified)
        return ApiEnvelope(ok=True, data=verified)
    except ProcessError as exc:
        return error_response(
            "command_failed",
            str(exc),
            status.HTTP_502_BAD_GATEWAY,
            {"command": exc.command, "stdout": exc.stdout[-4000:], "stderr": exc.stderr[-4000:]},
        )
    except Exception as exc:
        logger.exception("patch verification failed")
        return error_response("verification_failed", str(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)


@router.post("/scan/{scan_id}/patch/{patch_id}/open-pr", response_model=ApiEnvelope[PatchRecord])
async def open_pr(scan_id: str, patch_id: str) -> ApiEnvelope[PatchRecord] | JSONResponse:
    settings = get_settings()
    scan_store = ScanStore(settings.patchguard_data_dir)
    patch_store = PatchStore(settings.patchguard_data_dir / "patches")
    try:
        scan = scan_store.load_scan(scan_id)
    except FileNotFoundError:
        return error_response("scan_not_found", "Scan was not found", status.HTTP_404_NOT_FOUND)
    try:
        patch = patch_store.load_patch(patch_id)
    except FileNotFoundError:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    if patch.scan_id != scan_id:
        return error_response("patch_not_found", "Patch was not found", status.HTTP_404_NOT_FOUND)
    if patch.status != "passed":
        return error_response(
            "patch_not_verified",
            "Only a patch with verification status 'passed' can be opened as a PR",
            status.HTTP_409_CONFLICT,
        )
    try:
        result = await open_pull_request(scan, patch, settings)
        patch_store.save_patch(result)
        return ApiEnvelope(ok=True, data=result)
    except GitHubAutomationError as exc:
        return error_response("github_automation_failed", str(exc), status.HTTP_502_BAD_GATEWAY)
    except Exception as exc:
        logger.exception("pr automation failed")
        return error_response("github_automation_failed", str(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)


def error_response(code: str, message: str, http_status: int, detail: dict | None = None) -> JSONResponse:
    envelope = ApiEnvelope(ok=False, error=ApiError(code=code, message=message, detail=detail))
    return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))
