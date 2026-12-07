import json

import pytest
from gold_fixtures import gold_silver
from pyspark.sql import functions as F

from pitchiq.analytics.contracts import CONTRACTS
from pitchiq.analytics.gold_pipeline import build_gold, execute_queries
from pitchiq.analytics.quality import GoldQualityGate, validate_gold
from pitchiq.storage.parquet_writer import Publication, verify_roundtrip


def test_gold_edge_cases_roundtrip_queries_and_failure_preservation(spark, tmp_path):
    silver = gold_silver(spark)
    gate = GoldQualityGate(spark, "gold-fixture", tmp_path / "quarantine")
    try:
        tables = build_gold(silver, gate)
        validate_gold(tables, silver, gate)
        assert gate.report["status"] == "PASS"
        players = {r.player_id: r.asDict() for r in tables["player_match_stats"].collect()}
        assert set(players) == {100, 101, 200, 201}  # 102 never participates.
        assert players[100]["minutes_played"] == 66.0  # 51 + (60-45), overlap capped.
        assert players[101]["minutes_played"] == 71.0  # 36 + 17 + 18.
        assert players[200]["minutes_played"] == 137.0
        assert players[201]["minutes_played"] == 30.0
        assert players[100]["goals"] == 1 and players[100]["own_goals"] == 1
        assert players[100]["assists"] == 1 and players[100]["key_passes"] == 1
        assert players[100]["chances_created"] == 2 and players[100]["xa"] == 1.0
        assert players[100]["passes_attempted"] == 3
        assert players[100]["pass_completion_pct"] == pytest.approx(200 / 3)
        assert players[101]["goals"] == 1  # Includes ET penalty, excludes two shootout goals.
        assert players[201]["pass_completion_pct"] is None
        teams = {r.team_id: r.asDict() for r in tables["team_match_stats"].collect()}
        assert teams[10]["xg"] == pytest.approx(1.8)  # Aggregated xG can exceed one.
        assert teams[20]["xga"] == pytest.approx(1.8)
        assert teams[10]["regulation_result"] == "D"
        assert teams[10]["match_result"] == "W" and teams[10]["shootout_result"] == "W"
        tournament = tables["team_tournament_stats"].filter("team_id=10").first()
        assert (tournament.wins, tournament.draws, tournament.shootout_wins) == (0, 1, 1)
        target = tmp_path / "gold"
        for run in ("first", "repeat"):
            with Publication(target, run) as publication:
                publication.write(tables)
                staged = publication.read(spark, CONTRACTS)
                verify_roundtrip(tables, staged, {n: f.columns for n, f in tables.items()})
                query = execute_queries(spark, staged, {"min_minutes": 0, "min_passes": 1})
                assert len(query["results"]) == 10
                assert query["results"]["04_xg_per90"]["rows"] == 4
                publication.publish({"run_id": run})
        marker = (target / "_publication.json").read_bytes()
        bad = dict(tables)
        bad["player_match_stats"] = tables["player_match_stats"].withColumn(
            "passes_completed", F.lit(99).cast("long")
        )
        with Publication(target, "invalid") as publication:
            publication.write(bad)
            with pytest.raises(ValueError, match="Gold quality gate"):
                validate_gold(publication.read(spark, CONTRACTS), silver, gate)
        assert (target / "_publication.json").read_bytes() == marker
        assert json.loads(marker)["run_id"] == "repeat"
    finally:
        gate.close()
