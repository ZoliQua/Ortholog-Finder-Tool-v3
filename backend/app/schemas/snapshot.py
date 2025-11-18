from datetime import datetime

from pydantic import BaseModel

from app.schemas.analysis import AnalysisRequest


class SnapshotCreate(BaseModel):
    title: str
    description: str | None = None


class SnapshotCreateFromAnalysis(BaseModel):
    """Create a snapshot by running an analysis and saving the result."""
    title: str
    description: str | None = None
    query: AnalysisRequest


class SnapshotResponse(BaseModel):
    id: int
    title: str
    description: str | None
    created_at: datetime
    query_parameters: dict
    api_versions: dict
    database_versions: dict
    organism_ids: list
    result_data: dict
    venn_data: dict | None = None
    export_hash: str | None = None
    is_published: bool

    model_config = {"from_attributes": True}


class SnapshotListResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    created_at: datetime
    is_published: bool
    export_hash: str | None = None
    organism_ids: list = []

    model_config = {"from_attributes": True}
