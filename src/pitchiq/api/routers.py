from typing import Annotated

from fastapi import APIRouter, Path, Query, Request

from pitchiq.api import lab, repositories, services
from pitchiq.api.schemas import ROWS, Collection, Filters, Metadata, Overview, Resource

router = APIRouter(prefix="/api/v1")
FilterQuery = Annotated[Filters, Query()]


@router.get("/analytics/options", tags=["Analytics"])
def options(
    request: Request,
    competition_id: int | None = Query(None, gt=0),
    season_id: int | None = Query(None, gt=0),
):
    return lab.options(
        request.app.state.engine, Filters(competition_id=competition_id, season_id=season_id)
    )


@router.get("/metadata/data-lab", tags=["System"])
def data_lab(
    request: Request,
    competition_id: int | None = Query(None, gt=0),
    season_id: int | None = Query(None, gt=0),
):
    return lab.data_lab(
        request.app.state.engine, Filters(competition_id=competition_id, season_id=season_id)
    )


@router.get("/metadata", response_model=Resource[Metadata], tags=["System"])
def metadata(request: Request):
    return repositories.metadata(request.app.state.engine)


@router.get("/analytics/overview", response_model=Resource[Overview], tags=["Analytics"])
def overview(request: Request, filters: FilterQuery):
    return repositories.overview(request.app.state.engine, filters)


def list_endpoint(name):
    def endpoint(request: Request, filters: FilterQuery):
        return repositories.collection(request.app.state.engine, name, filters)

    return endpoint


def single_endpoint(entity):
    key = f"{entity}_id"

    def endpoint(request: Request, entity_id: Annotated[int, Path(gt=0, alias=key)]):
        return repositories.resource(request.app.state.engine, f"dim_{entity}s", key, entity_id)

    return endpoint


def stats_endpoint(entity, name):
    key = f"{entity}_id"

    def endpoint(
        request: Request, filters: FilterQuery, entity_id: Annotated[int, Path(gt=0, alias=key)]
    ):
        return services.entity_collection(
            request.app.state.engine, entity, entity_id, name, filters
        )

    return endpoint


for entity in ("player", "team", "match"):
    plural = entity + "s" if entity != "match" else "matches"
    dimension = "dim_" + plural
    # Match plural differs from other entity names.
    if entity == "match":

        def match_single(request: Request, match_id: Annotated[int, Path(gt=0)]):
            return repositories.resource(
                request.app.state.engine, "dim_matches", "match_id", match_id
            )

        single = match_single
    else:
        single = single_endpoint(entity)
    router.add_api_route(
        f"/{plural}",
        list_endpoint(dimension),
        response_model=Collection[ROWS[dimension]],
        tags=[plural],
        name=f"list_{plural}",
    )
    router.add_api_route(
        f"/{plural}/{{{entity}_id}}",
        single,
        response_model=Resource[ROWS[dimension]],
        tags=[plural],
        name=f"get_{entity}",
    )
    if entity != "match":
        for suffix, name in (
            ("stats", f"fact_{entity}_tournament_stats"),
            ("matches", f"fact_{entity}_match_stats"),
        ):
            router.add_api_route(
                f"/{plural}/{{{entity}_id}}/{suffix}",
                stats_endpoint(entity, name),
                response_model=Collection[ROWS[name]],
                tags=[plural],
                name=f"{entity}_{suffix}",
            )


def match_children(kind):
    name = f"fact_{kind}_match_stats"

    def endpoint(request: Request, match_id: Annotated[int, Path(gt=0)], filters: FilterQuery):
        repositories.resource(request.app.state.engine, "dim_matches", "match_id", match_id)
        return repositories.collection(
            request.app.state.engine, name, filters, {"match_id": match_id}
        )

    return endpoint


for kind in ("player", "team"):
    router.add_api_route(
        f"/matches/{{match_id}}/{kind}s",
        match_children(kind),
        response_model=Collection[ROWS[f"fact_{kind}_match_stats"]],
        tags=["matches"],
        name=f"match_{kind}s",
    )

router.add_api_route(
    "/competitions",
    list_endpoint("dim_competitions"),
    response_model=Collection[ROWS["dim_competitions"]],
    tags=["competitions"],
)


@router.get(
    "/competitions/{competition_id}/seasons",
    response_model=Collection[ROWS["dim_competitions"]],
    tags=["competitions"],
)
def seasons(request: Request, competition_id: Annotated[int, Path(gt=0)], filters: FilterQuery):
    repositories.resource(
        request.app.state.engine, "dim_competitions", "competition_id", competition_id
    )
    return repositories.collection(
        request.app.state.engine, "dim_competitions", filters, {"competition_id": competition_id}
    )


def leaderboard_endpoint(kind):
    def endpoint(request: Request, filters: FilterQuery):
        return services.leaderboard(request.app.state.engine, kind, filters)

    return endpoint


for kind in ("player", "team"):
    router.add_api_route(
        f"/analytics/{kind}-leaderboard",
        leaderboard_endpoint(kind),
        response_model=Collection[ROWS[f"fact_{kind}_tournament_stats"]],
        tags=["Analytics"],
        name=f"{kind}_leaderboard",
    )
