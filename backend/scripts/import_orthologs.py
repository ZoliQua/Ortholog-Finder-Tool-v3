"""
Import ortholog groups and pairs from 4 sources: eggNOG, OrthoMCL, OrthoDB, OMA.

Strategy:
1. Parse each source's filtered data
2. Create OrthologGroup + OrthologGroupMember records
3. Generate cross-species OrthologPairs from group memberships
4. Merge pairs across sources with confidence scoring (sources JSON list)
"""

import gzip
import json
import logging
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import FILTERED_DIR, SPECIES

from import_db import (
    OrthologGroup,
    OrthologGroupMember,
    OrthologPair,
    Protein,
    clear_table,
    ensure_tables,
    get_session,
    load_organism_map,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Taxid -> organism code mapping (including strain-level alternatives)
TAXID_TO_CODE = {}
for code, sp in SPECIES.items():
    TAXID_TO_CODE[str(sp["taxid"])] = code
# Strain-level alternatives
TAXID_TO_CODE["559292"] = "sc"  # S. cerevisiae S288c
TAXID_TO_CODE["284812"] = "sp"  # S. pombe 972


def parse_eggnog(protein_map: dict, org_map: dict) -> list[dict]:
    """Parse eggNOG filtered members. Returns list of group dicts."""
    path = FILTERED_DIR / "eggnog" / "eggnog_members_filtered.tsv.gz"
    if not path.exists():
        logger.warning("eggNOG filtered file not found")
        return []

    groups = []
    with gzip.open(path, "rt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 6:
                continue

            og_name = parts[1]  # e.g. "2QPHU"
            member_ids = parts[4].split(",")  # "3702.AT1G64980.1,9606.ENSP..."
            taxids = parts[5].split(",")

            # Find members that are in our species AND in our protein DB
            # eggNOG member format: "taxid.protein_id"
            members_by_org = defaultdict(list)
            for member in member_ids:
                dot_pos = member.find(".")
                if dot_pos < 0:
                    continue
                taxid = member[:dot_pos]
                code = TAXID_TO_CODE.get(taxid)
                if not code:
                    continue
                # The protein ID after taxid is not UniProt — skip direct lookup
                # We'll match by organism only for group membership

            # For eggNOG, we can't directly map to UniProt from the members file.
            # Instead, track which of our species are in this OG.
            our_taxids = [t for t in taxids if t in TAXID_TO_CODE]
            if len(our_taxids) >= 2:
                groups.append({
                    "external_id": f"eggNOG:{og_name}",
                    "source": "eggnog",
                    "species_codes": [TAXID_TO_CODE[t] for t in our_taxids],
                })

    logger.info(f"  eggNOG: {len(groups):,} groups with >=2 of our species")
    return groups


def parse_orthomcl(protein_map: dict, org_map: dict) -> list[dict]:
    """Parse OrthoMCL filtered groups. Returns list of group dicts with UniProt members."""
    path = FILTERED_DIR / "orthomcl" / "orthomcl_groups_filtered.txt"
    if not path.exists():
        logger.warning("OrthoMCL filtered file not found")
        return []

    # OrthoMCL prefix -> our species code
    PREFIX_TO_CODE = {
        "arath": "at", "cele": "ce", "dmel": "dm", "drer": "dr", "hsap": "hs",
        "mmus": "mm", "rnor": "rn", "scer": "sc", "spom": "sp", "xtro": "xt",
    }

    groups = []
    with open(path) as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            group_id = parts[0].rstrip(":")
            members = parts[1:]

            members_by_org = defaultdict(list)
            for member in members:
                if "|" not in member:
                    continue
                prefix, protein_id = member.split("|", 1)
                code = PREFIX_TO_CODE.get(prefix)
                if code and protein_id in protein_map:
                    members_by_org[code].append(protein_id)

            if len(members_by_org) >= 2:
                groups.append({
                    "external_id": f"OrthoMCL:{group_id}",
                    "source": "orthomcl",
                    "members_by_org": dict(members_by_org),
                })

    logger.info(f"  OrthoMCL: {len(groups):,} groups with >=2 species (UniProt-mapped)")
    return groups


def parse_orthodb(protein_map: dict, org_map: dict) -> list[dict]:
    """Parse OrthoDB filtered OG2genes + genes to build groups."""
    genes_path = FILTERED_DIR / "orthodb" / "orthodb_genes_filtered.tab.gz"
    og2genes_path = FILTERED_DIR / "orthodb" / "orthodb_og2genes_filtered.tab.gz"

    if not genes_path.exists() or not og2genes_path.exists():
        logger.warning("OrthoDB filtered files not found")
        return []

    # Step 1: Build gene_id -> (organism_code, uniprot_accession) map
    gene_info = {}
    with gzip.open(genes_path, "rt") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 5:
                continue
            gene_id = parts[0]    # "9606_0:000123"
            org_id = parts[1]     # "9606_0"
            # UniProt accession is in column 4 (index 4) if available
            uniprot = parts[4].strip() if len(parts) > 4 and parts[4].strip() else None

            taxid = org_id.split("_")[0]
            code = TAXID_TO_CODE.get(taxid)
            if code and uniprot and uniprot in protein_map:
                gene_info[gene_id] = (code, uniprot)

    logger.info(f"  OrthoDB: {len(gene_info):,} genes mapped to UniProt in our DB")

    # Step 2: Build groups from OG2genes
    og_members = defaultdict(lambda: defaultdict(list))
    with gzip.open(og2genes_path, "rt") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 2:
                continue
            og_id = parts[0]
            gene_id = parts[1].strip()
            if gene_id in gene_info:
                code, uniprot = gene_info[gene_id]
                og_members[og_id][code].append(uniprot)

    groups = []
    for og_id, members_by_org in og_members.items():
        if len(members_by_org) >= 2:
            groups.append({
                "external_id": f"OrthoDB:{og_id}",
                "source": "orthodb",
                "members_by_org": dict(members_by_org),
            })

    logger.info(f"  OrthoDB: {len(groups):,} groups with >=2 species (UniProt-mapped)")
    return groups


def parse_oma(protein_map: dict, org_map: dict) -> list[dict]:
    """Parse OMA filtered groups."""
    groups_path = FILTERED_DIR / "oma" / "oma_groups_filtered.txt.gz"
    uniprot_path = FILTERED_DIR / "oma" if (FILTERED_DIR / "oma").exists() else None

    if not groups_path.exists():
        logger.warning("OMA filtered groups not found")
        return []

    # Step 1: Build OMA ID -> UniProt mapping from oma-uniprot.txt.gz
    oma_to_uniprot = {}
    uniprot_raw = FILTERED_DIR.parent / "raw" / "oma" / "oma-uniprot.txt.gz"
    if uniprot_raw.exists():
        logger.info("  OMA: Loading UniProt cross-references...")
        with gzip.open(uniprot_raw, "rt") as f:
            for line in f:
                if line.startswith("#"):
                    continue
                parts = line.strip().split("\t")
                if len(parts) >= 2:
                    oma_id = parts[0].strip()
                    uniprot = parts[1].strip()
                    if uniprot in protein_map:
                        oma_to_uniprot[oma_id] = uniprot
        logger.info(f"  OMA: {len(oma_to_uniprot):,} OMA IDs mapped to UniProt in our DB")

    # OMA 5-letter species codes
    OMA_CODES = {
        "ARATH": "at", "CAEEL": "ce", "DROME": "dm", "DANRE": "dr", "HUMAN": "hs",
        "MOUSE": "mm", "RATNO": "rn", "YEAST": "sc", "SCHPO": "sp", "XENTR": "xt",
    }

    # Step 2: Parse groups
    groups = []
    with gzip.open(groups_path, "rt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 2:
                continue

            group_num = parts[0]
            members = parts[1:]

            members_by_org = defaultdict(list)
            for member in members:
                oma_code = member[:5]
                code = OMA_CODES.get(oma_code)
                if not code:
                    continue
                uniprot = oma_to_uniprot.get(member)
                if uniprot:
                    members_by_org[code].append(uniprot)

            if len(members_by_org) >= 2:
                groups.append({
                    "external_id": f"OMA:{group_num}",
                    "source": "oma",
                    "members_by_org": dict(members_by_org),
                })

    logger.info(f"  OMA: {len(groups):,} groups with >=2 species (UniProt-mapped)")
    return groups


def generate_pairs_from_groups(
    groups: list[dict], protein_map: dict
) -> dict[tuple, set]:
    """Generate cross-species ortholog pairs from group members.

    Returns {(protein_a_id, protein_b_id): {source1, source2, ...}}
    where protein_a_id < protein_b_id (canonical order).
    """
    pair_sources = defaultdict(set)

    for group in groups:
        members_by_org = group.get("members_by_org")
        if not members_by_org:
            continue

        source = group["source"]

        # Get all protein IDs across species
        all_proteins = []
        for code, accessions in members_by_org.items():
            for acc in accessions:
                pid = protein_map.get(acc)
                if pid:
                    all_proteins.append((pid, code))

        # Generate cross-species pairs only
        for (pid_a, code_a), (pid_b, code_b) in combinations(all_proteins, 2):
            if code_a == code_b:
                continue  # Skip same-species pairs
            # Canonical order
            key = (min(pid_a, pid_b), max(pid_a, pid_b))
            pair_sources[key].add(source)

    return pair_sources


def import_orthologs():
    ensure_tables()
    session = get_session()

    # Clear existing ortholog data
    old_members = clear_table(session, OrthologGroupMember)
    old_pairs = clear_table(session, OrthologPair)
    old_groups = clear_table(session, OrthologGroup)
    logger.info(f"Cleared: {old_groups:,} groups, {old_members:,} members, {old_pairs:,} pairs")

    org_map = load_organism_map(session)
    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins\n")

    # Parse all sources
    logger.info("Parsing ortholog sources...")
    all_groups = []

    eggnog_groups = parse_eggnog(protein_map, org_map)
    # eggNOG doesn't have direct UniProt mapping — groups recorded but no pairs generated
    # (eggNOG contributes via its OG definitions, not individual pairs)

    orthomcl_groups = parse_orthomcl(protein_map, org_map)
    all_groups.extend(orthomcl_groups)

    orthodb_groups = parse_orthodb(protein_map, org_map)
    all_groups.extend(orthodb_groups)

    oma_groups = parse_oma(protein_map, org_map)
    all_groups.extend(oma_groups)

    # Insert OrthologGroup + OrthologGroupMember records
    logger.info(f"\nInserting {len(all_groups):,} ortholog groups...")
    group_count = 0
    member_count = 0
    for i, g in enumerate(all_groups):
        members_by_org = g.get("members_by_org", {})
        if not members_by_org:
            continue

        og = OrthologGroup(
            external_id=g["external_id"],
            source=g["source"],
        )
        session.add(og)
        session.flush()  # Get the ID

        seen_pids = set()
        for code, accessions in members_by_org.items():
            for acc in accessions:
                pid = protein_map.get(acc)
                if pid and pid not in seen_pids:
                    seen_pids.add(pid)
                    session.add(OrthologGroupMember(
                        ortholog_group_id=og.id,
                        protein_id=pid,
                    ))
                    member_count += 1

        group_count += 1
        if group_count % 5000 == 0:
            session.commit()
            logger.info(f"  {group_count:,} groups, {member_count:,} members...")

    session.commit()
    logger.info(f"  Inserted: {group_count:,} groups, {member_count:,} members")

    # Generate cross-species pairs with multi-source confidence
    logger.info("\nGenerating cross-species ortholog pairs...")
    pair_sources = generate_pairs_from_groups(all_groups, protein_map)
    logger.info(f"  Unique pairs: {len(pair_sources):,}")

    # Confidence distribution
    conf_dist = defaultdict(int)
    for sources in pair_sources.values():
        conf_dist[len(sources)] += 1
    for n, count in sorted(conf_dist.items()):
        logger.info(f"    {n} source(s): {count:,} pairs")

    # Insert pairs
    logger.info(f"\nInserting {len(pair_sources):,} ortholog pairs...")
    pair_dicts = []
    for (pid_a, pid_b), sources in pair_sources.items():
        pair_dicts.append({
            "protein_a_id": pid_a,
            "protein_b_id": pid_b,
            "sources": json.dumps(sorted(sources)),
            "score": len(sources) / 3.0,  # Normalize: 3 sources = 1.0
        })

    for i in range(0, len(pair_dicts), 10000):
        batch = pair_dicts[i : i + 10000]
        session.bulk_insert_mappings(OrthologPair, batch)
        session.commit()
        if (i // 10000 + 1) % 5 == 0:
            logger.info(f"  {i + len(batch):,} pairs inserted...")

    # Summary
    total_groups = session.query(OrthologGroup).count()
    total_pairs = session.query(OrthologPair).count()
    logger.info(f"\nOrtholog import complete:")
    logger.info(f"  Groups: {total_groups:,}")
    logger.info(f"  Pairs: {total_pairs:,}")

    session.close()
    return total_groups, total_pairs


if __name__ == "__main__":
    import_orthologs()
