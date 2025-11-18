from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.integrations.string_client import string_client

router = APIRouter()


class NetworkRequest(BaseModel):
    identifiers: list[str]
    species_taxid: int
    required_score: int = 400


@router.post("/string")
async def get_string_network(request: NetworkRequest, db: AsyncSession = Depends(get_db)):
    """Get PPI network from STRING for a set of proteins."""
    interactions = await string_client.get_interactions(
        db,
        identifiers=request.identifiers,
        species_taxid=request.species_taxid,
        required_score=request.required_score,
    )
    return {"species_taxid": request.species_taxid, "interaction_count": len(interactions), "interactions": interactions}


@router.post("/string/enrichment")
async def get_string_enrichment(request: NetworkRequest, db: AsyncSession = Depends(get_db)):
    """Get functional enrichment from STRING."""
    enrichments = await string_client.get_enrichment(
        db, identifiers=request.identifiers, species_taxid=request.species_taxid
    )
    return {"enrichment_count": len(enrichments), "enrichments": enrichments}
