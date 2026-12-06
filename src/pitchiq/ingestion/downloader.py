"""Scope selection, complete ingestion and strict Bronze preflight."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from pitchiq.ingestion.client import StatsBombClient
from pitchiq.ingestion.manifest import Manifest


def selected_matches(config: dict[str, Any], limit: int | None = None) -> list[dict[str, Any]]:
    root = Path(config["storage"]["bronze_path"]) / "statsbomb"
    competitions = json.loads((root / "competitions.json").read_bytes())
    matches = []
    for selection in config["competitions"]:
        cid, sid = selection["competition_id"], selection["season_id"]
        found = [
            row
            for row in competitions
            if row.get("competition_id") == cid and row.get("season_id") == sid
        ]
        if len(found) != 1:
            raise ValueError(f"Competition-season {cid}/{sid} not uniquely present in source")
        if (cid, sid) == (43, 106) and (
            found[0]["competition_name"] != "FIFA World Cup" or found[0]["season_name"] != "2022"
        ):
            raise ValueError("Initial competition identity changed")
        rows = json.loads((root / f"matches/{cid}/{sid}.json").read_bytes())
        rows = sorted(rows, key=lambda row: row["match_id"])
        matches.extend(rows[:limit] if limit else rows)
    if not matches or len({row["match_id"] for row in matches}) != len(matches):
        raise ValueError("Match scope is empty or contains conflicting match identifiers")
    return matches


def ingest(
    config: dict[str, Any],
    logger: logging.LoggerAdapter,
    limit: int | None = None,
    force: bool = False,
) -> list[dict[str, Any]]:
    manifest = Manifest(Path(config["storage"]["metadata_path"]) / "manifest.json")
    client = StatsBombClient(config, manifest, logger)
    client.download("competitions.json", force)
    for selection in config["competitions"]:
        cid, sid = selection["competition_id"], selection["season_id"]
        client.download(f"matches/{cid}/{sid}.json", force)
    matches = selected_matches(config, limit)
    errors = []
    with ThreadPoolExecutor(max_workers=config["ingestion"]["concurrency"]) as executor:
        futures = [
            executor.submit(client.download, f"{kind}/{row['match_id']}.json", force)
            for row in matches
            for kind in ("events", "lineups")
        ]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as error:
                errors.append(str(error))
    if errors:
        raise RuntimeError(f"{len(errors)} downloads failed: {errors}")
    return matches


def preflight(config: dict[str, Any], limit: int | None = None) -> list[dict[str, Any]]:
    matches = selected_matches(config, limit)
    root = Path(config["storage"]["bronze_path"]) / "statsbomb"
    manifest = Manifest(Path(config["storage"]["metadata_path"]) / "manifest.json")
    relative = (
        ["competitions.json"]
        + [f"matches/{c['competition_id']}/{c['season_id']}.json" for c in config["competitions"]]
        + [f"{kind}/{row['match_id']}.json" for row in matches for kind in ("events", "lineups")]
    )
    for name in relative:
        path = root / name
        if not manifest.verified(path, config["source"]["revision"]):
            raise ValueError(f"Missing, unverified or corrupt Bronze file: {path}")
        content = json.loads(path.read_bytes())
        if not isinstance(content, list) or not content:
            raise ValueError(f"Empty or invalid Bronze array: {path}")
    return matches
