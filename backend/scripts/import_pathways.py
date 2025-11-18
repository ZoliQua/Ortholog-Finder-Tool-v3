"""
Import pathway data from Reactome and KEGG.

Reactome: UniProt2Reactome filtered file (direct UniProt→pathway mapping)
KEGG: gene_pathway links + kegg_uniprot conversion tables
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import FILTERED_DIR, SPECIES

from import_db import (
    PathwayMembership,
    clear_table,
    ensure_tables,
    get_session,
    load_protein_map,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def import_reactome(session, protein_map: dict) -> int:
    """Import Reactome pathway memberships."""
    path = FILTERED_DIR / "reactome" / "uniprot2reactome_filtered.txt"
    if not path.exists():
        logger.warning("Reactome filtered file not found")
        return 0

    memberships = []
    seen = set()

    with open(path) as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 6:
                continue

            accession = parts[0]    # UniProt accession
            pathway_id = parts[1]   # R-HSA-109581
            url = parts[2]          # https://reactome.org/...
            pathway_name = parts[3] # "Apoptosis"
            # parts[4] = evidence
            # parts[5] = species name

            pid = protein_map.get(accession)
            if not pid:
                continue

            key = (pid, pathway_id)
            if key in seen:
                continue
            seen.add(key)

            memberships.append({
                "protein_id": pid,
                "pathway_id": pathway_id,
                "pathway_name": pathway_name,
                "pathway_source": "Reactome",
                "pathway_url": url,
            })

    if memberships:
        for i in range(0, len(memberships), 10000):
            batch = memberships[i : i + 10000]
            session.bulk_insert_mappings(PathwayMembership, batch)
            session.commit()

    logger.info(f"  Reactome: {len(memberships):,} memberships")
    return len(memberships)


def import_kegg(session, protein_map: dict) -> int:
    """Import KEGG pathway memberships using gene_pathway + kegg_uniprot conversion."""
    kegg_dir = FILTERED_DIR / "kegg"
    if not kegg_dir.exists():
        logger.warning("KEGG filtered directory not found")
        return 0

    total = 0
    seen = set()
    memberships = []

    for code, sp in SPECIES.items():
        # Load KEGG gene -> UniProt mapping
        conv_file = kegg_dir / f"{code}_kegg_uniprot.tsv"
        if not conv_file.exists():
            continue

        kegg_to_uniprot = {}
        with open(conv_file) as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) >= 2:
                    kegg_gene = parts[0].strip()     # "hsa:7157"
                    uniprot_raw = parts[1].strip()    # "up:P04637"
                    uniprot = uniprot_raw.replace("up:", "")
                    kegg_to_uniprot[kegg_gene] = uniprot

        # Load pathway list for names
        pathway_names = {}
        pathway_file = kegg_dir / f"{code}_pathway_list.tsv"
        if pathway_file.exists():
            with open(pathway_file) as f:
                for line in f:
                    parts = line.strip().split("\t")
                    if len(parts) >= 2:
                        pw_id = parts[0].strip()      # "path:hsa04110"
                        pw_name = parts[1].strip()     # "Cell cycle - Homo sapiens"
                        # Remove species suffix from name
                        if " - " in pw_name:
                            pw_name = pw_name.rsplit(" - ", 1)[0]
                        pathway_names[pw_id] = pw_name

        # Load gene -> pathway links
        link_file = kegg_dir / f"{code}_gene_pathway.tsv"
        if not link_file.exists():
            continue

        species_count = 0
        with open(link_file) as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) < 2:
                    continue

                # Format: "path:hsa00010\thsa:10327" — pathway first, gene second
                pw_id = parts[0].strip()
                kegg_gene = parts[1].strip()

                uniprot = kegg_to_uniprot.get(kegg_gene)
                if not uniprot:
                    continue
                pid = protein_map.get(uniprot)
                if not pid:
                    continue

                # Clean pathway ID
                pw_id_clean = pw_id.replace("path:", "")
                key = (pid, pw_id_clean)
                if key in seen:
                    continue
                seen.add(key)

                pw_name = pathway_names.get(pw_id, pw_id_clean)
                memberships.append({
                    "protein_id": pid,
                    "pathway_id": pw_id_clean,
                    "pathway_name": pw_name,
                    "pathway_source": "KEGG",
                    "pathway_url": f"https://www.kegg.jp/pathway/{pw_id_clean}",
                })
                species_count += 1

        if species_count:
            logger.info(f"    [{code}] {species_count:,} KEGG memberships")
        total += species_count

    if memberships:
        for i in range(0, len(memberships), 10000):
            batch = memberships[i : i + 10000]
            session.bulk_insert_mappings(PathwayMembership, batch)
            session.commit()

    logger.info(f"  KEGG total: {total:,} memberships")
    return total


def import_pathways():
    ensure_tables()
    session = get_session()

    # Clear existing pathways
    old_count = clear_table(session, PathwayMembership)
    logger.info(f"Cleared {old_count:,} old pathway memberships")

    protein_map = load_protein_map(session)
    logger.info(f"Protein map: {len(protein_map):,} proteins\n")

    reactome_count = import_reactome(session, protein_map)
    kegg_count = import_kegg(session, protein_map)

    total = session.query(PathwayMembership).count()
    logger.info(f"\nPathway import complete: {total:,} total memberships")
    logger.info(f"  Reactome: {reactome_count:,}")
    logger.info(f"  KEGG: {kegg_count:,}")

    session.close()
    return total


if __name__ == "__main__":
    import_pathways()
