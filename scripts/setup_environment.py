"""Validate the installed runtime and exercise a real Spark Parquet round trip."""

import tempfile
from pathlib import Path

from pitchiq.utils.config import load_config
from pitchiq.utils.spark_session import create_spark, validate_runtime


def main() -> None:
    print(validate_runtime())
    spark = create_spark(load_config())
    try:
        with tempfile.TemporaryDirectory() as directory:
            path = (Path(directory) / "probe").as_posix()
            spark.range(5).write.parquet(path)
            assert spark.read.parquet(path).count() == 5
            print({"spark": spark.version, "parquet_round_trip": "PASS"})
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
