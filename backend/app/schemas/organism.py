from pydantic import BaseModel


class OrganismBase(BaseModel):
    code: str
    code_upper: str
    name_short: str
    name_full: str
    taxonomy_id: int
    is_original: bool = False


class OrganismResponse(OrganismBase):
    id: int

    model_config = {"from_attributes": True}
