"""
Import proteins from GOA files and STRING aliases.

Extracts UniProt accessions + gene names from GAF files,
then creates/updates Protein records linked to Organisms.
Preserves existing proteins (screen hits depend on them).
"""

import gzip
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import FILTERED_DIR, RAW_DIR, SPECIES

from import_db import (
    Organism,
    Protein,
    ensure_tables,
    get_session,
    load_organism_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def parse_gaf_proteins(gaf_path: Path) -> dict[str, str]:
    """Parse a GAF file and return {uniprot_accession: gene_name}."""
    proteins = {}
    opener = gzip.open if gaf_path.suffix == ".gz" else open

    with opener(gaf_path, "rt") as f:
        for line in f:
            if line.startswith("!"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 11:
                continue
            db = parts[0]        # "UniProtKB"
            accession = parts[1]  # "P04637"
            gene_name = parts[2]  # "TP53"
            if db in ("UniProtKB", "UniProt"):
                proteins[accession] = gene_name
    return proteins


def parse_goa_plain(goa_path: Path) -> dict[str, str]:
    """Parse a plain .goa file (non-GAF, used by proteomes/)."""
    proteins = {}
    with open(goa_path, "r") as f:
        for line in f:
            if line.startswith("!"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 11:
                continue
            db = parts[0]
            accession = parts[1]
            gene_name = parts[2]
            if db in ("UniProtKB", "UniProt"):
                proteins[accession] = gene_name
    return proteins


def import_proteins():
    ensure_tables()
    session = get_session()
    org_map = load_organism_map(session)

    if not org_map:
        logger.error("No organisms in DB. Run the legacy seeder first.")
        return

    # Collect existing proteins
    existing = {}
    for p in session.query(Protein).all():
        existing[p.uniprot_accession] = p

    logger.info(f"Existing proteins in DB: {len(existing):,}")

    new_proteins = []
    updated = 0
    total_by_species = {}

    for code, sp in SPECIES.items():
        org_id = org_map.get(code)
        if not org_id:
            logger.warning(f"  [{code}] No organism record — skipping")
            continue

        # Find the GOA file for this species
        gaf_files = list((RAW_DIR / "goa").glob(f"{code}_*.gaf.gz"))
        goa_files = list((RAW_DIR / "goa").glob(f"{code}_*.goa"))

        proteins = {}
        for gaf in gaf_files:
            proteins.update(parse_gaf_proteins(gaf))
        for goa in goa_files:
            proteins.update(parse_goa_plain(goa))

        if not proteins:
            logger.warning(f"  [{code}] No GOA file found")
            continue

        species_new = 0
        for acc, gene in proteins.items():
            if acc in existing:
                # Update gene name if missing
                p = existing[acc]
                if not p.gene_name and gene:
                    p.gene_name = gene
                    updated += 1
            else:
                new_proteins.append(
                    Protein(
                        uniprot_accession=acc,
                        gene_name=gene or None,
                        organism_id=org_id,
                    )
                )
                existing[acc] = True  # Mark as seen
                species_new += 1

        total_by_species[code] = (len(proteins), species_new)
        logger.info(f"  [{code}] {sp['name']}: {len(proteins):,} proteins, {species_new:,} new")

    # Bulk insert new proteins
    if new_proteins:
        logger.info(f"\nInserting {len(new_proteins):,} new proteins...")
        for i in range(0, len(new_proteins), 5000):
            batch = new_proteins[i : i + 5000]
            session.bulk_save_objects(batch)
            session.commit()
            logger.info(f"  Batch {i // 5000 + 1}: {len(batch)} inserted")

    if updated:
        session.commit()

    # Summary
    total_in_db = session.query(Protein).count()
    logger.info(f"\nProtein import complete:")
    logger.info(f"  New: {len(new_proteins):,}")
    logger.info(f"  Updated: {updated:,}")
    logger.info(f"  Total in DB: {total_in_db:,}")

    session.close()
    return len(new_proteins)


if __name__ == "__main__":
    import_proteins()
