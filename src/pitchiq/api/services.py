from pitchiq.api import repositories


def entity_collection(engine, entity, entity_id, fact, filters):
    repositories.resource(engine, f"dim_{entity}s", f"{entity}_id", entity_id)
    return repositories.collection(engine, fact, filters, {f"{entity}_id": entity_id})


def leaderboard(engine, kind, filters):
    values = filters.model_dump()
    if kind == "player" and filters.min_minutes is None:
        values["min_minutes"] = 180
    if filters.sort_by is None:
        values.update(sort_by="goals" if kind == "player" else "xg", sort_order="desc")
    return repositories.collection(engine, f"fact_{kind}_tournament_stats", type(filters)(**values))
