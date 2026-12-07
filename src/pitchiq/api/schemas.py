from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, create_model

from pitchiq.warehouse.mappings import CONTRACTS


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    competition_id: int | None = Field(None, gt=0)
    season_id: int | None = Field(None, gt=0)
    team_id: int | None = Field(None, gt=0)
    player_id: int | None = Field(None, gt=0)
    position: str | None = Field(None, min_length=1, max_length=100)
    min_minutes: float | None = Field(None, ge=0)
    min_passes: int | None = Field(None, ge=0)
    search: str | None = Field(None, min_length=1, max_length=100)
    sort_by: str | None = Field(None, min_length=1, max_length=64)
    sort_order: Literal["asc", "desc"] = "asc"
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class Pagination(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


T = TypeVar("T")


class Collection(BaseModel, Generic[T]):
    data: list[T]
    pagination: Pagination


class Resource(BaseModel, Generic[T]):
    data: T


TYPES = {"int": int, "bigint": int, "double": float, "string": str, "date": date, "boolean": bool}
ROWS = {
    name: create_model(
        name,
        __config__=ConfigDict(allow_inf_nan=False),
        **{
            col: (TYPES[typ] if col in spec["keys"] else TYPES[typ] | None, ...)
            for col, typ in spec["columns"].items()
        },
    )
    for name, spec in CONTRACTS.items()
}


class Publication(BaseModel):
    competition_id: int
    season_id: int
    run_id: str
    gold_run_id: str
    source_revision: str
    published_at: datetime


class Metadata(BaseModel):
    api_version: str
    metric_source: str
    publications: list[Publication]


class Overview(BaseModel):
    matches: int
    teams: int
    players: int
