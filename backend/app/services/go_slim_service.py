"""
GO Slim analysis service for MODE B (GO Extension Tool).

Provides:
- List available GO Slim terms and dates
- Query pre-computed results for a specific GO term + date
- Compare results across dates (time series)
- Compute conserved core and novel predictions from pre-computed data
"""

import json
import logging
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.go_slim_result import GoSlimResult

from itertools import combinations as iter_combinations

logger = logging.getLogger(__name__)

SPECIES_ORDER = ["at", "ce", "dm", "dr", "hs", "sc", "sp"]
SPECIES_LETTERS = {sp: chr(65 + i) for i, sp in enumerate(SPECIES_ORDER)}  # at→A, ce→B, ...
LETTERS_SPECIES = {v: k for k, v in SPECIES_LETTERS.items()}


async def get_available_go_terms(db: AsyncSession) -> list[dict]:
    """Return all GO terms that have pre-computed results, with row counts per date."""
    result = await db.execute(
        select(
            GoSlimResult.go_term_id,
            GoSlimResult.go_term_name,
            GoSlimResult.data_date,
            func.count(GoSlimResult.id),
        )
        .group_by(GoSlimResult.go_term_id, GoSlimResult.go_term_name, GoSlimResult.data_date)
        .order_by(GoSlimResult.go_term_id, GoSlimResult.data_date)
    )
    rows = result.all()

    # Group by GO term
    terms = {}
    for go_id, go_name, date, count in rows:
        if go_id not in terms:
            terms[go_id] = {"go_term_id": go_id, "go_term_name": go_name, "dates": {}}
        terms[go_id]["dates"][date] = count

    return sorted(terms.values(), key=lambda t: t["go_term_id"])


async def get_available_dates(db: AsyncSession) -> list[str]:
    """Return all available data dates."""
    result = await db.execute(
        select(distinct(GoSlimResult.data_date)).order_by(GoSlimResult.data_date)
    )
    return [row[0] for row in result.all()]


async def query_go_slim(
    db: AsyncSession,
    go_term_id: str,
    data_date: str,
    min_hit_species: int = 1,
) -> dict:
    """Query pre-computed GO Slim results for a specific term and date.

    Returns the full result set with KOG groups, H/M ratios, and per-species data.
    """
    result = await db.execute(
        select(GoSlimResult)
        .where(GoSlimResult.go_term_id == go_term_id)
        .where(GoSlimResult.data_date == data_date)
        .where(GoSlimResult.hit_species >= min_hit_species)
        .order_by(GoSlimResult.avg_hm.desc())
    )
    rows = result.scalars().all()

    if not rows:
        return {
            "go_term_id": go_term_id,
            "data_date": data_date,
            "total_groups": 0,
            "groups": [],
            "statistics": {},
        }

    groups = []
    conserved_core = 0
    novel_predictions = 0

    for row in rows:
        per_species_total = json.loads(row.per_species_total) if row.per_species_total else {}
        per_species_hit = json.loads(row.per_species_hit) if row.per_species_hit else {}

        # Determine conserved core: all species have hits
        is_conserved = row.hit_species == row.total_species and row.total_species > 0

        # Novel prediction: exactly 1 species missing, high H/M ratios
        is_novel = (
            row.hit_species == row.total_species - 1
            and row.avg_hm > 0.79
            and row.total_hm > 0.49
        )

        # Find predicted species (the one missing hits)
        predicted_species = None
        if is_novel:
            for code, hit_val in per_species_hit.items():
                total_val = per_species_total.get(code, "")
                if total_val and not hit_val:
                    predicted_species = code
                    break

        if is_conserved:
            conserved_core += 1
        if is_novel:
            novel_predictions += 1

        groups.append({
            "kog_group_id": row.kog_group_id,
            "avg_hm": row.avg_hm,
            "total_hm": row.total_hm,
            "hit_proteins": row.hit_proteins,
            "total_proteins": row.total_proteins,
            "hit_species": row.hit_species,
            "total_species": row.total_species,
            "per_species_total": per_species_total,
            "per_species_hit": per_species_hit,
            "is_conserved_core": is_conserved,
            "is_novel_prediction": is_novel,
            "predicted_species": predicted_species,
        })

    return {
        "go_term_id": go_term_id,
        "go_term_name": rows[0].go_term_name if rows else "",
        "data_date": data_date,
        "total_groups": len(groups),
        "conserved_core_count": conserved_core,
        "novel_prediction_count": novel_predictions,
        "groups": groups,
        "statistics": {
            "total_kog_groups": len(groups),
            "avg_hit_species": sum(g["hit_species"] for g in groups) / len(groups) if groups else 0,
            "avg_hm_mean": sum(g["avg_hm"] for g in groups) / len(groups) if groups else 0,
        },
    }


