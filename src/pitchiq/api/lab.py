"""Read-only, allowlisted report projection tied to published run identifiers."""

import json
import os
import re
from pathlib import Path

import sqlalchemy as sa

from pitchiq.api.repositories import metadata, predicates
from pitchiq.media.models import MEDIA
from pitchiq.warehouse.mappings import TABLES


def report(folder, run_id):
    if not re.fullmatch(r"[a-f0-9]{32}", run_id or ""):
        return {}
    path = Path(os.getenv("MATCHFORGE_REPORTS_DIR", "reports")) / folder / f"{run_id}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def data_lab(engine, filters):
    publications = [
        p
        for p in metadata(engine)["data"]["publications"]
        if (filters.competition_id is None or p["competition_id"] == filters.competition_id)
        and (filters.season_id is None or p["season_id"] == filters.season_id)
    ]
    runs = []
    for publication in publications:
        gold = report("pipeline", publication["gold_run_id"])
        silver = report("pipeline", gold.get("silver_run_id"))
        for source in (silver, gold):
            if source.get("status") == "SUCCESS":
                runs.append(
                    {
                        k: source.get(k)
                        for k in (
                            "run_id",
                            "command",
                            "started_at",
                            "finished_at",
                            "duration_seconds",
                            "status",
                            "match_count",
                        )
                    }
                )
    benchmarks = []
    qualities = []
    for pub in publications:
        gold = report("pipeline", pub["gold_run_id"])
        bench = report("benchmark", gold.get("silver_run_id"))
        if bench:
            benchmarks.append(
                {
                    **{
                        k: bench.get(k)
                        for k in (
                            "run_id",
                            "match_count",
                            "input_events",
                            "output_records",
                            "total_seconds",
                            "transformation_seconds",
                            "validation_seconds",
                            "spark_version",
                            "cache_state",
                        )
                    },
                    "hardware": {
                        k: bench.get("hardware", {}).get(k)
                        for k in ("platform", "cpu_count", "processor")
                    },
                    "spark": {
                        k: bench.get("spark", {}).get(k)
                        for k in ("master", "driver_memory", "shuffle_partitions")
                    },
                }
            )
        quality = report("data_quality", pub["gold_run_id"])
        if quality:
            qualities.append(
                {
                    "run_id": pub["gold_run_id"],
                    "status": quality.get("status"),
                    "warning_count": quality.get("warning_count"),
                    "checks": [
                        {
                            k: check.get(k)
                            for k in ("table", "rule", "status", "records", "severity")
                        }
                        for check in quality.get("checks", [])
                    ],
                    "tables": {
                        name: {
                            "output_records": value.get("output_records"),
                            "duplicate_keys": value.get("duplicate_keys"),
                        }
                        for name, value in quality.get("tables", {}).items()
                        if name
                        in (
                            "player_match_stats",
                            "team_match_stats",
                            "player_tournament_stats",
                            "team_tournament_stats",
                        )
                    },
                }
            )
    with engine.connect() as conn:
        catalogue = [
            {
                "name": name,
                "records": conn.scalar(
                    sa.select(sa.func.count())
                    .select_from(table)
                    .where(
                        *(
                            []
                            if name in ("dim_players", "dim_teams")
                            else predicates(table, filters)
                        )
                    )
                ),
            }
            for name, table in TABLES.items()
        ]
        media = {
            kind: conn.scalar(
                sa.select(sa.func.count())
                .select_from(table)
                .where(table.c.is_primary, table.c.verification_status == "verified")
            )
            for kind, table in MEDIA.items()
        }
    return {
        "data": {
            "publications": publications,
            "catalogue": catalogue,
            "runs": runs,
            "benchmarks": benchmarks,
            "quality": qualities,
            "media_coverage": media,
        }
    }


def options(engine, filters):
    with engine.connect() as conn:
        values = {}
        for key, name, column in (
            ("positions", "fact_player_tournament_stats", "primary_position"),
            ("stages", "dim_matches", "competition_stage"),
        ):
            table = TABLES[name]
            values[key] = list(
                conn.scalars(
                    sa.select(table.c[column])
                    .where(*predicates(table, filters), table.c[column].is_not(None))
                    .distinct()
                    .order_by(table.c[column])
                )
            )
    return {"data": values}
