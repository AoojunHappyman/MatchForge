"""Small Silver fixture with real football edge cases, never used in production."""

import json
from datetime import date

from pitchiq.schemas import CONTRACTS


def gold_silver(spark):
    rows = {name: [] for name in CONTRACTS}
    rows["competitions"] = [{"competition_id": 43, "season_id": 106}]
    rows["matches"] = [
        {
            "competition_id": 43,
            "season_id": 106,
            "match_id": 1,
            "match_date": date(2022, 12, 18),
            "home_team_id": 10,
            "away_team_id": 20,
            "home_score": 2,
            "away_score": 2,
            "kick_off": "17:00:00.000",
        }
    ]
    rows["teams"] = [{"team_id": 10, "team_name": "A"}, {"team_id": 20, "team_name": "B"}]
    rows["players"] = [
        {"player_id": p, "player_name": f"Player {p}"} for p in (100, 101, 102, 200, 201)
    ]
    rows["lineups"] = [
        {"match_id": 1, "team_id": t, "player_id": p}
        for t, p in [(10, 100), (10, 101), (10, 102), (20, 200), (20, 201)]
    ]

    def position(
        player,
        team,
        start="00:00",
        fp=1,
        end=None,
        tp=None,
        pos=1,
        reason="Starting XI",
        end_reason="Final Whistle",
    ):
        rows["player_positions"].append(
            {
                "match_id": 1,
                "team_id": team,
                "player_id": player,
                "position_id": pos,
                "position_name": f"Position {pos}",
                "from_time": start,
                "from_period": fp,
                "to_time": end,
                "to_period": tp,
                "start_reason": reason,
                "end_reason": end_reason,
            }
        )

    position(100, 10, end="60:00", tp=2, end_reason="Substitution - Off (Tactical)")
    position(100, 10, start="10:00", pos=2, reason="Tactical Shift")  # Stale open overlap.
    position(101, 10, start="60:00", fp=2, pos=3, reason="Substitution - On (Tactical)")
    position(200, 20)
    position(201, 20, pos=2)  # Open lineup interval must stop at the red-card event.

    def event(
        eid, team=10, player=None, period=1, typ="Pass", idx=1, clock="00:01:00.000", raw=None
    ):
        rows["events"].append(
            {
                "event_id": eid,
                "match_id": 1,
                "team_id": team,
                "player_id": player,
                "period": period,
                "event_type": typ,
                "event_type_id": {"Pass": 30, "Shot": 16}.get(typ, 34),
                "event_index": idx,
                "event_timestamp": clock,
                "minute": 1,
                "second": 0,
                "competition_id": 43,
                "season_id": 106,
                "original_record": json.dumps(raw or {}),
            }
        )

    for period, clock in [
        (1, "00:51:00.000"),
        (2, "00:51:00.000"),
        (3, "00:17:00.000"),
        (4, "00:18:00.000"),
        (5, "00:05:00.000"),
    ]:
        event(f"end{period}", period=period, typ="Half End", idx=100 + period, clock=clock)
    event("sub", player=100, period=2, typ="Substitution", clock="00:15:00.000")
    event(
        "red",
        team=20,
        player=201,
        typ="Bad Behaviour",
        clock="00:30:00.000",
        raw={"bad_behaviour": {"card": {"name": "Red Card"}}},
    )
    event("own", player=100, typ="Own Goal Against", idx=25)
    event("own-mirror", team=20, typ="Own Goal For", idx=26)

    def shot(eid, player, team, period, xg, outcome="Goal", idx=11):
        event(eid, team, player, period, "Shot", idx)
        rows["shots"].append(
            {
                "event_id": eid,
                "match_id": 1,
                "team_id": team,
                "player_id": player,
                "xg": xg,
                "shot_outcome": outcome,
                "is_goal": outcome == "Goal",
            }
        )

    shot("goal", 100, 10, 1, 0.3)
    shot("saved", 100, 10, 1, 0.7, "Saved to Post", 21)
    shot("et-penalty", 101, 10, 3, 0.8, idx=30)
    rows["shots"][-1]["shot_type"] = "Penalty"
    shot("et-goal", 200, 20, 4, 0.4, idx=40)
    for eid, team, player in [("so-a1", 10, 101), ("so-a2", 10, 101), ("so-b1", 20, 200)]:
        shot(eid, player, team, 5, 0.8, idx=60)
    for eid, linked, assist, key, completed, period, idx in [
        ("both", "goal", True, True, True, 1, 10),
        ("key", "saved", False, True, True, 1, 20),
        ("incomplete", None, False, False, False, 1, 22),
        ("shootout-pass", None, False, False, True, 5, 23),
    ]:
        event(eid, player=100, period=period, idx=idx)
        rows["passes"].append(
            {
                "event_id": eid,
                "match_id": 1,
                "team_id": 10,
                "player_id": 100,
                "assisted_shot_id": linked,
                "is_goal_assist": assist,
                "is_shot_assist": key,
                "is_completed": completed,
            }
        )
    frames = {}
    for name, records in rows.items():
        ddl = ", ".join(part.replace(":", " ") for part in CONTRACTS[name][0].split())
        ddl += ", source_file string, original_record string"
        for record in records:
            record.setdefault("source_file", "fixture.json")
            record.setdefault("original_record", "{}")
        frames[name] = spark.createDataFrame(records, ddl)
    return frames
