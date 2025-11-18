"""
Venn diagram / set intersection service.

Ports the combinatorial logic from the PHP VennDiagram class
(inc_functions.php) and the analyzer counting from QueryGO.

Computes all 2^n - 1 non-empty subset intersections for n species.
For 2-7 species → classical Venn regions
For 8-10 species → UpSet-style intersection data
"""

import logging
from itertools import combinations

logger = logging.getLogger(__name__)


def generate_all_subsets(species_codes: list[str]) -> list[tuple[str, ...]]:
    """
    Generate all non-empty subsets of species codes.

    For n species, returns 2^n - 1 subsets.
    E.g., for ["SC", "SP", "HS"]:
      ("SC",), ("SP",), ("HS",),
      ("SC","SP"), ("SC","HS"), ("SP","HS"),
      ("SC","SP","HS")
    """
    subsets = []
    for r in range(1, len(species_codes) + 1):
        for combo in combinations(species_codes, r):
            subsets.append(combo)
    return subsets


def compute_venn_intersections(
    groups: list[dict],
    species_codes: list[str],
) -> dict[str, int]:
    """
    Compute exclusive intersection counts for Venn diagram regions.

    Each ortholog group is assigned to exactly ONE Venn region based on
    which species it covers. A group covering SC, SP, and HS goes into
    the "SC,SP,HS" region (the exclusive 3-way intersection).

    Args:
        groups: list of ortholog group dicts with "proteins": {code: [accs]}
        species_codes: ordered list of selected species codes

    Returns: {"SC,SP": 5, "SC,SP,HS": 12, ...} — count per region
    """
    code_set = set(species_codes)

    # Count groups per exact species combination
    region_counts: dict[str, int] = {}

    for group in groups:
        # Which of the selected species does this group cover?
        present = sorted(
            code for code in group.get("proteins", {}).keys()
            if code in code_set and len(group["proteins"].get(code, [])) > 0
        )

        if not present:
            continue

        region_key = ",".join(present)
        region_counts[region_key] = region_counts.get(region_key, 0) + 1

    return region_counts


def compute_inclusive_intersections(
    groups: list[dict],
    species_codes: list[str],
) -> dict[str, int]:
    """
    Compute inclusive intersection counts (a group in SC,SP,HS counts in
    all subsets: SC, SP, HS, SC+SP, SC+HS, SP+HS, SC+SP+HS).

    Useful for UpSet plots and statistical analysis.
    """
    code_set = set(species_codes)

    # First, find which species each group covers
    group_species: list[set[str]] = []
    for group in groups:
        present = {
            code for code in group.get("proteins", {}).keys()
            if code in code_set and len(group["proteins"].get(code, [])) > 0
        }
        if present:
            group_species.append(present)

    # Count for each subset how many groups include ALL species in that subset
    subsets = generate_all_subsets(species_codes)
    inclusive: dict[str, int] = {}

    for subset in subsets:
        subset_set = set(subset)
        count = sum(1 for gs in group_species if subset_set.issubset(gs))
        if count > 0:
            key = ",".join(subset)
            inclusive[key] = count

    return inclusive


def build_venn_data(
    groups: list[dict],
    species_codes: list[str],
    organism_names: dict[str, str],
) -> dict:
    """
    Build complete Venn diagram data structure.

    Args:
        groups: ortholog groups
        species_codes: selected species codes (ordered)
        organism_names: {code: display_name} e.g. {"sc": "S.cerevisiae"}

    Returns dict compatible with VennData schema.
    """
    intersections = compute_venn_intersections(groups, species_codes)
    total_groups = sum(intersections.values())

    # For UpSet plots (8+ species), include inclusive intersections
    use_upset = len(species_codes) > 7
    if use_upset:
        inclusive = compute_inclusive_intersections(groups, species_codes)
    else:
        inclusive = None

    result = {
        "intersections": intersections,
        "species_labels": {
            code: organism_names.get(code, code) for code in species_codes
        },
        "total_groups": total_groups,
    }

    if inclusive:
        result["inclusive_intersections"] = inclusive

    logger.info(
        f"Venn data: {len(species_codes)} species, "
        f"{total_groups} groups in {len(intersections)} regions"
    )

    return result
