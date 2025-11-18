"""
Core analysis pipeline orchestrator.

Reimplements the Lekeres class pipeline from functions.php + QueryGO from
inc_analyzer_dumper.php, adapted for live API data + legacy DB.

Pipeline:
1. Resolve GO terms → seed proteins (QuickGO or presets)
2. Build ortholog groups (legacy DB + OMA live)
3. Apply conservation filters (query levels 2-5)
4. Enrich with pathway data
5. Compute H/M ratios and novel predictions
6. Build network data (STRING PPI)
7. Compute Venn diagram intersections

Query Levels (from original tool):
  Level 2: Orthologs must exist in ALL selected species
  Level 3: Must have pathway annotations
  Level 4: Must appear in published screen hit lists
  Level 5: Must have conserved pathways across ALL species
"""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organism import Organism
from app.models.preset import Preset
from app.models.protein import Protein
from app.models.screen import ScreenHit
from app.schemas.analysis import (
    AnalysisRequest,
    AnalysisResponse,
    OrthologGroupResult,
    VennData,
)
from app.services.ortholog_service import (
    build_ortholog_groups,
    enrich_groups_with_live_orthologs,
    get_organisms_by_codes,
)
from app.services.pathway_service import (
    analyze_pathway_conservation,
    enrich_groups_with_pathways,
    filter_groups_by_pathways,
)
from app.services.prediction_service import (
    GroupPrediction,
    compute_predictions_for_groups,
)
from app.services.venn_service import build_venn_data

logger = logging.getLogger(__name__)


async def _resolve_go_terms(
    db: AsyncSession,
    request: AnalysisRequest,
) -> list[str]:
    """Resolve GO terms from request: either explicit list or from preset."""
    if request.go_terms:
        return request.go_terms

    if request.preset_slug:
        result = await db.execute(
            select(Preset).where(Preset.slug == request.preset_slug)
        )
        preset = result.scalar_one_or_none()
        if preset and preset.go_terms:
            return preset.go_terms

    return []


async def _resolve_seed_proteins(
    db: AsyncSession,
    go_terms: list[str],
    organism_map: dict[str, Organism],
) -> dict[str, list[str]]:
    """
    Find proteins annotated with the given GO terms in each selected species.

    Strategy:
    1. Check local go_annotations table (from legacy import, if populated)
    2. Query QuickGO API for each GO term + species
    3. Cross-reference returned accessions with proteins in our DB
       (only proteins in our DB can be used for ortholog group building)

    Returns: {organism_code: [accessions]}
    """
    from app.models.go_annotation import GoAnnotation

    seed_proteins: dict[str, list[str]] = {}
    org_id_to_code = {org.id: code for code, org in organism_map.items()}

    # Strategy 1: Query local go_annotations table
    result = await db.execute(
        select(GoAnnotation.protein_id, GoAnnotation.go_term_id)
        .where(GoAnnotation.go_term_id.in_(go_terms))
    )
    local_annotations = result.all()

    if local_annotations:
        protein_ids = list({row[0] for row in local_annotations})
        result = await db.execute(
            select(Protein).where(Protein.id.in_(protein_ids))
        )
        proteins = result.scalars().all()

        for protein in proteins:
            if protein.organism_id in org_id_to_code:
                code = org_id_to_code[protein.organism_id]
                seed_proteins.setdefault(code, []).append(protein.uniprot_accession)

    if seed_proteins:
        total = sum(len(v) for v in seed_proteins.values())
        logger.info(f"Resolved {total} seed proteins from local DB across {len(seed_proteins)} species")
        return seed_proteins

    # Strategy 2: QuickGO API → cross-reference with our DB
    from app.integrations.quickgo_client import quickgo_client

    # Collect all accessions from QuickGO
    quickgo_accessions: dict[str, set[str]] = {}

    for go_term in go_terms:
        for code, org in organism_map.items():
            try:
                annotations = await quickgo_client.get_annotations(
                    db, go_term, taxonomy_id=org.taxonomy_id, limit=200
                )
                if isinstance(annotations, list):
                    for ann in annotations:
                        acc = ann.get("accession", "")
                        if acc:
                            quickgo_accessions.setdefault(code, set()).add(acc)
            except Exception as e:
                logger.debug(f"QuickGO query failed for {go_term}/{code}: {e}")

    if not quickgo_accessions:
        logger.info("No annotations from QuickGO")
        return {}

    total_from_api = sum(len(v) for v in quickgo_accessions.values())
    logger.info(f"QuickGO returned {total_from_api} unique accessions across {len(quickgo_accessions)} species")

    # Cross-reference: keep only accessions that exist in our protein DB
    all_api_accessions = set()
    for accs in quickgo_accessions.values():
        all_api_accessions.update(accs)

    result = await db.execute(
        select(Protein)
        .where(Protein.uniprot_accession.in_(list(all_api_accessions)))
    )
    known_proteins = {p.uniprot_accession: p for p in result.scalars().all()}

    for code in quickgo_accessions:
        matched = [acc for acc in quickgo_accessions[code] if acc in known_proteins]
        if matched:
            seed_proteins[code] = sorted(matched)

    total_matched = sum(len(v) for v in seed_proteins.values())
    logger.info(
        f"Cross-referenced: {total_matched}/{total_from_api} proteins exist in our DB "
        f"across {len(seed_proteins)} species"
    )

    return seed_proteins


