"""Spark validators; only bounded aggregate rows are brought to the driver."""

import time
from functools import reduce
from pathlib import Path
from typing import Any

from pyspark import StorageLevel
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from pitchiq.quality.rules import RELATIONSHIPS, domain_rules
from pitchiq.schemas import CONTRACTS, columns


class QualityGate:
    def __init__(self, run_id: str, quarantine: Path) -> None:
        self.run_id = run_id
        self.quarantine = quarantine / run_id
        self.report: dict[str, Any] = {
            "run_id": run_id,
            "status": "RUNNING",
            "tables": {},
            "failed_rules": [],
            "referential_integrity": [],
            "warning_count": 0,
            "invalid_records": 0,
        }
        self.cached: list[DataFrame] = []
        self.invalid_signatures: dict[str, list[DataFrame]] = {}

    def cache(self, frame: DataFrame) -> DataFrame:
        frame.persist(StorageLevel.DISK_ONLY)
        self.cached.append(frame)
        return frame

    def close(self) -> None:
        for frame in self.cached:
            frame.unpersist()

    def reject(
        self,
        table: str,
        frame: DataFrame,
        rule: str,
        severity: str = "CRITICAL",
        count: int | None = None,
    ) -> int:
        count = frame.count() if count is None else count
        if count:
            self.report["failed_rules"].append(
                {"table": table, "rule": rule, "severity": severity, "records": count}
            )
            if severity == "WARNING":
                self.report["warning_count"] += count
            else:
                self.invalid_signatures.setdefault(table, []).append(
                    frame.select(
                        F.sha2(F.to_json(F.struct(*sorted(frame.columns))), 256).alias(
                            "record_signature"
                        )
                    )
                )
            original = (
                F.col("original_record")
                if "original_record" in frame.columns
                else F.to_json(F.struct("*"))
            )
            source = (
                F.col("source_file")
                if "source_file" in frame.columns
                else F.lit(None).cast("string")
            )
            frame.select(
                original.alias("original_record"),
                source.alias("source_file"),
                F.lit(table).alias("table"),
                F.lit(rule).alias("validation_rule"),
                F.lit(rule).alias("failure_reason"),
                F.lit(severity).alias("severity"),
                F.lit(self.run_id).alias("run_id"),
                F.current_timestamp().alias("detected_at"),
            ).coalesce(1).write.mode("overwrite").parquet(
                (self.quarantine / table / rule).as_posix()
            )
        return count

    def prepare(self, table: str, frame: DataFrame) -> DataFrame:
        expected, keys = CONTRACTS[table]
        actual = dict(frame.dtypes)
        for spec in expected.split():
            name, dtype = spec.split(":")
            if actual.get(name) != dtype:
                self.reject(table, frame, f"schema_{name}")
                raise ValueError(f"{table}.{name}: expected {dtype}, got {actual.get(name)}")
        business = columns(table)
        frame = self.cache(frame.select(*business, "source_file", "original_record"))
        count = frame.count()
        # Collapse logical exact duplicates, retaining a stable source representative.
        distinct = self.cache(
            frame.groupBy(*business)
            .agg(F.min(F.struct("source_file", "original_record")).alias("_lineage"))
            .select(*business, "_lineage.*")
        )
        unique_count = distinct.count()
        conflicts = distinct.groupBy(*keys).count().filter("count > 1").select(*keys)
        conflicting = distinct.join(conflicts, keys, "inner")
        conflict_count = conflicting.count()
        dimension = table in ("teams", "players")
        self.reject(
            table,
            conflicting,
            "conflicting_primary_key",
            "WARNING" if dimension else "CRITICAL",
            conflict_count,
        )
        if dimension:
            order = [F.col(c).asc_nulls_last() for c in business if c not in keys]
            distinct = self.cache(
                distinct.withColumn(
                    "_rank",
                    F.row_number().over(
                        Window.partitionBy(*keys).orderBy(*order, "source_file", "original_record")
                    ),
                )
                .filter("_rank = 1")
                .drop("_rank")
            )
        null_key = reduce(lambda a, b: a | b, [F.col(k).isNull() for k in keys])
        rules = {"null_primary_key": null_key, **domain_rules(table)}
        conditions = [F.coalesce(condition, F.lit(False)) for condition in rules.values()]
        invalid = reduce(lambda a, b: a | b, conditions)
        aggregates = [
            F.sum(F.when(condition, 1).otherwise(0)).alias(rule)
            for rule, condition in zip(rules, conditions, strict=True)
        ]
        metrics = (
            distinct.agg(*aggregates, F.sum(F.when(invalid, 1).otherwise(0)).alias("_invalid"))
            .first()
            .asDict()
        )
        for rule, condition in zip(rules, conditions, strict=True):
            self.reject(table, distinct.filter(condition), rule, count=metrics[rule] or 0)
        self.report["invalid_records"] += metrics["_invalid"] or 0
        nulls = (
            distinct.agg(*[F.sum(F.col(c).isNull().cast("long")).alias(c) for c in business])
            .first()
            .asDict()
        )
        self.report["tables"][table] = {
            "input_records": count,
            "output_records": distinct.count(),
            "exact_duplicate_records": count - unique_count,
            "conflicting_duplicate_records": conflict_count,
            "invalid_records": metrics["_invalid"] or 0,
            "null_values": {k: v or 0 for k, v in nulls.items()},
            "schema": actual,
        }
        # Critical violations block the whole scope; no partial valid subset is published.
        return distinct

    def validate(
        self, tables: dict[str, DataFrame], prepared: bool = False
    ) -> dict[str, DataFrame]:
        started = time.perf_counter()
        clean = (
            tables
            if prepared
            else {name: self.prepare(name, frame) for name, frame in tables.items()}
        )
        for child, child_keys, parent, parent_keys in RELATIONSHIPS:
            non_null = reduce(lambda a, b: a & b, [F.col(k).isNotNull() for k in child_keys])
            parents = (
                clean[parent]
                .select(*[F.col(p).alias(c) for c, p in zip(child_keys, parent_keys, strict=True)])
                .dropDuplicates()
            )
            invalid = clean[child].filter(non_null).join(parents, child_keys, "left_anti")
            rule = f"fk_{'_'.join(child_keys)}_{parent}"
            count = self.reject(child, invalid, rule)
            self.report["referential_integrity"].append(
                {
                    "table": child,
                    "rule": rule,
                    "invalid_records": count,
                    "status": "FAIL" if count else "PASS",
                }
            )
        for table, event_type in (("passes", "Pass"), ("shots", "Shot")):
            parent = clean["events"].filter(F.col("event_type") == event_type)
            missing = parent.join(clean[table].select("event_id"), "event_id", "left_anti")
            extra = clean[table].join(parent.select("event_id"), "event_id", "left_anti")
            self.reject(table, missing, "missing_subtype")
            self.reject(table, extra, "wrong_subtype")
        self.report["invalid_records"] = 0
        for table, frames in self.invalid_signatures.items():
            invalid_count = reduce(lambda a, b: a.unionByName(b), frames).distinct().count()
            self.report["tables"][table]["invalid_records"] = invalid_count
            self.report["invalid_records"] += invalid_count
        self.report["validation_duration_seconds"] = time.perf_counter() - started
        self.report["status"] = (
            "FAIL"
            if any(r["severity"] == "CRITICAL" for r in self.report["failed_rules"])
            else "PASS"
        )
        self.report["total_input_records"] = sum(
            t["input_records"] for t in self.report["tables"].values()
        )
        self.report["total_output_records"] = sum(
            t["output_records"] for t in self.report["tables"].values()
        )
        return clean
