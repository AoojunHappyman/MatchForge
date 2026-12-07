import pytest
from gold_fixtures import gold_silver
from pyspark.sql import functions as F

from pitchiq.analytics.metrics import event_metrics, ratios, strict_sum
from pitchiq.analytics.player_stats import player_tournament_stats
from pitchiq.analytics.quality import GoldQualityGate


def test_missing_xg_and_zero_are_distinct(spark, tmp_path):
    source = spark.createDataFrame([(1, 0.0), (1, None), (2, 0.0)], "group int, xg double")
    actual = {r.group: r.xg for r in source.groupBy("group").agg(strict_sum("xg")).collect()}
    assert actual == {1: None, 2: 0.0}
    zero = spark.createDataFrame([(0, 0)], "passes_attempted long, passes_completed long")
    assert ratios(zero).first().pass_completion_pct is None
    silver = gold_silver(spark)
    silver["shots"] = silver["shots"].withColumn(
        "xg", F.when(F.col("event_id") == "goal", F.lit(None).cast("double")).otherwise(F.col("xg"))
    )
    gate = GoldQualityGate(spark, "missing-xg", tmp_path)
    try:
        _, passes, _ = event_metrics(silver, gate)
        assert passes.filter("event_id='both'").first().xa is None
        assert passes.filter("event_id='incomplete'").first().xa == 0.0
    finally:
        gate.close()


@pytest.mark.parametrize("kind", ["wrong_team", "wrong_match", "duplicate"])
def test_invalid_xa_links_are_rejected(spark, tmp_path, kind):
    silver = gold_silver(spark)
    passes = silver["passes"]
    if kind == "duplicate":
        passes = passes.withColumn(
            "assisted_shot_id",
            F.when(F.col("event_id") == "both", "saved").otherwise(F.col("assisted_shot_id")),
        )
    else:
        field, value = ("team_id", 20) if kind == "wrong_team" else ("match_id", 2)
        passes = passes.withColumn(
            field, F.when(F.col("event_id") == "both", value).otherwise(F.col(field))
        )
    silver["passes"] = passes
    gate = GoldQualityGate(spark, kind, tmp_path)
    try:
        with pytest.raises(ValueError):
            event_metrics(silver, gate)
    finally:
        gate.close()


def test_tournament_ratios_use_totals_and_position_duration(spark):
    from pitchiq.analytics.metrics import COUNTS

    data = []
    for mid, attempts, complete, minutes, position in [(1, 1, 1, 10.0, "A"), (2, 9, 0, 90.0, "B")]:
        row = dict.fromkeys(COUNTS, 0)
        row.update(
            match_id=mid,
            team_id=10,
            player_id=100,
            competition_id=43,
            season_id=106,
            player_name="P",
            team_name="T",
            minutes_played=minutes,
            is_starter=True,
            passes_attempted=attempts,
            passes_completed=complete,
            xg=0.0,
            xa=0.0,
        )
        data.append(row)
    matches = spark.createDataFrame(data)
    segments = spark.createDataFrame(
        [(1, 10, 100, 1, "A", 600.0), (2, 10, 100, 2, "B", 5400.0)],
        "match_id long, team_id long, player_id long, position_id int, "
        "position_name string, seconds double",
    )
    row = player_tournament_stats(matches, segments).first()
    assert row.pass_completion_pct == 10.0  # Not the unweighted mean of 100% and 0%.
    assert row.minutes_played == 100.0 and row.appearances == 2
    assert row.primary_position == "B"
