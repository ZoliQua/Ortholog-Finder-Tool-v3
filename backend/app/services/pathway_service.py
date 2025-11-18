"""
Pathway enrichment service.

Ports the PathWayAnalyzer logic from the PHP Lekeres class.

Features:
- Query local DB for legacy KEGG/Reactome pathway data
- Query Reactome API for live pathway data
- Count pathway conservation across species
- Identify conserved pathways (present in multiple species)
"""

import logging
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pathway import PathwayMembership
from app.models.protein import Protein

logger = logging.getLogger(__name__)

# Minimum species count for a pathway to be considered conserved
# (from original Lekeres PathWayAnalyzer: pathway in >2 species)
MIN_SPECIES_FOR_CONSERVED_PATHWAY = 3


async def get_pathway_annotations_for_proteins(
    db: AsyncSession,
    accessions: list[str],
) -> dict[str, list[dict]]:
    """
    Get pathway annotations from local DB for a list of protein accessions.

    Returns: {accession: [{pathway_id, pathway_name, pathway_source}]}
    """
    if not accessions:
        return {}

    result = await db.execute(
        select(PathwayMembership, Protein.uniprot_accession)
        .join(Protein, PathwayMembership.protein_id == Protein.id)
        .where(Protein.uniprot_accession.in_(accessions))
    )

    pathways_by_protein: dict[str, list[dict]] = defaultdict(list)
    for membership, accession in result.all():
        pathways_by_protein[accession].append({
            "pathway_id": membership.pathway_id,
            "pathway_name": membership.pathway_name,
            "pathway_source": membership.pathway_source,
        })

    return dict(pathways_by_protein)


async def enrich_groups_with_pathways(
    db: AsyncSession,
    groups: list[dict],
) -> list[dict]:
    """
    Add pathway annotations to ortholog groups from local DB.

    Adds "pathway_annotations" key to each group:
    {organism_code: [pathway_names]}
    """
    # Collect all accessions across all groups
    all_accessions = []
    for group in groups:
        for accs in group.get("proteins", {}).values():
            all_accessions.extend(accs)

    all_accessions = list(set(all_accessions))

    if not all_accessions:
        return groups

    # Batch query pathways
    pathway_map = await get_pathway_annotations_for_proteins(db, all_accessions)

    # Annotate each group
    for group in groups:
        group_pathways: dict[str, list[str]] = defaultdict(list)

        for code, accessions in group.get("proteins", {}).items():
            for acc in accessions:
                if acc in pathway_map:
                    for pw in pathway_map[acc]:
                        name = pw["pathway_name"]
                        if name not in group_pathways[code]:
                            group_pathways[code].append(name)

        group["pathway_annotations"] = dict(group_pathways)

    return groups


def analyze_pathway_conservation(
    groups: list[dict],
    selected_species: list[str],
) -> dict[str, dict]:
    """
    Analyze pathway conservation across species in ortholog groups.

    Ports the PathWayAnalyzer logic from Lekeres:
    - Count how many species share each pathway
    - Identify conserved pathways (present in >2 species)
    - For Level 5: pathways present in ALL species

    Returns: {
        pathway_name: {
            "species": [codes],
            "species_count": int,
            "is_conserved": bool,
            "is_fully_conserved": bool,
        }
    }
    """
    pathway_species: dict[str, set[str]] = defaultdict(set)

    for group in groups:
        annotations = group.get("pathway_annotations", {})
        for code in selected_species:
            for pathway_name in annotations.get(code, []):
                pathway_species[pathway_name].add(code)

    total_species = len(selected_species)

    result = {}
    for pathway_name, species_set in sorted(
        pathway_species.items(), key=lambda x: len(x[1]), reverse=True
    ):
        count = len(species_set)
        result[pathway_name] = {
            "species": sorted(species_set),
            "species_count": count,
            "is_conserved": count >= MIN_SPECIES_FOR_CONSERVED_PATHWAY,
            "is_fully_conserved": count == total_species,
        }

    conserved_count = sum(1 for v in result.values() if v["is_conserved"])
    logger.info(
        f"Pathway analysis: {len(result)} pathways, {conserved_count} conserved (>={MIN_SPECIES_FOR_CONSERVED_PATHWAY} species)"
    )

    return result


def filter_groups_by_pathways(
    groups: list[dict],
    selected_species: list[str],
    require_all_species: bool = False,
) -> list[dict]:
    """
    Filter ortholog groups by pathway annotation presence.

    Level 3: group must have at least one pathway annotation
    Level 5: group must have a pathway conserved across ALL selected species
    """
    filtered = []

    for group in groups:
        annotations = group.get("pathway_annotations", {})

        if require_all_species:
            # Level 5: find a pathway shared by all species
            pathway_species: dict[str, set[str]] = defaultdict(set)
            for code in selected_species:
                for pw_name in annotations.get(code, []):
                    pathway_species[pw_name].add(code)

            has_conserved = any(
                len(species) == len(selected_species)
                for species in pathway_species.values()
            )
            if has_conserved:
                group["has_fully_conserved_pathway"] = True
                filtered.append(group)
        else:
            # Level 3: any pathway annotation present
            has_any_pathway = any(
                len(pws) > 0 for pws in annotations.values()
            )
            if has_any_pathway:
                filtered.append(group)

    return filtered
