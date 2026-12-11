"""Batch media/identity decoration. No football metrics are recomputed."""

import sqlalchemy as sa

from pitchiq.media.models import MEDIA
from pitchiq.media.provider import allowed_url
from pitchiq.warehouse.mappings import TABLES


def decorate(conn, rows):
    rows = [dict(r) for r in rows]
    teams = {
        r[k]
        for r in rows
        for k in ("team_id", "opponent_team_id", "home_team_id", "away_team_id")
        if r.get(k) is not None
    }
    players = {r["player_id"] for r in rows if r.get("player_id") is not None}
    names = {}
    if teams:
        names = dict(
            conn.execute(
                sa.select(TABLES["dim_teams"].c.team_id, TABLES["dim_teams"].c.team_name).where(
                    TABLES["dim_teams"].c.team_id.in_(teams)
                )
            ).all()
        )
    assets = {}
    for kind, ids in (("player", players), ("team", teams)):
        if not ids:
            continue
        table = MEDIA[kind]
        result = conn.execute(
            sa.select(table).where(
                table.c[f"{kind}_id"].in_(ids),
                table.c.is_primary,
                table.c.verification_status == "verified",
                table.c.license.is_not(None),
            )
        ).mappings()
        for asset in result:
            if allowed_url(asset["image_url"], image=True) and allowed_url(asset["source_url"]):
                assets[(kind, asset[f"{kind}_id"], asset["asset_type"])] = dict(asset)
    for row in rows:
        row["media"] = (
            assets.get(("player", row.get("player_id"), "portrait"))
            if "player_id" in row
            else assets.get(("team", row.get("team_id"), "flag"))
        )
        for prefix in ("", "opponent_", "home_", "away_"):
            key = f"{prefix}team_id"
            if key in row:
                row[f"{prefix}team_name"] = names.get(row[key])
                row[f"{prefix}team_media"] = assets.get(("team", row[key], "flag"))
    return rows
