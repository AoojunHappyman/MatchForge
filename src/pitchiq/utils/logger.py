"""JSON logging and atomic JSON report storage."""

import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        stage = getattr(record, "stage", "pipeline")
        if message.startswith("stage="):
            stage = message.split()[0].split("=", 1)[1]
        elif message.startswith("download="):
            stage = "ingestion"
        return json.dumps(
            {
                "timestamp": utc_now(),
                "level": record.levelname,
                "run_id": getattr(record, "run_id", None),
                "stage": stage,
                "message": message,
                "error": self.formatException(record.exc_info) if record.exc_info else None,
            }
        )


def configure_logging(directory: str, run_id: str, level: str = "INFO") -> logging.LoggerAdapter:
    Path(directory).mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("pitchiq")
    logger.propagate = False
    for handler in logger.handlers:
        handler.close()
    logger.handlers.clear()
    logger.setLevel(level)
    for handler in (
        logging.StreamHandler(),
        logging.FileHandler(Path(directory) / f"{run_id}.jsonl", encoding="utf-8"),
    ):
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    return logging.LoggerAdapter(logger, {"run_id": run_id})
