"""
Legacy data importer: reads the original Ortholog Finder Tool CSV files
and populates the v2 database.

Legacy data files (from orthologfindertool.com/_dataset/):
  - ALL_ortholog_dbs_merged.csv  (225K lines, semicolon-separated)
  - {AT,DM,HS,SC,SP}_interact_deg2_exp.csv  (CR line endings, semicolon-separated)
  - kegg_pathways_uniprot.tsv  (tab-separated)
  - reactome_pathways_uniprot.tsv  (tab-separated)
  - regular_names.txt  (tab-separated)
"""

import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organism import Organism
from app.models.protein import Protein
from app.models.ortholog_pair import OrthologPair
from app.models.pathway import PathwayMembership
from app.models.screen import ScreenDataset, ScreenHit
from app.models.preset import Preset
from app.legacy.seed_data import ORGANISMS, PRESETS, SCREEN_DATASETS, LEGACY_SPECIES_MAP

logger = logging.getLogger(__name__)

# Path to the legacy dataset directory
LEGACY_DATASET_DIR = Path(__file__).parent.parent.parent / "data" / "legacy"


def _read_lines(filepath: Path) -> list[str]:
    """Read file handling both \\n and \\r line endings (legacy files use \\r)."""
    content = filepath.read_text(encoding="utf-8", errors="replace")
    # Try \n first, fallback to \r (some legacy files use only \r)
    lines = content.split("\n")
    if len(lines) < 10:
        lines = content.split("\r")
    return [line.strip() for line in lines if line.strip()]


async def seed_organisms(db: AsyncSession) -> dict[str, Organism]:
    """Seed organisms table. Returns {code: Organism} mapping."""
    existing = (await db.execute(select(Organism))).scalars().all()
    if existing:
        logger.info(f"Organisms already seeded ({len(existing)} found)")
        return {o.code: o for o in existing}

    organisms = {}
    for data in ORGANISMS:
        org = Organism(**data)
        db.add(org)
        organisms[data["code"]] = org

    await db.flush()
    logger.info(f"Seeded {len(organisms)} organisms")
    return organisms


async def seed_presets(db: AsyncSession) -> None:
    """Seed research area presets."""
    existing = (await db.execute(select(Preset))).scalars().all()
    if existing:
        logger.info(f"Presets already seeded ({len(existing)} found)")
        return

    for data in PRESETS:
        db.add(Preset(**data))

    await db.flush()
    logger.info(f"Seeded {len(PRESETS)} presets")


async def _get_or_create_protein(
    db: AsyncSession,
    accession: str,
    organism: Organism,
    protein_cache: dict[str, Protein],
    gene_name: str | None = None,
) -> Protein:
    """Get existing protein or create new one. Uses in-memory cache."""
    accession = accession.strip().upper()
    if accession in protein_cache:
        return protein_cache[accession]

    protein = Protein(
        uniprot_accession=accession,
        gene_name=gene_name,
        organism_id=organism.id,
    )
    db.add(protein)
    protein_cache[accession] = protein
    return protein


async def import_regular_names(
    db: AsyncSession, protein_cache: dict[str, Protein]
) -> dict[str, str]:
    """Import regular_names.txt -> update protein gene names. Returns {accession: gene_name}."""
    filepath = LEGACY_DATASET_DIR / "regular_names.txt"
    if not filepath.exists():
        logger.warning(f"File not found: {filepath}")
        return {}

    names = {}
    lines = _read_lines(filepath)
    for line in lines:
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        accession = parts[0].strip()
        gene_info = parts[1].strip()
        gene_name = gene_info.split(" ")[0].strip().strip('"')
        names[accession] = gene_name

        # Update protein if already in cache
        if accession.upper() in protein_cache:
            protein_cache[accession.upper()].gene_name = gene_name

    logger.info(f"Loaded {len(names)} gene names from regular_names.txt")
    return names


