from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.integrations.reactome_client import reactome_client

router = APIRouter()


@router.get("/reactome/{accession}")
async def get_reactome_pathways(accession: str, db: AsyncSession = Depends(get_db)):
    """Get Reactome pathways for a protein."""
    pathways = await reactome_client.get_pathways_for_protein(db, accession)
    return {"accession": accession, "pathway_count": len(pathways), "pathways": pathways}


@router.get("/reactome/detail/{pathway_id}")
async def get_pathway_detail(pathway_id: str, db: AsyncSession = Depends(get_db)):
    """Get Reactome pathway details."""
    detail = await reactome_client.get_pathway_details(db, pathway_id)
    if not detail:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Pathway '{pathway_id}' not found")
    return detail


@router.get("/search")
async def search_pathways(
    q: str = Query(..., min_length=2),
    species: str = "Homo sapiens",
    db: AsyncSession = Depends(get_db),
):
    """Search Reactome pathways by keyword."""
    return await reactome_client.search_pathways(db, q, species=species)
