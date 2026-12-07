"""Validate physical source contracts and exact JDBC roundtrips."""

from functools import reduce

from pyspark.sql import functions as F

from pitchiq.warehouse.mappings import CONTRACTS


def scope_condition(scopes):
    return reduce(
        lambda a, b: a | b,
        [(F.col("competition_id") == c) & (F.col("season_id") == s) for c, s in scopes],
    )


def validate_frame(name, frame):
    spec = CONTRACTS[name]
    actual = {f.name: f.dataType.simpleString() for f in frame.schema}
    if actual != spec["columns"]:
        raise ValueError(f"Warehouse schema mismatch: {name}")
    if (
        frame.filter(reduce(lambda a, b: a | b, [F.col(k).isNull() for k in spec["keys"]]))
        .limit(1)
        .count()
    ):
        raise ValueError(f"Null primary key: {name}")
    if frame.groupBy(*spec["keys"]).count().filter("count > 1").limit(1).count():
        raise ValueError(f"Duplicate primary key: {name}")
    return frame.count()


def reconcile(source, target, name):
    cols = source.columns
    if source.select(cols).exceptAll(target.select(cols)).limit(1).count() or (
        target.select(cols).exceptAll(source.select(cols)).limit(1).count()
    ):
        raise ValueError(f"JDBC value reconciliation failed: {name}")