async def import_ortholog_pairs(
    db: AsyncSession,
    organisms: dict[str, Organism],
    protein_cache: dict[str, Protein],
    gene_names: dict[str, str],
) -> int:
    """
    Import ALL_ortholog_dbs_merged.csv -> ortholog_pairs + proteins.

    Format: Species1;UniProt1;Species2;UniProt2;DB1;DB2;DB3;DB4;DB5;
    """
    filepath = LEGACY_DATASET_DIR / "ALL_ortholog_dbs_merged.csv"
    if not filepath.exists():
        logger.warning(f"File not found: {filepath}")
        return 0

    lines = _read_lines(filepath)
    count = 0
    skipped = 0
    batch_size = 5000

    # Track seen pairs to skip duplicates (legacy data has duplicate pairwise entries)
    seen_pairs: set[tuple[str, str]] = set()

    # First pass: collect all proteins to create them in bulk
    logger.info(f"  Parsing {len(lines)} lines...")
    pairs_to_create = []

    for line in lines:
        fields = line.split(";")
        if len(fields) < 4:
            continue

        species_a = fields[0].strip()
        accession_a = fields[1].strip()
        species_b = fields[2].strip()
        accession_b = fields[3].strip()

        if not accession_a or not accession_b:
            continue

        # Collect database sources
        sources = []
        for j in range(4, len(fields)):
            db_name = fields[j].strip()
            if db_name:
                sources.append(db_name.split("(")[0].strip())

        if not sources:
            continue

        # Resolve organism codes
        code_a = LEGACY_SPECIES_MAP.get(species_a)
        code_b = LEGACY_SPECIES_MAP.get(species_b)
        if not code_a or not code_b:
            continue

        # Deduplicate: normalize pair order
        key = (min(accession_a, accession_b), max(accession_a, accession_b))
        if key in seen_pairs:
            skipped += 1
            continue
        seen_pairs.add(key)

        pairs_to_create.append((code_a, accession_a, code_b, accession_b, sources))

    logger.info(f"  {len(pairs_to_create)} unique pairs to import ({skipped} duplicates skipped)")

    # Create all proteins first
    for code_a, accession_a, code_b, accession_b, sources in pairs_to_create:
        org_a = organisms.get(code_a)
        org_b = organisms.get(code_b)
        if not org_a or not org_b:
            continue
        await _get_or_create_protein(db, accession_a, org_a, protein_cache, gene_name=gene_names.get(accession_a))
        await _get_or_create_protein(db, accession_b, org_b, protein_cache, gene_name=gene_names.get(accession_b))

    await db.flush()
    logger.info(f"  Created {len(protein_cache)} proteins")

    # Now create all pairs
    for code_a, accession_a, code_b, accession_b, sources in pairs_to_create:
        protein_a = protein_cache.get(accession_a.upper())
        protein_b = protein_cache.get(accession_b.upper())
        if not protein_a or not protein_b or not protein_a.id or not protein_b.id:
            continue

        pair = OrthologPair(
            protein_a_id=protein_a.id,
            protein_b_id=protein_b.id,
            sources=";".join(sources),
        )
        db.add(pair)
        count += 1

        if count % batch_size == 0:
            await db.flush()
            logger.info(f"  Imported {count}/{len(pairs_to_create)} ortholog pairs...")

    await db.flush()
    logger.info(f"Imported {count} ortholog pairs from legacy data")
    return count


async def import_screen_data(
    db: AsyncSession,
    organisms: dict[str, Organism],
    protein_cache: dict[str, Protein],
    gene_names: dict[str, str],
) -> int:
    """
    Import {XX}_interact_deg2_exp.csv -> screen_datasets + screen_hits + proteins.

    Format (CR-separated, semicolon fields):
    UniProt;ScreenType;col2;col3;score1;rank1;score2;rank2;score3;rank3;score4;rank4;count1;count2;GeneName
    """
    species_files = {
        "sc": "SC_interact_deg2_exp.csv",
        "sp": "SP_interact_deg2_exp.csv",
        "hs": "HS_interact_deg2_exp.csv",
        "dm": "DM_interact_deg2_exp.csv",
        "at": "AT_interact_deg2_exp.csv",
    }

    # Create screen datasets first
    datasets = {}
    for sd_data in SCREEN_DATASETS:
        code = sd_data["organism_code"]
        org = organisms.get(code)
        if not org:
            continue
        dataset = ScreenDataset(
            name=sd_data["name"],
            organism_id=org.id,
            pubmed_id=sd_data["pubmed_id"],
            description=sd_data["description"],
            screen_type=sd_data["screen_type"],
        )
        db.add(dataset)
        # Map by (code, screen_name_prefix) for linking hits later
        datasets[(code, sd_data["name"].split(",")[0].split(" ")[0].upper())] = dataset

    await db.flush()

    total_hits = 0

    for code, filename in species_files.items():
        filepath = LEGACY_DATASET_DIR / filename
        if not filepath.exists():
            logger.warning(f"File not found: {filepath}")
            continue

        org = organisms.get(code)
        if not org:
            continue

        lines = _read_lines(filepath)
        logger.info(f"Importing {len(lines)} proteins from {filename}")

        for line in lines:
            fields = line.split(";")
            if len(fields) < 2:
                continue

            accession = fields[0].strip()
            hit_type = fields[1].strip() if len(fields) > 1 else None

            if not accession:
                continue

            # Get gene name from the last field or from regular_names
            gene_name = gene_names.get(accession)

            protein = await _get_or_create_protein(
                db, accession, org, protein_cache, gene_name=gene_name,
            )

            if not protein.id:
                await db.flush()

            # Find matching dataset for this organism
            # Use hit_type to match: FIRST/JORGENSEN -> Jorgensen dataset, etc.
            dataset_key = None
            if hit_type:
                for key, ds in datasets.items():
                    if key[0] == code:
                        dataset_key = key
                        break

            if dataset_key and dataset_key in datasets:
                hit = ScreenHit(
                    screen_dataset_id=datasets[dataset_key].id,
                    protein_id=protein.id,
                    hit_type=hit_type,
                )
                db.add(hit)
                total_hits += 1

        await db.flush()

    logger.info(f"Imported {total_hits} screen hits across {len(species_files)} species")
    return total_hits


