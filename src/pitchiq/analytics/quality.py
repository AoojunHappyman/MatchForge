"""Gold integrity, independently recomputed totals and tolerance-based reconciliation."""

from functools import reduce
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

from pitchiq.analytics.contracts import CONTRACTS
from pitchiq.analytics.metrics import ADDITIVE, PER90, ratio, strict_sum
from pitchiq.analytics.team_stats import TEAM_COUNTS
from pitchiq.quality.validators import QualityGate

TOLERANCE = 1e-7


class GoldQualityGate(QualityGate):
    """Reuse quality/quarantine utilities while bounding analytical query-plan size."""

    def __init__(self, spark: SparkSession, run_id: str, quarantine: Path) -> None:
        super().__init__(run_id, quarantine)
        quarantine.mkdir(parents=True, exist_ok=True)
        self.scratch = TemporaryDirectory(prefix=".gold-checkpoints-", dir=quarantine)
        spark.sparkContext.setCheckpointDir(Path(self.scratch.name).resolve().as_posix())

    def cache(self, frame: DataFrame) -> DataFrame:
        return super().cache(frame.checkpoint(eager=True))

    def reject(
        self,
        table: str,
        frame: DataFrame,
        rule: str,
        severity: str = "CRITICAL",
        count: int | None = None,
    ) -> int:
        count = super().reject(table, frame, rule, severity, count)
        self.report.setdefault("checks", []).append(
            {
                "table": table,
                "rule": rule,
                "severity": severity,
                "records": count,
                "status": "FAIL" if count else "PASS",
            }
        )
        if count and severity == "CRITICAL":
            self.report["status"] = "FAIL"
        return count

    def close(self) -> None:
        try:
            super().close()
        finally:
            self.scratch.cleanup()


def unequal(left: Column, right: Column) -> Column:
    return (left.isNull() != right.isNull()) | (
        F.abs(left.cast("double") - right.cast("double")) > TOLERANCE
    )


def reconcile(
    gate: QualityGate,
    name: str,
    actual: DataFrame,
    expected: DataFrame,
    keys: list[str],
    metrics: list[str],
) -> None:
    wanted = expected.select(
        *keys,
        *[F.col(c).alias(f"expected_{c}") for c in metrics],
        F.lit(True).alias("expected_row"),
    )
    joined = actual.withColumn("actual_row", F.lit(True)).join(wanted, keys, "full")
    bad = F.col("expected_row").isNull() | F.col("actual_row").isNull()
    for c in metrics:
        bad = bad | unequal(F.col(c), F.col(f"expected_{c}"))
    gate.reject(name, joined.filter(bad), "reconciliation")


