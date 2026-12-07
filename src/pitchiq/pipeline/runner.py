"""Single entry point: ingest, transform, validate, run, status."""

import argparse
import copy
import json
import os
import platform
import time
from pathlib import Path
from uuid import uuid4

from pitchiq.ingestion.downloader import ingest, preflight
from pitchiq.processing.tables import SourceSchemaError, transform
from pitchiq.quality.validators import QualityGate
from pitchiq.schemas import CONTRACTS
from pitchiq.storage.parquet_writer import Publication, verify_roundtrip
from pitchiq.utils.config import load_config
from pitchiq.utils.logger import configure_logging, utc_now, write_json
from pitchiq.utils.spark_session import create_spark, validate_runtime


def scoped_config(config: dict, limit: int | None) -> dict:
    config = copy.deepcopy(config)
    config["storage"].setdefault(
        "gold_path", str(Path(config["storage"]["silver_path"]).parent / "gold")
    )
    if limit:
        scope = "_".join(f"{c['competition_id']}-{c['season_id']}" for c in config["competitions"])
        for key in ("silver_path", "quarantine_path", "gold_path"):
            path = Path(config["storage"][key])
            config["storage"][key] = str(
                path.parent / "smoke" / f"{scope}-first-{limit}" / path.name
            )
    return config


def size_bytes(root: Path) -> int:
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) if root.exists() else 0


