"""Player match statistics and weighted tournament aggregation."""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from pitchiq.analytics.metrics import ADDITIVE, COUNTS, aggregate_metrics, ratios, strict_sum
from pitchiq.analytics.playing_time import PLAYER_KEY


def player_match_stats(
    participation: DataFrame,
    context: DataFrame,
    players: DataFrame,
    shots: DataFrame,
    passes: DataFrame,
    own: DataFrame,
) -> DataFrame:
    base = participation.join(context, ["match_id", "team_id"]).join(
        players.select("player_id", "player_name"), "player_id"
    )
    return ratios(aggregate_metrics(base, PLAYER_KEY, shots, passes, own), per90=True)


def player_tournament_stats(matches: DataFrame, segments: DataFrame) -> DataFrame:
    keys = ["competition_id", "season_id", "team_id", "player_id"]
    totals = matches.groupBy(*keys).agg(
        F.first("team_name").alias("team_name"),
        F.first("player_name").alias("player_name"),
        F.count("match_id").alias("appearances"),
        F.sum(F.col("is_starter").cast("long")).alias("starts"),
        strict_sum("minutes_played"),
        *[F.sum(c).cast("long").alias(c) for c in COUNTS],
        *[strict_sum(c) for c in ADDITIVE if c not in COUNTS],
    )
    durations = (
        segments.join(matches.select(*PLAYER_KEY, "competition_id", "season_id"), PLAYER_KEY)
        .groupBy(*keys, "position_id", "position_name")
        .agg(F.sum("seconds").alias("seconds"))
    )
    primary = (
        durations.withColumn(
            "rank",
            F.row_number().over(
                Window.partitionBy(*keys).orderBy(
                    F.col("seconds").desc(), "position_id", "position_name"
                )
            ),
        )
        .filter("rank=1")
        .select(*keys, F.col("position_name").alias("primary_position"))
    )
    return ratios(totals.join(primary, keys, "left"), per90=True)
