"""
Re-import legacy ortholog pairs from ALL_ortholog_dbs_merged.csv.

Adds legacy pairs to existing ortholog_pairs table WITHOUT clearing it.
Merges with existing pairs by adding "legacy" to sources list.

Legacy CSV format (semicolon-separated):
    Species1;UniProt1;Species2;UniProt2;DB1;DB2;DB3;DB4;DB5;DB6

DB fields contain database evidence like:
    HomoloGene (HG0000409);orthoMCL ortholog (1.131, OG5_127412);inParanoid (1.000, INP0711)
"""

import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from import_db import (
    OrthologPair,
    ensure_tables,
    get_session,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

LEGACY_CSV = Path("/Users/Zoli/Code/Orthologs/4-orthologfindertool/orthologfindertool-v3/backend/data/legacy/ALL_ortholog_dbs_merged.csv")

LEGACY_SPECIES_MAP = {
    "A.thaliana": "at",
    "C.elegans": "ce",
    "D.melanogaster": "dm",
    "D.rerio": "dr",
    "H.sapiens": "hs",
    "S.cerevisiae": "sc",
    "S.pombe": "sp",
}


def import_legacy_pairs():
    ensure_tables()
    session = get_session()
    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins")

    if not LEGACY_CSV.exists():
        logger.error(f"Legacy CSV not found: {LEGACY_CSV}")
        return

    # Load existing pairs
    from sqlalchemy import text
    existing_pairs = {}
    rows = session.execute(text(
        "SELECT id, protein_a_id, protein_b_id, sources FROM ortholog_pairs"
    )).fetchall()
    for row in rows:
        key = (row[1], row[2])
        existing_pairs[key] = (row[0], row[3])

    logger.info(f"Existing pairs: {len(existing_pairs):,}")

    # Parse legacy CSV
    content = LEGACY_CSV.read_text(encoding="utf-8", errors="replace")
    lines = content.split("\n")
    lines = [l.strip() for l in lines if l.strip()]
    logger.info(f"Legacy CSV: {len(lines):,} lines")

    seen_pairs = set()
    updated = 0
    created = 0
    skipped_species = 0
    skipped_protein = 0

    for i, line in enumerate(lines):
        fields = line.split(";")
        if len(fields) < 4:
            continue

        species_a = fields[0].strip()
        acc_a = fields[1].strip().upper()
        species_b = fields[2].strip()
        acc_b = fields[3].strip().upper()

        if not acc_a or not acc_b:
            continue

        code_a = LEGACY_SPECIES_MAP.get(species_a)
        code_b = LEGACY_SPECIES_MAP.get(species_b)
        if not code_a or not code_b:
            skipped_species += 1
            continue

        pid_a = protein_map.get(acc_a)
        pid_b = protein_map.get(acc_b)
        if not pid_a or not pid_b:
            skipped_protein += 1
            continue

        # Canonical order
        key = (min(pid_a, pid_b), max(pid_a, pid_b))
        if key in seen_pairs:
            continue
        seen_pairs.add(key)

        # Count legacy DB sources
        db_sources = []
        for j in range(4, len(fields)):
            db_name = fields[j].strip()
            if db_name:
                # Extract just the DB name (before parentheses)
                db_short = db_name.split("(")[0].strip().lower()
                if db_short:
                    db_sources.append(db_short)

        if key in existing_pairs:
            pair_id, existing_sources_str = existing_pairs[key]
            try:
                source_list = json.loads(existing_sources_str)
            except (json.JSONDecodeError, TypeError):
                source_list = []

            if "legacy" not in source_list:
                source_list.append("legacy")
                new_sources = json.dumps(sorted(source_list))
                new_score = len(source_list) / 5.0  # Now 5 possible: orthomcl, orthodb, oma, inparanoid, legacy
                session.execute(text(
                    "UPDATE ortholog_pairs SET sources = :sources, score = :score WHERE id = :id"
                ), {"sources": new_sources, "score": new_score, "id": pair_id})
                updated += 1
        else:
            session.add(OrthologPair(
                protein_a_id=key[0],
                protein_b_id=key[1],
                sources=json.dumps(["legacy"]),
                score=0.2,  # 1 out of 5 sources
            ))
            created += 1

        if (updated + created) % 10000 == 0 and (updated + created) > 0:
            session.commit()
            if (updated + created) % 50000 == 0:
                logger.info(f"  Progress: {updated:,} updated, {created:,} created...")

    session.commit()

    logger.info(f"\nLegacy pair import complete:")
    logger.info(f"  Parsed: {len(seen_pairs):,} unique pairs")
    logger.info(f"  Updated existing: {updated:,} (added 'legacy' to sources)")
    logger.info(f"  Created new: {created:,}")
    logger.info(f"  Skipped (species): {skipped_species:,}")
    logger.info(f"  Skipped (protein not in DB): {skipped_protein:,}")

    final_count = session.query(OrthologPair).count()
    logger.info(f"  Total pairs now: {final_count:,}")

    session.close()


if __name__ == "__main__":
    import_legacy_pairs()
