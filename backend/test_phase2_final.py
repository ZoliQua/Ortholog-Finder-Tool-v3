"""
Phase 2 Final Integration Test - tests all API clients through the app layer with DB caching.
"""
import asyncio
import logging
import sys

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("phase2_test")

# Suppress noisy httpx logs
logging.getLogger("httpx").setLevel(logging.WARNING)


async def setup_db():
    """Create an in-memory test database."""
    from app.models.cache import ApiCache
    from app.database import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    return engine, session_factory


async def test_reactome(db: AsyncSession):
    """Test Reactome client with fixed UniProt mapping endpoint."""
    from app.integrations.reactome_client import reactome_client

    print("\n=== REACTOME ===")

    # 1. Pathways for CDK1
    pathways = await reactome_client.get_pathways_for_protein(db, "P06493")
    print(f"Pathways for P06493 (CDK1): {len(pathways)}")
    if pathways:
        for p in pathways[:3]:
            print(f"  {p['pathway_id']}: {p['pathway_name']} [{p['species']}]")

    # 2. Pathway details
    if pathways:
        detail = await reactome_client.get_pathway_details(db, pathways[0]["pathway_id"])
        if detail:
            print(f"Detail for {detail['pathway_id']}: {detail['name']}")
            print(f"  Summary: {detail.get('summary', '')[:100]}...")

    # 3. Search
    results = await reactome_client.search_pathways(db, "autophagy")
    print(f"Search 'autophagy': {len(results)} results")
    for r in results[:3]:
        print(f"  {r['pathway_id']}: {r['pathway_name']}")

    await reactome_client.close()
    return len(pathways) > 0


async def test_oma(db: AsyncSession):
    """Test OMA client with fixed species structure."""
    from app.integrations.oma_client import oma_client

    print("\n=== OMA ===")

    # 1. Protein info
    info = await oma_client.get_protein_info(db, "P06493")
    if info:
        print(f"P06493: OMA={info['oma_id']}, organism={info['organism']}, taxid={info['taxonomy_id']}")
        print(f"  group={info['oma_group']}, hog={info['oma_hog_id']}")

    # 2. Orthologs
    orthologs = await oma_client.get_orthologs(db, "P06493", rel_type="all")
    print(f"Orthologs for P06493: {len(orthologs)}")
    for o in orthologs[:5]:
        print(f"  {o['oma_id']} [{o['species_code']}] {o['organism'][:40] if o['organism'] else 'N/A'} ({o['rel_type']})")

    # 3. Orthologs in specific species (S.cerevisiae = 559292)
    yeast_orthologs = await oma_client.get_orthologs_in_species(db, "P06493", 559292)
    print(f"Yeast (559292) orthologs: {len(yeast_orthologs)}")
    for o in yeast_orthologs:
        print(f"  {o['oma_id']} {o['canonical_id']}")

    # 4. OMA group
    group = await oma_client.get_ortholog_group(db, "P06493")
    if group:
        print(f"OMA Group {group['group_id']}: {len(group['members'])} members")
        for m in group['members'][:5]:
            print(f"  {m['oma_id']} [{m.get('species_code', '?')}] {(m.get('organism') or '')[:40]}")
    else:
        print("OMA Group: not found (may need different endpoint)")

    await oma_client.close()
    return len(orthologs) > 0


async def test_orthodb(db: AsyncSession):
    """Test OrthoDB client."""
    from app.integrations.orthodb_client import orthodb_client

    print("\n=== OrthoDB ===")

    # 1. Search for CDK1
    results = await orthodb_client.search_gene(db, "CDK1")
    print(f"Search 'CDK1': {len(results)} orthogroups")
    if results:
        gid = results[0]["orthodb_id"]
        print(f"  First group: {gid}")

        # 2. Group details
        group = await orthodb_client.get_orthogroup(db, gid)
        if group:
            print(f"  Name: {group['name']}, genes: {group.get('total_genes')}, species: {group.get('total_species')}")

        # 3. Group members (filtered to our species)
        our_taxids = [9606, 4932, 7227, 3702, 4896, 6239, 7955, 10090, 10116, 8364]
        members = await orthodb_client.get_orthogroup_members(db, gid, taxonomy_ids=our_taxids)
        print(f"  Members in our species: {len(members)}")
        for m in members[:5]:
            print(f"    {m.get('accession', 'N/A')} ({m.get('organism', 'N/A')[:30]})")

    await orthodb_client.close()
    return len(results) > 0


