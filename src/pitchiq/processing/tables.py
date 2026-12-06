"""All nine Phase 1 tables; no Python row-processing UDFs or Pandas."""

from pathlib import Path
from typing import Any

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from pitchiq.schemas import COMPETITIONS, EVENTS, LINEUPS, MATCHES

LINEAGE = ["source_file", "original_record"]


class SourceSchemaError(ValueError):
    def __init__(self, invalid: DataFrame) -> None:
        super().__init__("Source records violate the explicit JSON schema")
        self.invalid = invalid


def read_source(spark: SparkSession, paths: list[Path], schema: StructType) -> DataFrame:
    files = spark.read.text([p.resolve().as_posix() for p in paths], wholetext=True)
    raw = files.withColumn("source_file", F.input_file_name()).select(
        "source_file",
        F.explode(F.from_json("value", "array<string>", {"mode": "FAILFAST"})).alias(
            "original_record"
        ),
    )
    checked_schema = StructType([*schema.fields, StructField("_corrupt_record", StringType())])
    parsed = raw.withColumn(
        "record", F.from_json("original_record", checked_schema, {"mode": "PERMISSIVE"})
    ).select("record.*", "source_file", "original_record")
    invalid = parsed.filter(F.col("_corrupt_record").isNotNull())
    if invalid.limit(1).count():
        raise SourceSchemaError(invalid)
    return parsed.drop("_corrupt_record")


def with_match_id(frame: DataFrame) -> DataFrame:
    return frame.withColumn(
        "match_id", F.regexp_extract("source_file", r"/([0-9]+)\.json$", 1).cast("long")
    )


def fields(frame: DataFrame, mapping: dict[str, str]) -> DataFrame:
    return frame.select(
        *[F.col(source).alias(target) for target, source in mapping.items()], *LINEAGE
    )


def event_tables(events: DataFrame) -> dict[str, DataFrame]:
    common = {
        "event_id": "id",
        "match_id": "match_id",
        "player_id": "player.id",
        "team_id": "team.id",
    }
    # Select coordinates directly, avoiding an event-to-event join and row multiplication.
    central = events.select(
        F.col("id").alias("event_id"),
        "match_id",
        F.col("index").alias("event_index"),
        "period",
        F.col("timestamp").alias("event_timestamp"),
        "minute",
        "second",
        F.col("type.id").alias("event_type_id"),
        F.col("type.name").alias("event_type"),
        "possession",
        F.col("possession_team.id").alias("possession_team_id"),
        F.col("play_pattern.name").alias("play_pattern"),
        F.col("team.id").alias("team_id"),
        F.col("player.id").alias("player_id"),
        F.col("position.id").alias("position_id"),
        F.col("position.name").alias("position_name"),
        F.col("location")[0].alias("location_x"),
        F.col("location")[1].alias("location_y"),
        "duration",
        "under_pressure",
        "competition_id",
        "season_id",
        *LINEAGE,
    )
    passes = events.filter(F.col("type.id") == 30).select(
        *[F.col(v).alias(k) for k, v in common.items()],
        F.col("pass.recipient.id").alias("recipient_id"),
        F.col("location")[0].alias("start_x"),
        F.col("location")[1].alias("start_y"),
        F.col("pass.end_location")[0].alias("end_x"),
        F.col("pass.end_location")[1].alias("end_y"),
        F.col("pass.length").alias("pass_length"),
        F.col("pass.angle").alias("pass_angle"),
        F.col("pass.height.name").alias("pass_height"),
        F.col("pass.type.name").alias("pass_type"),
        F.col("pass.outcome.name").alias("pass_outcome"),
        F.col("pass.outcome").isNull().alias("is_completed"),
        *[
            F.coalesce(F.col(f"pass.{source}"), F.lit(False)).alias(target)
            for source, target in [
                ("cross", "is_cross"),
                ("shot_assist", "is_shot_assist"),
                ("goal_assist", "is_goal_assist"),
            ]
        ],
        F.col("pass.assisted_shot_id").alias("assisted_shot_id"),
        *LINEAGE,
    )
    shots = events.filter(F.col("type.id") == 16).select(
        *[F.col(v).alias(k) for k, v in common.items()],
        F.col("location")[0].alias("location_x"),
        F.col("location")[1].alias("location_y"),
        *[
            F.col("shot.end_location")[index].alias(name)
            for index, name in enumerate(("end_x", "end_y", "end_z"))
        ],
        F.col("shot.statsbomb_xg").alias("xg"),
        F.col("shot.type.name").alias("shot_type"),
        F.col("shot.outcome.name").alias("shot_outcome"),
        F.col("shot.body_part.name").alias("body_part"),
        F.col("shot.technique.name").alias("technique"),
        F.when(F.col("shot.outcome.name").isNull(), F.lit(None).cast("boolean"))
        .otherwise(F.col("shot.outcome.name") == "Goal")
        .alias("is_goal"),
        F.col("shot.key_pass_id").alias("key_pass_id"),
        *LINEAGE,
    )
    return {"events": central, "passes": passes, "shots": shots}


