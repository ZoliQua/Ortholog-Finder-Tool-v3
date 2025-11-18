from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.organism import Organism
from app.schemas.organism import OrganismResponse

router = APIRouter()


@router.get("/", response_model=list[OrganismResponse])
async def list_organisms(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Organism).order_by(Organism.code))
    return result.scalars().all()


@router.get("/{code}", response_model=OrganismResponse)
async def get_organism(code: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Organism).where(Organism.code == code.lower()))
    organism = result.scalar_one_or_none()
    if not organism:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Organism '{code}' not found")
    return organism
