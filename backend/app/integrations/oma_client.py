"""
OMA (Orthologous MAtrix) Browser API client.
https://omabrowser.org/api/

Used for:
- Ortholog group lookup for a protein
- Pairwise ortholog queries
- Cross-species ortholog resolution

OMA API response structure (as of 2024+):
- species: {code, taxon_id, species, genome_url} (top-level, not nested under "organism")
- orthologs have no xref field; use canonicalid as fallback
- group endpoint uses group number: /group/{group_nr}/
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class OMAClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.oma_api_url,
            source_name="oma",
            default_cache_ttl=settings.cache_ttl_short,  # 7 days
        )

    async def get_protein_info(self, db: AsyncSession, accession: str) -> dict | None:
        """
        Get OMA protein entry by UniProt accession.
        Returns OMA canonical ID + cross-references.
        """
        data = await self.get_cached(db, f"/protein/{accession}/")
        if not data:
            return None

        species = data.get("species", {})
        return {
            "oma_id": data.get("omaid"),
            "canonical_id": data.get("canonicalid"),
            "accession": accession,
            "organism": species.get("species"),
            "taxonomy_id": species.get("taxon_id"),
            "oma_group": data.get("oma_group"),
            "oma_hog_id": data.get("oma_hog_id"),
        }

    async def get_orthologs(
        self, db: AsyncSession, accession: str, rel_type: str = "1:1"
    ) -> list[dict]:
        """
        Get all orthologs for a protein.
        rel_type: '1:1', '1:many', 'many:1', 'many:many', or 'all'
        """
        data = await self.get_cached(
            db,
            f"/protein/{accession}/orthologs/",
            cache_ttl=settings.cache_ttl_short,
        )
        if not data:
            return []

        entries = data if isinstance(data, list) else data.get("results", [])

        orthologs = []
        for entry in entries:
            species = entry.get("species", {})
            ortholog = {
                "oma_id": entry.get("omaid"),
                "canonical_id": entry.get("canonicalid"),
                "organism": species.get("species"),
                "taxonomy_id": species.get("taxon_id"),
                "species_code": species.get("code"),
                "rel_type": entry.get("rel_type", ""),
                "score": entry.get("score"),
                "oma_group": entry.get("oma_group"),
            }
            if rel_type == "all" or ortholog["rel_type"] == rel_type:
                orthologs.append(ortholog)

        return orthologs

    async def get_ortholog_group(self, db: AsyncSession, accession: str) -> dict | None:
        """
        Get the OMA group that contains this protein.
        First gets protein info to find group number, then fetches group details.
        """
        # Get protein info first to find group number
        protein = await self.get_protein_info(db, accession)
        if not protein or not protein.get("oma_group"):
            return None

        group_nr = protein["oma_group"]
        data = await self.get_cached(db, f"/group/{group_nr}/")

        if not data:
            return None

        members = []
        member_list = data.get("members", []) if isinstance(data, dict) else []
        for member in member_list:
            species = member.get("species", {})
            members.append({
                "oma_id": member.get("omaid"),
                "canonical_id": member.get("canonicalid"),
                "organism": species.get("species"),
                "taxonomy_id": species.get("taxon_id"),
                "species_code": species.get("code"),
            })

        return {
            "group_id": data.get("group_nr") or group_nr,
            "fingerprint": data.get("fingerprint"),
            "members": members,
            "source": "oma",
        }

    async def get_pairwise_orthologs(
        self, db: AsyncSession, accession_a: str, accession_b: str
    ) -> dict | None:
        """Check if two proteins are orthologs according to OMA."""
        data = await self.get_cached(
            db,
            f"/pairs/{accession_a}/{accession_b}/",
            cache_ttl=settings.cache_ttl_long,
        )
        if not data:
            return None

        return {
            "protein_a": accession_a,
            "protein_b": accession_b,
            "rel_type": data.get("rel_type"),
            "score": data.get("score"),
            "source": "oma",
        }

    async def get_orthologs_in_species(
        self, db: AsyncSession, accession: str, target_taxonomy_id: int
    ) -> list[dict]:
        """Get orthologs of a protein in a specific target species."""
        all_orthologs = await self.get_orthologs(db, accession, rel_type="all")
        return [o for o in all_orthologs if o.get("taxonomy_id") == target_taxonomy_id]


# Singleton
oma_client = OMAClient()
