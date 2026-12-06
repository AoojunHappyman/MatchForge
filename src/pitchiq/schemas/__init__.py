"""Explicit StatsBomb source contracts, inspected against the pinned real source.

Unknown additive fields are retained in original_record lineage, not promoted to
Silver automatically. Incompatible types fail JSON parsing rather than being coerced.
"""

from pyspark.sql.types import (
    ArrayType,
    BooleanType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
)

INT, L, S, D, B = IntegerType(), LongType(), StringType(), DoubleType(), BooleanType()


def struct(**fields) -> StructType:
    return StructType([StructField(name, dtype, True) for name, dtype in fields.items()])


NAMED = struct(id=INT, name=S)
PERSON = struct(id=L, name=S)
COMPETITIONS = struct(
    competition_id=INT,
    season_id=INT,
    competition_name=S,
    season_name=S,
    country_name=S,
    competition_gender=S,
    competition_international=B,
    competition_youth=B,
)


def team(side: str) -> StructType:
    return struct(
        **{
            f"{side}_team_id": INT,
            f"{side}_team_name": S,
            f"{side}_team_gender": S,
            "country": NAMED,
        }
    )


MATCHES = struct(
    match_id=L,
    match_date=S,
    kick_off=S,
    competition=struct(competition_id=INT),
    season=struct(season_id=INT),
    home_team=team("home"),
    away_team=team("away"),
    home_score=INT,
    away_score=INT,
    match_week=INT,
    competition_stage=NAMED,
    stadium=NAMED,
    referee=NAMED,
)
POSITION = struct(
    **{
        "position_id": INT,
        "position": S,
        "from": S,
        "to": S,
        "from_period": INT,
        "to_period": INT,
        "start_reason": S,
        "end_reason": S,
    }
)
PLAYER = struct(
    player_id=L,
    player_name=S,
    player_nickname=S,
    jersey_number=INT,
    country=NAMED,
    positions=ArrayType(POSITION),
)
LINEUPS = struct(team_id=INT, team_name=S, lineup=ArrayType(PLAYER))
PASS = struct(
    recipient=PERSON,
    length=D,
    angle=D,
    height=NAMED,
    type=NAMED,
    outcome=NAMED,
    end_location=ArrayType(D),
    cross=B,
    shot_assist=B,
    goal_assist=B,
    assisted_shot_id=S,
)
SHOT = struct(
    statsbomb_xg=D,
    end_location=ArrayType(D),
    type=NAMED,
    outcome=NAMED,
    body_part=NAMED,
    technique=NAMED,
    key_pass_id=S,
)
EVENTS = struct(
    **{
        "id": S,
        "index": INT,
        "period": INT,
        "timestamp": S,
        "minute": INT,
        "second": INT,
        "type": NAMED,
        "possession": INT,
        "possession_team": NAMED,
        "play_pattern": NAMED,
        "team": NAMED,
        "player": PERSON,
        "position": NAMED,
        "location": ArrayType(D),
        "duration": D,
        "under_pressure": B,
        "pass": PASS,
        "shot": SHOT,
    }
)

# name: (column:type contract, primary key)
CONTRACTS = {
    "competitions": (
        "competition_id:int season_id:int competition_name:string season_name:string "
        "country_name:string competition_gender:string competition_international:boolean "
        "competition_youth:boolean",
        ["competition_id", "season_id"],
    ),
    "matches": (
        "match_id:bigint competition_id:int season_id:int match_date:date kick_off:string "
        "home_team_id:int away_team_id:int home_score:int away_score:int match_week:int "
        "competition_stage:string stadium_name:string referee_name:string",
        ["match_id"],
    ),
    "teams": ("team_id:int team_name:string country_name:string team_gender:string", ["team_id"]),
    "players": (
        "player_id:bigint player_name:string player_nickname:string country_name:string",
        ["player_id"],
    ),
    "lineups": (
        "match_id:bigint team_id:int player_id:bigint jersey_number:int",
        ["match_id", "team_id", "player_id"],
    ),
    "player_positions": (
        "match_id:bigint team_id:int player_id:bigint position_id:int "
        "position_name:string from_time:string to_time:string from_period:int "
        "to_period:int start_reason:string end_reason:string",
        ["match_id", "team_id", "player_id", "position_id", "from_period", "from_time"],
    ),
    "events": (
        "event_id:string match_id:bigint event_index:int period:int event_timestamp:string "
        "minute:int second:int event_type_id:int event_type:string possession:int "
        "possession_team_id:int play_pattern:string team_id:int player_id:bigint "
        "position_id:int position_name:string location_x:double location_y:double "
        "duration:double under_pressure:boolean competition_id:int season_id:int",
        ["event_id"],
    ),
    "passes": (
        "event_id:string match_id:bigint player_id:bigint recipient_id:bigint team_id:int "
        "start_x:double start_y:double end_x:double end_y:double pass_length:double "
        "pass_angle:double pass_height:string pass_type:string pass_outcome:string "
        "is_completed:boolean is_cross:boolean is_shot_assist:boolean is_goal_assist:boolean "
        "assisted_shot_id:string",
        ["event_id"],
    ),
    "shots": (
        "event_id:string match_id:bigint player_id:bigint team_id:int location_x:double "
        "location_y:double end_x:double end_y:double end_z:double xg:double shot_type:string "
        "shot_outcome:string body_part:string technique:string is_goal:boolean key_pass_id:string",
        ["event_id"],
    ),
}


def columns(table: str) -> list[str]:
    return [field.split(":")[0] for field in CONTRACTS[table][0].split()]
