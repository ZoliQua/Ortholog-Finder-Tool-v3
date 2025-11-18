"""
OrthoDB v11 API client.
https://data.orthodb.org/v11/

Used for:
- Supplementary ortholog data (cross-validates OMA)
- Orthogroup details
- Species-specific ortholog searches
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class OrthoDBClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.orthodb_api_url,
            source_name="orthodb",
            default_cache_ttl=settings.cache_ttl_short,  # 7 days
        )

    async def search_gene(
        self, db: AsyncSession, gene_name: str, taxonomy_id: int | None = None
    ) -> list[dict]:
        """
        Search OrthoDB by gene name.
        Returns list of matching orthogroups.
        """
        params = {"query": gene_name, "level": "2759"}  # 2759 = Eukaryota
        if taxonomy_id:
            params["species"] = str(taxonomy_id)

        data = await self.get_cached(db, "/search", params=params)
        if not data or "data" not in data:
            return []

        results = []
        for group_id in data["data"][:20]:  # Limit to top 20
            results.append({"orthodb_id": group_id})

        return results

    async def get_orthogroup(self, db: AsyncSession, group_id: str) -> dict | None:
        """
        Get details for an OrthoDB orthogroup.
        Returns group info with member species and genes.
        """
        data = await self.get_cached(db, "/group", params={"id": group_id})
        if not data or "data" not in data:
            return None

        group_data = data["data"]
        return {
            "group_id": group_id,
            "name": group_data.get("name"),
            "description": group_data.get("description"),
            "total_genes": group_data.get("total_genes_count"),
            "total_species": group_data.get("total_species_count"),
            "source": "orthodb",
        }

    async def get_orthogroup_members(
        self, db: AsyncSession, group_id: str, taxonomy_ids: list[int] | None = None
    ) -> list[dict]:
        """
        Get all genes in an orthogroup, optionally filtered by species.
        OrthoDB returns data grouped by organism, each containing a list of genes.
        Note: OrthoDB v11 /orthologs species param doesn't reliably filter,
        so we filter client-side when taxonomy_ids are provided.
        """
        data = await self.get_cached(db, "/orthologs", params={"id": group_id})
        if not data or "data" not in data:
            return []

        # Build a set of target taxids (as strings with _suffix stripped) for matching
        target_taxids = None
        if taxonomy_ids:
            target_taxids = {str(t) for t in taxonomy_ids}

        members = []
        for org_group in data["data"]:
            organism_info = org_group.get("organism", {})
            org_name = organism_info.get("name", "")
            org_taxid_raw = str(organism_info.get("id", ""))
            # OrthoDB uses format "9606_0" — extract numeric prefix
            org_taxid_numeric = org_taxid_raw.split("_")[0] if "_" in org_taxid_raw else org_taxid_raw

            if target_taxids and org_taxid_numeric not in target_taxids:
                continue

            for gene in org_group.get("genes", []):
                gene_id = gene.get("gene_id", {})
                members.append({
                    "orthodb_gene_id": gene_id.get("id"),
                    "orthodb_param": gene_id.get("param"),
                    "organism": org_name,
                    "taxonomy_id": int(org_taxid_numeric) if org_taxid_numeric.isdigit() else None,
                    "description": gene.get("description"),
                })

        return members

    async def get_orthologs_for_gene(
        self, db: AsyncSession, gene_name: str, source_taxonomy_id: int, target_taxonomy_ids: list[int]
    ) -> list[dict]:
        """
        Find orthologs of a gene in target species.
        1. Search for the gene to find its orthogroup
        2. Get members of that orthogroup filtered by target species
        """
        # Step 1: Find orthogroup
        search_results = await self.search_gene(db, gene_name, taxonomy_id=source_taxonomy_id)
        if not search_results:
            return []

        # Step 2: Get members from first matching group
        group_id = search_results[0]["orthodb_id"]
        members = await self.get_orthogroup_members(db, group_id, taxonomy_ids=target_taxonomy_ids)

        return members


# Singleton
orthodb_client = OrthoDBClient()
