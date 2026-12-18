from typing import Literal

from pydantic import Field

from app.schemas.common import CamelModel
from app.schemas.parcel import CoordinateOut

GraphStatusName = Literal["ready", "updating", "failed", "missing"]


class DepotInfoOut(CamelModel):
    configured: bool
    name: str | None = None
    address: str | None = None
    coordinate: CoordinateOut | None = None
    graph_status: GraphStatusName | None = None
    graph_error: str | None = None


class DepotUpdate(CamelModel):
    name: str = Field(max_length=500)
    address: str = Field(max_length=500)
