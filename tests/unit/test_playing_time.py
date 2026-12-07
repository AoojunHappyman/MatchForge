import pytest
from gold_fixtures import gold_silver
from pyspark.sql import functions as F

from pitchiq.analytics.playing_time import playing_time
from pitchiq.analytics.quality import GoldQualityGate


def test_temporary_absence_and_invalid_intervals(spark, tmp_path):
    silver = gold_silver(spark)
    positions = silver["player_positions"]
    original = positions.filter("player_id=200")
    off = original.withColumn("to_time", F.lit("10:00")).withColumn("to_period", F.lit(1))
    back = original.withColumn("from_time", F.lit("15:00")).withColumn(
        "start_reason", F.lit("Player On")
    )
    reverse = (
        original.withColumn("from_period", F.lit(4))
        .withColumn("from_time", F.lit("120:00"))
        .withColumn("to_period", F.lit(2))
        .withColumn("to_time", F.lit("60:00"))
    )
    positions = (
        positions.filter("player_id!=200").unionByName(off).unionByName(back).unionByName(reverse)
    )
    gate = GoldQualityGate(spark, "intervals", tmp_path)
    try:
        actual, _ = playing_time(positions, silver["events"], gate)
        assert actual.filter("player_id=200").first().minutes_played == 132.0
        assert any(
            r["rule"] == "invalid_position_interval" and r["records"] == 1
            for r in gate.report["failed_rules"]
        )
    finally:
        gate.close()


def test_missing_period_end_is_not_invented(spark, tmp_path):
    silver = gold_silver(spark)
    events = silver["events"].filter("event_id != 'end2'")
    gate = GoldQualityGate(spark, "missing-clock", tmp_path)
    try:
        with pytest.raises(ValueError, match="Half End"):
            playing_time(silver["player_positions"], events, gate)
    finally:
        gate.close()


def test_boundary_appearance_and_shootout_end(spark, tmp_path):
    silver = gold_silver(spark)
    positions = silver["player_positions"]
    # A documented entrant at the final whistle has zero recorded duration, not a guessed minute.
    entrant = (
        positions.filter("player_id=200")
        .withColumn("player_id", F.lit(102).cast("long"))
        .withColumn("team_id", F.lit(10))
        .withColumn("from_period", F.lit(4))
        .withColumn("from_time", F.lit("123:00"))
        .withColumn("start_reason", F.lit("Substitution - On (Tactical)"))
    )
    positions = positions.withColumn(
        "to_period", F.when(F.col("player_id") == 200, F.lit(5)).otherwise(F.col("to_period"))
    ).withColumn(
        "to_time", F.when(F.col("player_id") == 200, F.lit("120:00")).otherwise(F.col("to_time"))
    )
    gate = GoldQualityGate(spark, "boundary", tmp_path)
    try:
        actual, _ = playing_time(positions.unionByName(entrant), silver["events"], gate)
        assert actual.filter("player_id=102").first().minutes_played == 0.0
        assert actual.filter("player_id=200").first().minutes_played == 137.0
    finally:
        gate.close()