def execute(args: argparse.Namespace) -> int:
    started = time.perf_counter()
    run_id = uuid4().hex
    report = {
        "run_id": run_id,
        "command": args.command,
        "started_at": utc_now(),
        "status": "RUNNING",
    }
    quality = {"run_id": run_id, "status": "NOT_RUN", "reason": "No transformation executed"}
    spark = gate = None
    logger = configure_logging("logs", run_id)
    try:
        config = load_config(args.config)
        if (args.competition_id is None) != (args.season_id is None):
            raise ValueError("--competition-id and --season-id must be supplied together")
        if args.match_limit is not None and args.match_limit <= 0:
            raise ValueError("--match-limit must be positive")
        if args.competition_id is not None:
            if args.competition_id <= 0 or args.season_id <= 0:
                raise ValueError("Competition and season IDs must be positive")
            config["competitions"] = [
                {"competition_id": args.competition_id, "season_id": args.season_id}
            ]
        config = scoped_config(config, args.match_limit)
        logger = configure_logging(
            config["logging"]["directory"], run_id, config["logging"]["level"]
        )
        report.update(config=config, runtime=validate_runtime())
        logger.info("command=%s run_id=%s scope=%s", args.command, run_id, config["competitions"])
        if args.dry_run:
            report["status"] = "DRY_RUN"
            print(json.dumps(config, indent=2))
            return 0
        if args.command == "status":
            path = Path(config["storage"]["silver_path"]) / "_publication.json"
            report["publication"] = json.loads(path.read_text()) if path.exists() else None
            print(json.dumps(report["publication"], indent=2))
            report["status"] = "SUCCESS"
            return 0
        if args.command == "warehouse":
            from dotenv import load_dotenv

            from pitchiq.warehouse.loader import run_warehouse

            load_dotenv()
            jar = Path(os.environ.get("JDBC_JAR", ".runtime/jdbc/postgresql-42.7.8.jar"))
            if not jar.is_file():
                raise ValueError("JDBC driver missing; run python scripts/setup_jdbc.py")
            config["spark"]["jars"] = jar.resolve().as_uri()
            spark = create_spark(config)
            run_warehouse(spark, config, args.match_limit, report, logger)
            quality.update(status="PASS", reason="Warehouse source/JDBC reconciliation passed")
            report["status"] = "SUCCESS"
            return 0
        if args.command == "gold":
            from pitchiq.analytics.gold_pipeline import run_gold
            from pitchiq.analytics.quality import GoldQualityGate

            spark = create_spark(config)
            gate = GoldQualityGate(spark, run_id, Path(config["storage"]["quarantine_path"]))
            quality = gate.report
            run_gold(spark, config, gate, args.match_limit, report, logger)
            report["status"] = "SUCCESS"
            return 0
        if args.command in ("ingest", "run"):
            tick = time.perf_counter()
            ingest(config, logger, args.match_limit, args.force_refresh)
            report["ingestion_duration_seconds"] = time.perf_counter() - tick
        scope = preflight(config, args.match_limit)
        report["match_count"] = len(scope)
        if args.command == "ingest":
            quality = {
                "run_id": run_id,
                "status": "BRONZE_VERIFIED",
                "match_count": len(scope),
                "reason": "Bronze scope and checksums verified; Silver not evaluated",
            }
            report["status"] = "SUCCESS"
            return 0
        spark = create_spark(config)
        gate = QualityGate(run_id, Path(config["storage"]["quarantine_path"]))
        quality = gate.report
        tick = time.perf_counter()
        if args.command == "validate":
            tables = {
                name: spark.read.parquet((Path(config["storage"]["silver_path"]) / name).as_posix())
                for name in CONTRACTS
            }
        else:
            tables = transform(spark, config, scope)
        # Materialize transformation separately from quality for honest timing.
        for name in tables:
            tables[name] = gate.cache(tables[name])
            logger.info("stage=transform table=%s records=%d", name, tables[name].count())
            if args.command == "validate":
                keys = CONTRACTS[name][1]
                duplicates = tables[name].groupBy(*keys).count().filter("count > 1").select(*keys)
                gate.reject(name, tables[name].join(duplicates, keys), "published_duplicate_key")
        report["transformation_duration_seconds"] = time.perf_counter() - tick
        clean = gate.validate(tables)
        logger.info(
            "stage=quality status=%s duration=%.3f",
            quality["status"],
            quality["validation_duration_seconds"],
        )
        if quality["status"] != "PASS":
            raise ValueError("Critical data quality failure; publication blocked")
        if args.command != "validate":
            with Publication(Path(config["storage"]["silver_path"]), run_id) as publication:
                publication.write(clean, config["storage"]["compression"])
                reloaded = publication.read(spark)
                verify_roundtrip(clean, reloaded)
                # Roundtrip equality proves checked records and types survived storage.
                report["parquet_roundtrip"] = "PASS"
                publication.publish(
                    {
                        "run_id": run_id,
                        "source_revision": config["source"]["revision"],
                        "competitions": config["competitions"],
                        "match_limit": args.match_limit,
                        "counts": {n: t["output_records"] for n, t in quality["tables"].items()},
                        "quality_status": quality["status"],
                        "published_at": utc_now(),
                    }
                )
        report["status"] = "SUCCESS"
        bronze = Path(config["storage"]["bronze_path"]) / "statsbomb"
        raw_paths = (
            [bronze / "competitions.json"]
            + [
                bronze / f"matches/{c['competition_id']}/{c['season_id']}.json"
                for c in config["competitions"]
            ]
            + [
                bronze / f"{kind}/{r['match_id']}.json"
                for r in scope
                for kind in ("events", "lineups")
            ]
        )
        benchmark = {
            "run_id": run_id,
            "scope": config["competitions"],
            "match_count": len(scope),
            "match_limit": args.match_limit,
            "input_events": quality["tables"]["events"]["input_records"],
            "output_records": quality["total_output_records"],
            "raw_bytes": sum(p.stat().st_size for p in raw_paths),
            "parquet_bytes": size_bytes(Path(config["storage"]["silver_path"])),
            "transformation_seconds": report["transformation_duration_seconds"],
            "validation_seconds": quality["validation_duration_seconds"],
            "total_seconds": time.perf_counter() - started,
            "events_per_transform_second": quality["tables"]["events"]["input_records"]
            / max(report["transformation_duration_seconds"], 1e-9),
            "hardware": {
                "platform": platform.platform(),
                "cpu_count": os.cpu_count(),
                "processor": platform.processor(),
            },
            "spark": config["spark"],
            "spark_version": spark.version,
            "cache_state": "fresh Spark session; filesystem cache uncontrolled",
        }
        write_json(Path("reports/benchmark") / f"{run_id}.json", benchmark)
        return 0
    except Exception as error:
        if isinstance(error, SourceSchemaError) and gate:
            quality["invalid_records"] = gate.reject("source", error.invalid, "source_schema")
        report.update(status="FAILED", error=str(error))
        if quality["status"] in ("NOT_RUN", "RUNNING"):
            quality.update(status="ERROR", reason=str(error))
        logger.exception("Pipeline failed; publication not attempted for invalid data")
        return 1
    finally:
        # A dead JVM must never prevent failure reports from being written.
        for cleanup in (gate.close if gate else None, spark.stop if spark else None):
            if cleanup:
                try:
                    cleanup()
                except Exception as cleanup_error:
                    logger.error("Runtime cleanup failed: %s", cleanup_error)
                    report.setdefault("cleanup_errors", []).append(str(cleanup_error))
        report.update(finished_at=utc_now(), duration_seconds=time.perf_counter() - started)
        write_json(Path("reports/pipeline") / f"{run_id}.json", report)
        write_json(Path("reports/data_quality") / f"{run_id}.json", quality)
        logger.info(
            "status=%s duration=%.3f run_id=%s",
            report["status"],
            report["duration_seconds"],
            run_id,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["ingest", "transform", "validate", "run", "status", "gold", "warehouse"]
    )
    parser.add_argument("--config", default="config/pipeline.yaml")
    parser.add_argument("--competition-id", type=int)
    parser.add_argument("--season-id", type=int)
    parser.add_argument("--match-limit", type=int)
    parser.add_argument("--force-refresh", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return execute(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
