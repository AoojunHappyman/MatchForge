"""Versioned source contracts and SQLAlchemy metadata, shared with the API."""

import json
from pathlib import Path

import sqlalchemy as sa

CONTRACTS = json.loads(Path(__file__).with_name("schema_v1.json").read_text())
metadata = sa.MetaData()
TYPES = {
    "int": sa.Integer,
    "bigint": sa.BigInteger,
    "double": sa.Double,
    "boolean": sa.Boolean,
    "date": sa.Date,
    "string": sa.Text,
}
TABLES = {}
for name, spec in CONTRACTS.items():
    TABLES[name] = sa.Table(
        name,
        metadata,
        *[
            sa.Column(
                col,
                TYPES[typ](),
                primary_key=col in spec["keys"],
                nullable=False if col in spec["keys"] else True,
            )
            for col, typ in spec["columns"].items()
        ],
    )


def fk(table, local, target, remote):
    TABLES[table].append_constraint(
        sa.ForeignKeyConstraint(local, [f"{target}.{c}" for c in remote])
    )


fk(
    "dim_matches",
    ["competition_id", "season_id"],
    "dim_competitions",
    ["competition_id", "season_id"],
)
for side in ("home", "away"):
    fk("dim_matches", [f"{side}_team_id"], "dim_teams", ["team_id"])
TABLES["dim_matches"].append_constraint(
    sa.UniqueConstraint("match_id", "competition_id", "season_id")
)
for name, table in TABLES.items():
    if not name.startswith("fact_"):
        continue
    fk(name, ["competition_id", "season_id"], "dim_competitions", ["competition_id", "season_id"])
    fk(name, ["team_id"], "dim_teams", ["team_id"])
    if "player_id" in table.c:
        fk(name, ["player_id"], "dim_players", ["player_id"])
    if "match_id" in table.c:
        fk(
            name,
            ["match_id", "competition_id", "season_id"],
            "dim_matches",
            ["match_id", "competition_id", "season_id"],
        )
        fk(name, ["opponent_team_id"], "dim_teams", ["team_id"])
    for col in table.c:
        if col.name.endswith("_id"):
            col.nullable = False
        if isinstance(col.type, sa.Double):
            table.append_constraint(
                sa.CheckConstraint(
                    f'"{col.name}" IS NULL OR ("{col.name}" > \'-Infinity\'::float8 '
                    f"AND \"{col.name}\" < 'Infinity'::float8)",
                    name=f"ck_{name}_{col.name}_finite",
                )
            )
    for col in (
        "minutes_played",
        "shots",
        "shots_on_target",
        "passes_attempted",
        "passes_completed",
        "goals",
        "own_goals",
        "xg",
        "xa",
        "xga",
    ):
        if col in table.c:
            table.append_constraint(sa.CheckConstraint(f"{col} >= 0"))
    table.append_constraint(sa.CheckConstraint("passes_completed <= passes_attempted"))
    table.append_constraint(sa.CheckConstraint("shots_on_target <= shots"))
    table.append_constraint(sa.CheckConstraint("pass_completion_pct BETWEEN 0 AND 100"))
    sa.Index(f"ix_{name}_scope_team", table.c.competition_id, table.c.season_id, table.c.team_id)
    if "player_id" in table.c:
        sa.Index(
            f"ix_{name}_player_scope", table.c.player_id, table.c.competition_id, table.c.season_id
        )
sa.Index(
    "ix_matches_scope_date",
    TABLES["dim_matches"].c.competition_id,
    TABLES["dim_matches"].c.season_id,
    TABLES["dim_matches"].c.match_date,
)
for entity in ("players", "teams"):
    sa.Index(f"ix_{entity}_name", TABLES[f"dim_{entity}"].c[f"{entity[:-1]}_name"])
PUBLICATIONS = sa.Table(
    "warehouse_publications",
    metadata,
    sa.Column("competition_id", sa.Integer, primary_key=True),
    sa.Column("season_id", sa.Integer, primary_key=True),
    sa.Column("run_id", sa.Text, nullable=False),
    sa.Column("gold_run_id", sa.Text, nullable=False),
    sa.Column("source_revision", sa.Text, nullable=False),
    sa.Column("published_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
)
