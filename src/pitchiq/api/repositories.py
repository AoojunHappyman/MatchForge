"""Parameterized SQLAlchemy queries; no SQL or metrics supplied by clients."""

import math

import sqlalchemy as sa
from fastapi import HTTPException

from pitchiq.api.enrichment import decorate
from pitchiq.warehouse.mappings import CONTRACTS, PUBLICATIONS, TABLES


def predicates(table, filters):
    values = filters.model_dump(exclude_none=True)
    clauses = []
    dimensions = table.name in ("dim_players", "dim_teams")
    membership = TABLES[
        "fact_player_tournament_stats"
        if table.name == "dim_players"
        else "fact_team_tournament_stats"
    ]
    member_clauses = []
    for field in ("competition_id", "season_id", "team_id", "player_id"):
        if field not in values:
            continue
        if field in table.c:
            clauses.append(table.c[field] == values[field])
        elif dimensions and field in membership.c:
            member_clauses.append(membership.c[field] == values[field])
        elif table.name == "dim_matches" and field == "team_id":
            clauses.append(
                sa.or_(table.c.home_team_id == values[field], table.c.away_team_id == values[field])
            )
        elif table.name == "dim_matches" and field == "player_id":
            pm = TABLES["fact_player_match_stats"]
            clauses.append(
                sa.exists(
                    sa.select(1).where(
                        pm.c.match_id == table.c.match_id, pm.c.player_id == values[field]
                    )
                )
            )
        else:
            raise HTTPException(422, f"{field} is not applicable to this resource")
    for param, col in (
        ("min_minutes", "minutes_played"),
        ("min_passes", "passes_attempted"),
        ("position", "position_name" if "position_name" in table.c else "primary_position"),
    ):
        if param not in values:
            continue
        target = (
            table if col in table.c else membership if dimensions and col in membership.c else None
        )
        if target is None:
            raise HTTPException(422, f"{param} is not applicable to this resource")
        expr = (
            target.c[col] == values[param]
            if param == "position"
            else target.c[col] >= values[param]
        )
        (clauses if target is table else member_clauses).append(expr)
    if member_clauses:
        key = "player_id" if table.name == "dim_players" else "team_id"
        clauses.append(
            sa.exists(sa.select(1).where(membership.c[key] == table.c[key], *member_clauses))
        )
    if filters.search:
        cols = [c for c in table.c if c.name.endswith("_name")]
        if not cols:
            raise HTTPException(422, "search is not applicable to this resource")
        clauses.append(sa.or_(*[c.icontains(filters.search, autoescape=True) for c in cols]))
    if filters.stage:
        if "competition_stage" not in table.c:
            raise HTTPException(422, "stage is only applicable to matches")
        clauses.append(table.c.competition_stage == filters.stage)
    return clauses


def collection(engine, name, filters, fixed=None):
    table = TABLES[name]
    clauses = predicates(table, filters)
    for col, value in (fixed or {}).items():
        clauses.append(table.c[col] == value)
    sort = filters.sort_by or CONTRACTS[name]["keys"][0]
    if sort not in table.c:
        raise HTTPException(422, "Unsupported sort_by")
    order = table.c[sort].desc() if filters.sort_order == "desc" else table.c[sort].asc()
    ordering = [
        order.nulls_last(),
        *[table.c[k].asc() for k in CONTRACTS[name]["keys"] if k != sort],
    ]
    with engine.connect() as conn:
        total = conn.scalar(sa.select(sa.func.count()).select_from(table).where(*clauses))
        rows = (
            conn.execute(
                sa.select(table)
                .where(*clauses)
                .order_by(*ordering)
                .offset((filters.page - 1) * filters.page_size)
                .limit(filters.page_size)
            )
            .mappings()
            .all()
        )
        rows = decorate(conn, rows)
    return {
        "data": rows,
        "pagination": {
            "page": filters.page,
            "page_size": filters.page_size,
            "total": total,
            "total_pages": math.ceil(total / filters.page_size),
        },
    }


def resource(engine, name, key, value):
    table = TABLES[name]
    with engine.connect() as conn:
        row = conn.execute(sa.select(table).where(table.c[key] == value)).mappings().first()
        if row is not None:
            row = decorate(conn, [row])[0]
    if row is None:
        raise HTTPException(404, "Resource not found")
    return {"data": row}


def metadata(engine):
    with engine.connect() as conn:
        rows = (
            conn.execute(
                sa.select(PUBLICATIONS).order_by(
                    PUBLICATIONS.c.competition_id, PUBLICATIONS.c.season_id
                )
            )
            .mappings()
            .all()
        )
    return {
        "data": {
            "api_version": "v1",
            "metric_source": "validated Gold Parquet",
            "publications": rows,
        }
    }


def overview(engine, filters):
    # Aggregate published Gold values; never redefine their football formulas.
    if any(
        getattr(filters, k) is not None
        for k in (
            "team_id",
            "player_id",
            "position",
            "min_minutes",
            "min_passes",
            "search",
            "sort_by",
            "stage",
        )
    ):
        raise HTTPException(422, "Overview supports competition_id and season_id")
    with engine.connect() as conn:
        counts = {}
        for key, name, id_col in (
            ("matches", "dim_matches", "match_id"),
            ("teams", "fact_team_tournament_stats", "team_id"),
            ("players", "fact_player_tournament_stats", "player_id"),
        ):
            table = TABLES[name]
            counts[key] = conn.scalar(
                sa.select(sa.func.count(sa.distinct(table.c[id_col]))).where(
                    *predicates(table, filters)
                )
            )
        team = TABLES["fact_team_tournament_stats"]
        totals = (
            conn.execute(
                sa.select(
                    sa.func.sum(team.c.goals_for).label("goals"),
                    sa.func.sum(team.c.xg).label("xg"),
                    sa.func.sum(team.c.shots).label("shots"),
                ).where(*predicates(team, filters))
            )
            .mappings()
            .one()
        )
        counts.update(totals)
        counts["players_indexed"] = conn.scalar(
            sa.select(sa.func.count()).select_from(TABLES["dim_players"])
        )
    return {"data": counts}
