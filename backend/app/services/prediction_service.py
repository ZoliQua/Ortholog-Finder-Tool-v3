"""
Novel annotation prediction service.

Ports the H/M (Hit/Member) ratio logic from the PHP QueryGO class
(inc_analyzer_dumper.php).

Key concept:
- "Hit" = protein annotated with the query GO term
- "Member" = protein present in the ortholog group for that species
- H/M ratio = how many group members in a species are annotated

Novel prediction thresholds (from original tool):
- All-but-one species have GO annotation hits
- Average H/M ratio > 0.79
- Total H/M ratio > 0.49
"""

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Original thresholds from PhD tool
NOVEL_PREDICTION_AVG_HM_THRESHOLD = 0.79
NOVEL_PREDICTION_TOTAL_HM_THRESHOLD = 0.49


@dataclass
class SpeciesHMScore:
    """H/M ratio for a single species in an ortholog group."""
    species_code: str
    hit_count: int = 0
    member_count: int = 0

    @property
    def ratio(self) -> float:
        if self.member_count == 0:
            return 0.0
        return self.hit_count / self.member_count

    @property
    def has_hits(self) -> bool:
        return self.hit_count > 0


@dataclass
class GroupPrediction:
    """Prediction result for an ortholog group."""
    group_id: str
    species_scores: dict[str, SpeciesHMScore] = field(default_factory=dict)
    avg_hm_ratio: float = 0.0
    total_hm_ratio: float = 0.0
    hit_species_count: int = 0
    total_species_count: int = 0
    is_conserved_core: bool = False
    is_novel_prediction: bool = False
    predicted_species: list[str] = field(default_factory=list)

    @property
    def conservation_score(self) -> float:
        """Conservation score: fraction of species with hits."""
        if self.total_species_count == 0:
            return 0.0
        return self.hit_species_count / self.total_species_count


def compute_hm_ratios(
    group: dict,
    hit_proteins: dict[str, set[str]],
    selected_species: list[str],
) -> GroupPrediction:
    """
    Compute Hit/Member ratios for an ortholog group.

    Args:
        group: ortholog group dict with "proteins": {code: [accessions]}
        hit_proteins: {species_code: set(accessions)} — proteins annotated with query GO term
        selected_species: list of species codes in this analysis

    Returns: GroupPrediction with all scores computed
    """
    prediction = GroupPrediction(group_id=group["group_id"])
    prediction.total_species_count = len(selected_species)

    total_hits = 0
    total_members = 0
    ratios = []

    for code in selected_species:
        members = group.get("proteins", {}).get(code, [])
        hits_in_species = hit_proteins.get(code, set())

        hit_count = sum(1 for acc in members if acc in hits_in_species)
        member_count = len(members)

        score = SpeciesHMScore(
            species_code=code,
            hit_count=hit_count,
            member_count=member_count,
        )
        prediction.species_scores[code] = score

        if member_count > 0:
            total_hits += hit_count
            total_members += member_count
            if score.has_hits:
                prediction.hit_species_count += 1
                ratios.append(score.ratio)

    # Average H/M ratio (average of per-species ratios for species with hits)
    if ratios:
        prediction.avg_hm_ratio = sum(ratios) / len(ratios)

    # Total H/M ratio
    if total_members > 0:
        prediction.total_hm_ratio = total_hits / total_members

    # Conserved core: all selected species have at least one hit
    prediction.is_conserved_core = (
        prediction.hit_species_count == prediction.total_species_count
    )

    # Novel prediction: exactly one species missing hits,
    # plus H/M thresholds met
    missing_species = [
        code for code in selected_species
        if code in prediction.species_scores
        and prediction.species_scores[code].member_count > 0
        and not prediction.species_scores[code].has_hits
    ]

    if (
        len(missing_species) == 1
        and prediction.hit_species_count == prediction.total_species_count - 1
        and prediction.avg_hm_ratio > NOVEL_PREDICTION_AVG_HM_THRESHOLD
        and prediction.total_hm_ratio > NOVEL_PREDICTION_TOTAL_HM_THRESHOLD
    ):
        prediction.is_novel_prediction = True
        prediction.predicted_species = missing_species

    return prediction


def compute_predictions_for_groups(
    groups: list[dict],
    hit_proteins: dict[str, set[str]],
    selected_species: list[str],
) -> list[GroupPrediction]:
    """
    Compute H/M ratios and novel predictions for all ortholog groups.

    Args:
        groups: list of ortholog group dicts
        hit_proteins: {species_code: set(accessions)} — GO-annotated proteins
        selected_species: list of species codes

    Returns: list of GroupPrediction objects
    """
    predictions = []

    for group in groups:
        prediction = compute_hm_ratios(group, hit_proteins, selected_species)
        predictions.append(prediction)

    conserved = sum(1 for p in predictions if p.is_conserved_core)
    novel = sum(1 for p in predictions if p.is_novel_prediction)

    logger.info(
        f"Predictions: {len(predictions)} groups, "
        f"{conserved} conserved core, {novel} novel predictions"
    )

    return predictions
