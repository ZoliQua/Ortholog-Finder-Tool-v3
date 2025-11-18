from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.preset import Preset

router = APIRouter()


@router.get("/")
async def list_presets(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Preset).where(Preset.is_active).order_by(Preset.display_order))
    presets = result.scalars().all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "go_terms": p.go_terms,
            "default_organisms": p.default_organisms,
        }
        for p in presets
    ]


@router.get("/{slug}")
async def get_preset(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Preset).where(Preset.slug == slug))
    preset = result.scalar_one_or_none()
    if not preset:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Preset '{slug}' not found")
    return {
        "id": preset.id,
        "name": preset.name,
        "slug": preset.slug,
        "description": preset.description,
        "go_terms": preset.go_terms,
        "default_organisms": preset.default_organisms,
    }
