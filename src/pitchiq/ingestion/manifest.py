"""File integrity and serialized manifest updates."""

import hashlib
import json
import threading
from pathlib import Path
from typing import Any

from pitchiq.utils.logger import write_json


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Manifest:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.lock = threading.Lock()
        self.entries: dict[str, Any] = json.loads(path.read_text()) if path.exists() else {}

    def verified(self, path: Path, revision: str) -> bool:
        entry = self.entries.get(path.as_posix(), {})
        return (
            path.is_file()
            and entry.get("status") == "success"
            and entry.get("source_revision") == revision
            and entry.get("file_size") == path.stat().st_size
            and entry.get("checksum") == checksum(path)
        )

    def record(self, path: Path, entry: dict[str, Any]) -> None:
        with self.lock:
            self.entries[path.as_posix()] = entry
            write_json(self.path, self.entries)
