"""
STRING v12 API client.
https://string-db.org/api/

Used for:
- Protein-protein interaction (PPI) networks
- Functional enrichment analysis
- Interaction partners lookup

STRING uses POST for most queries and uses its own protein IDs,
but supports UniProt accessions via the identifier resolution endpoint.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class STRINGClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.string_api_url,
            source_name="string",
            default_cache_ttl=settings.cache_ttl_short,  # 7 days
        )

    async def get_interactions(
        self,
        db: AsyncSession,
        identifiers: list[str],
        species_taxid: int,
        required_score: int = 400,
        network_type: str = "functional",
    ) -> list[dict]:
        """
        Get PPI network for a set of proteins.

        Args:
            identifiers: UniProt accessions or gene names
            species_taxid: NCBI taxonomy ID
            required_score: Minimum combined score (0-1000), default 400 (medium confidence)
            network_type: 'functional' or 'physical'
        """
        if not identifiers:
            return []

        data = await self.post_cached(
            db,
            "/json/network",
            data={
                "identifiers": "\r".join(identifiers),
                "species": str(species_taxid),
                "required_score": str(required_score),
                "network_type": network_type,
                "caller_identity": "orthologfindertool",
            },
        )

        if not data or not isinstance(data, list):
            return []

        interactions = []
        for edge in data:
            interactions.append({
                "protein_a": edge.get("preferredName_A", edge.get("stringId_A", "")),
                "protein_b": edge.get("preferredName_B", edge.get("stringId_B", "")),
                "string_id_a": edge.get("stringId_A"),
                "string_id_b": edge.get("stringId_B"),
                "combined_score": edge.get("score", 0),
                "nscore": edge.get("nscore", 0),
                "fscore": edge.get("fscore", 0),
                "pscore": edge.get("pscore", 0),
                "ascore": edge.get("ascore", 0),
                "escore": edge.get("escore", 0),
                "dscore": edge.get("dscore", 0),
                "tscore": edge.get("tscore", 0),
            })

        return interactions

    async def get_interaction_partners(
        self,
        db: AsyncSession,
        identifier: str,
        species_taxid: int,
        limit: int = 50,
        required_score: int = 400,
    ) -> list[dict]:
        """Get interaction partners for a single protein."""
        data = await self.post_cached(
            db,
            "/json/interaction_partners",
            data={
                "identifiers": identifier,
                "species": str(species_taxid),
                "required_score": str(required_score),
                "limit": str(limit),
                "caller_identity": "orthologfindertool",
            },
        )

        if not data or not isinstance(data, list):
            return []

        partners = []
        for entry in data:
            partners.append({
                "protein": entry.get("preferredName_B", entry.get("stringId_B", "")),
                "string_id": entry.get("stringId_B"),
                "combined_score": entry.get("score", 0),
                "experimental_score": entry.get("escore", 0),
            })

        return partners

    async def get_enrichment(
        self, db: AsyncSession, identifiers: list[str], species_taxid: int
    ) -> list[dict]:
        """
        Get functional enrichment for a set of proteins.
        Returns enriched GO terms, KEGG pathways, etc.
        """
        if not identifiers:
            return []

        data = await self.post_cached(
            db,
            "/json/enrichment",
            data={
                "identifiers": "\r".join(identifiers),
                "species": str(species_taxid),
                "caller_identity": "orthologfindertool",
            },
        )

        if not data or not isinstance(data, list):
            return []

        enrichments = []
        for entry in data:
            enrichments.append({
                "category": entry.get("category", ""),
                "term": entry.get("term", ""),
                "description": entry.get("description", ""),
                "p_value": entry.get("p_value", 1.0),
                "fdr": entry.get("fdr", 1.0),
                "number_of_genes": entry.get("number_of_genes", 0),
                "number_of_genes_in_background": entry.get("number_of_genes_in_background", 0),
                "input_genes": entry.get("inputGenes", ""),
            })

        return enrichments

    async def resolve_identifiers(
        self, db: AsyncSession, identifiers: list[str], species_taxid: int
    ) -> dict[str, str]:
        """
        Resolve UniProt accessions to STRING IDs.
        Returns {input_identifier: string_id}.
        """
        data = await self.post_cached(
            db,
            "/json/get_string_ids",
            data={
                "identifiers": "\r".join(identifiers),
                "species": str(species_taxid),
                "caller_identity": "orthologfindertool",
            },
        )

        if not data or not isinstance(data, list):
            return {}

        mapping = {}
        for entry in data:
            input_id = entry.get("queryItem", "")
            string_id = entry.get("stringId", "")
            if input_id and string_id:
                mapping[input_id] = string_id

        return mapping


# Singleton
string_client = STRINGClient()