async def compute_venn_overlaps(
    db: AsyncSession,
    go_term_id: str,
    data_date: str,
    use_hit: bool = True,
) -> dict:
    """Compute exclusive Venn diagram overlaps for 7 species.

    For each KOG group, determine which exact combination of species has data
    (hit or total proteins). Then count exclusive intersections — a group
    belongs to exactly one region of the Venn diagram.

    Returns: {
        "overlaps": {"A": 5, "AB": 3, "ABCDEFG": 12, ...},
        "kog_mapping": {"A": ["KOG1234", ...], "AB": ["KOG5678", ...], ...},
        "species_sums": {"A": 42, "B": 38, ...},
        "species_labels": {"A": "A. thaliana", ...},
        "total_groups": 133,
    }
    """
    result = await db.execute(
        select(GoSlimResult)
        .where(GoSlimResult.go_term_id == go_term_id)
        .where(GoSlimResult.data_date == data_date)
    )
    rows = result.scalars().all()

    species_names = {
        "A": "A. thaliana", "B": "C. elegans", "C": "D. melanogaster",
        "D": "D. rerio", "E": "H. sapiens", "F": "S. cerevisiae", "G": "S. pombe",
    }

    # Generate all 127 combinations
    letters = list("ABCDEFG")
    all_combos = []
    for r in range(1, 8):
        for combo in iter_combinations(letters, r):
            all_combos.append("".join(combo))

    overlaps = {c: 0 for c in all_combos}
    kog_mapping = {c: [] for c in all_combos}
    species_sums = {l: 0 for l in letters}

    for row in rows:
        per_species = json.loads(row.per_species_hit if use_hit else row.per_species_total) if (row.per_species_hit if use_hit else row.per_species_total) else {}

        # Determine which species have data
        present_letters = []
        for sp, letter in SPECIES_LETTERS.items():
            val = per_species.get(sp, "")
            if val and val.strip():
                present_letters.append(letter)

        if not present_letters:
            continue

        # Exact combination key
        combo_key = "".join(sorted(present_letters))
        if combo_key in overlaps:
            overlaps[combo_key] += 1
            kog_mapping[combo_key].append(row.kog_group_id)

        # Species sums (inclusive — count in all regions containing this letter)
        for letter in present_letters:
            species_sums[letter] += 1

    # Filter out zero-count combinations for cleaner response
    non_zero_overlaps = {k: v for k, v in overlaps.items() if v > 0}

    total = sum(1 for row in rows
                if any((json.loads(row.per_species_hit) if row.per_species_hit else {}).get(sp, "").strip()
                       for sp in SPECIES_ORDER)) if use_hit else len(rows)

    return {
        "go_term_id": go_term_id,
        "data_date": data_date,
        "mode": "hit" if use_hit else "total",
        "overlaps": overlaps,  # All 127, including zeros (SVG needs them)
        "kog_mapping": {k: v for k, v in kog_mapping.items() if v},  # Only non-empty
        "species_sums": species_sums,
        "species_labels": species_names,
        "total_groups": sum(overlaps.values()),
    }


async def compare_dates(
    db: AsyncSession,
    go_term_id: str,
    dates: list[str],
) -> dict:
    """Compare GO Slim results across dates for time series analysis."""
    comparisons = {}
    for date in sorted(dates):
        result = await query_go_slim(db, go_term_id, date)
        comparisons[date] = {
            "total_groups": result["total_groups"],
            "conserved_core_count": result["conserved_core_count"],
            "novel_prediction_count": result["novel_prediction_count"],
            "statistics": result["statistics"],
        }

    return {
        "go_term_id": go_term_id,
        "dates": sorted(dates),
        "comparisons": comparisons,
    }
