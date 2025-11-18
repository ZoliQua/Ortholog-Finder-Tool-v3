from pydantic import BaseModel

from app.schemas.organism import OrganismResponse


class ProteinBase(BaseModel):
    uniprot_accession: str
    gene_name: str | None = None
    protein_name: str | None = None


class ProteinResponse(ProteinBase):
    id: int
    organism: OrganismResponse | None = None

    model_config = {"from_attributes": True}


class ProteinSearchRequest(BaseModel):
    query: str
    organism_codes: list[str] | None = None
    limit: int = 50
