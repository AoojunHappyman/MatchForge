"""Period-local clocks, departure caps and disjoint on-pitch position segments."""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

from pitchiq.quality.validators import QualityGate

PLAYER_KEY = ["match_id", "team_id", "player_id"]


def clock_seconds(column: str, event_clock: bool = False) -> Column:
    parts = F.split(F.col(column), ":")
    if event_clock:
        return (
            parts[0].cast("double") * 3600 + parts[1].cast("double") * 60 + parts[2].cast("double")
        )
    return parts[0].cast("double") * 60 + parts[1].cast("double")


def nominal_offset(period: Column) -> Column:
    return F.element_at(F.array(*[F.lit(v) for v in (0.0, 2700.0, 5400.0, 6300.0)]), period)


def playing_time(
    positions: DataFrame, events: DataFrame, gate: QualityGate
) -> tuple[DataFrame, DataFrame]:
    """Return participation and disjoint position segments, excluding period five.

    Half End supplies observed period duration including stoppage. Lineup MM:SS is
    nominal match time (45/90/105 resets); event HH:MM:SS is period-local. A terminal
    substitution/red card caps *every* interval, including stale open overlaps.
    Reversed intervals are quarantined, never converted into invented durations.
    """
    events = events.filter(F.col("period").between(1, 4)).withColumn(
        "clock", clock_seconds("event_timestamp", True)
    )
    ends = gate.cache(
        events.filter("event_type = 'Half End'")
        .groupBy("match_id", "period")
        .agg(F.max("clock").alias("period_end"))
    )
    missing = (
        events.select("match_id", "period")
        .distinct()
        .join(ends, ["match_id", "period"], "left_anti")
    )
    if gate.reject("playing_time", missing, "missing_half_end"):
        raise ValueError("Playing time requires observed Half End clocks for every played period")
    card = F.coalesce(
        F.get_json_object("original_record", "$.foul_committed.card.name"),
        F.get_json_object("original_record", "$.bad_behaviour.card.name"),
    )
    exits = (
        events.filter(
            (F.col("event_type") == "Substitution") | card.isin("Red Card", "Second Yellow")
        )
        .filter(F.col("player_id").isNotNull())
        .groupBy(*PLAYER_KEY)
        .agg(
            F.min(
                F.struct(F.col("period").alias("exit_period"), F.col("clock").alias("exit_clock"))
            ).alias("exit")
        )
        .select(*PLAYER_KEY, "exit.*")
    )
    intervals = (
        positions.filter(F.col("from_period").between(1, 4))
        .withColumn(
            "start_clock", clock_seconds("from_time") - nominal_offset(F.col("from_period"))
        )
        .withColumn(
            "end_clock",
            F.when(F.col("to_period") == 5, 0.0).otherwise(
                clock_seconds("to_time") - nominal_offset(F.col("to_period"))
            ),
        )
    )
    bad = (
        F.col("start_clock").isNull()
        | ~F.col("from_time").rlike(r"^\d+:[0-5]\d$")
        | (F.col("start_clock") < 0)
        | (F.col("to_time").isNull() != F.col("to_period").isNull())
        | (F.col("to_time").isNotNull() & F.col("end_clock").isNull())
        | (F.col("to_time").isNotNull() & ~F.col("to_time").rlike(r"^\d+:[0-5]\d$"))
        | (F.col("to_period") < F.col("from_period"))
        | (
            (F.col("to_period") == F.col("from_period"))
            & (F.col("end_clock") < F.col("start_clock"))
        )
    )
    gate.reject("playing_time", intervals.filter(bad), "invalid_position_interval", "WARNING")
    intervals = intervals.filter(~F.coalesce(bad, F.lit(False)))
    # Explicit terminal position endpoints provide a fallback where an off-event is absent.
    terminal = (
        intervals.filter(
            F.col("end_reason").startswith("Substitution - Off")
            | F.col("end_reason").contains("Red Card")
        )
        .filter(F.col("to_period").between(1, 4))
        .select(
            *PLAYER_KEY,
            F.col("to_period").alias("exit_period"),
            F.col("end_clock").alias("exit_clock"),
        )
    )
    exits = (
        exits.unionByName(terminal)
        .groupBy(*PLAYER_KEY)
        .agg(F.min(F.struct("exit_period", "exit_clock")).alias("exit"))
        .select(*PLAYER_KEY, "exit.*")
    )
    intervals = intervals.withColumn(
        "interval_id",
        F.sha2(
            F.to_json(
                F.struct(
                    *PLAYER_KEY, "position_id", "from_period", "from_time", "to_period", "to_time"
                )
            ),
            256,
        ),
    ).join(exits, PLAYER_KEY, "left")
    periods = intervals.join(ends, "match_id").filter(
        (F.col("period") >= F.col("from_period"))
        & (F.col("period") <= F.coalesce("to_period", F.lit(4)))
        & (F.col("period") <= F.coalesce("exit_period", F.lit(4)))
    )
    periods = periods.withColumn(
        "start",
        F.when(F.col("period") == F.col("from_period"), F.col("start_clock")).otherwise(0.0),
    ).withColumn(
        "end",
        F.least(
            "period_end",
            F.when(F.col("period") == F.col("to_period"), F.col("end_clock")).otherwise(
                F.col("period_end")
            ),
            F.when(F.col("period") == F.col("exit_period"), F.col("exit_clock")).otherwise(
                F.col("period_end")
            ),
        ),
    )
    periods = gate.cache(
        periods.filter(F.col("end") >= F.col("start")).select(
            *PLAYER_KEY,
            "period",
            "position_id",
            "position_name",
            "interval_id",
            "start",
            "end",
            "start_reason",
            "from_period",
            "start_clock",
        )
    )
    # Segment at every endpoint: selecting one covering interval prevents any double counting.
    group = [*PLAYER_KEY, "period"]
    boundaries = (
        periods.select(*group, F.col("start").alias("boundary"))
        .unionByName(periods.select(*group, F.col("end").alias("boundary")))
        .distinct()
    )
    spans = boundaries.withColumn(
        "segment_end", F.lead("boundary").over(Window.partitionBy(*group).orderBy("boundary"))
    ).filter(F.col("segment_end") > F.col("boundary"))
    covered = spans.join(periods, group).filter(
        (F.col("start") <= F.col("boundary")) & (F.col("end") >= F.col("segment_end"))
    )
    rank = Window.partitionBy(*group, "boundary").orderBy(
        F.col("start").desc(), F.col("end").desc(), "position_id", "interval_id"
    )
    segments = gate.cache(
        covered.withColumn("rank", F.row_number().over(rank))
        .filter("rank=1")
        .select(
            *group,
            "position_id",
            "position_name",
            "interval_id",
            "boundary",
            "segment_end",
            (F.col("segment_end") - F.col("boundary")).alias("seconds"),
        )
    )
    participation = periods.groupBy(*PLAYER_KEY).agg(
        F.max(
            (F.col("start_reason") == "Starting XI")
            & (F.col("from_period") == 1)
            & (F.col("start_clock") == 0)
        ).alias("is_starter")
    )
    minutes = segments.groupBy(*PLAYER_KEY).agg((F.sum("seconds") / 60.0).alias("minutes_played"))
    longest = segments.groupBy(*PLAYER_KEY, "interval_id", "position_id", "position_name").agg(
        F.sum("seconds").alias("seconds")
    )
    primary = (
        longest.withColumn(
            "rank",
            F.row_number().over(
                Window.partitionBy(*PLAYER_KEY).orderBy(
                    F.col("seconds").desc(), "position_id", "interval_id"
                )
            ),
        )
        .filter("rank=1")
        .select(*PLAYER_KEY, "position_name")
    )
    return participation.join(minutes, PLAYER_KEY, "left").fillna({"minutes_played": 0.0}).join(
        primary, PLAYER_KEY, "left"
    ), segments
