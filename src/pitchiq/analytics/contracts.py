"""Explicit Gold field types, grains and canonical column order."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from pitchiq.analytics.metrics import COUNTS, PER90
from pitchiq.analytics.team_stats import TEAM_COUNTS

COMP = "competition_id:int season_id:int"
MATCH = f"{COMP} match_id:bigint match_date:date team_id:int opponent_team_id:int is_home:boolean"
PLAYER_METRICS = (
    " ".join(f"{name}:bigint" for name in COUNTS)
    + " xg:double xa:double pass_completion_pct:double "
    + " ".join(f"{name}_per90:double" for name in PER90)
)
TEAM_METRICS = (
    " ".join(f"{name}:bigint" for name in TEAM_COUNTS)
    + " xg:double xga:double xg_difference:double pass_completion_pct:double"
)
CONTRACTS = {
    "player_match_stats": (
        f"{MATCH} player_id:bigint player_name:string position_name:string "
        f"is_starter:boolean minutes_played:double {PLAYER_METRICS}",
        ["match_id", "team_id", "player_id"],
    ),
    "team_match_stats": (
        f"{MATCH} team_name:string {TEAM_METRICS} clean_sheet:boolean "
        "regulation_result:string match_result:string shootout_result:string",
        ["match_id", "team_id"],
    ),
    "player_tournament_stats": (
        f"{COMP} team_id:int team_name:string player_id:bigint player_name:string "
        "primary_position:string appearances:bigint starts:bigint "
        f"minutes_played:double {PLAYER_METRICS}",
        ["competition_id", "season_id", "team_id", "player_id"],
    ),
    "team_tournament_stats": (
        f"{COMP} team_id:int team_name:string matches_played:bigint wins:bigint "
        "draws:bigint losses:bigint shootout_wins:bigint shootout_losses:bigint "
        f"clean_sheets:bigint {TEAM_METRICS} goals_per_match:double "
        "xg_per_match:double xga_per_match:double",
        ["competition_id", "season_id", "team_id"],
    ),
}


def project(name: str, frame: DataFrame) -> DataFrame:
    return frame.select(
        *[
            F.col(part.split(":")[0]).cast(part.split(":")[1]).alias(part.split(":")[0])
            for part in CONTRACTS[name][0].split()
        ]
    )
