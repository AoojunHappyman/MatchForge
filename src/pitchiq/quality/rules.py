"""Declarative primary keys, foreign keys and conditional domain checks."""

from pyspark.sql import Column
from pyspark.sql import functions as F

# child, child columns, parent, parent columns; null optional references are allowed.
RELATIONSHIPS = [
    ("matches", ["competition_id", "season_id"], "competitions", ["competition_id", "season_id"]),
    ("matches", ["home_team_id"], "teams", ["team_id"]),
    ("matches", ["away_team_id"], "teams", ["team_id"]),
    ("lineups", ["match_id"], "matches", ["match_id"]),
    ("lineups", ["team_id"], "teams", ["team_id"]),
    ("lineups", ["player_id"], "players", ["player_id"]),
    (
        "player_positions",
        ["match_id", "team_id", "player_id"],
        "lineups",
        ["match_id", "team_id", "player_id"],
    ),
    ("events", ["match_id"], "matches", ["match_id"]),
    ("events", ["competition_id", "season_id"], "competitions", ["competition_id", "season_id"]),
    ("events", ["team_id"], "teams", ["team_id"]),
    ("events", ["possession_team_id"], "teams", ["team_id"]),
    ("events", ["player_id"], "players", ["player_id"]),
    (
        "events",
        ["match_id", "team_id", "player_id"],
        "lineups",
        ["match_id", "team_id", "player_id"],
    ),
    (
        "passes",
        ["event_id", "match_id", "team_id", "player_id"],
        "events",
        ["event_id", "match_id", "team_id", "player_id"],
    ),
    (
        "shots",
        ["event_id", "match_id", "team_id", "player_id"],
        "events",
        ["event_id", "match_id", "team_id", "player_id"],
    ),
    ("passes", ["recipient_id"], "players", ["player_id"]),
    ("passes", ["assisted_shot_id"], "shots", ["event_id"]),
    ("shots", ["key_pass_id"], "passes", ["event_id"]),
]


def domain_rules(table: str) -> dict[str, Column]:
    rules = {}
    if table == "matches":
        rules.update(
            negative_score=(F.col("home_score") < 0) | (F.col("away_score") < 0),
            same_teams=F.col("home_team_id") == F.col("away_team_id"),
            missing_match_context=F.col("home_team_id").isNull()
            | F.col("away_team_id").isNull()
            | F.col("competition_id").isNull()
            | F.col("season_id").isNull(),
            invalid_date=F.col("match_date").isNull(),
            invalid_kick_off=~F.col("kick_off").rlike(r"^\d{2}:[0-5]\d:[0-5]\d\.\d{3}$"),
        )
    if table == "events":
        # Parse only to validate the period clock; retain the original string in Silver.
        parsed_clock = F.try_to_timestamp(
            F.concat(F.lit("1970-01-01 "), F.col("event_timestamp")),
            F.lit("yyyy-MM-dd HH:mm:ss.SSS"),
        )
        rules.update(
            negative_minute=F.col("minute") < 0,
            invalid_second=~F.col("second").between(0, 59),
            invalid_period=~F.col("period").between(1, 5),
            invalid_index=F.col("event_index") < 1,
            invalid_timestamp=F.col("event_timestamp").isNotNull()
            & (
                ~F.col("event_timestamp").rlike(r"^\d{2}:[0-5]\d:[0-5]\d\.\d{3}$")
                | parsed_clock.isNull()
            ),
            missing_event_context=F.col("match_id").isNull()
            | F.col("team_id").isNull()
            | F.col("event_index").isNull()
            | F.col("event_type_id").isNull()
            | F.col("competition_id").isNull()
            | F.col("season_id").isNull(),
            negative_duration=F.col("duration") < 0,
        )
    if table == "shots":
        rules.update(
            invalid_xg=~F.col("xg").between(0, 1) | F.isnan("xg"),
            missing_shot_outcome=F.col("shot_outcome").isNull(),
        )
    coordinate_sets = {
        "events": [("location_x", "location_y")],
        "passes": [("start_x", "start_y"), ("end_x", "end_y")],
        "shots": [("location_x", "location_y")],
    }
    # Shot endpoints can be outside the pitch for off-target shots; never constrain them.
    for x, y in coordinate_sets.get(table, []):
        rules[f"invalid_{x}"] = ~F.col(x).between(0, 120) | F.isnan(x)
        rules[f"invalid_{y}"] = ~F.col(y).between(0, 80) | F.isnan(y)
    return rules
