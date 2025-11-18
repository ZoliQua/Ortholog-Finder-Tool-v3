from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.integrations.quickgo_client import quickgo_client

router = APIRouter()


@router.get("/search")
async def search_go_terms(q: str = Query(..., min_length=2), limit: int = 20, db: AsyncSession = Depends(get_db)):
    """Search GO terms by name or keyword via QuickGO API."""
    return await quickgo_client.search_go_terms(db, q, limit=limit)


@router.get("/{go_id}")
async def get_go_term(go_id: str, db: AsyncSession = Depends(get_db)):
    """Get GO term details."""
    result = await quickgo_client.get_go_term(db, go_id)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"GO term '{go_id}' not found")
    return result


@router.get("/{go_id}/annotations")
async def get_go_annotations(
    go_id: str,
    taxonomy_id: int | None = None,
    limit: int = Query(default=200, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get proteins annotated with a GO term, optionally filtered by species."""
    return await quickgo_client.get_annotations(db, go_id, taxonomy_id=taxonomy_id, limit=limit)
