"""Full-scope publication, rollback and recovery under a single-writer lock."""

import os
import shutil
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession

from pitchiq.schemas import CONTRACTS, columns
from pitchiq.utils.logger import write_json


class Publication:
    def __init__(self, target: Path, run_id: str) -> None:
        self.target = target.resolve()
        self.stage = self.target.with_name(f".{target.name}.stage-{run_id}")
        self.backup = self.target.with_name(f".{target.name}.backup")
        self.lock = self.target.with_name(f".{target.name}.lock")
        self.owns_lock = False

    def __enter__(self):
        self.target.parent.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as error:
            raise RuntimeError(
                f"Writer lock exists: {self.lock}. Check active process before recovery."
            ) from error
        with os.fdopen(descriptor, "w") as handle:
            handle.write(str(os.getpid()))
        self.owns_lock = True
        if self.backup.exists() and not self.target.exists():
            os.replace(self.backup, self.target)
        elif self.backup.exists():
            shutil.rmtree(self.backup)
        self.stage.mkdir()
        return self

    def write(self, tables: dict[str, DataFrame], compression: str = "snappy") -> None:
        for name, frame in tables.items():
            writer = (
                frame.coalesce(2 if name in ("events", "passes") else 1)
                .write.mode("errorifexists")
                .option("compression", compression)
            )
            if name == "events":
                writer = writer.partitionBy("competition_id", "season_id")
            writer.parquet((self.stage / name).as_posix())

    def read(self, spark: SparkSession, table_names=None) -> dict[str, DataFrame]:
        names = CONTRACTS if table_names is None else table_names
        return {name: spark.read.parquet((self.stage / name).as_posix()) for name in names}

    def publish(self, metadata: dict) -> None:
        write_json(self.stage / "_publication.json", metadata)
        if self.target.exists():
            os.replace(self.target, self.backup)
        try:
            os.replace(self.stage, self.target)
        except Exception:
            if self.backup.exists():
                os.replace(self.backup, self.target)
            raise
        if self.backup.exists():
            shutil.rmtree(self.backup)

    def __exit__(self, *args):
        if self.stage.exists():
            shutil.rmtree(self.stage)
        if self.owns_lock:
            self.lock.unlink(missing_ok=True)


def verify_roundtrip(
    original: dict[str, DataFrame],
    reloaded: dict[str, DataFrame],
    column_names: dict[str, list[str]] | None = None,
) -> None:
    for name, frame in original.items():
        selected = columns(name) if column_names is None else column_names[name]
        left, right = frame.select(*selected), reloaded[name].select(*selected)
        if dict(left.dtypes) != dict(right.dtypes):
            raise ValueError(f"Parquet schema changed: {name}")
        if left.exceptAll(right).limit(1).count() or right.exceptAll(left).limit(1).count():
            raise ValueError(f"Parquet round-trip changed records: {name}")