async def _get_screen_hit_accessions(
    db: AsyncSession,
    organism_ids: list[int],
) -> set[str]:
    """Get all protein accessions that appear in published screen hit lists."""
    result = await db.execute(
        select(Protein.uniprot_accession)
        .join(ScreenHit, ScreenHit.protein_id == Protein.id)
        .where(Protein.organism_id.in_(organism_ids))
    )
    return {row[0] for row in result.all()}


def _apply_stringency_filter(
    groups: list[dict],
    stringency: int,
    selected_species: list[str],
    screen_hits: set[str],
) -> list[dict]:
    """
    Apply query level filters (from original Lekeres class).

    Level 2: Orthologs in ALL selected species
    Level 3: Must have pathway annotations
    Level 4: Must appear in screen hit lists
    Level 5: Conserved pathways across ALL species
    """
    filtered = groups

    if stringency >= 2:
        # Level 2: group must have proteins in ALL selected species
        filtered = [
            g for g in filtered
            if all(
                len(g.get("proteins", {}).get(code, [])) > 0
                for code in selected_species
            )
        ]
        logger.info(f"Level 2 filter: {len(filtered)} groups (all {len(selected_species)} species)")

    if stringency >= 3:
        # Level 3: must have pathway annotations
        filtered = filter_groups_by_pathways(
            filtered, selected_species, require_all_species=False
        )
        logger.info(f"Level 3 filter: {len(filtered)} groups (with pathways)")

    if stringency >= 4:
        # Level 4: at least one protein must be in a published screen
        filtered = [
            g for g in filtered
            if any(
                acc in screen_hits
                for accs in g.get("proteins", {}).values()
                for acc in accs
            )
        ]
        logger.info(f"Level 4 filter: {len(filtered)} groups (in screen lists)")

    if stringency >= 5:
        # Level 5: conserved pathways across ALL species
        filtered = filter_groups_by_pathways(
            filtered, selected_species, require_all_species=True
        )
        logger.info(f"Level 5 filter: {len(filtered)} groups (conserved pathways)")

    return filtered


def _build_response_groups(
    groups: list[dict],
    predictions: list[GroupPrediction],
) -> list[OrthologGroupResult]:
    """Convert internal group dicts + predictions to response schema."""
    prediction_map = {p.group_id: p for p in predictions}

    results = []
    for group in groups:
        gid = group["group_id"]
        pred = prediction_map.get(gid)

        result = OrthologGroupResult(
            group_id=gid,
            source=group.get("source", "legacy"),
            proteins=group.get("proteins", {}),
            conservation_score=pred.conservation_score if pred else 0.0,
            is_conserved_core=pred.is_conserved_core if pred else False,
            is_novel_prediction=pred.is_novel_prediction if pred else False,
            predicted_species=pred.predicted_species if pred else None,
            pathway_annotations=group.get("pathway_annotations"),
        )
        results.append(result)

    # Sort: conserved core first, then by conservation score descending
    results.sort(
        key=lambda r: (
            -int(r.is_conserved_core),
            -int(r.is_novel_prediction),
            -r.conservation_score,
        )
    )

    return results