def validate_gold(
    tables: dict[str, DataFrame], silver: dict[str, DataFrame], gate: QualityGate
) -> None:
    for name, frame in tables.items():
        contract, keys = CONTRACTS[name]
        if dict(frame.dtypes) != dict(part.split(":") for part in contract.split()):
            raise ValueError(f"Gold type contract mismatch: {name}")
        gate.reject(
            name,
            frame.filter(reduce(lambda a, b: a | b, [F.col(k).isNull() for k in keys])),
            "null_key",
        )
        gate.reject(name, frame.groupBy(*keys).count().filter("count>1"), "duplicate_key")
        rules = [
            F.col("passes_completed") > F.col("passes_attempted"),
            F.col("shots_on_target") > F.col("shots"),
            ~F.col("pass_completion_pct").between(0, 100),
            unequal(
                F.col("pass_completion_pct"), ratio("passes_completed", "passes_attempted", 100.0)
            ),
        ]
        nonnegative = [
            c
            for c, dtype in frame.dtypes
            if dtype == "bigint" and not c.endswith("_id") and c != "goal_difference"
        ]
        nonnegative += [c for c in ("minutes_played", "xg", "xa", "xga") if c in frame.columns]
        rules += [F.col(c) < 0 for c in nonnegative]
        if "minutes_played" in frame.columns:
            rules += [unequal(F.col(f"{c}_per90"), ratio(c, "minutes_played", 90.0)) for c in PER90]
        bad = reduce(lambda a, b: a | b, [F.coalesce(r, F.lit(False)) for r in rules])
        gate.reject(name, frame.filter(bad), "metric_domain_or_ratio")
        for ref, columns in (
            ("teams", ["team_id"]),
            ("competitions", ["competition_id", "season_id"]),
        ):
            gate.reject(
                name, frame.join(silver[ref].select(*columns), columns, "left_anti"), f"fk_{ref}"
            )
        if "player_id" in frame.columns:
            gate.reject(
                name,
                frame.join(silver["players"].select("player_id"), "player_id", "left_anti"),
                "fk_players",
            )
        if "match_id" in frame.columns:
            gate.reject(
                name,
                frame.join(silver["matches"].select("match_id"), "match_id", "left_anti"),
                "fk_matches",
            )
        gate.report["tables"][name] = {
            "output_records": frame.count(),
            "schema": dict(frame.dtypes),
            "null_values": frame.agg(
                *[F.sum(F.col(c).isNull().cast("long")).alias(c) for c in frame.columns]
            )
            .first()
            .asDict(),
        }
    pm, tm, pt, tt = [tables[n] for n in CONTRACTS]
    gate.reject(
        "player_match_stats",
        pm.join(
            silver["lineups"].select("match_id", "team_id", "player_id"),
            ["match_id", "team_id", "player_id"],
            "left_anti",
        ),
        "fk_lineups",
    )
    participants = (
        silver["player_positions"]
        .filter(F.col("from_period").between(1, 4))
        .select("match_id", "team_id", "player_id")
        .distinct()
    )
    gate.reject(
        "player_match_stats",
        pm.join(participants, ["match_id", "team_id", "player_id"], "left_anti"),
        "unused_substitute",
    )
    rows = tm.groupBy("match_id").count()
    gate.reject(
        "team_match_stats",
        silver["matches"]
        .select("match_id")
        .join(rows, "match_id", "left")
        .filter("count IS NULL OR count != 2"),
        "two_teams_per_match",
    )
    opponent = tm.select(
        "match_id", F.col("team_id").alias("opponent_team_id"), F.col("xg").alias("opponent_xg")
    )
    gate.reject(
        "team_match_stats",
        tm.join(opponent, ["match_id", "opponent_team_id"]).filter(
            unequal(F.col("xga"), F.col("opponent_xg"))
        ),
        "xga_opponent_xg",
    )
    pkeys = CONTRACTS["player_tournament_stats"][1]
    expected = pm.groupBy(*pkeys).agg(
        F.count("match_id").alias("appearances"),
        F.sum(F.col("is_starter").cast("long")).alias("starts"),
        *[strict_sum(c) for c in ["minutes_played", *ADDITIVE]],
    )
    reconcile(
        gate,
        "player_tournament_stats",
        pt,
        expected,
        pkeys,
        ["appearances", "starts", "minutes_played", *ADDITIVE],
    )
    tkeys = CONTRACTS["team_tournament_stats"][1]
    expected = tm.groupBy(*tkeys).agg(
        F.count("match_id").alias("matches_played"),
        *[strict_sum(c) for c in [*TEAM_COUNTS, "xg", "xga", "xg_difference"]],
    )
    reconcile(
        gate,
        "team_tournament_stats",
        tt,
        expected,
        tkeys,
        ["matches_played", *TEAM_COUNTS, "xg", "xga", "xg_difference"],
    )
    gate.reject(
        "team_tournament_stats",
        tt.filter(F.col("wins") + F.col("draws") + F.col("losses") != F.col("matches_played")),
        "result_totals",
    )
    # Independent source-period filter verifies counts rather than trusting the aggregation path.
    shot_rows = (
        silver["shots"]
        .join(silver["events"].select("event_id", "period"), "event_id")
        .filter("period BETWEEN 1 AND 4")
    )
    if gate.reject(
        "shots",
        shot_rows.filter(~F.col("xg").between(0, 1) | F.isnan("xg")),
        "individual_xg_bounds",
    ):
        raise ValueError("Individual xG outside [0,1]")
    keys = ["match_id", "team_id"]
    expected = shot_rows.groupBy(*keys).agg(
        F.count("event_id").alias("shots"),
        strict_sum("xg"),
        F.sum(F.col("shot_outcome").isin("Goal", "Saved", "Saved to Post").cast("long")).alias(
            "shots_on_target"
        ),
    )
    expected = (
        tm.select(*keys)
        .join(expected, keys, "left")
        .withColumn("xg", F.when(F.col("shots").isNull(), 0.0).otherwise(F.col("xg")))
        .fillna({"shots": 0, "shots_on_target": 0})
    )
    reconcile(gate, "team_source_shots", tm, expected, keys, ["shots", "xg", "shots_on_target"])
    player_sums = pm.groupBy(*keys).agg(
        *[
            strict_sum(c)
            for c in [
                "shots",
                "shots_on_target",
                "xg",
                "passes_attempted",
                "passes_completed",
                "own_goals",
                "key_passes",
                "chances_created",
            ]
        ]
    )
    reconcile(
        gate,
        "team_player_totals",
        tm,
        player_sums,
        keys,
        [
            "shots",
            "shots_on_target",
            "xg",
            "passes_attempted",
            "passes_completed",
            "own_goals",
            "key_passes",
            "chances_created",
        ],
    )
    gate.report["status"] = (
        "FAIL" if any(r["severity"] == "CRITICAL" for r in gate.report["failed_rules"]) else "PASS"
    )
    if gate.report["status"] != "PASS":
        raise ValueError("Gold quality gate failed; publication blocked")
