"""Isolated PostgreSQL integration tests; enable MATCHFORGE_TEST_DATABASE=1."""

import os
import runpy
from datetime import date
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.exc import DBAPIError

from pitchiq.api.database import create_api_engine
from pitchiq.api.main import create_app
from pitchiq.warehouse.loader import publish, stage_frames
from pitchiq.warehouse.mappings import CONTRACTS, TABLES
from pitchiq.warehouse.settings import DatabaseSettings
from pitchiq.warehouse.validators import validate_frame

pytestmark = pytest.mark.skipif(
    os.getenv("MATCHFORGE_TEST_DATABASE") != "1",
    reason="Requires dedicated local PostgreSQL and JDBC driver",
)


def snapshot(engine):
    with engine.connect() as conn:
        return {
            n: [
                dict(r)
                for r in conn.execute(
                    sa.select(t).order_by(*[t.c[k] for k in CONTRACTS[n]["keys"]])
                ).mappings()
            ]
            for n, t in TABLES.items()
        }


def fixture_frames(spark):
    data = {
        "dim_competitions": [
            {
                "competition_id": 43,
                "season_id": 106,
                "competition_name": "Cup",
                "season_name": "2022",
            }
        ],
        "dim_teams": [{"team_id": 10, "team_name": "A"}, {"team_id": 20, "team_name": "B"}],
        "dim_players": [
            {"player_id": 100, "player_name": "Alpha"},
            {"player_id": 200, "player_name": "Beta"},
        ],
        "dim_matches": [
            {
                "match_id": 1,
                "competition_id": 43,
                "season_id": 106,
                "match_date": date(2022, 12, 18),
                "home_team_id": 10,
                "away_team_id": 20,
                "home_score": 1,
                "away_score": 0,
            }
        ],
    }
    for name, spec in CONTRACTS.items():
        if not name.startswith("fact_"):
            continue
        data[name] = []
        for team, player, label in ((10, 100, "Alpha"), (20, 200, "Beta")):
            row = {c: (0 if typ == "bigint" else None) for c, typ in spec["columns"].items()}
            row.update(
                competition_id=43,
                season_id=106,
                team_id=team,
                player_id=player,
                match_id=1,
                match_date=date(2022, 12, 18),
                opponent_team_id=30 - team,
                player_name=label,
                team_name="A" if team == 10 else "B",
                minutes_played=200.0,
                passes_attempted=2,
                passes_completed=1,
                pass_completion_pct=50.0,
                xg=0.12345678912345678,
                xa=None,
                xga=0.12345678912345678,
                goals=1 if team == 10 else 0,
                appearances=1,
                matches_played=1,
                position_name="Forward",
                primary_position="Forward",
            )
            data[name].append({c: row.get(c) for c in spec["columns"]})
    return {
        name: spark.createDataFrame(
            [{c: row.get(c) for c in spec["columns"]} for row in data[name]],
            ", ".join(f"{c} {typ}" for c, typ in spec["columns"].items()),
        )
        for name, spec in CONTRACTS.items()
    }


@pytest.fixture(scope="module")
def warehouse(spark):
    original = DatabaseSettings.from_env()
    admin = original.engine().execution_options(isolation_level="AUTOCOMMIT")
    test_name = "matchforge_test_" + uuid4().hex[:12]
    with admin.connect() as conn:
        conn.execute(sa.text(f'CREATE DATABASE "{test_name}"'))
    previous = os.environ.get("DATABASE_NAME")
    os.environ["DATABASE_NAME"] = test_name
    settings = DatabaseSettings.from_env()
    engine = settings.engine()
    stage = "stage_test"
    try:
        cfg = Config("alembic.ini")
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            assert conn.scalar(sa.text("SELECT version_num FROM alembic_version")) == "0002"
        runpy.run_path("scripts/setup_api_role.py")["main"]()
        frames = fixture_frames(spark)
        counts = stage_frames(spark, engine, settings, frames, stage)
        assert counts["fact_player_match_stats"] == 2
        publish(
            engine, stage, {(43, 106)}, {"run_id": "fixture", "source_revision": "a" * 40}, "one"
        )
        yield engine, settings, frames, stage
    finally:
        engine.dispose()
        if previous is None:
            os.environ.pop("DATABASE_NAME", None)
        else:
            os.environ["DATABASE_NAME"] = previous
        with admin.connect() as conn:
            conn.execute(sa.text(f'DROP DATABASE "{test_name}" WITH (FORCE)'))
        admin.dispose()


