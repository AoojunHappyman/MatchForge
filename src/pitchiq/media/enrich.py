"""Run: python -m pitchiq.media.enrich --mapping config/media.json."""

import argparse
import hashlib
import json
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from pitchiq.media.models import MEDIA
from pitchiq.media.provider import Wikimedia
from pitchiq.warehouse.mappings import TABLES
from pitchiq.warehouse.settings import DatabaseSettings


def normalized(value):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", value.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def resolve_player(provider, mapping, row):
    if normalized(row["player_name"]) != normalized(mapping["statsbomb_name"]):
        raise ValueError("Warehouse identity changed; review mapping")
    entity = provider.entity(mapping["qid"])
    names = [x["value"] for x in entity.get("labels", {}).values()]
    names += [x["value"] for values in entity.get("aliases", {}).values() for x in values]
    if normalized(mapping["external_name"]) not in {normalized(x) for x in names}:
        raise ValueError("External name not verified")
    countries = [
        x["mainsnak"].get("datavalue", {}).get("value", {}).get("id")
        for x in entity.get("claims", {}).get("P27", [])
    ]
    if mapping["country_qid"] not in countries or row["team_name"] != mapping["team_name"]:
        raise ValueError("Nationality/team mismatch")
    images = entity.get("claims", {}).get("P18", [])
    if not images:
        raise ValueError("No verified image claim")
    return mapping.get("filename") or images[0]["mainsnak"]["datavalue"]["value"]


def upsert_asset(conn, kind, values):
    table = MEDIA[kind]
    key = f"{kind}_id"
    media_id = hashlib.sha256(
        f"{kind}:{values[key]}:{values['asset_type']}:{values['source_url']}".encode()
    ).hexdigest()
    old = conn.execute(sa.select(table).where(table.c.media_id == media_id)).mappings().first()
    # Exact reruns leave timestamps and contents unchanged.
    if old and all(old[k] == v for k, v in values.items()):
        return False
    conn.execute(
        table.update()
        .where(table.c[key] == values[key], table.c.asset_type == values["asset_type"])
        .values(is_primary=False)
    )
    now = datetime.now(UTC)
    data = dict(values, media_id=media_id, verified_at=now, updated_at=now)
    conn.execute(
        insert(table).values(**data).on_conflict_do_update(index_elements=["media_id"], set_=data)
    )
    return True


def run(mapping_path, provider=None):
    config = json.loads(Path(mapping_path).read_text(encoding="utf-8"))
    if config.get("provider", "wikimedia") != "wikimedia":
        raise ValueError("Unsupported provider")
    provider = provider or Wikimedia(interval=config.get("request_interval", 0.25))
    engine = DatabaseSettings.from_env().engine()
    failures, changes = [], 0
    with engine.connect() as conn:
        teams = [dict(r) for r in conn.execute(sa.select(TABLES["dim_teams"])).mappings()]
        players = {
            r["player_id"]: dict(r)
            for r in conn.execute(sa.select(TABLES["fact_player_tournament_stats"])).mappings()
        }
    for kind, items in (("team", teams), ("player", config["players"])):
        for item in items:
            entity_id = item[f"{kind}_id"]
            try:
                if kind == "team":
                    mapping = config["teams"][item["team_name"]]
                    filename = mapping["filename"]
                    extra = {"country_code": mapping["code"], "external_entity_id": mapping["code"]}
                else:
                    filename = resolve_player(provider, item, players[entity_id])
                    extra = {"external_entity_id": item["qid"]}
                values = dict(
                    provider.asset(filename),
                    **extra,
                    **{f"{kind}_id": entity_id},
                    asset_type="flag" if kind == "team" else "portrait",
                    verification_status="verified",
                    is_primary=True,
                )
                with engine.begin() as conn:
                    changes += upsert_asset(conn, kind, values)
            except Exception as exc:
                # Provider failure is isolated to one entity; preserve previous verified assets.
                failures.append({"kind": kind, "id": entity_id, "reason": type(exc).__name__})
    with engine.connect() as conn:
        coverage = {
            kind: conn.scalar(
                sa.select(sa.func.count())
                .select_from(t)
                .where(t.c.is_primary, t.c.verification_status == "verified")
            )
            for kind, t in MEDIA.items()
        }
        indexed_players = conn.scalar(sa.select(sa.func.count()).select_from(TABLES["dim_players"]))
    report = dict(
        coverage=coverage,
        changed=changes,
        unresolved=failures,
        participating_players=len(players),
        indexed_players=indexed_players,
        supported_teams=len(teams),
    )
    Path("reports/media").mkdir(parents=True, exist_ok=True)
    Path("reports/media/coverage.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    engine.dispose()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mapping", default="config/media.json")
    print(json.dumps(run(parser.parse_args().mapping), indent=2))
