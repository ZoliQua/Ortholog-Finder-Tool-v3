from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    organism_codes: list[str] = Field(..., min_length=2, max_length=10)
    go_terms: list[str] | None = None  # e.g. ["GO:0008361"]
    preset_slug: str | None = None  # e.g. "cell_size"
    stringency: int = Field(default=2, ge=2, le=5)  # maps to query levels 2-5
    hit_threshold: int = Field(default=2, ge=1)  # minimum species with GO hits


class OrthologGroupResult(BaseModel):
    group_id: str
    source: str
    proteins: dict[str, list[str]]  # {organism_code: [uniprot_ids]}
    conservation_score: float
    is_conserved_core: bool
    is_novel_prediction: bool
    predicted_species: list[str] | None = None
    pathway_annotations: dict[str, list[str]] | None = None  # {organism_code: [pathway_names]}


class VennData(BaseModel):
    intersections: dict[str, int]  # {"SC,SP": 42, "SC,SP,HS": 15, ...}
    species_labels: dict[str, str]  # {"sc": "S.cerevisiae", ...}
    total_groups: int


class AnalysisResponse(BaseModel):
    query: AnalysisRequest
    total_groups: int
    conserved_core_count: int
    novel_prediction_count: int
    ortholog_groups: list[OrthologGroupResult]
    venn_data: VennData
    statistics: dict
