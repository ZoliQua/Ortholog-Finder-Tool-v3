"""
MODE B API: GO Slim analysis endpoints.

Provides pre-computed GO Slim results with time series comparison.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.go_slim_service import (
    compare_dates,
    get_available_dates,
    get_available_go_terms,
    query_go_slim,
)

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
