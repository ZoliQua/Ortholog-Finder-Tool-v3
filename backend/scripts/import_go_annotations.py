"""
Import GO annotations from GOA GAF files.

Clears existing GO annotations and imports fresh data from
the downloaded per-species GAF files.
"""

import gzip
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import RAW_DIR, SPECIES

from import_db import (
    GoAnnotation,
    clear_table,
    ensure_tables,
    get_session,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# GAF aspect column mapping
ASPECT_MAP = {"P": "P", "F": "F", "C": "C"}


def parse_gaf_annotations(gaf_path: Path, protein_map: dict[str, int]) -> list[dict]:
    """Parse GAF file and return annotation dicts for proteins we have in DB."""
    annotations = []
    seen = set()
    opener = gzip.open if gaf_path.suffix == ".gz" else open

    with opener(gaf_path, "rt") as f:
        for line in f:
            if line.startswith("!"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 15:
                continue

            accession = parts[1]
            go_term = parts[4]       # GO:0008361
            evidence = parts[6]      # IEA, IDA, etc.
            aspect = parts[8]        # P, F, C
            go_name = parts[11] if len(parts) > 11 else None

            protein_id = protein_map.get(accession)
            if not protein_id:
                continue

            # Deduplicate by (protein_id, go_term)
            key = (protein_id, go_term)
            if key in seen:
                continue
            seen.add(key)

            annotations.append({
                "protein_id": protein_id,
                "go_term_id": go_term,
                "go_term_name": go_name,
                "go_aspect": ASPECT_MAP.get(aspect),
                "evidence_code": evidence,
                "source": "GOA",
            })

    return annotations


def parse_goa_plain(goa_path: Path, protein_map: dict[str, int]) -> list[dict]:
    """Parse plain .goa file (same format as GAF but uncompressed)."""
    return parse_gaf_annotations(goa_path, protein_map)


def import_go_annotations():
    ensure_tables()
    session = get_session()

    # Clear existing GO annotations
    old_count = clear_table(session, GoAnnotation)
    logger.info(f"Cleared {old_count:,} old GO annotations")

    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins")

    all_annotations = []
    global_seen = set()

    for code, sp in SPECIES.items():
        gaf_files = list((RAW_DIR / "goa").glob(f"{code}_*.gaf.gz"))
        goa_files = list((RAW_DIR / "goa").glob(f"{code}_*.goa"))
        files = gaf_files + goa_files

        species_count = 0
        for f in files:
            annots = parse_gaf_annotations(f, protein_map)
            for a in annots:
                key = (a["protein_id"], a["go_term_id"])
                if key not in global_seen:
                    global_seen.add(key)
                    all_annotations.append(a)
                    species_count += 1

        if species_count:
            logger.info(f"  [{code}] {sp['name']}: {species_count:,} annotations")

    # Bulk insert
    if all_annotations:
        logger.info(f"\nInserting {len(all_annotations):,} GO annotations...")
        for i in range(0, len(all_annotations), 10000):
            batch = all_annotations[i : i + 10000]
            session.bulk_insert_mappings(GoAnnotation, batch)
            session.commit()
            if (i // 10000 + 1) % 10 == 0:
                logger.info(f"  {i + len(batch):,} inserted...")

    total = session.query(GoAnnotation).count()
    logger.info(f"\nGO annotation import complete: {total:,} annotations")

    session.close()
    return len(all_annotations)


if __name__ == "__main__":
    import_go_annotations()
