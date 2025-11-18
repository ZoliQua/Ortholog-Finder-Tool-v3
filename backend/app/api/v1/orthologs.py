from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.integrations.oma_client import oma_client
from app.integrations.orthodb_client import orthodb_client

router = APIRouter()


@router.get("/oma/{accession}")
async def get_oma_orthologs(accession: str, db: AsyncSession = Depends(get_db)):
    """Get orthologs from OMA for a protein."""
    orthologs = await oma_client.get_orthologs(db, accession, rel_type="all")
    return {"accession": accession, "source": "oma", "orthologs": orthologs}


@router.get("/oma/{accession}/group")
async def get_oma_group(accession: str, db: AsyncSession = Depends(get_db)):
    """Get OMA ortholog group for a protein."""
    group = await oma_client.get_ortholog_group(db, accession)
    if not group:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"No OMA group found for '{accession}'")
    return group


@router.get("/orthodb/search")
async def search_orthodb(gene: str, taxonomy_id: int | None = None, db: AsyncSession = Depends(get_db)):
    """Search OrthoDB by gene name."""
    return await orthodb_client.search_gene(db, gene, taxonomy_id=taxonomy_id)


@router.get("/orthodb/group/{group_id}")
async def get_orthodb_group(group_id: str, db: AsyncSession = Depends(get_db)):
    """Get OrthoDB orthogroup details."""
    group = await orthodb_client.get_orthogroup(db, group_id)
    if not group:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"OrthoDB group '{group_id}' not found")
    return group
