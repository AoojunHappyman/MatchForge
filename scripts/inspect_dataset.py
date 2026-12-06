"""Inspect actual Parquet, compare generations and repeat equivalent Spark queries."""

import argparse
import json
import shutil
import time
from pathlib import Path
from uuid import uuid4

from pyspark.sql import functions as F

from pitchiq.ingestion.downloader import preflight
from pitchiq.processing.tables import read_source
from pitchiq.schemas import CONTRACTS, EVENTS, LINEUPS, columns
from pitchiq.utils.config import load_config
from pitchiq.utils.logger import write_json
from pitchiq.utils.spark_session import create_spark


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/pipeline.yaml")
    parser.add_argument("--save-baseline", action="store_true")
    parser.add_argument("--compare-baseline", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    root = Path(config["storage"]["silver_path"])
    baseline = Path("reports/idempotency/baseline")
    if args.save_baseline:
        if baseline.exists():
            raise ValueError("Baseline already exists; choose explicitly whether to retain it")
        shutil.copytree(root, baseline)
    spark = create_spark(config)
    output = {"tables": {}, "queries": [], "spark_version": spark.version}
    try:
        for table in CONTRACTS:
            frame = spark.read.parquet((root / table).as_posix()).cache()
            business = frame.select(*columns(table))
            keys = CONTRACTS[table][1]
            null_condition = F.lit(False)
            for key in keys:
                null_condition = null_condition | F.col(key).isNull()
            info = {
                "count": frame.count(),
                "schema": dict(frame.dtypes),
                "null_primary_keys": frame.filter(null_condition).count(),
                "duplicate_keys": frame.groupBy(*keys).count().filter("count > 1").count(),
                "files": len(list((root / table).rglob("*.parquet"))),
            }
            files = list((root / table).rglob("*.parquet"))
            codecs = set()
            physical_rows = 0
            for file in files:
                jpath = spark._jvm.org.apache.hadoop.fs.Path(file.resolve().as_posix())
                footer = spark._jvm.org.apache.parquet.hadoop.ParquetFileReader.readFooter(
                    spark._jsc.hadoopConfiguration(), jpath
                )
                for block in footer.getBlocks():
                    physical_rows += block.getRowCount()
                    for column in block.getColumns():
                        codecs.add(str(column.getCodec()))
            info.update(compression=sorted(codecs), physical_rows=physical_rows)
            assert physical_rows == info["count"] and codecs == {"SNAPPY"}
            assert info["null_primary_keys"] == info["duplicate_keys"] == 0
            if args.compare_baseline:
                old = spark.read.parquet((baseline / table).as_posix()).select(*columns(table))
                differences = business.exceptAll(old).count() + old.exceptAll(business).count()
                info["baseline_differences"] = differences
                assert differences == 0, f"Idempotency failure: {table}"
            output["tables"][table] = info
            frame.unpersist()
        scope = preflight(config)
        bronze = Path(config["storage"]["bronze_path"]) / "statsbomb"
        rosters = read_source(
            spark, [bronze / f"lineups/{m['match_id']}.json" for m in scope], LINEUPS
        ).select(F.explode("lineup").alias("player"))
        variants = (
            rosters.select("player.*")
            .groupBy("player_id")
            .agg(
                F.collect_set(
                    F.to_json(
                        F.struct(
                            "player_name",
                            "player_nickname",
                            F.col("country.name").alias("country_name"),
                        )
                    )
                ).alias("variants")
            )
            .filter(F.size("variants") > 1)
        )
        output["player_attribute_variants"] = [
            row.asDict() for row in variants.limit(100).collect()
        ]
        # Same uncached count-by-event-type query, different physical representations.
        expected = None
        for iteration in range(3):
            for storage in ("json", "parquet"):
                tick = time.perf_counter()
                if storage == "json":
                    events = read_source(
                        spark, [bronze / f"events/{m['match_id']}.json" for m in scope], EVENTS
                    )
                    query = events.select(F.col("type.name").alias("event_type"))
                else:
                    query = spark.read.parquet((root / "events").as_posix()).select("event_type")
                # Bounded event-type categories only, not event records.
                result = {
                    row["event_type"]: row["count"]
                    for row in query.groupBy("event_type").count().collect()
                }
                duration = time.perf_counter() - tick
                expected = result if expected is None else expected
                assert result == expected
                output["queries"].append(
                    {
                        "iteration": iteration + 1,
                        "storage": storage,
                        "seconds": duration,
                        "input_events": sum(result.values()),
                        "state": "first query; OS cache uncontrolled"
                        if iteration == 0
                        else "warm filesystem/JVM",
                    }
                )
        output["event_type_counts"] = expected
        output["status"] = "PASS"
        path = Path("reports/benchmark") / f"inspection-{uuid4().hex}.json"
        write_json(path, output)
        print(
            json.dumps(
                {
                    "report": str(path),
                    "status": output["status"],
                    "counts": {n: t["count"] for n, t in output["tables"].items()},
                    "queries": output["queries"],
                },
                indent=2,
            )
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
