"""Tests for the pathway enrichment service."""

import pytest

from app.services.pathway_service import (
    analyze_pathway_conservation,
    filter_groups_by_pathways,
)


def _make_group(group_id: str, proteins: dict, pathways: dict | None = None) -> dict:
    g = {"group_id": group_id, "proteins": proteins}
    if pathways is not None:
        g["pathway_annotations"] = pathways
    return g


class TestAnalyzePathwayConservation:
    def test_conserved_pathway(self):
        groups = [
            _make_group("G1", {}, pathways={
                "sc": ["Cell cycle"],
                "sp": ["Cell cycle"],
                "hs": ["Cell cycle"],
            }),
        ]
        result = analyze_pathway_conservation(groups, ["sc", "sp", "hs"])

        assert "Cell cycle" in result
        assert result["Cell cycle"]["species_count"] == 3
        assert result["Cell cycle"]["is_conserved"] is True
        assert result["Cell cycle"]["is_fully_conserved"] is True

    def test_partially_conserved_pathway(self):
        groups = [
            _make_group("G1", {}, pathways={
                "sc": ["mTOR signaling"],
                "sp": ["mTOR signaling"],
                "hs": [],
            }),
        ]
        result = analyze_pathway_conservation(groups, ["sc", "sp", "hs"])

        assert result["mTOR signaling"]["species_count"] == 2
        assert result["mTOR signaling"]["is_conserved"] is False  # <3 species
        assert result["mTOR signaling"]["is_fully_conserved"] is False


class TestFilterGroupsByPathways:
    def test_level3_any_pathway(self):
        groups = [
            _make_group("G1", {}, pathways={"sc": ["Cell cycle"], "sp": []}),
            _make_group("G2", {}, pathways={"sc": [], "sp": []}),
        ]
        result = filter_groups_by_pathways(groups, ["sc", "sp"], require_all_species=False)

        assert len(result) == 1
        assert result[0]["group_id"] == "G1"

    def test_level5_conserved_pathways(self):
        groups = [
            _make_group("G1", {}, pathways={
                "sc": ["Cell cycle"],
                "sp": ["Cell cycle"],
                "hs": ["Cell cycle"],
            }),
            _make_group("G2", {}, pathways={
                "sc": ["Autophagy"],
                "sp": [],
                "hs": ["Autophagy"],
            }),
        ]
        result = filter_groups_by_pathways(
            groups, ["sc", "sp", "hs"], require_all_species=True
        )

        assert len(result) == 1
        assert result[0]["group_id"] == "G1"
