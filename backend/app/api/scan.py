import logging
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from app.config import get_settings
from app.models import ApiEnvelope, ApiError, ScanRequest, ScanSummary, StoredScan, VulnerabilityReport
from app.services.graph_engine import GraphEngineError, build_dependency_graph
from app.services.process import ProcessError
from app.services.repository import RepositoryError, clone_repository
from app.services.storage import ScanStore
from app.services.vulnerability_intelligence import VulnerabilityIntelligenceError, enrich_graph_vulnerabilities


logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/scan", response_model=ApiEnvelope[ScanSummary])
async def scan_repository(request: ScanRequest) -> ApiEnvelope[ScanSummary] | JSONResponse:
    settings = get_settings()
    store = ScanStore(settings.patchguard_data_dir)
    try:
        scan_id, clone_path = await clone_repository(str(request.repo_url), settings)
        graph, ecosystem = await build_dependency_graph(clone_path)
        node_count = len(graph.nodes)
        edge_count = len(graph.edges)
        max_depth = max((node.depth for node in graph.nodes), default=0)
        stored_scan = StoredScan(
            scan_id=scan_id,
            repo_url=str(request.repo_url),
            clone_path=str(clone_path),
            graph=graph,
            node_count=node_count,
            edge_count=edge_count,
            max_depth=max_depth,
            ecosystem=ecosystem,
        )
        store.save_scan(stored_scan)
        summary = ScanSummary(
            scan_id=scan_id,
            repo_url=str(request.repo_url),
            node_count=node_count,
            edge_count=edge_count,
            max_depth=max_depth,
            ecosystem=ecosystem,
            graph=graph,
        )
        return ApiEnvelope(ok=True, data=summary)
    except RepositoryError as exc:
        return error_response("invalid_repo", str(exc), status.HTTP_422_UNPROCESSABLE_ENTITY)
    except GraphEngineError as exc:
        return error_response("graph_failed", str(exc), status.HTTP_422_UNPROCESSABLE_ENTITY)
    except ProcessError as exc:
        return error_response(
            "command_failed",
            str(exc),
            status.HTTP_502_BAD_GATEWAY,
            {"command": exc.command, "stdout": exc.stdout[-4000:], "stderr": exc.stderr[-4000:]},
        )
    except Exception as exc:
        logger.exception("scan failed")
        return error_response("scan_failed", str(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)


@router.get("/scan/{scan_id}", response_model=ApiEnvelope[StoredScan])
async def get_scan(scan_id: str) -> ApiEnvelope[StoredScan] | JSONResponse:
    settings = get_settings()
    store = ScanStore(settings.patchguard_data_dir)
    try:
        return ApiEnvelope(ok=True, data=store.load_scan(scan_id))
    except FileNotFoundError:
        return error_response("scan_not_found", "Scan was not found", status.HTTP_404_NOT_FOUND)


@router.get("/scan/{scan_id}/vulnerabilities", response_model=ApiEnvelope[VulnerabilityReport])
async def get_vulnerabilities(scan_id: str) -> ApiEnvelope[VulnerabilityReport] | JSONResponse:
    settings = get_settings()
    store = ScanStore(settings.patchguard_data_dir)
    try:
        scan = store.load_scan(scan_id)
        graph, vulnerabilities, score, lookup_failures = await enrich_graph_vulnerabilities(scan.graph)
        scan.graph = graph
        store.save_scan(scan)
        report = VulnerabilityReport(
            scan_id=scan_id,
            score=score,
            vulnerability_count=len(vulnerabilities),
            vulnerabilities=vulnerabilities,
            lookup_failures=lookup_failures,
        )
        return ApiEnvelope(ok=True, data=report)
    except FileNotFoundError:
        return error_response("scan_not_found", "Scan was not found", status.HTTP_404_NOT_FOUND)
    except VulnerabilityIntelligenceError as exc:
        return error_response("vulnerability_lookup_failed", str(exc), status.HTTP_502_BAD_GATEWAY)
    except Exception as exc:
        logger.exception("vulnerability lookup failed")
        return error_response("vulnerability_lookup_failed", str(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)


def error_response(code: str, message: str, http_status: int, detail: dict | None = None) -> JSONResponse:
    envelope = ApiEnvelope(ok=False, error=ApiError(code=code, message=message, detail=detail))
    return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))
