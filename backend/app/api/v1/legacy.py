from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.organism import Organism
from app.models.ortholog_pair import OrthologPair
from app.models.protein import Protein
from app.models.screen import ScreenDataset, ScreenHit

router = APIRouter()


@router.get("/stats")
async def legacy_stats(db: AsyncSession = Depends(get_db)):
    """Overview of imported legacy data."""
    organisms = (await db.execute(select(func.count()).select_from(Organism))).scalar()
    proteins = (await db.execute(select(func.count()).select_from(Protein))).scalar()
    pairs = (await db.execute(select(func.count()).select_from(OrthologPair))).scalar()
    datasets = (await db.execute(select(func.count()).select_from(ScreenDataset))).scalar()
    hits = (await db.execute(select(func.count()).select_from(ScreenHit))).scalar()

    return {
        "organisms": organisms,
        "proteins": proteins,
        "ortholog_pairs": pairs,
        "screen_datasets": datasets,
        "screen_hits": hits,
    }
