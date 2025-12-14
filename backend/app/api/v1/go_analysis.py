"""
MODE B API: GO Slim analysis endpoints.

Provides pre-computed GO Slim results with time series comparison.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.go_slim_service import (
    compare_dates,
    compute_venn_overlaps,
    get_available_dates,
    get_available_go_terms,
    query_go_slim,
)
from app.integrations.quickgo_client import quickgo_client

router = APIRouter(prefix="/go-analysis", tags=["GO Analysis (MODE B)"])


@router.get("/terms")
async def list_go_terms(db: AsyncSession = Depends(get_db)):
    """List all available GO Slim terms with data availability per date."""
    terms = await get_available_go_terms(db)
    return {"terms": terms, "total": len(terms)}


@router.get("/dates")
async def list_dates(db: AsyncSession = Depends(get_db)):
    """List all available data dates."""
    dates = await get_available_dates(db)
    return {"dates": dates}


@router.get("/query")
async def query_go(
    go_term: str = Query(..., description="GO term ID, e.g. GO:0006914"),
    date: str = Query(..., description="Data date, e.g. 2024-02"),
    min_hit_species: int = Query(default=1, ge=1, le=7, description="Minimum species with hits"),
    db: AsyncSession = Depends(get_db),
):
    """Query GO Slim results for a specific term and date."""
    result = await query_go_slim(db, go_term, date, min_hit_species)
    if result["total_groups"] == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No results for {go_term} at date {date}",
        )
    return result


@router.get("/term-info")
async def get_go_term_info(
    go_term: str = Query(..., description="GO term ID, e.g. GO:0006914"),
    db: AsyncSession = Depends(get_db),
):
    """Fetch GO term details (definition, synonyms, children) from QuickGO."""
    try:
        details = await quickgo_client.get_term_details(db, go_term)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"QuickGO API error: {e}")
    if not details:
        raise HTTPException(status_code=404, detail=f"GO term {go_term} not found")
    return details


@router.get("/venn")
async def get_venn_data(
    go_term: str = Query(..., description="GO term ID"),
    date: str = Query(..., description="Data date"),
    mode: str = Query(default="hit", description="'hit' or 'total' proteins"),
    db: AsyncSession = Depends(get_db),
):
    """Compute Venn diagram overlaps for 7 species."""
    use_hit = mode != "total"
    result = await compute_venn_overlaps(db, go_term, date, use_hit)
    return result


@router.get("/compare")
async def compare_go_dates(
    go_term: str = Query(..., description="GO term ID"),
    db: AsyncSession = Depends(get_db),
):
    """Compare GO Slim results across all available dates (time series)."""
    dates = await get_available_dates(db)
    if not dates:
        raise HTTPException(status_code=404, detail="No data available")
    result = await compare_dates(db, go_term, dates)
    return result