def transform(
    spark: SparkSession, config: dict[str, Any], scope: list[dict[str, Any]]
) -> dict[str, DataFrame]:
    root = Path(config["storage"]["bronze_path"]) / "statsbomb"
    competitions = read_source(spark, [root / "competitions.json"], COMPETITIONS)
    condition = F.lit(False)
    for c in config["competitions"]:
        condition = condition | (
            (F.col("competition_id") == c["competition_id"])
            & (F.col("season_id") == c["season_id"])
        )
    competitions = competitions.filter(condition)
    raw_matches = read_source(
        spark,
        [
            root / f"matches/{c['competition_id']}/{c['season_id']}.json"
            for c in config["competitions"]
        ],
        MATCHES,
    )
    raw_matches = raw_matches.filter(F.col("match_id").isin([r["match_id"] for r in scope]))
    matches = fields(
        raw_matches,
        {
            "match_id": "match_id",
            "competition_id": "competition.competition_id",
            "season_id": "season.season_id",
            "match_date": "match_date",
            "kick_off": "kick_off",
            "home_team_id": "home_team.home_team_id",
            "away_team_id": "away_team.away_team_id",
            "home_score": "home_score",
            "away_score": "away_score",
            "match_week": "match_week",
            "competition_stage": "competition_stage.name",
            "stadium_name": "stadium.name",
            "referee_name": "referee.name",
        },
    ).withColumn("match_date", F.to_date("match_date", "yyyy-MM-dd"))
    sides = [
        fields(
            raw_matches,
            {
                "team_id": f"{s}_team.{s}_team_id",
                "team_name": f"{s}_team.{s}_team_name",
                "country_name": f"{s}_team.country.name",
                "team_gender": f"{s}_team.{s}_team_gender",
            },
        )
        for s in ("home", "away")
    ]
    teams = sides[0].unionByName(sides[1])
    raw_lineups = with_match_id(
        read_source(spark, [root / f"lineups/{r['match_id']}.json" for r in scope], LINEUPS)
    )
    roster = raw_lineups.withColumn("player", F.explode_outer("lineup"))
    players = fields(
        roster,
        {
            "player_id": "player.player_id",
            "player_name": "player.player_name",
            "player_nickname": "player.player_nickname",
            "country_name": "player.country.name",
        },
    )
    lineups = fields(
        roster,
        {
            "match_id": "match_id",
            "team_id": "team_id",
            "player_id": "player.player_id",
            "jersey_number": "player.jersey_number",
        },
    )
    intervals = roster.withColumn("interval", F.explode_outer("player.positions"))
    # An empty positions array means unused substitute, not an invalid interval.
    intervals = intervals.filter(F.col("interval").isNotNull())
    positions = fields(
        intervals,
        {
            "match_id": "match_id",
            "team_id": "team_id",
            "player_id": "player.player_id",
            "position_id": "interval.position_id",
            "position_name": "interval.position",
            "from_time": "interval.from",
            "to_time": "interval.to",
            "from_period": "interval.from_period",
            "to_period": "interval.to_period",
            "start_reason": "interval.start_reason",
            "end_reason": "interval.end_reason",
        },
    )
    raw_events = with_match_id(
        read_source(spark, [root / f"events/{r['match_id']}.json" for r in scope], EVENTS)
    )
    lookup = matches.select("match_id", "competition_id", "season_id")
    if lookup.groupBy("match_id").count().filter("count != 1").limit(1).count():
        raise ValueError("Match lookup violates many-to-one join cardinality")
    raw_events = raw_events.join(F.broadcast(lookup), "match_id", "left")
    return {
        "competitions": competitions,
        "matches": matches,
        "teams": teams,
        "players": players,
        "lineups": lineups,
        "player_positions": positions,
        **event_tables(raw_events),
    }
