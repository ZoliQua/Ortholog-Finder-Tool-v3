"""
Import STRING protein-protein interactions.

Uses protein.aliases files to map STRING IDs to UniProt accessions,
then imports protein.links with combined scores.
"""

import gzip
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import FILTERED_DIR, SPECIES

from import_db import (
    Interaction,
    clear_table,
    ensure_tables,
    get_session,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# STRING taxids (including strain-level)
STRING_TAXIDS = {
    "at": 3702, "ce": 6239, "dm": 7227, "dr": 7955, "hs": 9606,
    "mm": 10090, "rn": 10116, "sc": 4932, "sp": 284812, "xt": 8364,
}

MIN_COMBINED_SCORE = 400  # Medium confidence threshold


def load_string_to_uniprot(aliases_path: Path) -> dict[str, str]:
    """Parse protein.aliases file to build STRING ID -> UniProt accession map."""
    string_to_uniprot = {}

    with gzip.open(aliases_path, "rt") as f:
        header = f.readline()  # Skip header
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 3:
                continue
            string_id = parts[0]   # "9606.ENSP00000269305"
            alias = parts[1]       # "P04637"
            source = parts[2]      # "UniProt_AC"

            if "UniProt" in source and len(alias) <= 15:
                # Prefer UniProt_AC over UniProt_ID
                if string_id not in string_to_uniprot or "AC" in source:
                    string_to_uniprot[string_id] = alias

    return string_to_uniprot


def import_ppi():
    ensure_tables()
    session = get_session()

    # Clear existing interactions
    old_count = clear_table(session, Interaction)
    logger.info(f"Cleared {old_count:,} old interactions")

    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins\n")

    total_interactions = 0

    for code, sp in SPECIES.items():
        stid = STRING_TAXIDS[code]
        aliases_path = FILTERED_DIR / "string" / f"{code}_{stid}.protein.aliases.v12.0.txt.gz"
        links_path = FILTERED_DIR / "string" / f"{code}_{stid}.protein.links.v12.0.txt.gz"

        if not aliases_path.exists() or not links_path.exists():
            logger.warning(f"  [{code}] STRING files not found")
            continue

        # Load STRING -> UniProt mapping
        string_to_uniprot = load_string_to_uniprot(aliases_path)
        logger.info(f"  [{code}] {len(string_to_uniprot):,} STRING IDs mapped to UniProt")

        # Parse links
        interactions = []
        skipped = 0
        with gzip.open(links_path, "rt") as f:
            header = f.readline()  # "protein1 protein2 combined_score"
            for line in f:
                parts = line.strip().split()
                if len(parts) < 3:
                    continue

                string_a = parts[0]
                string_b = parts[1]
                try:
                    score = int(parts[2])
                except ValueError:
                    continue

                if score < MIN_COMBINED_SCORE:
                    continue

                uniprot_a = string_to_uniprot.get(string_a)
                uniprot_b = string_to_uniprot.get(string_b)
                if not uniprot_a or not uniprot_b:
                    skipped += 1
                    continue

                pid_a = protein_map.get(uniprot_a)
                pid_b = protein_map.get(uniprot_b)
                if not pid_a or not pid_b or pid_a == pid_b:
                    skipped += 1
                    continue

                # Canonical order
                if pid_a > pid_b:
                    pid_a, pid_b = pid_b, pid_a

                interactions.append({
                    "protein_a_id": pid_a,
                    "protein_b_id": pid_b,
                    "combined_score": score,
                    "source": "STRING",
                })

        # Deduplicate (same pair can appear in both directions)
        seen = set()
        unique = []
        for ix in interactions:
            key = (ix["protein_a_id"], ix["protein_b_id"])
            if key not in seen:
                seen.add(key)
                unique.append(ix)

        # Bulk insert
        if unique:
            for i in range(0, len(unique), 10000):
                batch = unique[i : i + 10000]
                session.bulk_insert_mappings(Interaction, batch)
                session.commit()

        total_interactions += len(unique)
        logger.info(f"  [{code}] {len(unique):,} interactions (score >= {MIN_COMBINED_SCORE}), {skipped:,} skipped")

    total = session.query(Interaction).count()
    logger.info(f"\nPPI import complete: {total:,} interactions")

    session.close()
    return total


if __name__ == "__main__":
    import_ppi()
