"""Validated file configuration; paths are relative to the working directory."""

from pathlib import Path
from typing import Any

import yaml


def load_config(path: str | Path = "config/pipeline.yaml") -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a mapping")
    for section in ("project", "spark", "ingestion", "storage", "quality", "logging"):
        if not isinstance(config.get(section), dict):
            raise ValueError(f"Missing configuration section: {section}")
    selections = config.get("competitions")
    if not isinstance(selections, list) or not selections:
        raise ValueError("competitions must be a nonempty list")
    for selection in selections:
        for key in ("competition_id", "season_id"):
            if type(selection.get(key)) is not int or selection[key] <= 0:
                raise ValueError(f"{key} must be a positive integer")
    for key in ("request_timeout", "concurrency"):
        if config["ingestion"].get(key, 0) <= 0:
            raise ValueError(f"ingestion.{key} must be positive")
    if config["ingestion"].get("max_retries", -1) < 0:
        raise ValueError("max_retries cannot be negative")
    if config["spark"].get("shuffle_partitions", 0) <= 0:
        raise ValueError("shuffle_partitions must be positive")
    for key in ("bronze_path", "silver_path", "quarantine_path", "metadata_path"):
        if not config["storage"].get(key):
            raise ValueError(f"Missing storage.{key}")
    paths = [
        Path(config["storage"][key]).resolve()
        for key in ("bronze_path", "silver_path", "quarantine_path", "metadata_path")
    ]
    if any(
        a == b or a in b.parents or b in a.parents
        for i, a in enumerate(paths)
        for b in paths[i + 1 :]
    ):
        raise ValueError("Storage paths must be separate, non-nested directories")
    if config["storage"].get("format") != "parquet":
        raise ValueError("Phase 1 storage format must be parquet")
    if config["storage"].get("compression") != "snappy":
        raise ValueError("Phase 1 compression must be snappy")
    if config["quality"].get("fail_on_critical") is not True:
        raise ValueError("Critical failures must block publication")
    source_path = Path(path).resolve().parent / "data_sources.yaml"
    with source_path.open(encoding="utf-8") as handle:
        config["source"] = yaml.safe_load(handle)["statsbomb"]
    revision = config["source"].get("revision", "")
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("source revision must be a pinned 40-character commit SHA")
    return config
