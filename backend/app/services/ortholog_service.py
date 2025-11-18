"""
Ortholog resolution service.

Finds ortholog groups for a set of proteins across selected species.
Uses:
1. Legacy DB data (ortholog_pairs from imported CSV)
2. OMA Browser API (live)
3. OrthoDB API (live, cross-validation)

Ports the ortholog resolution logic from the PHP Lekeres class.
"""

import logging
from collections import defaultdict

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.organism import Organism
from app.models.ortholog_pair import OrthologPair
from app.models.protein import Protein

logger = logging.getLogger(__name__)


async def get_organisms_by_codes(
    db: AsyncSession, codes: list[str]
) -> dict[str, Organism]:
    """Load organisms by their 2-letter codes."""
    result = await db.execute(
        select(Organism).where(Organism.code.in_(codes))
    )
    organisms = result.scalars().all()
    return {org.code: org for org in organisms}


async def find_orthologs_for_proteins(
    db: AsyncSession,
    protein_accessions: list[str],
    target_organism_ids: list[int],
) -> dict[str, dict[str, list[str]]]:
    """
    Find orthologs for a list of proteins in target organisms using legacy DB.

    Returns: {source_accession: {organism_code: [ortholog_accessions]}}
    """
    if not protein_accessions:
        return {}

    # Get protein IDs for the query proteins
    result = await db.execute(
        select(Protein).where(Protein.uniprot_accession.in_(protein_accessions))
    )
    query_proteins = {p.uniprot_accession: p for p in result.scalars().all()}

    if not query_proteins:
        return {}

    protein_ids = [p.id for p in query_proteins.values()]

    # Get all ortholog pairs involving these proteins
    result = await db.execute(
        select(OrthologPair)
        .options(
            joinedload(OrthologPair.protein_a).joinedload(Protein.organism),
            joinedload(OrthologPair.protein_b).joinedload(Protein.organism),
        )
        .where(
            or_(
                OrthologPair.protein_a_id.in_(protein_ids),
                OrthologPair.protein_b_id.in_(protein_ids),
            )
        )
    )
    pairs = result.unique().scalars().all()

    # Build mapping: source_accession -> {organism_code: [ortholog_accessions]}
    orthologs: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    target_org_set = set(target_organism_ids)

    for pair in pairs:
        pa = pair.protein_a
        pb = pair.protein_b

        # Determine which is source, which is target
        if pa.uniprot_accession in query_proteins:
            source_acc = pa.uniprot_accession
            target = pb
        elif pb.uniprot_accession in query_proteins:
            source_acc = pb.uniprot_accession
            target = pa
        else:
            continue

        if target.organism and target.organism_id and target.organism.id in target_org_set:
            code = target.organism.code
            acc = target.uniprot_accession
            if acc not in orthologs[source_acc][code]:
                orthologs[source_acc][code].append(acc)

    return dict(orthologs)


async def build_ortholog_groups(
    db: AsyncSession,
    seed_proteins: dict[str, list[str]],
    organism_map: dict[str, Organism],
) -> list[dict]:
    """
    Build ortholog groups from seed proteins.

    Args:
        seed_proteins: {organism_code: [accessions]} — proteins annotated with query GO terms
        organism_map: {code: Organism} — selected organisms

    Returns list of ortholog group dicts:
        [{
            "group_id": str,
            "source": str,
            "proteins": {org_code: [accessions]},
            "species_count": int,
        }]
    """
    all_accessions = []
    acc_to_org: dict[str, str] = {}
    for code, accessions in seed_proteins.items():
        for acc in accessions:
            all_accessions.append(acc)
            acc_to_org[acc] = code

    if not all_accessions:
        return []

    target_org_ids = [org.id for org in organism_map.values()]

    # Get orthologs from legacy DB
    ortholog_map = await find_orthologs_for_proteins(
        db, all_accessions, target_org_ids
    )

    # Build groups: each seed protein + its orthologs form a group
    groups = []
    seen_group_keys: set[str] = set()
    group_counter = 0

    for source_acc in all_accessions:
        source_code = acc_to_org[source_acc]

        proteins_by_org: dict[str, list[str]] = defaultdict(list)
        proteins_by_org[source_code].append(source_acc)

        if source_acc in ortholog_map:
            for org_code, orth_accs in ortholog_map[source_acc].items():
                if org_code in organism_map:
                    proteins_by_org[org_code].extend(orth_accs)

        # Deduplicate within each organism
        proteins_by_org = {
            code: sorted(set(accs))
            for code, accs in proteins_by_org.items()
        }

        # Create a group key to avoid duplicate groups
        group_key = "|".join(
            f"{k}:{','.join(v)}" for k, v in sorted(proteins_by_org.items())
        )
        if group_key in seen_group_keys:
            continue
        seen_group_keys.add(group_key)

        group_counter += 1
        groups.append({
            "group_id": f"OFT-{group_counter:05d}",
            "source": "legacy",
            "proteins": dict(proteins_by_org),
            "species_count": len(proteins_by_org),
        })

    logger.info(f"Built {len(groups)} ortholog groups from {len(all_accessions)} seed proteins")
    return groups


async def enrich_groups_with_live_orthologs(
    db: AsyncSession,
    groups: list[dict],
    organism_map: dict[str, Organism],
) -> list[dict]:
    """
    Enrich ortholog groups with live OMA data for species not covered by legacy DB.

    Only queries OMA for groups that are missing expected species.
    """
    from app.integrations.oma_client import oma_client

    target_codes = set(organism_map.keys())
    taxid_to_code = {org.taxonomy_id: code for code, org in organism_map.items()}

    enriched_count = 0

    for group in groups:
        present_codes = set(group["proteins"].keys())
        missing_codes = target_codes - present_codes

        if not missing_codes:
            continue

        # Pick a representative protein to query OMA
        representative_acc = None
        for accs in group["proteins"].values():
            if accs:
                representative_acc = accs[0]
                break

        if not representative_acc:
            continue

        try:
            oma_orthologs = await oma_client.get_orthologs(db, representative_acc, rel_type="1:1")
            for orth in oma_orthologs:
                taxid = orth.get("taxonomy_id")
                if taxid and taxid in taxid_to_code:
                    code = taxid_to_code[taxid]
                    if code in missing_codes:
                        canonical = orth.get("canonical_id", "")
                        if canonical and canonical not in group["proteins"].get(code, []):
                            group["proteins"].setdefault(code, []).append(canonical)
                            enriched_count += 1

            group["species_count"] = len(group["proteins"])
        except Exception as e:
            logger.debug(f"OMA enrichment failed for {representative_acc}: {e}")

    if enriched_count:
        logger.info(f"OMA enrichment added {enriched_count} orthologs to groups")

    return groups
