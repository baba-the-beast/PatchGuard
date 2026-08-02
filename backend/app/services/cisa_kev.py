"""Best-effort enrichment from CISA's Known Exploited Vulnerabilities catalog."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass

import httpx


logger = logging.getLogger(__name__)

CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
CATALOG_TTL_SECONDS = 6 * 60 * 60


@dataclass(frozen=True)
class KevEntry:
    cve_id: str
    due_date: str | None
    required_action: str | None


_catalog: dict[str, KevEntry] = {}
_catalog_expires_at = 0.0
_catalog_lock = asyncio.Lock()


async def get_kev_catalog() -> dict[str, KevEntry]:
    """Return a cached CVE-indexed CISA KEV catalog.

    This enrichment must never prevent a scan from returning OSV findings, so a
    refresh failure leaves a still-valid cached result available to callers.
    """
    global _catalog, _catalog_expires_at
    if time.monotonic() < _catalog_expires_at:
        return _catalog
    async with _catalog_lock:
        if time.monotonic() < _catalog_expires_at:
            return _catalog
        timeout = httpx.Timeout(20.0, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": "PatchGuard/0.1 security-scanner"}) as client:
            response = await client.get(CISA_KEV_URL)
            response.raise_for_status()
        payload = response.json()
        vulnerabilities = payload.get("vulnerabilities")
        if not isinstance(vulnerabilities, list):
            raise ValueError("CISA KEV catalog did not contain a vulnerabilities list")
        _catalog = {
            str(item["cveID"]).upper(): KevEntry(
                cve_id=str(item["cveID"]).upper(),
                due_date=str(item["dueDate"]) if item.get("dueDate") else None,
                required_action=str(item["requiredAction"]) if item.get("requiredAction") else None,
            )
            for item in vulnerabilities
            if isinstance(item, dict) and item.get("cveID")
        }
        _catalog_expires_at = time.monotonic() + CATALOG_TTL_SECONDS
        logger.info("refreshed CISA KEV catalog", extra={"entry_count": len(_catalog)})
        return _catalog


def find_kev_entry(cve_ids: list[str], catalog: dict[str, KevEntry]) -> KevEntry | None:
    return next((catalog[cve_id.upper()] for cve_id in cve_ids if cve_id.upper() in catalog), None)
