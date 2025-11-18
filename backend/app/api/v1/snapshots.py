from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.snapshot import (
    SnapshotCreateFromAnalysis,
    SnapshotListResponse,
    SnapshotResponse,
)
from app.services.analysis_service import run_analysis
from app.services.snapshot_service import (
    create_snapshot,
    delete_snapshot,
    get_snapshot_by_hash,
    get_snapshot_by_id,
    list_snapshots,
    publish_snapshot,
)

router = APIRouter()


@router.get("/", response_model=list[SnapshotListResponse])
async def list_snapshots_endpoint(db: AsyncSession = Depends(get_db)):
    """List all saved snapshots."""
    snapshots = await list_snapshots(db)
    return snapshots


@router.post("/", response_model=SnapshotResponse)
async def create_snapshot_endpoint(
    payload: SnapshotCreateFromAnalysis,
    db: AsyncSession = Depends(get_db),
):
    """Run an analysis and save the result as a snapshot."""
    response = await run_analysis(db, payload.query)

    if response.total_groups == 0:
        raise HTTPException(
            status_code=400,
            detail="Analysis returned no results — cannot create snapshot",
        )

    snapshot = await create_snapshot(
        db, payload.title, payload.description, response
    )
    await db.commit()
    return snapshot


@router.get("/hash/{export_hash}", response_model=SnapshotResponse)
async def get_snapshot_by_hash_endpoint(
    export_hash: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a snapshot by its export hash (permalink)."""
    snapshot = await get_snapshot_by_hash(db, export_hash)
    if not snapshot:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return snapshot


@router.get("/{snapshot_id}", response_model=SnapshotResponse)
async def get_snapshot_endpoint(
    snapshot_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get full snapshot details by ID."""
    snapshot = await get_snapshot_by_id(db, snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=404, detail=f"Snapshot {snapshot_id} not found"
        )
    return snapshot


@router.post("/{snapshot_id}/publish", response_model=SnapshotResponse)
async def publish_snapshot_endpoint(
    snapshot_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Mark a snapshot as published (for citation purposes)."""
    snapshot = await publish_snapshot(db, snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=404, detail=f"Snapshot {snapshot_id} not found"
        )
    await db.commit()
    return snapshot


@router.delete("/{snapshot_id}")
async def delete_snapshot_endpoint(
    snapshot_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a snapshot."""
    deleted = await delete_snapshot(db, snapshot_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail=f"Snapshot {snapshot_id} not found"
        )
    await db.commit()
    return {"status": "deleted", "id": snapshot_id}
