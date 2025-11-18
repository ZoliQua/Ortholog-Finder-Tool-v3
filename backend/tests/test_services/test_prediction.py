"""Tests for the prediction service (H/M ratio computation)."""

import pytest

from app.services.prediction_service import (
    compute_hm_ratios,
    compute_predictions_for_groups,
    NOVEL_PREDICTION_AVG_HM_THRESHOLD,
    NOVEL_PREDICTION_TOTAL_HM_THRESHOLD,
)


def _make_group(group_id: str, proteins: dict[str, list[str]]) -> dict:
    return {"group_id": group_id, "proteins": proteins}


class TestComputeHMRatios:
    def test_all_species_annotated_is_conserved_core(self):
        """Group with hits in all species → conserved core."""
        group = _make_group("G1", {
            "sc": ["P38903"],
            "sp": ["P04551"],
            "hs": ["P06493"],
        })
        hits = {
            "sc": {"P38903"},
            "sp": {"P04551"},
            "hs": {"P06493"},
        }
        pred = compute_hm_ratios(group, hits, ["sc", "sp", "hs"])

        assert pred.is_conserved_core is True
        assert pred.hit_species_count == 3
        assert pred.total_species_count == 3
        assert pred.conservation_score == 1.0
        assert pred.avg_hm_ratio == 1.0
        assert pred.total_hm_ratio == 1.0

    def test_one_species_missing_is_not_conserved_core(self):
        """Group with hits in 2/3 species → not conserved core."""
        group = _make_group("G2", {
            "sc": ["P38903"],
            "sp": ["P04551"],
            "hs": ["P06493"],
        })
        hits = {
            "sc": {"P38903"},
            "sp": {"P04551"},
            "hs": set(),  # no hits in human
        }
        pred = compute_hm_ratios(group, hits, ["sc", "sp", "hs"])

        assert pred.is_conserved_core is False
        assert pred.hit_species_count == 2

    def test_novel_prediction_conditions(self):
        """Novel prediction: 1 species missing, high H/M ratios."""
        group = _make_group("G3", {
            "sc": ["P1"],
            "sp": ["P2"],
            "hs": ["P3"],
            "dm": ["P4"],
            "at": ["P5"],
        })
        # 4 out of 5 species annotated, all with perfect H/M
        hits = {
            "sc": {"P1"},
            "sp": {"P2"},
            "hs": {"P3"},
            "dm": {"P4"},
            "at": set(),  # missing — prediction target
        }
        pred = compute_hm_ratios(group, hits, ["sc", "sp", "hs", "dm", "at"])

        assert pred.is_novel_prediction is True
        assert pred.predicted_species == ["at"]
        assert pred.avg_hm_ratio > NOVEL_PREDICTION_AVG_HM_THRESHOLD
        assert pred.total_hm_ratio > NOVEL_PREDICTION_TOTAL_HM_THRESHOLD

    def test_no_novel_prediction_when_two_missing(self):
        """No novel prediction when 2+ species missing hits."""
        group = _make_group("G4", {
            "sc": ["P1"],
            "sp": ["P2"],
            "hs": ["P3"],
            "dm": ["P4"],
            "at": ["P5"],
        })
        hits = {
            "sc": {"P1"},
            "sp": {"P2"},
            "hs": {"P3"},
            "dm": set(),
            "at": set(),
        }
        pred = compute_hm_ratios(group, hits, ["sc", "sp", "hs", "dm", "at"])

        assert pred.is_novel_prediction is False

    def test_no_novel_prediction_when_low_hm_ratio(self):
        """No novel prediction when H/M ratio below threshold."""
        # 4 species with 1 hit each but also 4 non-hit members
        group = _make_group("G5", {
            "sc": ["P1", "P1b", "P1c", "P1d"],
            "sp": ["P2", "P2b", "P2c", "P2d"],
            "hs": ["P3", "P3b", "P3c", "P3d"],
            "dm": ["P4", "P4b", "P4c", "P4d"],
            "at": ["P5"],
        })
        hits = {
            "sc": {"P1"},       # 1/4 = 0.25
            "sp": {"P2"},       # 1/4 = 0.25
            "hs": {"P3"},       # 1/4 = 0.25
            "dm": {"P4"},       # 1/4 = 0.25
            "at": set(),
        }
        pred = compute_hm_ratios(group, hits, ["sc", "sp", "hs", "dm", "at"])

        assert pred.avg_hm_ratio < NOVEL_PREDICTION_AVG_HM_THRESHOLD
        assert pred.is_novel_prediction is False

    def test_empty_group(self):
        """Empty group → zero scores."""
        group = _make_group("G6", {})
        pred = compute_hm_ratios(group, {}, ["sc", "sp"])

        assert pred.conservation_score == 0.0
        assert pred.is_conserved_core is False
        assert pred.is_novel_prediction is False


class TestComputePredictionsForGroups:
    def test_batch_computation(self):
        groups = [
            _make_group("G1", {"sc": ["P1"], "sp": ["P2"], "hs": ["P3"]}),
            _make_group("G2", {"sc": ["P4"], "sp": ["P5"]}),
        ]
        hits = {
            "sc": {"P1", "P4"},
            "sp": {"P2", "P5"},
            "hs": {"P3"},
        }
        predictions = compute_predictions_for_groups(groups, hits, ["sc", "sp", "hs"])

        assert len(predictions) == 2
        assert predictions[0].is_conserved_core is True  # G1: all 3 species
        assert predictions[1].is_conserved_core is False  # G2: missing hs