async def import_pathways(
    db: AsyncSession,
    protein_cache: dict[str, Protein],
    organisms: dict[str, Organism],
) -> int:
    """
    Import KEGG and Reactome pathway data.

    KEGG format (tab-sep): UniProt1  UniProt2  PathwayID  PathwayName  Species  URL  Source
    Reactome format (tab-sep): UniProt1  UniProt2  [REACTOME: N processes]  ProcessList  Species  URL  Source
    """
    count = 0
    seen_pathways: set[tuple[str, str]] = set()  # (accession, pathway_id)

    # --- KEGG ---
    kegg_path = LEGACY_DATASET_DIR / "kegg_pathways_uniprot.tsv"
    if kegg_path.exists():
        lines = _read_lines(kegg_path)
        for line in lines:
            parts = line.split("\t")
            if len(parts) < 6:
                continue

            accession = parts[0].strip().upper()
            pathway_id = parts[2].strip()
            pathway_name = parts[3].strip()
            species_name = parts[4].strip()

            # Deduplicate
            key = (accession, pathway_id)
            if key in seen_pathways:
                continue
            seen_pathways.add(key)

            org_code = LEGACY_SPECIES_MAP.get(species_name)
            if not org_code or org_code not in organisms:
                continue

            if accession not in protein_cache:
                protein = await _get_or_create_protein(
                    db, accession, organisms[org_code], protein_cache,
                )
                await db.flush()
            else:
                protein = protein_cache[accession]

            pm = PathwayMembership(
                protein_id=protein.id,
                pathway_id=pathway_id,
                pathway_name=pathway_name,
                pathway_source="KEGG",
                pathway_url=f"https://www.genome.jp/kegg-bin/show_pathway?{pathway_id}",
            )
            db.add(pm)
            count += 1

            if count % 5000 == 0:
                await db.flush()

        await db.flush()
        logger.info(f"Imported {count} KEGG pathway memberships")

    # --- Reactome ---
    reactome_count = 0
    reactome_path = LEGACY_DATASET_DIR / "reactome_pathways_uniprot.tsv"
    if reactome_path.exists():
        lines = _read_lines(reactome_path)
        for line in lines:
            parts = line.split("\t")
            if len(parts) < 6:
                continue

            accession = parts[0].strip().upper()
            process_list = parts[3].strip()
            species_name = parts[4].strip()

            # Deduplicate
            pathway_id = f"REACTOME:{accession}"
            key = (accession, pathway_id)
            if key in seen_pathways:
                continue
            seen_pathways.add(key)

            org_code = LEGACY_SPECIES_MAP.get(species_name)
            if not org_code or org_code not in organisms:
                continue

            if accession not in protein_cache:
                protein = await _get_or_create_protein(
                    db, accession, organisms[org_code], protein_cache,
                )
                await db.flush()
            else:
                protein = protein_cache[accession]

            pm = PathwayMembership(
                protein_id=protein.id,
                pathway_id=pathway_id,
                pathway_name=process_list[:500] if process_list else "Reactome processes",
                pathway_source="Reactome",
                pathway_url=f"https://reactome.org/content/query?q={accession}",
            )
            db.add(pm)
            reactome_count += 1

            if reactome_count % 5000 == 0:
                await db.flush()

        await db.flush()
        logger.info(f"Imported {reactome_count} Reactome pathway memberships")

    return count + reactome_count


async def run_full_import(db: AsyncSession) -> dict:
    """Run the complete legacy data import pipeline."""
    logger.info("=" * 60)
    logger.info("Starting legacy data import")
    logger.info(f"Legacy data directory: {LEGACY_DATASET_DIR}")
    logger.info("=" * 60)

    stats = {}

    # 1. Seed organisms
    organisms = await seed_organisms(db)
    stats["organisms"] = len(organisms)

    # 2. Seed presets
    await seed_presets(db)
    stats["presets"] = len(PRESETS)

    # 3. Import gene names
    protein_cache: dict[str, Protein] = {}
    gene_names = await import_regular_names(db, protein_cache)
    stats["gene_names"] = len(gene_names)

    # 4. Import ortholog pairs (the big one: 225K lines)
    pair_count = await import_ortholog_pairs(db, organisms, protein_cache, gene_names)
    stats["ortholog_pairs"] = pair_count

    # 5. Import screen data
    hit_count = await import_screen_data(db, organisms, protein_cache, gene_names)
    stats["screen_hits"] = hit_count

    # 6. Import pathways
    pathway_count = await import_pathways(db, protein_cache, organisms)
    stats["pathway_memberships"] = pathway_count

    # 7. Commit everything
    await db.commit()
    stats["proteins"] = len(protein_cache)

    logger.info("=" * 60)
    logger.info("Legacy import complete!")
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")
    logger.info("=" * 60)

    return stats
