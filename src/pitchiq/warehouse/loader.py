"""JDBC staging followed by atomic, scope-aware PostgreSQL publication."""

import json
import time
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from pitchiq.utils.logger import write_json
from pitchiq.warehouse.mappings import CONTRACTS, PUBLICATIONS, TABLES
from pitchiq.warehouse.settings import DatabaseSettings
from pitchiq.warehouse.validators import reconcile, scope_condition, validate_frame


def read_sources(spark, config, match_limit):
    if match_limit is not None:
        raise ValueError(
            "Warehouse requires complete competition-season publications; no match-limit"
        )
    roots = {layer: Path(config["storage"][f"{layer}_path"]) for layer in ("silver", "gold")}
    meta = {k: json.loads((v / "_publication.json").read_text()) for k, v in roots.items()}
    scopes = {(c["competition_id"], c["season_id"]) for c in config["competitions"]}
    for layer, item in meta.items():
        available = {(x["competition_id"], x["season_id"]) for x in item["competitions"]}
        if (
            item.get("quality_status") != "PASS"
            or item.get("match_limit") is not None
            or item.get("source_revision") != config["source"]["revision"]
            or not scopes <= available
        ):
            raise ValueError(f"Unvalidated or incompatible {layer} publication")
    if meta["gold"]["silver_run_id"] != meta["silver"]["run_id"]:
        raise ValueError("Gold and Silver lineage mismatch")
    frames = {}
    for name, spec in CONTRACTS.items():
        raw = spark.read.parquet((roots[spec["layer"]] / spec["source"]).as_posix())
        frame = raw.select(list(spec["columns"]))
        if "competition_id" in frame.columns:
            frame = frame.filter(scope_condition(scopes))
        frames[name] = frame
    # Dimensions include unused roster players, restricted to selected matches.
    lineups = spark.read.parquet((roots["silver"] / "lineups").as_posix()).join(
        frames["dim_matches"].select("match_id"), "match_id", "left_semi"
    )
    frames["dim_players"] = (
        frames["dim_players"]
        .join(lineups.select("player_id").distinct(), "player_id", "left_semi")
        .select(list(CONTRACTS["dim_players"]["columns"]))
    )
    teams = (
        frames["dim_matches"]
        .selectExpr("home_team_id AS team_id")
        .union(frames["dim_matches"].selectExpr("away_team_id AS team_id"))
        .distinct()
    )
    frames["dim_teams"] = (
        frames["dim_teams"]
        .join(teams, "team_id", "left_semi")
        .select(list(CONTRACTS["dim_teams"]["columns"]))
    )
    for name in frames:
        validate_frame(name, frames[name])
    # Validate all physical Gold row counts against its publication before scope filtering.
    for name, count in meta["gold"]["counts"].items():
        if spark.read.parquet((roots["gold"] / name).as_posix()).count() != count:
            raise ValueError("Gold publication row count mismatch")
    return frames, scopes, meta["gold"]


def stage_frames(spark, engine, settings, frames, stage):
    counts = {}
    with engine.begin() as conn:
        conn.execute(sa.text(f'CREATE SCHEMA "{stage}"'))
        for name in CONTRACTS:
            conn.execute(
                sa.text(f'CREATE TABLE "{stage}"."{name}" (LIKE public."{name}" INCLUDING ALL)')
            )
    for name, frame in frames.items():
        counts[name] = validate_frame(name, frame)
        frame.coalesce(1).write.jdbc(
            settings.jdbc(), f'"{stage}"."{name}"', mode="append", properties=settings.properties()
        )
        loaded = spark.read.jdbc(
            settings.jdbc(), f'"{stage}"."{name}"', properties=settings.properties()
        )
        if loaded.count() != counts[name]:
            raise ValueError(f"Staged row count mismatch: {name}")
        reconcile(frame, loaded, name)
    return counts


def publish(engine, stage, scopes, gold, run_id):
    """Only this transaction touches published tables. FK errors roll back deletions."""
    if not scopes:
        raise ValueError("Explicit nonempty publication scope required")
    with engine.begin() as conn:
        conn.execute(sa.text("SELECT pg_advisory_xact_lock(694203001)"))

        def scoped(table):
            return sa.or_(
                *[sa.and_(table.c.competition_id == c, table.c.season_id == s) for c, s in scopes]
            )

        for name, table in reversed(list(TABLES.items())):
            if name.startswith("fact_") or name == "dim_matches":
                conn.execute(table.delete().where(scoped(table)))
        for name, table in TABLES.items():
            staged = sa.Table(name, sa.MetaData(), schema=stage, autoload_with=conn)
            if "competition_id" in table.c:
                outside = conn.scalar(
                    sa.select(sa.func.count()).select_from(staged).where(~scoped(staged))
                )
                if outside:
                    raise ValueError("Staging contains rows outside explicit replacement scope")
            statement = insert(table).from_select(list(table.c.keys()), sa.select(staged))
            if name in ("dim_teams", "dim_players"):
                # Shared entities outside the scope are never silently changed.
                keys = CONTRACTS[name]["keys"]
                mismatch = sa.or_(
                    *[
                        table.c[c].is_distinct_from(staged.c[c])
                        for c in table.c.keys()
                        if c not in keys
                    ]
                )
                joined = table.join(staged, sa.and_(*[table.c[k] == staged.c[k] for k in keys]))
                if conn.scalar(sa.select(sa.func.count()).select_from(joined).where(mismatch)):
                    raise ValueError(f"Conflicting shared dimension: {name}")
                statement = statement.on_conflict_do_nothing(index_elements=keys)
            elif name == "dim_competitions":
                statement = statement.on_conflict_do_update(
                    index_elements=CONTRACTS[name]["keys"],
                    set_={
                        c: statement.excluded[c]
                        for c in table.c.keys()
                        if c not in CONTRACTS[name]["keys"]
                    },
                )
            conn.execute(statement)
        for c, s in scopes:
            statement = insert(PUBLICATIONS).values(
                competition_id=c,
                season_id=s,
                run_id=run_id,
                gold_run_id=gold["run_id"],
                source_revision=gold["source_revision"],
            )
            conn.execute(
                statement.on_conflict_do_update(
                    index_elements=["competition_id", "season_id"],
                    set_={
                        **{
                            k: statement.excluded[k]
                            for k in ("run_id", "gold_run_id", "source_revision")
                        },
                        "published_at": sa.func.now(),
                    },
                )
            )


def run_warehouse(spark, config, match_limit, report, logger):
    start = time.perf_counter()
    settings = DatabaseSettings.from_env()
    engine = settings.engine()
    stage = "stage_" + report["run_id"]
    details = {"run_id": report["run_id"], "status": "FAILED"}
    try:
        frames, scopes, gold = read_sources(spark, config, match_limit)
        counts = stage_frames(spark, engine, settings, frames, stage)
        publish(engine, stage, scopes, gold, report["run_id"])
        details.update(
            status="SUCCESS",
            counts=counts,
            gold_run_id=gold["run_id"],
            reconciliation="Exact source-to-JDBC equality, all fields",
            scopes=sorted(scopes),
        )
        logger.info("warehouse published counts=%s", counts)
        report["warehouse"] = details
    finally:
        try:
            with engine.begin() as conn:
                conn.execute(sa.text(f'DROP SCHEMA IF EXISTS "{stage}" CASCADE'))
        finally:
            engine.dispose()
            details["duration_seconds"] = time.perf_counter() - start
            write_json(Path("reports/warehouse") / f"{report['run_id']}.json", details)
