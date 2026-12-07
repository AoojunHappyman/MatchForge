"""Inspect physical Gold Parquet and compare a repeated publication by natural key."""

import argparse
import json
import shutil
from functools import reduce
from pathlib import Path
from uuid import uuid4

from pyspark.sql import functions as F

from pitchiq.analytics.contracts import CONTRACTS
from pitchiq.analytics.quality import TOLERANCE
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
    root = Path(config["storage"].get("gold_path", "data/gold"))
    baseline = Path("reports/gold/baseline")
    if args.save_baseline:
        shutil.copytree(root, baseline)  # Existing evidence is never silently overwritten.
    spark = create_spark(config)
    report = {
        "tables": {},
        "tolerance": TOLERANCE,
        "publication": json.loads((root / "_publication.json").read_text()),
    }
    try:
        for name, (_, keys) in CONTRACTS.items():
            frame = spark.read.parquet((root / name).as_posix())
            info = {
                "rows": frame.count(),
                "schema": frame.schema.jsonValue(),
                "null_keys": frame.filter(
                    reduce(lambda a, b: a | b, [F.col(k).isNull() for k in keys])
                ).count(),
                "duplicate_keys": frame.groupBy(*keys).count().filter("count>1").count(),
            }
            assert info["null_keys"] == info["duplicate_keys"] == 0
            physical_rows, codecs = 0, set()
            files = list((root / name).glob("*.parquet"))
            for file in files:
                footer = spark._jvm.org.apache.parquet.hadoop.ParquetFileReader.readFooter(
                    spark._jsc.hadoopConfiguration(),
                    spark._jvm.org.apache.hadoop.fs.Path(file.resolve().as_posix()),
                )
                for block in footer.getBlocks():
                    physical_rows += block.getRowCount()
                    for col in block.getColumns():
                        codecs.add(str(col.getCodec()))
            info.update(
                parquet_files=len(files),
                bytes=sum(f.stat().st_size for f in files),
                compression=sorted(codecs),
                physical_rows=physical_rows,
            )
            assert physical_rows == info["rows"] and codecs == {"SNAPPY"}
            if args.compare_baseline:
                previous = spark.read.parquet((baseline / name).as_posix())
                assert dict(previous.dtypes) == dict(frame.dtypes)
                joined = frame.alias("a").join(previous.alias("b"), keys, "full")
                bad = F.lit(False)
                for column, dtype in frame.dtypes:
                    left, right = F.col(f"a.{column}"), F.col(f"b.{column}")
                    if dtype == "double":
                        bad = (
                            bad
                            | (left.isNull() != right.isNull())
                            | F.coalesce(F.abs(left - right) > TOLERANCE, F.lit(False))
                        )
                    else:
                        bad = bad | ~left.eqNullSafe(right)
                info["baseline_different_rows"] = joined.filter(bad).count()
                assert info["baseline_different_rows"] == 0
            report["tables"][name] = info
            frame.createOrReplaceTempView(name)
        report["totals"] = (
            spark.sql("""SELECT sum(goals_for) goals, sum(own_goals) own_goals,
            sum(shots) shots, sum(shots_on_target) shots_on_target, sum(xg) xg,
            sum(passes_attempted) passes_attempted FROM team_match_stats""")
            .first()
            .asDict()
        )
        report["player_totals"] = (
            spark.sql("""SELECT sum(goals) shot_goals, sum(assists) assists,
            sum(xa) xa, sum(chances_created) chances_created, sum(key_passes) key_passes,
            sum(minutes_played) minutes_played FROM player_match_stats""")
            .first()
            .asDict()
        )
        report["final"] = [
            r.asDict()
            for r in spark.sql("""SELECT team_name, goals_for,
            goals_against, regulation_result, match_result, shootout_result
            FROM team_match_stats WHERE match_id=3869685 ORDER BY team_id""").collect()
        ]
        report["status"] = "PASS"
        path = Path("reports/gold") / f"inspection-{uuid4().hex}.json"
        write_json(path, report)
        print(
            json.dumps(
                {
                    "report": str(path),
                    "status": "PASS",
                    "totals": report["totals"],
                    "player_totals": report["player_totals"],
                    "final": report["final"],
                },
                indent=2,
            )
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
