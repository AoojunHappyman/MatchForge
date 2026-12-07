"""Validated Silver -> staged, reconciled Gold, using the existing pipeline lifecycle."""

import copy
import json
import time
from functools import reduce
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from pitchiq.analytics.contracts import CONTRACTS, project
from pitchiq.analytics.metrics import event_metrics
from pitchiq.analytics.player_stats import player_match_stats, player_tournament_stats
from pitchiq.analytics.playing_time import PLAYER_KEY, playing_time
from pitchiq.analytics.quality import validate_gold
from pitchiq.analytics.team_stats import team_context, team_match_stats, team_tournament_stats
from pitchiq.quality.validators import QualityGate
from pitchiq.schemas import CONTRACTS as SILVER_CONTRACTS
from pitchiq.storage.parquet_writer import Publication, verify_roundtrip
from pitchiq.utils.logger import utc_now, write_json


def build_gold(silver: dict[str, DataFrame], gate: QualityGate) -> dict[str, DataFrame]:
    participation, segments = playing_time(silver["player_positions"], silver["events"], gate)
    participation = gate.cache(participation)
    participation.count()
    shots, passes, own = event_metrics(silver, gate)
    for name, frame in (("shots", shots), ("passes", passes), ("own_goals", own)):
        if gate.reject(
            name,
            frame.join(participation.select(*PLAYER_KEY), PLAYER_KEY, "left_anti"),
            "missing_participation",
        ):
            raise ValueError("Performance event actor has no valid participation interval")
    context = gate.cache(team_context(silver["matches"], silver["teams"]))
    pm = gate.cache(
        player_match_stats(participation, context, silver["players"], shots, passes, own)
    )
    pm.count()
    tm = gate.cache(team_match_stats(context, shots, passes, own, silver, gate))
    tm.count()
    pt = player_tournament_stats(pm, segments)
    tt = team_tournament_stats(tm)
    return {
        name: gate.cache(project(name, frame))
        for name, frame in zip(CONTRACTS, [pm, tm, pt, tt], strict=True)
    }


def execute_queries(spark: SparkSession, tables: dict[str, DataFrame], settings: dict) -> dict:
    for name, frame in tables.items():
        frame.createOrReplaceTempView(name)
    params = {
        "min_minutes": float(settings.get("min_minutes", 180)),
        "min_passes": int(settings.get("min_passes", 100)),
        "player_id": settings.get("player_id"),
    }
    if params["min_minutes"] < 0 or params["min_passes"] < 0:
        raise ValueError("Gold analytical thresholds cannot be negative")
    results = {}
    for path in sorted((Path(__file__).resolve().parents[3] / "queries/gold").glob("*.sql")):
        frame = spark.sql(path.read_text(encoding="utf-8"), args=params)
        results[path.stem] = {
            "rows": frame.count(),
            "preview": [r.asDict() for r in frame.limit(10).collect()],
        }
    if len(results) != 10:
        raise ValueError("Expected ten executable Gold SQL examples")
    return {"parameters": params, "results": results}


def run_gold(
    spark: SparkSession,
    config: dict,
    gate: QualityGate,
    match_limit: int | None,
    report: dict,
    logger,
) -> None:
    started = time.perf_counter()
    root = Path(config["storage"]["silver_path"])
    target = Path(config["storage"].get("gold_path", root.parent / "gold"))
    for key in ("silver_path", "bronze_path", "metadata_path", "quarantine_path"):
        other, output = Path(config["storage"][key]).resolve(), target.resolve()
        if output == other or output in other.parents or other in output.parents:
            raise ValueError(f"Gold output overlaps protected storage: {key}")
    metadata_path = root / "_publication.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if (
        metadata.get("quality_status") != "PASS"
        or metadata.get("source_revision") != config["source"]["revision"]
    ):
        raise ValueError(
            "Gold requires a validated Silver publication at the configured source revision"
        )
    if metadata.get("match_limit") != match_limit:
        raise ValueError("Silver publication match-limit scope does not match Gold request")
    requested = {(c["competition_id"], c["season_id"]) for c in config["competitions"]}
    available = {(c["competition_id"], c["season_id"]) for c in metadata["competitions"]}
    if not requested <= available:
        raise ValueError("Requested competition-season is not in published Silver")
    silver = {name: spark.read.parquet((root / name).as_posix()) for name in SILVER_CONTRACTS}
    condition = reduce(
        lambda a, b: a | b,
        [(F.col("competition_id") == c) & (F.col("season_id") == s) for c, s in requested],
    )
    silver["matches"] = silver["matches"].filter(condition)
    silver["competitions"] = silver["competitions"].filter(condition)
    ids = silver["matches"].select("match_id")
    for name in ("events", "passes", "shots", "lineups", "player_positions"):
        silver[name] = silver[name].join(ids, "match_id", "left_semi")
    for name, frame in silver.items():
        keys = SILVER_CONTRACTS[name][1]
        if gate.reject(
            name, frame.groupBy(*keys).count().filter("count>1"), "silver_duplicate_key"
        ):
            raise ValueError("Silver keys are not unique")
    silver = gate.validate(silver)
    if gate.report["status"] != "PASS":
        raise ValueError("Silver validation failed")
    gate.report["silver_validation"] = copy.deepcopy(gate.report)
    gate.report["tables"] = {}
    gate.report["status"] = "RUNNING"
    tables = build_gold(silver, gate)
    for name, frame in tables.items():
        logger.info("stage=gold table=%s records=%s", name, frame.count())
    validate_gold(tables, silver, gate)
    with Publication(target, gate.run_id) as publication:
        publication.write(tables)
        staged = publication.read(spark, CONTRACTS)
        verify_roundtrip(tables, staged, {name: frame.columns for name, frame in tables.items()})
        # Exact roundtrip equality transfers all quality checks to staged records.
        query_results = execute_queries(spark, staged, config.get("gold", {}))
        write_json(Path("reports/gold") / f"{gate.run_id}-queries.json", query_results)
        publication.publish(
            {
                "run_id": gate.run_id,
                "silver_run_id": metadata["run_id"],
                "source_revision": metadata["source_revision"],
                "competitions": config["competitions"],
                "match_limit": match_limit,
                "quality_status": "PASS",
                "published_at": utc_now(),
                "counts": {
                    name: info["output_records"] for name, info in gate.report["tables"].items()
                },
            }
        )
    report.update(
        gold_duration_seconds=time.perf_counter() - started,
        silver_run_id=metadata["run_id"],
        match_count=silver["matches"].count(),
        parquet_roundtrip="PASS",
        sql_queries=len(query_results["results"]),
    )
    gate.report["gold_duration_seconds"] = report["gold_duration_seconds"]
