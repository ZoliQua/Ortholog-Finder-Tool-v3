"""
QuickGO / Gene Ontology API client.
https://www.ebi.ac.uk/QuickGO/services/

Used for:
- GO term search and details
- GO annotations for proteins
- GO term hierarchy (descendants, ancestors)
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class QuickGOClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.quickgo_api_url,
            source_name="quickgo",
            default_cache_ttl=settings.cache_ttl_short,  # 7 days
        )

    async def get_go_term(self, db: AsyncSession, go_id: str) -> dict | None:
        """
        Get details for a GO term.
        go_id: e.g. 'GO:0006914'
        """
        data = await self.get_cached(
            db,
            f"/ontology/go/terms/{go_id}",
            cache_ttl=90 * 24 * 3600,  # 90 days — terms rarely change
        )

        if not data or "results" not in data:
            return None

        results = data["results"]
        if not results:
            return None

        term = results[0]
        return {
            "go_id": term.get("id"),
            "name": term.get("name"),
            "aspect": term.get("aspect"),  # 'biological_process', 'molecular_function', 'cellular_component'
            "definition": term.get("definition", {}).get("text"),
            "is_obsolete": term.get("isObsolete", False),
            "synonyms": [s.get("name") for s in term.get("synonyms", [])],
        }

    async def search_go_terms(self, db: AsyncSession, query: str, limit: int = 20) -> list[dict]:
        """
        Search for GO terms by name or keyword.
        """
        data = await self.get_cached(
            db,
            "/ontology/go/search",
            params={"query": query, "limit": str(limit)},
        )

        if not data or "results" not in data:
            return []

        results = []
        for term in data["results"]:
            if term.get("isObsolete"):
                continue
            results.append({
                "go_id": term.get("id"),
                "name": term.get("name"),
                "aspect": term.get("aspect"),
            })

        return results

    async def get_annotations(
        self,
        db: AsyncSession,
        go_id: str,
        taxonomy_id: int | None = None,
        limit: int = 200,
    ) -> list[dict]:
        """
        Get proteins annotated with a specific GO term.
        Returns list of {accession, gene_name, qualifier, evidence_code}.
        Note: QuickGO max page size is 200.
        """
        params = {
            "goId": go_id,
            "limit": str(min(limit, 200)),
            "goUsage": "descendants",  # Include child terms
        }
        if taxonomy_id:
            params["taxonId"] = str(taxonomy_id)

        data = await self.get_cached(db, "/annotation/search", params=params)

        if not data or "results" not in data:
            return []

        annotations = []
        seen = set()

        for ann in data["results"]:
            accession = ann.get("geneProductId", "")
            # QuickGO returns IDs like "UniProtKB:P12345"
            if ":" in accession:
                accession = accession.split(":")[-1]

            if accession in seen:
                continue
            seen.add(accession)

            annotations.append({
                "accession": accession,
                "go_term_id": ann.get("goId"),
                "go_term_name": ann.get("goName"),
                "go_aspect": ann.get("goAspect"),
                "evidence_code": ann.get("goEvidence"),
                "qualifier": ann.get("qualifier"),
                "taxonomy_id": ann.get("taxonId"),
            })

        return annotations

    async def get_descendants(self, db: AsyncSession, go_id: str) -> list[dict]:
        """
        Get all child terms of a GO term (descendants in the ontology).
        Useful for expanding a query to include sub-processes.
        """
        data = await self.get_cached(
            db,
            f"/ontology/go/terms/{go_id}/descendants",
            params={"relations": "is_a,part_of"},
            cache_ttl=30 * 24 * 3600,  # 30 days
        )

        if not data or "results" not in data:
            return []

        descendants = []
        for term in data["results"]:
            if term.get("isObsolete"):
                continue
            descendants.append({
                "go_id": term.get("id"),
                "name": term.get("name"),
                "aspect": term.get("aspect"),
            })

        return descendants

    async def get_ancestors(self, db: AsyncSession, go_id: str) -> list[dict]:
        """Get parent terms of a GO term (ancestors in the ontology)."""
        data = await self.get_cached(
            db,
            f"/ontology/go/terms/{go_id}/ancestors",
            params={"relations": "is_a,part_of"},
            cache_ttl=30 * 24 * 3600,
        )

        if not data or "results" not in data:
            return []

        ancestors = []
        for term in data["results"]:
            ancestors.append({
                "go_id": term.get("id"),
                "name": term.get("name"),
                "aspect": term.get("aspect"),
            })

        return ancestors


# Singleton
quickgo_client = QuickGOClient()
