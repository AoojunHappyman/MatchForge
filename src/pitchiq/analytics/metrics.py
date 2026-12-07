"""Native Spark metric primitives with explicit null and shootout semantics."""

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from pitchiq.quality.validators import QualityGate

COUNTS = [
    "goals",
    "assists",
    "own_goals",
    "shots",
    "shots_on_target",
    "passes_attempted",
    "passes_completed",
    "key_passes",
    "chances_created",
]
ADDITIVE = [*COUNTS, "xg", "xa"]
PER90 = ["goals", "assists", "xg", "xa", "shots", "chances_created"]


def ratio(numerator: str, denominator: str, scale: float = 1.0) -> Column:
    return F.when(
        F.col(denominator) > 0, F.col(numerator).cast("double") * scale / F.col(denominator)
    )


def strict_sum(name: str) -> Column:
    """A missing component makes the aggregate unknown, not an artificial partial total."""
    return F.when(F.count(name) == F.count(F.lit(1)), F.sum(name)).cast("double").alias(name)


def ratios(frame: DataFrame, per90: bool = False) -> DataFrame:
    frame = frame.withColumn(
        "pass_completion_pct", ratio("passes_completed", "passes_attempted", 100.0)
    )
    if per90:
        for metric in PER90:
            frame = frame.withColumn(f"{metric}_per90", ratio(metric, "minutes_played", 90.0))
    return frame


def event_metrics(
    silver: dict[str, DataFrame], gate: QualityGate
) -> tuple[DataFrame, DataFrame, DataFrame]:
    events = silver["events"].select(
        "event_id", "match_id", "team_id", "player_id", "period", "event_index", "event_type"
    )
    context = events.select("event_id", "period", "event_index")
    shots_all = silver["shots"].join(context, "event_id")
    shots = gate.cache(
        shots_all.filter(F.col("period").between(1, 4)).select(
            "event_id",
            "match_id",
            "team_id",
            "player_id",
            "period",
            "event_index",
            "xg",
            "shot_outcome",
            "key_pass_id",
            (F.col("shot_outcome") == "Goal").cast("long").alias("goals"),
            F.col("shot_outcome")
            .isin("Goal", "Saved", "Saved to Post")
            .cast("long")
            .alias("shots_on_target"),
        )
    )
    passes = silver["passes"].join(context, "event_id").filter(F.col("period").between(1, 4))
    target = shots.select(
        F.col("event_id").alias("assisted_shot_id"),
        F.col("match_id").alias("shot_match"),
        F.col("team_id").alias("shot_team"),
        F.col("event_index").alias("shot_index"),
        F.col("xg").alias("linked_xg"),
    )
    linked = passes.join(target, "assisted_shot_id", "left")
    invalid = linked.filter(
        F.col("assisted_shot_id").isNotNull()
        & (
            F.col("shot_match").isNull()
            | (F.col("match_id") != F.col("shot_match"))
            | (F.col("team_id") != F.col("shot_team"))
            | (F.col("event_index") >= F.col("shot_index"))
        )
    )
    if gate.reject("passes", invalid, "invalid_xa_link"):
        raise ValueError(
            "xA links must reference a later non-shootout shot for the same match/team"
        )
    duplicate = (
        linked.filter(F.col("assisted_shot_id").isNotNull())
        .groupBy("assisted_shot_id")
        .count()
        .filter("count>1")
    )
    if gate.reject("passes", duplicate, "duplicate_xa_attribution"):
        raise ValueError("A shot has multiple xA attributions")
    unknown = (F.col("is_shot_assist") | F.col("is_goal_assist")) & F.col(
        "assisted_shot_id"
    ).isNull()
    gate.reject("passes", linked.filter(unknown), "assist_without_shot_link", "WARNING")
    passes = gate.cache(
        linked.select(
            "event_id",
            "match_id",
            "team_id",
            "player_id",
            "period",
            "assisted_shot_id",
            F.lit(1).cast("long").alias("passes_attempted"),
            F.col("is_completed").cast("long").alias("passes_completed"),
            F.col("is_goal_assist").cast("long").alias("assists"),
            (F.col("is_shot_assist") & ~F.col("is_goal_assist")).cast("long").alias("key_passes"),
            (F.col("is_shot_assist") | F.col("is_goal_assist"))
            .cast("long")
            .alias("chances_created"),
            F.when(F.col("assisted_shot_id").isNotNull(), F.col("linked_xg"))
            .when(unknown, F.lit(None).cast("double"))
            .otherwise(0.0)
            .alias("xa"),
        )
    )
    own = gate.cache(events.filter("event_type = 'Own Goal Against' AND period BETWEEN 1 AND 4"))
    return shots, passes, own


def aggregate_metrics(
    base: DataFrame, keys: list[str], shots: DataFrame, passes: DataFrame, own: DataFrame
) -> DataFrame:
    shot_stats = shots.groupBy(*keys).agg(
        F.count("event_id").alias("shots"),
        F.sum("goals").alias("goals"),
        F.sum("shots_on_target").alias("shots_on_target"),
        strict_sum("xg"),
    )
    pass_stats = passes.groupBy(*keys).agg(
        *[
            F.sum(c).cast("long").alias(c)
            for c in [
                "passes_attempted",
                "passes_completed",
                "assists",
                "key_passes",
                "chances_created",
            ]
        ],
        strict_sum("xa"),
    )
    own_stats = own.groupBy(*keys).agg(F.count("event_id").alias("own_goals"))
    result = (
        base.join(shot_stats, keys, "left")
        .join(pass_stats, keys, "left")
        .join(own_stats, keys, "left")
        .fillna({c: 0 for c in COUNTS})
    )
    return result.withColumn(
        "xg", F.when(F.col("shots") == 0, 0.0).otherwise(F.col("xg"))
    ).withColumn("xa", F.when(F.col("passes_attempted") == 0, 0.0).otherwise(F.col("xa")))