async def test_string(db: AsyncSession):
    """Test STRING client."""
    from app.integrations.string_client import string_client

    print("\n=== STRING ===")

    # 1. Network for yeast cell cycle proteins
    identifiers = ["CDC28", "CLB2", "CLN3", "SIC1", "CDC20"]
    interactions = await string_client.get_interactions(
        db, identifiers=identifiers, species_taxid=4932, required_score=400
    )
    print(f"Network for {identifiers}: {len(interactions)} interactions")
    for i in interactions[:5]:
        print(f"  {i['protein_a']} <-> {i['protein_b']} (score={i['combined_score']})")

    # 2. Enrichment
    enrichments = await string_client.get_enrichment(db, identifiers=identifiers, species_taxid=4932)
    print(f"Enrichment: {len(enrichments)} terms")
    for e in enrichments[:5]:
        print(f"  [{e['category']}] {e['term']}: {e['description'][:50]} (p={e['p_value']:.2e})")

    # 3. Resolve identifiers
    mapping = await string_client.resolve_identifiers(db, ["P06493", "CDK1"], species_taxid=9606)
    print(f"Resolve IDs: {mapping}")

    await string_client.close()
    return len(interactions) > 0


async def test_quickgo(db: AsyncSession):
    """Test QuickGO client (already verified but include for completeness)."""
    from app.integrations.quickgo_client import quickgo_client

    print("\n=== QuickGO ===")

    # Search
    results = await quickgo_client.search_go_terms(db, "cell cycle", limit=5)
    print(f"Search 'cell cycle': {len(results)} terms")
    for r in results[:3]:
        print(f"  {r['go_id']}: {r['name']} [{r.get('aspect', '')}]")

    await quickgo_client.close()
    return len(results) > 0


async def test_uniprot(db: AsyncSession):
    """Test UniProt client."""
    from app.integrations.uniprot_client import uniprot_client

    print("\n=== UniProt ===")

    protein = await uniprot_client.get_protein(db, "P06493")
    if protein:
        print(f"P06493: {protein.get('gene_name')} - {protein.get('protein_name')}")
        print(f"  Organism: {protein.get('organism')}")
        go = protein.get("go_annotations", [])
        print(f"  GO annotations: {len(go)}")

    await uniprot_client.close()
    return protein is not None


async def main():
    print("=" * 60)
    print("PHASE 2 - FINAL INTEGRATION TEST")
    print("=" * 60)

    engine, session_factory = await setup_db()

    results = {}
    async with session_factory() as db:
        results["UniProt"] = await test_uniprot(db)
        await db.commit()

    async with session_factory() as db:
        results["QuickGO"] = await test_quickgo(db)
        await db.commit()

    async with session_factory() as db:
        results["Reactome"] = await test_reactome(db)
        await db.commit()

    async with session_factory() as db:
        results["OMA"] = await test_oma(db)
        await db.commit()

    async with session_factory() as db:
        results["OrthoDB"] = await test_orthodb(db)
        await db.commit()

    async with session_factory() as db:
        results["STRING"] = await test_string(db)
        await db.commit()

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for name, ok in results.items():
        status = "PASS" if ok else "FAIL"
        print(f"  {name:12s}: {status}")

    all_pass = all(results.values())
    print(f"\nOverall: {'ALL PASS' if all_pass else 'SOME FAILURES'}")

    await engine.dispose()
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
