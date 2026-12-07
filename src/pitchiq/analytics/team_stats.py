"""Score reconciliation separates shot goals, own goals, extra time and shootouts."""

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F

from pitchiq.analytics.metrics import aggregate_metrics, ratio, ratios, strict_sum
from pitchiq.quality.validators import QualityGate

TEAM_KEY = ["match_id", "team_id"]
TEAM_COUNTS = [
    "goals_for",
    "goals_against",
    "goal_difference",
    "own_goals",
    "shots",
    "shots_on_target",
    "passes_attempted",
    "passes_completed",
    "key_passes",
    "chances_created",
]


def result(own: Column, opponent: Column) -> Column:
    return (
        F.when(own.isNull() | opponent.isNull(), F.lit(None).cast("string"))
        .when(own > opponent, "W")
        .when(own < opponent, "L")
        .otherwise("D")
    )


def team_context(matches: DataFrame, teams: DataFrame) -> DataFrame:
    sides = []
    for side, other in (("home", "away"), ("away", "home")):
        sides.append(
            matches.select(
                "competition_id",
                "season_id",
                "match_id",
                "match_date",
                F.col(f"{side}_team_id").alias("team_id"),
                F.col(f"{other}_team_id").alias("opponent_team_id"),
                F.lit(side == "home").alias("is_home"),
                F.col(f"{side}_score").cast("long").alias("goals_for"),
                F.col(f"{other}_score").cast("long").alias("goals_against"),
            )
        )
    return sides[0].unionByName(sides[1]).join(teams.select("team_id", "team_name"), "team_id")


def team_match_stats(
    context: DataFrame,
    shots: DataFrame,
    passes: DataFrame,
    own: DataFrame,
    silver: dict[str, DataFrame],
    gate: QualityGate,
) -> DataFrame:
    stats = aggregate_metrics(context, TEAM_KEY, shots, passes, own)
    regulation = (
        shots.filter("period <= 2").groupBy(*TEAM_KEY).agg(F.sum("goals").alias("reg_shot_goals"))
    )
    own_reg = (
        own.filter("period <= 2").groupBy(*TEAM_KEY).agg(F.count("event_id").alias("reg_own_goals"))
    )
    penalty_shots = (
        silver["shots"]
        .join(silver["events"].select("event_id", "period"), "event_id")
        .filter("period=5")
    )
    shootouts = penalty_shots.groupBy(*TEAM_KEY).agg(
        F.sum(F.col("is_goal").cast("long")).alias("shootout_goals")
    )
    stats = (
        stats.join(regulation, TEAM_KEY, "left")
        .join(own_reg, TEAM_KEY, "left")
        .join(shootouts, TEAM_KEY, "left")
        .fillna({"reg_shot_goals": 0, "reg_own_goals": 0})
    )
    opponent = stats.select(
        "match_id",
        F.col("team_id").alias("opponent_team_id"),
        F.col("xg").alias("xga"),
        F.col("own_goals").alias("opponent_own_goals"),
        F.col("reg_shot_goals").alias("opponent_reg_shots"),
        F.col("reg_own_goals").alias("opponent_reg_own"),
        F.col("shootout_goals").alias("opponent_shootout_goals"),
    )
    stats = stats.join(opponent, ["match_id", "opponent_team_id"])
    mismatch = stats.filter(
        F.col("goals_for").isNotNull()
        & (F.col("goals_for") != F.col("goals") + F.col("opponent_own_goals"))
    )
    if gate.reject("team_match_stats", mismatch, "authoritative_score_reconciliation"):
        raise ValueError("Shot goals plus opponent own goals disagree with authoritative scores")
    stats = stats.withColumn(
        "shootout_result", result(F.col("shootout_goals"), F.col("opponent_shootout_goals"))
    )
    incomplete = stats.filter(
        F.col("shootout_goals").isNotNull()
        & (F.col("shootout_result").isNull() | (F.col("shootout_result") == "D"))
    )
    if gate.reject("team_match_stats", incomplete, "incomplete_shootout"):
        raise ValueError("Shootout outcome cannot be determined")
    return ratios(
        stats.withColumn("goal_difference", F.col("goals_for") - F.col("goals_against"))
        .withColumn("xg_difference", F.col("xg") - F.col("xga"))
        .withColumn("clean_sheet", F.col("goals_against") == 0)
        .withColumn(
            "regulation_result",
            result(
                F.col("reg_shot_goals") + F.col("opponent_reg_own"),
                F.col("opponent_reg_shots") + F.col("reg_own_goals"),
            ),
        )
        .withColumn(
            "match_result",
            F.coalesce("shootout_result", result(F.col("goals_for"), F.col("goals_against"))),
        )
    )


def team_tournament_stats(matches: DataFrame) -> DataFrame:
    keys = ["competition_id", "season_id", "team_id"]
    totals = matches.groupBy(*keys).agg(
        F.first("team_name").alias("team_name"),
        F.count("match_id").alias("matches_played"),
        F.sum((F.col("goals_for") > F.col("goals_against")).cast("long")).alias("wins"),
        F.sum((F.col("goals_for") == F.col("goals_against")).cast("long")).alias("draws"),
        F.sum((F.col("goals_for") < F.col("goals_against")).cast("long")).alias("losses"),
        F.sum(F.coalesce((F.col("shootout_result") == "W").cast("long"), F.lit(0))).alias(
            "shootout_wins"
        ),
        F.sum(F.coalesce((F.col("shootout_result") == "L").cast("long"), F.lit(0))).alias(
            "shootout_losses"
        ),
        F.sum(F.col("clean_sheet").cast("long")).alias("clean_sheets"),
        *[F.sum(c).cast("long").alias(c) for c in TEAM_COUNTS],
        strict_sum("xg"),
        strict_sum("xga"),
    )
    totals = ratios(totals.withColumn("xg_difference", F.col("xg") - F.col("xga")))
    for name, metric in (
        ("goals_per_match", "goals_for"),
        ("xg_per_match", "xg"),
        ("xga_per_match", "xga"),
    ):
        totals = totals.withColumn(name, ratio(metric, "matches_played"))
    return totals
