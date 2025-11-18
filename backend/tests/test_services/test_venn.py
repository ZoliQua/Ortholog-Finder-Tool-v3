"""Tests for the Venn diagram / set intersection service."""

import pytest

from app.services.venn_service import (
    generate_all_subsets,
    compute_venn_intersections,
    compute_inclusive_intersections,
    build_venn_data,
)


def _make_group(group_id: str, proteins: dict[str, list[str]]) -> dict:
    return {"group_id": group_id, "proteins": proteins}


class TestGenerateAllSubsets:
    def test_two_species(self):
        subsets = generate_all_subsets(["sc", "sp"])
        assert len(subsets) == 3  # 2^2 - 1
        assert ("sc",) in subsets
        assert ("sp",) in subsets
        assert ("sc", "sp") in subsets

    def test_three_species(self):
        subsets = generate_all_subsets(["sc", "sp", "hs"])
        assert len(subsets) == 7  # 2^3 - 1

    def test_seven_species(self):
        subsets = generate_all_subsets(["a", "b", "c", "d", "e", "f", "g"])
        assert len(subsets) == 127  # 2^7 - 1

    def test_single_species(self):
        subsets = generate_all_subsets(["sc"])
        assert len(subsets) == 1
        assert subsets == [("sc",)]


class TestComputeVennIntersections:
    def test_basic_intersections(self):
        groups = [
            _make_group("G1", {"sc": ["P1"], "sp": ["P2"]}),          # SC,SP
            _make_group("G2", {"sc": ["P3"], "hs": ["P4"]}),          # HS,SC
            _make_group("G3", {"sc": ["P5"], "sp": ["P6"], "hs": ["P7"]}),  # HS,SC,SP
            _make_group("G4", {"sc": ["P8"]}),                        # SC only
        ]
        result = compute_venn_intersections(groups, ["hs", "sc", "sp"])

        assert result.get("sc,sp") == 1     # G1
        assert result.get("hs,sc") == 1     # G2
        assert result.get("hs,sc,sp") == 1  # G3
        assert result.get("sc") == 1        # G4

    def test_ignores_species_not_selected(self):
        groups = [
            _make_group("G1", {"sc": ["P1"], "dm": ["P2"]}),  # dm not selected
        ]
        result = compute_venn_intersections(groups, ["sc", "sp"])

        assert result.get("sc") == 1
        assert "dm" not in str(result)

    def test_empty_groups(self):
        result = compute_venn_intersections([], ["sc", "sp"])
        assert result == {}


class TestComputeInclusiveIntersections:
    def test_inclusive_counting(self):
        groups = [
            _make_group("G1", {"sc": ["P1"], "sp": ["P2"], "hs": ["P3"]}),
        ]
        result = compute_inclusive_intersections(groups, ["hs", "sc", "sp"])

        # G1 should appear in all subsets: hs, sc, sp, hs+sc, hs+sp, sc+sp, hs+sc+sp
        assert result.get("hs") == 1
        assert result.get("sc") == 1
        assert result.get("sp") == 1
        assert result.get("hs,sc") == 1
        assert result.get("hs,sp") == 1
        assert result.get("sc,sp") == 1
        assert result.get("hs,sc,sp") == 1


class TestBuildVennData:
    def test_complete_structure(self):
        groups = [
            _make_group("G1", {"sc": ["P1"], "sp": ["P2"]}),
            _make_group("G2", {"sc": ["P3"]}),
        ]
        names = {"sc": "S.cerevisiae", "sp": "S.pombe"}

        result = build_venn_data(groups, ["sc", "sp"], names)

        assert result["total_groups"] == 2
        assert result["species_labels"]["sc"] == "S.cerevisiae"
        assert "sc,sp" in result["intersections"]
        assert "sc" in result["intersections"]
