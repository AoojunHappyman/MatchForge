"""Bounded, retrying HTTP downloads with byte-preserving atomic writes."""

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from pitchiq.ingestion.manifest import Manifest
from pitchiq.utils.logger import utc_now


class StatsBombClient:
    def __init__(
        self, config: dict[str, Any], manifest: Manifest, logger: logging.LoggerAdapter
    ) -> None:
        self.config = config
        self.manifest = manifest
        self.logger = logger

    def download(self, relative: str, force: bool = False) -> Path:
        revision = self.config["source"]["revision"]
        root = Path(self.config["storage"]["bronze_path"]) / "statsbomb"
        path = root / relative
        url = f"{self.config['source']['base_url']}/{revision}/data/{relative}"
        if not force and self.manifest.verified(path, revision):
            self.logger.info("download=verified_cache file=%s", relative)
            return path
        entry = {
            "source": "statsbomb",
            "source_revision": revision,
            "file_path": path.as_posix(),
            "source_url": url,
            "checksum": None,
            "file_size": None,
            "downloaded_at": utc_now(),
            "status": "failed",
            "error_message": None,
        }
        temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        try:
            retry = Retry(
                total=self.config["ingestion"]["max_retries"],
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["GET"],
                respect_retry_after_header=True,
            )
            # A session per worker request avoids sharing requests.Session across threads.
            with requests.Session() as session:
                session.mount("https://", HTTPAdapter(max_retries=retry))
                response = session.get(url, timeout=self.config["ingestion"]["request_timeout"])
                response.raise_for_status()
                content = response.content
            parsed = json.loads(content)
            if not isinstance(parsed, list) or not all(isinstance(row, dict) for row in parsed):
                raise ValueError(f"Expected a JSON array of objects: {relative}")
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_bytes(content)
            os.replace(temporary, path)
            entry.update(
                checksum=hashlib.sha256(content).hexdigest(),
                file_size=len(content),
                downloaded_at=utc_now(),
                status="success",
            )
            self.logger.info("download=success file=%s bytes=%d", relative, len(content))
            return path
        except Exception as error:
            entry["error_message"] = str(error)
            self.logger.exception("download=failed file=%s", relative)
            raise
        finally:
            temporary.unlink(missing_ok=True)
            self.manifest.record(path, entry)
