"""
UniProt REST API client.
https://rest.uniprot.org/

Used for:
- Protein detail lookup by accession
- Batch protein search
- ID mapping between databases
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.integrations.base_client import BaseApiClient

logger = logging.getLogger(__name__)


class UniProtClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            base_url=settings.uniprot_api_url,
            source_name="uniprot",
            default_cache_ttl=settings.cache_ttl_long,  # 30 days
        )

    async def get_protein(self, db: AsyncSession, accession: str) -> dict | None:
        """
        Get protein details by UniProt accession.
        Returns: {accession, id, proteinName, geneName, organism, sequence, ...}
        """
        data = await self.get_cached(db, f"/uniprotkb/{accession}.json")
        if not data:
            return None

        return {
            "accession": data.get("primaryAccession", accession),
            "gene_name": _extract_gene_name(data),
            "protein_name": _extract_protein_name(data),
            "organism": data.get("organism", {}).get("scientificName"),
            "taxonomy_id": data.get("organism", {}).get("taxonId"),
            "sequence_length": data.get("sequence", {}).get("length"),
            "go_annotations": _extract_go_annotations(data),
        }

    async def search_proteins(
        self, db: AsyncSession, query: str, taxonomy_id: int | None = None, limit: int = 25
    ) -> list[dict]:
        """
        Search UniProt for proteins matching a query.
        query: gene name, protein name, or accession
        """
        search_query = query
        if taxonomy_id:
            search_query = f"({query}) AND (organism_id:{taxonomy_id})"

        params = {
            "query": search_query,
            "format": "json",
            "size": str(limit),
            "fields": "accession,gene_names,protein_name,organism_name,organism_id",
        }

        data = await self.get_cached(db, "/uniprotkb/search", params=params)
        if not data or "results" not in data:
            return []

        results = []
        for entry in data["results"]:
            results.append({
                "accession": entry.get("primaryAccession"),
                "gene_name": _extract_gene_name(entry),
                "protein_name": _extract_protein_name(entry),
                "organism": entry.get("organism", {}).get("scientificName"),
                "taxonomy_id": entry.get("organism", {}).get("taxonId"),
            })

        return results

    async def get_go_annotations(self, db: AsyncSession, accession: str) -> list[dict]:
        """Get GO annotations for a protein from UniProt."""
        data = await self.get_protein(db, accession)
        if not data:
            return []
        return data.get("go_annotations", [])

    async def batch_get_proteins(self, db: AsyncSession, accessions: list[str]) -> dict[str, dict]:
        """Get details for multiple proteins. Returns {accession: protein_data}."""
        results = {}
        for accession in accessions:
            data = await self.get_protein(db, accession)
            if data:
                results[accession] = data
        return results


def _extract_gene_name(entry: dict) -> str | None:
    """Extract primary gene name from UniProt JSON."""
    genes = entry.get("genes", [])
    if genes:
        primary = genes[0].get("geneName", {})
        if isinstance(primary, dict):
            return primary.get("value")
        # Some entries have it as a string
        return str(primary) if primary else None
    return None


def _extract_protein_name(entry: dict) -> str | None:
    """Extract recommended protein name from UniProt JSON."""
    protein = entry.get("proteinDescription", {})
    rec_name = protein.get("recommendedName", {})
    if rec_name:
        full_name = rec_name.get("fullName", {})
        if isinstance(full_name, dict):
            return full_name.get("value")
    # Fallback to submitted name
    sub_names = protein.get("submissionNames", [])
    if sub_names:
        full_name = sub_names[0].get("fullName", {})
        if isinstance(full_name, dict):
            return full_name.get("value")
    return None


def _extract_go_annotations(entry: dict) -> list[dict]:
    """Extract GO annotations from UniProt JSON cross-references."""
    annotations = []
    for xref in entry.get("uniProtKBCrossReferences", []):
        if xref.get("database") == "GO":
            go_id = xref.get("id", "")
            properties = {p["key"]: p["value"] for p in xref.get("properties", [])}
            go_term = properties.get("GoTerm", "")

            # Parse "C:nucleus" -> aspect="C", name="nucleus"
            aspect = ""
            name = go_term
            if ":" in go_term:
                aspect, name = go_term.split(":", 1)

            annotations.append({
                "go_term_id": go_id,
                "go_term_name": name.strip(),
                "go_aspect": aspect.strip(),
                "evidence_code": properties.get("GoEvidenceType", ""),
                "source": "UniProt",
            })

    return annotations


# Singleton instance
uniprot_client = UniProtClient()
