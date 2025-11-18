"""Tests for the snapshot service."""

import pytest

from app.services.snapshot_service import (
    _compute_export_hash,
    _collect_api_versions,
)


class TestComputeExportHash:
    def test_deterministic(self):
        q = {"organism_codes": ["sc", "sp"], "stringency": 2}
        r = {"total_groups": 42}
        h1 = _compute_export_hash(q, r)
        h2 = _compute_export_hash(q, r)
        assert h1 == h2

    def test_different_query_different_hash(self):
        q1 = {"organism_codes": ["sc", "sp"], "stringency": 2}
        q2 = {"organism_codes": ["sc", "sp", "hs"], "stringency": 2}
        r = {"total_groups": 42}
        assert _compute_export_hash(q1, r) != _compute_export_hash(q2, r)

    def test_different_result_count_different_hash(self):
        q = {"organism_codes": ["sc", "sp"], "stringency": 2}
        r1 = {"total_groups": 42}
        r2 = {"total_groups": 99}
        assert _compute_export_hash(q, r1) != _compute_export_hash(q, r2)

    def test_hash_length(self):
        h = _compute_export_hash({}, {})
        assert len(h) == 16
        assert all(c in "0123456789abcdef" for c in h)


class TestCollectApiVersions:
    def test_contains_tool_version(self):
        versions = _collect_api_versions()
        assert "tool_version" in versions
        assert versions["tool_version"] == "2.0.0"

    def test_contains_all_apis(self):
        versions = _collect_api_versions()
        assert "oma_api" in versions
        assert "string_api" in versions
        assert "quickgo_api" in versions
        assert "reactome_api" in versions
        assert "uniprot_api" in versions
        assert "orthodb_api" in versions
