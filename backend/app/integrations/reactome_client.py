"""
Reactome Content Service API client.
https://reactome.org/ContentService/

Used for:
- Pathway lookup for proteins (via UniProt mapping endpoint)
- Pathway details and hierarchy
"""

import logging
import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class ReactomeClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.reactome_api_url,
            source_name="reactome",
            default_cache_ttl=settings.cache_ttl_medium,  # 14 days
        )

    async def get_pathways_for_protein(self, db: AsyncSession, accession: str) -> list[dict]:
        """
        Get all Reactome pathways that contain a given protein.
        Uses the UniProt mapping endpoint: /data/mapping/UniProt/{accession}/pathways
        """
        data = await self.get_cached(
            db,
            f"/data/mapping/UniProt/{accession}/pathways",
        )

        if not data or not isinstance(data, list):
            return []

        pathways = []
        for pathway in data:
            pathways.append({
                "pathway_id": pathway.get("stId", ""),
                "pathway_name": pathway.get("displayName", ""),
                "species": pathway.get("speciesName", ""),
                "pathway_url": f"https://reactome.org/content/detail/{pathway.get('stId', '')}",
                "source": "Reactome",
            })

        return pathways

    async def get_pathway_details(self, db: AsyncSession, pathway_id: str) -> dict | None:
        """
        Get details for a Reactome pathway.
        pathway_id: e.g. 'R-HSA-109581'
        """
        data = await self.get_cached(db, f"/data/query/{pathway_id}")

        if not data:
            return None

        return {
            "pathway_id": data.get("stId"),
            "name": data.get("displayName"),
            "species": data.get("species", [{}])[0].get("displayName", "") if data.get("species") else "",
            "summary": data.get("summation", [{}])[0].get("text", "") if data.get("summation") else "",
            "is_in_disease": data.get("isInDisease", False),
        }

    async def get_contained_events(self, db: AsyncSession, pathway_id: str) -> list[dict]:
        """Get sub-pathways / events contained in a pathway."""
        data = await self.get_cached(db, f"/data/pathway/{pathway_id}/containedEvents")

        if not data or not isinstance(data, list):
            return []

        events = []
        for event in data:
            events.append({
                "event_id": event.get("stId"),
                "name": event.get("displayName"),
                "type": event.get("schemaClass"),  # 'Pathway', 'Reaction', etc.
            })

        return events

    async def search_pathways(
        self, db: AsyncSession, query: str, species: str = "Homo sapiens"
    ) -> list[dict]:
        """Search Reactome for pathways by keyword."""
        data = await self.get_cached(
            db,
            "/search/query",
            params={
                "query": query,
                "species": species,
                "types": "Pathway",
                "cluster": "true",
            },
        )

        if not data or "results" not in data:
            return []

        pathways = []
        for group in data["results"]:
            for entry in group.get("entries", []):
                name = entry.get("name", "")
                # Strip HTML highlighting tags from search results
                name = re.sub(r"<[^>]+>", "", name)
                pathways.append({
                    "pathway_id": entry.get("stId"),
                    "pathway_name": name,
                    "species": entry.get("species", [""])[0] if entry.get("species") else "",
                    "exact_type": entry.get("exactType"),
                })

        return pathways


# Singleton
reactome_client = ReactomeClient()