def test_migrations_jdbc_idempotency_and_null_precision(warehouse):
    engine, _, _, stage = warehouse
    before = snapshot(engine)
    publish(engine, stage, {(43, 106)}, {"run_id": "fixture", "source_revision": "a" * 40}, "two")
    assert snapshot(engine) == before
    row = before["fact_player_match_stats"][0]
    assert row["xa"] is None
    assert row["xg"] == 0.12345678912345678


def test_invalid_schema_and_duplicate_rejected(warehouse):
    _, _, frames, _ = warehouse
    name = "dim_players"
    with pytest.raises(ValueError, match="schema mismatch"):
        validate_frame(name, frames[name].drop("player_name"))
    with pytest.raises(ValueError, match="Duplicate"):
        validate_frame(name, frames[name].union(frames[name]))


def test_fk_failure_rolls_back_deletions(warehouse):
    engine, _, _, stage = warehouse
    before = snapshot(engine)
    with engine.begin() as conn:
        conn.execute(
            sa.text(f"UPDATE {stage}.fact_player_match_stats SET player_id=999 WHERE player_id=100")
        )
    try:
        with pytest.raises(DBAPIError):
            publish(
                engine, stage, {(43, 106)}, {"run_id": "bad", "source_revision": "a" * 40}, "bad"
            )
        assert snapshot(engine) == before
    finally:
        with engine.begin() as conn:
            conn.execute(
                sa.text(
                    f"UPDATE {stage}.fact_player_match_stats SET player_id=100 WHERE player_id=999"
                )
            )


def test_scope_replacement_stale_and_outside_preservation(warehouse):
    engine, _, _, stage = warehouse
    with engine.begin() as conn:
        # Independent competition-season sharing global player/team dimensions.
        for name, table in TABLES.items():
            if "competition_id" not in table.c:
                continue
            cols = list(table.c.keys())
            selections = [
                "44" if c == "competition_id" else "2" if c == "match_id" else c for c in cols
            ]
            conn.execute(
                sa.text(
                    f"INSERT INTO {name} ({', '.join(cols)}) "
                    f"SELECT {', '.join(selections)} FROM {name} "
                    "WHERE competition_id=43"
                )
            )
        conn.execute(sa.text(f"DELETE FROM {stage}.fact_player_match_stats WHERE player_id=200"))
    before = snapshot(engine)
    try:
        publish(
            engine, stage, {(43, 106)}, {"run_id": "fixture", "source_revision": "a" * 40}, "scope"
        )
        after = snapshot(engine)
        assert len([r for r in after["fact_player_match_stats"] if r["competition_id"] == 43]) == 1
        for name in CONTRACTS:
            assert [r for r in before[name] if r.get("competition_id") == 44] == [
                r for r in after[name] if r.get("competition_id") == 44
            ]
    finally:
        with engine.begin() as conn:
            conn.execute(
                sa.text(
                    f"INSERT INTO {stage}.fact_player_match_stats "
                    "SELECT * FROM fact_player_match_stats WHERE false"
                )
            )
            # Restore removed row from outside scope without changing its metric values.
            cols = list(TABLES["fact_player_match_stats"].c.keys())
            selections = [
                "43" if c == "competition_id" else "1" if c == "match_id" else c for c in cols
            ]
            conn.execute(
                sa.text(
                    f"INSERT INTO {stage}.fact_player_match_stats "
                    f"SELECT {', '.join(selections)} FROM fact_player_match_stats "
                    "WHERE competition_id=44 AND player_id=200"
                )
            )
        publish(
            engine,
            stage,
            {(43, 106)},
            {"run_id": "fixture", "source_revision": "a" * 40},
            "restore",
        )
        with engine.begin() as conn:
            for name, table in reversed(list(TABLES.items())):
                if "competition_id" in table.c:
                    conn.execute(table.delete().where(table.c.competition_id == 44))


