"""
Import InParanoid v9 pairwise ortholog data into the existing database.

Adds InParanoid v9 pairs to existing ortholog_pairs and ortholog_groups tables
WITHOUT clearing them first (additive import).

InParanoid v9 SQLtable format (per species pair file):
    GroupID  BitScore  Species.fa  InparalogScore  ProteinID  OrthologScore
    1        3010      559292.fa   1.0             P33334     1.0
    1        3010      9606.fa     1.0             Q6P2Q9     1.0

Same GroupID = one ortholog group. Protein IDs are UniProt accessions.
"""

import json
import logging
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from import_db import (
    OrthologGroup,
    OrthologGroupMember,
    OrthologPair,
    ensure_tables,
    get_session,
    load_organism_map,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# InParanoid v9 data directory
INPARANOID_DIR = Path("/Users/Zoli/Code/Orthologs/1-databases/inparanoid/v9")

# TaxID to organism code mapping (InParanoid uses these TaxIDs in filenames)
TAXID_TO_CODE = {
    "3702": "at",
    "6239": "ce",
    "7227": "dm",
    "7955": "dr",
    "9606": "hs",
    "10090": "mm",
    "10116": "rn",
    "559292": "sc",
    "284812": "sp",
    "8364": "xt",
}


def parse_inparanoid_file(filepath: Path, protein_map: dict) -> list[dict]:
    """Parse a single InParanoid v9 SQLtable file.

    Returns list of group dicts with members_by_org.
    """
    groups_raw = defaultdict(list)  # group_id -> [(code, accession)]

    with open(filepath) as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 5:
                continue

            group_id = parts[0]
            species_field = parts[2]  # e.g. "559292.fa"
            accession = parts[4]      # UniProt accession

            # Extract TaxID from species field
            taxid = species_field.replace(".fa", "")
            code = TAXID_TO_CODE.get(taxid)
            if not code:
                continue

            # Only include proteins that exist in our DB
            if accession not in protein_map:
                continue

            groups_raw[group_id].append((code, accession))

    # Convert to group dicts
    groups = []
    for group_id, members in groups_raw.items():
        members_by_org = defaultdict(list)
        for code, acc in members:
            members_by_org[code].append(acc)

        # Must have members from both species
        if len(members_by_org) >= 2:
            groups.append({
                "group_id": group_id,
                "members_by_org": dict(members_by_org),
            })

    return groups


def import_inparanoid_v9():
    """Import all InParanoid v9 pairwise ortholog files."""
    ensure_tables()
    session = get_session()

    org_map = load_organism_map(session)
    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins")

    # Check for existing InParanoid data
    existing_inp = session.query(OrthologGroup).filter(
        OrthologGroup.source == "inparanoid"
    ).count()
    if existing_inp > 0:
        logger.info(f"Found {existing_inp:,} existing InParanoid groups — skipping (already imported)")
        session.close()
        return

    # Find all InParanoid v9 files
    pair_files = sorted(INPARANOID_DIR.glob("*.tsv"))
    logger.info(f"Found {len(pair_files)} InParanoid v9 pair files in {INPARANOID_DIR}")

    if not pair_files:
        logger.warning("No InParanoid v9 files found!")
        session.close()
        return

    # Parse all files
    all_pair_sources = defaultdict(set)  # (pid_a, pid_b) -> {source}
    total_groups = 0
    total_members = 0

    for filepath in pair_files:
        fname = filepath.stem  # e.g. "at_ce_3702_6239"
        groups = parse_inparanoid_file(filepath, protein_map)

        for g in groups:
            # Create OrthologGroup
            external_id = f"InParanoid:{fname}:{g['group_id']}"
            og = OrthologGroup(
                external_id=external_id,
                source="inparanoid",
            )
            session.add(og)
            session.flush()

            # Add members
            seen_pids = set()
            for code, accessions in g["members_by_org"].items():
                for acc in accessions:
                    pid = protein_map.get(acc)
                    if pid and pid not in seen_pids:
                        seen_pids.add(pid)
                        session.add(OrthologGroupMember(
                            ortholog_group_id=og.id,
                            protein_id=pid,
                        ))
                        total_members += 1

            total_groups += 1

            # Generate cross-species pairs
            all_proteins = []
            for code, accessions in g["members_by_org"].items():
                for acc in accessions:
                    pid = protein_map.get(acc)
                    if pid:
                        all_proteins.append((pid, code))

            for (pid_a, code_a), (pid_b, code_b) in combinations(all_proteins, 2):
                if code_a == code_b:
                    continue
                key = (min(pid_a, pid_b), max(pid_a, pid_b))
                all_pair_sources[key].add("inparanoid")

        if total_groups % 5000 == 0 and total_groups > 0:
            session.commit()
            logger.info(f"  {filepath.name}: {total_groups:,} groups, {total_members:,} members...")

    session.commit()
    logger.info(f"\nInParanoid v9 groups: {total_groups:,} groups, {total_members:,} members")

    # Now merge pairs with existing data
    # Load existing pairs to check for overlap
    from sqlalchemy import text
    existing_pairs = {}
    rows = session.execute(text(
        "SELECT id, protein_a_id, protein_b_id, sources FROM ortholog_pairs"
    )).fetchall()
    for row in rows:
        key = (row[1], row[2])
        existing_pairs[key] = (row[0], row[3])

    logger.info(f"Existing pairs: {len(existing_pairs):,}")
    logger.info(f"New InParanoid pairs: {len(all_pair_sources):,}")

    # Update existing pairs (add "inparanoid" to sources) or create new ones
    updated = 0
    created = 0

    for (pid_a, pid_b), sources in all_pair_sources.items():
        key = (pid_a, pid_b)
        if key in existing_pairs:
            pair_id, existing_sources = existing_pairs[key]
            # Parse existing sources and add inparanoid
            try:
                source_list = json.loads(existing_sources)
            except (json.JSONDecodeError, TypeError):
                source_list = [s.strip() for s in existing_sources.split(";") if s.strip()]

            if "inparanoid" not in source_list:
                source_list.append("inparanoid")
                new_sources = json.dumps(sorted(source_list))
                new_score = len(source_list) / 4.0  # Now 4 possible sources
                session.execute(text(
                    "UPDATE ortholog_pairs SET sources = :sources, score = :score WHERE id = :id"
                ), {"sources": new_sources, "score": new_score, "id": pair_id})
                updated += 1
        else:
            # New pair
            session.add(OrthologPair(
                protein_a_id=pid_a,
                protein_b_id=pid_b,
                sources=json.dumps(["inparanoid"]),
                score=0.25,  # 1 out of 4 sources
            ))
            created += 1

        if (updated + created) % 10000 == 0 and (updated + created) > 0:
            session.commit()

    session.commit()

    logger.info(f"\nInParanoid v9 pair integration:")
    logger.info(f"  Updated existing pairs: {updated:,} (added 'inparanoid' to sources)")
    logger.info(f"  Created new pairs: {created:,}")
    logger.info(f"  Total pairs now: {len(existing_pairs) + created:,}")

    # Final stats
    final_groups = session.query(OrthologGroup).count()
    final_pairs = session.query(OrthologPair).count()
    logger.info(f"\nFinal DB state:")
    logger.info(f"  Ortholog groups: {final_groups:,}")
    logger.info(f"  Ortholog pairs: {final_pairs:,}")

    session.close()


if __name__ == "__main__":
    import_inparanoid_v9()
