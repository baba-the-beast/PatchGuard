import unittest

from app.services.cisa_kev import KevEntry, find_kev_entry
from app.services.vulnerability_intelligence import extract_cve_ids


class CisaKevTests(unittest.TestCase):
    def test_finds_catalog_entry_from_an_osv_cve_alias(self) -> None:
        catalog = {"CVE-2024-1234": KevEntry("CVE-2024-1234", "2026-01-01", "Apply updates")}
        entry = find_kev_entry(["CVE-2024-1234"], catalog)

        self.assertIsNotNone(entry)
        self.assertEqual(entry.due_date, "2026-01-01")

    def test_extracts_cve_primary_id_and_aliases(self) -> None:
        cve_ids = extract_cve_ids({"id": "GHSA-example", "aliases": ["CVE-2024-1234", "GHSA-other"]})

        self.assertEqual(cve_ids, ["CVE-2024-1234"])


if __name__ == "__main__":
    unittest.main()
