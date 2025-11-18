from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.database import get_db
from app.models.protein import Protein
from app.models.organism import Organism
from app.schemas.protein import ProteinResponse

router = APIRouter()


@router.get("/", response_model=list[ProteinResponse])
async def list_proteins(
    organism_code: str | None = None,
    limit: int = Query(default=100, le=1000),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Protein).options(joinedload(Protein.organism)).offset(offset).limit(limit)
    if organism_code:
        query = query.join(Organism).where(Organism.code == organism_code.lower())
    result = await db.execute(query)
    return result.scalars().unique().all()


@router.get("/search", response_model=list[ProteinResponse])
async def search_proteins(
    q: str = Query(..., min_length=2),
    organism_code: str | None = None,
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Protein)
        .options(joinedload(Protein.organism))
        .where(
            (Protein.uniprot_accession.ilike(f"%{q}%"))
            | (Protein.gene_name.ilike(f"%{q}%"))
        )
        .limit(limit)
    )
    if organism_code:
        query = query.join(Organism).where(Organism.code == organism_code.lower())
    result = await db.execute(query)
    return result.scalars().unique().all()


@router.get("/{accession}", response_model=ProteinResponse)
async def get_protein(accession: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Protein).options(joinedload(Protein.organism)).where(Protein.uniprot_accession == accession.upper())
    )
    protein = result.scalar_one_or_none()
    if not protein:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Protein '{accession}' not found")
    return protein