async def run_analysis(
    db: AsyncSession,
    request: AnalysisRequest,
) -> AnalysisResponse:
    """
    Main analysis pipeline.

    Orchestrates the full workflow from GO term resolution to final results.
    """
    logger.info(
        f"Starting analysis: species={request.organism_codes}, "
        f"go_terms={request.go_terms}, preset={request.preset_slug}, "
        f"stringency={request.stringency}"
    )

    # Step 0: Load organisms
    organism_map = await get_organisms_by_codes(db, request.organism_codes)
    if len(organism_map) < 2:
        return _empty_response(request, "Need at least 2 valid organism codes")

    selected_species = sorted(organism_map.keys())

    # Step 1: Resolve GO terms
    go_terms = await _resolve_go_terms(db, request)
    if not go_terms:
        return _empty_response(request, "No GO terms resolved from request")

    # Step 2: Find seed proteins annotated with GO terms
    seed_proteins = await _resolve_seed_proteins(db, go_terms, organism_map)
    if not seed_proteins:
        return _empty_response(request, "No proteins found for the given GO terms")

    # Build hit protein sets (for H/M ratio computation)
    hit_proteins: dict[str, set[str]] = {
        code: set(accs) for code, accs in seed_proteins.items()
    }

    # Step 3: Build ortholog groups from seed proteins
    groups = await build_ortholog_groups(db, seed_proteins, organism_map)
    if not groups:
        return _empty_response(request, "No ortholog groups could be built")

    logger.info(f"Built {len(groups)} initial ortholog groups")

    # Step 3b: Enrich with live OMA orthologs for missing species
    # Limit to top 200 groups to avoid excessive API calls
    if len(groups) > 200:
        enriched_groups = await enrich_groups_with_live_orthologs(
            db, groups[:200], organism_map
        )
        groups = enriched_groups + groups[200:]  # append un-enriched remainder
    else:
        groups = await enrich_groups_with_live_orthologs(db, groups, organism_map)

    # Step 4: Enrich with pathway data (from local DB)
    groups = await enrich_groups_with_pathways(db, groups)

    # Compute Venn diagram BEFORE stringency filtering
    # (shows full species distribution across all groups)
    organism_names = {code: org.name_short for code, org in organism_map.items()}
    venn_data = build_venn_data(groups, selected_species, organism_names)

    # Step 5: Apply stringency filters
    screen_hits = await _get_screen_hit_accessions(
        db, [org.id for org in organism_map.values()]
    )
    filtered_groups = _apply_stringency_filter(
        groups, request.stringency, selected_species, screen_hits
    )

    if not filtered_groups:
        return _empty_response(
            request,
            f"No groups passed stringency level {request.stringency} filter"
        )

    # Step 6: Compute H/M ratios and predictions (on filtered groups)
    predictions = compute_predictions_for_groups(
        filtered_groups, hit_proteins, selected_species
    )

    # Step 7: Analyze pathway conservation
    pathway_conservation = analyze_pathway_conservation(
        filtered_groups, selected_species
    )

    # Build response
    response_groups = _build_response_groups(filtered_groups, predictions)

    conserved_core_count = sum(1 for g in response_groups if g.is_conserved_core)
    novel_prediction_count = sum(1 for g in response_groups if g.is_novel_prediction)

    # Apply hit_threshold filter
    if request.hit_threshold > 1:
        pred_map = {p.group_id: p for p in predictions}
        response_groups = [
            g for g in response_groups
            if (pred_map.get(g.group_id) and
                pred_map[g.group_id].hit_species_count >= request.hit_threshold)
        ]

    response = AnalysisResponse(
        query=request,
        total_groups=len(response_groups),
        conserved_core_count=conserved_core_count,
        novel_prediction_count=novel_prediction_count,
        ortholog_groups=response_groups,
        venn_data=VennData(**venn_data),
        statistics={
            "seed_protein_count": sum(len(v) for v in seed_proteins.values()),
            "initial_group_count": venn_data.get("total_groups", 0),
            "go_terms_used": go_terms,
            "stringency_level": request.stringency,
            "species_count": len(selected_species),
            "conserved_pathways": sum(
                1 for v in pathway_conservation.values() if v["is_conserved"]
            ),
            "fully_conserved_pathways": sum(
                1 for v in pathway_conservation.values() if v["is_fully_conserved"]
            ),
        },
    )

    logger.info(
        f"Analysis complete: {response.total_groups} groups, "
        f"{conserved_core_count} conserved core, "
        f"{novel_prediction_count} novel predictions"
    )

    return response


def _empty_response(request: AnalysisRequest, message: str) -> AnalysisResponse:
    """Return an empty response with an informative message."""
    logger.warning(f"Empty analysis result: {message}")
    return AnalysisResponse(
        query=request,
        total_groups=0,
        conserved_core_count=0,
        novel_prediction_count=0,
        ortholog_groups=[],
        venn_data=VennData(
            intersections={},
            species_labels={code: code for code in request.organism_codes},
            total_groups=0,
        ),
        statistics={"status": "empty", "message": message},
    )
