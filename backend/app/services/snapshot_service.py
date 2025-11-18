"""
Snapshot service — saves and loads analysis result snapshots
for publication reproducibility.

Each snapshot captures:
- The full query parameters
- All result data (ortholog groups, venn, statistics)
- API/database version metadata at the time of creation
- A deterministic export hash for deduplication
"""

import hashlib
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.snapshot import Snapshot
from app.schemas.analysis import AnalysisResponse

logger = logging.getLogger(__name__)


def _compute_export_hash(query_params: dict, result_data: dict) -> str:
    """Deterministic hash of query + results for deduplication."""
    payload = json.dumps(
        {"query": query_params, "total_groups": result_data.get("total_groups", 0)},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _collect_api_versions() -> dict:
    """Collect current API/tool version metadata."""
    return {
        "tool_version": settings.app_version,
        "oma_api": settings.oma_api_url,
        "orthodb_api": settings.orthodb_api_url,
        "string_api": settings.string_api_url,
        "uniprot_api": settings.uniprot_api_url,
        "reactome_api": settings.reactome_api_url,
        "quickgo_api": settings.quickgo_api_url,
    }


def _collect_database_versions() -> dict:
    """Collect database metadata."""
    return {
        "database_engine": "sqlite" if "sqlite" in settings.database_url else "postgresql",
        "snapshot_created": datetime.now(timezone.utc).isoformat(),
    }


async def create_snapshot(
    db: AsyncSession,
    title: str,
    description: str | None,
    response: AnalysisResponse,
) -> Snapshot:
    """Save an analysis result as a reproducibility snapshot."""
    query_params = response.query.model_dump()
    result_data = {
        "total_groups": response.total_groups,
        "conserved_core_count": response.conserved_core_count,
        "novel_prediction_count": response.novel_prediction_count,
        "ortholog_groups": [g.model_dump() for g in response.ortholog_groups],
        "statistics": response.statistics,
    }
    venn_data = response.venn_data.model_dump()

    export_hash = _compute_export_hash(query_params, result_data)

    # Check for duplicate
    existing = await db.execute(
        select(Snapshot).where(Snapshot.export_hash == export_hash)
    )
    if existing.scalar_one_or_none():
        logger.info(f"Snapshot with hash {export_hash} already exists, updating")
        stmt = select(Snapshot).where(Snapshot.export_hash == export_hash)
        result = await db.execute(stmt)
        snap = result.scalar_one()
        snap.title = title
        snap.description = description
        await db.flush()
        return snap

    snapshot = Snapshot(
        title=title,
        description=description,
        query_parameters=query_params,
        api_versions=_collect_api_versions(),
        database_versions=_collect_database_versions(),
        organism_ids=query_params.get("organism_codes", []),
        result_data=result_data,
        venn_data=venn_data,
        export_hash=export_hash,
        is_published=False,
    )

    db.add(snapshot)
    await db.flush()
    await db.refresh(snapshot)

    logger.info(f"Created snapshot #{snapshot.id}: '{title}' (hash={export_hash})")
    return snapshot


async def get_snapshot_by_id(db: AsyncSession, snapshot_id: int) -> Snapshot | None:
    """Load a snapshot by ID."""
    result = await db.execute(
        select(Snapshot).where(Snapshot.id == snapshot_id)
    )
    return result.scalar_one_or_none()


async def get_snapshot_by_hash(db: AsyncSession, export_hash: str) -> Snapshot | None:
    """Load a snapshot by its export hash (for permalinks)."""
    result = await db.execute(
        select(Snapshot).where(Snapshot.export_hash == export_hash)
    )
    return result.scalar_one_or_none()


async def list_snapshots(db: AsyncSession) -> list[Snapshot]:
    """List all snapshots, most recent first."""
    result = await db.execute(
        select(Snapshot).order_by(Snapshot.created_at.desc())
    )
    return list(result.scalars().all())


async def delete_snapshot(db: AsyncSession, snapshot_id: int) -> bool:
    """Delete a snapshot by ID."""
    snapshot = await get_snapshot_by_id(db, snapshot_id)
    if not snapshot:
        return False
    await db.delete(snapshot)
    await db.flush()
    logger.info(f"Deleted snapshot #{snapshot_id}")
    return True


async def publish_snapshot(db: AsyncSession, snapshot_id: int) -> Snapshot | None:
    """Mark a snapshot as published (for citation)."""
    snapshot = await get_snapshot_by_id(db, snapshot_id)
    if not snapshot:
        return None
    snapshot.is_published = True
    await db.flush()
    logger.info(f"Published snapshot #{snapshot_id}")
    return snapshot
