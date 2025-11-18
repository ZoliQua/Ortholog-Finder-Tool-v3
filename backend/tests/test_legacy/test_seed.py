"""Tests for seed data and organism definitions."""

import pytest
from sqlalchemy import select

from app.legacy.importer import seed_organisms, seed_presets
from app.legacy.seed_data import ORGANISMS, PRESETS
from app.models.organism import Organism
from app.models.preset import Preset


@pytest.mark.asyncio
async def test_seed_organisms(db):
    organisms = await seed_organisms(db)
    await db.flush()

    assert len(organisms) == 10
    assert "sc" in organisms
    assert "mm" in organisms  # new organism
    assert organisms["sc"].taxonomy_id == 559292
    assert organisms["mm"].taxonomy_id == 10090
    assert organisms["sc"].is_original is True
    assert organisms["mm"].is_original is False


@pytest.mark.asyncio
async def test_seed_organisms_idempotent(db):
    """Running seed twice should not duplicate data."""
    orgs1 = await seed_organisms(db)
    await db.flush()
    orgs2 = await seed_organisms(db)
    await db.flush()

    result = await db.execute(select(Organism))
    all_orgs = result.scalars().all()
    assert len(all_orgs) == 10


@pytest.mark.asyncio
async def test_seed_presets(db):
    await seed_organisms(db)
    await seed_presets(db)
    await db.flush()

    result = await db.execute(select(Preset))
    presets = result.scalars().all()
    assert len(presets) == 6

    slugs = {p.slug for p in presets}
    assert "cell-size" in slugs
    assert "autophagy" in slugs
    assert "dna-damage" in slugs


@pytest.mark.asyncio
async def test_organism_data_completeness():
    """All organisms have required fields."""
    for org in ORGANISMS:
        assert len(org["code"]) == 2
        assert len(org["code_upper"]) == 2
        assert org["code"].lower() == org["code"]
        assert org["code_upper"].upper() == org["code_upper"]
        assert org["taxonomy_id"] > 0


@pytest.mark.asyncio
async def test_preset_data_completeness():
    """All presets have required fields and valid GO terms."""
    for preset in PRESETS:
        assert preset["slug"]
        assert preset["name"]
        assert len(preset["go_terms"]) > 0
        for go_term in preset["go_terms"]:
            assert go_term.startswith("GO:")
