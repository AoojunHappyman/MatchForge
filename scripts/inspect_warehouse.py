"""Inspect actual PostgreSQL, compare repeat loads, and benchmark a running API."""

import argparse
import hashlib
import json
import statistics
import time
from pathlib import Path

import requests
import sqlalchemy as sa

from pitchiq.utils.logger import write_json
from pitchiq.warehouse.mappings import CONTRACTS, TABLES
from pitchiq.warehouse.settings import DatabaseSettings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--save-baseline", action="store_true")
    parser.add_argument("--compare-baseline", action="store_true")
    parser.add_argument("--api-url")
    args = parser.parse_args()
    engine = DatabaseSettings.from_env().engine()
    report = {"tables": {}, "status": "PASS"}
    hashes = {}
    try:
        with engine.connect() as conn:
            report["postgres_version"] = conn.scalar(sa.text("SHOW server_version"))
            for name, table in TABLES.items():
                rows = [
                    dict(r)
                    for r in conn.execute(
                        sa.select(table).order_by(*[table.c[k] for k in CONTRACTS[name]["keys"]])
                    ).mappings()
                ]
                serialized = json.dumps(rows, sort_keys=True, default=str, allow_nan=False)
                hashes[name] = hashlib.sha256(serialized.encode()).hexdigest()
                report["tables"][name] = {"rows": len(rows), "sha256": hashes[name]}
            report["totals"] = dict(
                conn.execute(
                    sa.text(
                        "SELECT sum(goals_for) AS goals, sum(own_goals) AS own_goals, "
                        "sum(shots) AS shots, sum(xg) AS xg, sum(passes_attempted) AS passes "
                        "FROM fact_team_match_stats"
                    )
                )
                .mappings()
                .one()
            )
            report["foreign_keys"] = conn.scalar(
                sa.text(
                    "SELECT count(*) FROM pg_constraint WHERE contype='f' "
                    "AND connamespace='public'::regnamespace"
                )
            )
            report["unvalidated_constraints"] = conn.scalar(
                sa.text(
                    "SELECT count(*) FROM pg_constraint WHERE NOT convalidated "
                    "AND connamespace='public'::regnamespace"
                )
            )
            assert report["unvalidated_constraints"] == 0
            player = conn.scalar(sa.text("SELECT min(player_id) FROM fact_player_match_stats"))
            team = conn.scalar(sa.text("SELECT min(team_id) FROM dim_teams"))
            match = conn.scalar(sa.text("SELECT min(match_id) FROM dim_matches"))
            competition = conn.scalar(sa.text("SELECT min(competition_id) FROM dim_competitions"))
        baseline = Path("reports/warehouse/baseline.json")
        if args.save_baseline:
            baseline.parent.mkdir(parents=True, exist_ok=True)
            with baseline.open("x") as f:
                json.dump(hashes, f, indent=2)
        if args.compare_baseline:
            expected = json.loads(baseline.read_text())
            assert hashes == expected, "Database contents changed on repeated load"
            report["repeat_equality"] = "PASS: exact canonical hashes, all eight tables"
        if args.api_url:
            paths = [
                "/health",
                "/api/v1/metadata",
                "/api/v1/competitions",
                f"/api/v1/competitions/{competition}/seasons",
                "/api/v1/players",
                f"/api/v1/players/{player}",
                f"/api/v1/players/{player}/stats",
                f"/api/v1/players/{player}/matches",
                "/api/v1/teams",
                f"/api/v1/teams/{team}",
                f"/api/v1/teams/{team}/stats",
                f"/api/v1/teams/{team}/matches",
                "/api/v1/matches",
                f"/api/v1/matches/{match}",
                f"/api/v1/matches/{match}/players",
                f"/api/v1/matches/{match}/teams",
                "/api/v1/analytics/overview",
                "/api/v1/analytics/player-leaderboard",
                "/api/v1/analytics/team-leaderboard",
                "/docs",
                "/openapi.json",
            ]
            report["endpoints"] = {}
            with requests.Session() as session:
                for path in paths:
                    tick = time.perf_counter()
                    result = session.get(args.api_url + path, timeout=30)
                    assert result.status_code == 200, (path, result.status_code)
                    report["endpoints"][path] = {
                        "status": result.status_code,
                        "elapsed_ms": (time.perf_counter() - tick) * 1000,
                    }
                report["benchmarks"] = {}
                for path in (
                    "/api/v1/analytics/player-leaderboard?competition_id=43&season_id=106",
                    "/api/v1/players/5503/matches",
                    "/api/v1/analytics/overview",
                ):
                    samples = []
                    for _ in range(10):
                        tick = time.perf_counter()
                        result = session.get(args.api_url + path, timeout=30)
                        result.raise_for_status()
                        samples.append((time.perf_counter() - tick) * 1000)
                    report["benchmarks"][path] = {
                        "samples": 10,
                        "median_ms": statistics.median(samples),
                        "max_ms": max(samples),
                    }
                report["messi"] = session.get(
                    args.api_url + "/api/v1/players/5503/stats", timeout=30
                ).json()
        target = Path("reports/warehouse/inspection.json")
        write_json(target, report)
        print(json.dumps(report, indent=2, default=str))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
