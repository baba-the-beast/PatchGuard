import json
from pathlib import Path
from app.models import PatchRecord, StoredScan


class ScanStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def save_scan(self, scan: StoredScan) -> None:
        path = self.data_dir / f"{scan.scan_id}.json"
        path.write_text(scan.model_dump_json(indent=2), encoding="utf-8")

    def load_scan(self, scan_id: str) -> StoredScan:
        path = self.data_dir / f"{scan_id}.json"
        if not path.exists():
            raise FileNotFoundError(scan_id)
        return StoredScan.model_validate(json.loads(path.read_text(encoding="utf-8")))


class PatchStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def save_patch(self, patch: PatchRecord) -> None:
        path = self.data_dir / f"{patch.patch_id}.json"
        path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")

    def load_patch(self, patch_id: str) -> PatchRecord:
        path = self.data_dir / f"{patch_id}.json"
        if not path.exists():
            raise FileNotFoundError(patch_id)
        return PatchRecord.model_validate(json.loads(path.read_text(encoding="utf-8")))