@pytest.fixture
def client(warehouse):
    engine = create_api_engine()
    try:
        with TestClient(create_app(engine)) as client:
            yield client
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/api/v1/metadata",
        "/api/v1/competitions",
        "/api/v1/competitions/43/seasons",
        "/api/v1/players",
        "/api/v1/players/100",
        "/api/v1/players/100/stats",
        "/api/v1/players/100/matches",
        "/api/v1/teams",
        "/api/v1/teams/10",
        "/api/v1/teams/10/stats",
        "/api/v1/teams/10/matches",
        "/api/v1/matches",
        "/api/v1/matches/1",
        "/api/v1/matches/1/players",
        "/api/v1/matches/1/teams",
        "/api/v1/analytics/overview",
        "/api/v1/analytics/player-leaderboard",
        "/api/v1/analytics/team-leaderboard",
        "/docs",
        "/openapi.json",
    ],
)
def test_all_endpoints(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize(
    "query",
    [
        "page=0",
        "page_size=101",
        "page_size=0",
        "sort_order=sideways",
        "competition_id=-1",
        "min_minutes=-1",
        "min_passes=-1",
        "sort_by=goals;DROP TABLE dim_players",
        "unknown=yes",
        "min_minutes=NaN",
        "min_minutes=Infinity",
    ],
)
def test_invalid_parameters(client, query):
    assert client.get("/api/v1/analytics/player-leaderboard?" + query).status_code == 422


def test_api_filters_pagination_nulls_missing(client):
    base = "/api/v1/analytics/player-leaderboard"
    first = client.get(base + "?page_size=1").json()
    second = client.get(base + "?page_size=1&page=2").json()
    assert first["pagination"]["total"] == 2
    assert first["data"][0]["player_id"] != second["data"][0]["player_id"]
    assert first["data"][0]["xa"] is None
    assert client.get(base + "?page=100").json()["data"] == []
    assert client.get(base + "?min_minutes=201").json()["data"] == []
    assert client.get(base + "?min_passes=3").json()["data"] == []
    assert client.get(base + "?team_id=10&position=Forward").json()["pagination"]["total"] == 1
    assert client.get(base + "?competition_id=999").json()["data"] == []
    assert client.get("/api/v1/players?search=Alpha&team_id=10").json()["pagination"]["total"] == 1
    assert client.get("/api/v1/players?search=%27%20OR%201=1--").json()["data"] == []
    assert client.get("/api/v1/matches?team_id=20&player_id=100").json()["pagination"]["total"] == 1
    assert client.get("/api/v1/players/999").status_code == 404
    assert client.get("/api/v1/players/999/stats").status_code == 404
    assert client.get("/api/v1/matches/0").status_code == 422


def test_api_role_cannot_write(warehouse):
    engine = create_api_engine()
    try:
        with engine.connect() as conn, pytest.raises(DBAPIError):
            conn.execute(sa.text("DELETE FROM dim_players"))
    finally:
        engine.dispose()


def test_media_primary_verified_only_and_idempotency(warehouse, client):
    from pitchiq.media.enrich import upsert_asset
    from pitchiq.media.models import MEDIA

    engine = warehouse[0]
    values = dict(
        player_id=100,
        external_entity_id="Q1",
        asset_type="portrait",
        image_url="https://upload.wikimedia.org/wikipedia/commons/a/a.jpg",
        source_url="https://commons.wikimedia.org/wiki/File:A.jpg",
        license="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        attribution="Test author",
        author="Test author",
        verification_status="verified",
        is_primary=True,
    )
    try:
        with engine.begin() as conn:
            assert upsert_asset(conn, "player", values)
            assert not upsert_asset(conn, "player", values)
        response = client.get("/api/v1/players/100").json()["data"]
        assert response["media"]["license"] == "CC BY 4.0"
        with engine.begin() as conn:
            conn.execute(MEDIA["player"].update().values(verification_status="pending_review"))
        assert client.get("/api/v1/players/100").json()["data"]["media"] is None
    finally:
        with engine.begin() as conn:
            conn.execute(MEDIA["player"].delete())


def test_additive_options_lab_and_stage_validation(client):
    assert client.get("/api/v1/analytics/options").json()["data"]["positions"] == ["Forward"]
    lab = client.get("/api/v1/metadata/data-lab").json()["data"]
    assert lab["runs"] == []  # Fixture publication has no genuine reports.
    assert lab["benchmarks"] == []
    assert client.get("/api/v1/players?stage=Final").status_code == 422
    assert client.get("/api/v1/matches?stage=Final").json()["data"] == []
