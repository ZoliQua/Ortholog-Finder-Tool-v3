"""
Validate v3 pipeline against v1-web legacy output.

Legacy reference: _query/jsonquery_sc.txt
- 821 results for SC (S. cerevisiae) cell-size proteins
- Each result has orthologs in AT, DM, SP, HS (5 species total)
- Uses ALL_ortholog_dbs_merged.csv as ortholog source

This script:
1. Extracts reference protein pairs from legacy output
2. Checks how many of those pairs exist in the v3 ortholog_pairs table
3. Tests the ortholog group building logic
4. Reports coverage and discrepancies
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from import_db import ensure_tables, get_session, load_protein_map

LEGACY_QUERY = Path("/Users/Zoli/Code/Orthologs/4-orthologfindertool/orthologfindertool-v1-web/_query/jsonquery_sc.txt")
LEGACY_DATASET = Path("/Users/Zoli/Code/Orthologs/4-orthologfindertool/orthologfindertool-v1-web/_dataset")


def extract_accessions_from_html(html: str) -> list[str]:
    """Extract UniProt accessions from legacy HTML output."""
    matches = re.findall(r'uniprot\.org/uniprot/(\w+)', html)
    return matches


def load_legacy_results() -> list[dict]:
    """Load and parse legacy query results."""
    with open(LEGACY_QUERY) as f:
        data = json.load(f)

    results = []
    for row in data["aaData"]:
        # Columns: [SC_protein, SC_pathways, AT_orth, AT_paths, DM_orth, DM_paths, SP_orth, SP_paths, HS_orth, HS_paths]
        sc_acc = extract_accessions_from_html(str(row[0]))
        at_acc = extract_accessions_from_html(str(row[2]))
        dm_acc = extract_accessions_from_html(str(row[4]))
        sp_acc = extract_accessions_from_html(str(row[6]))
        hs_acc = extract_accessions_from_html(str(row[8]))

        if sc_acc:
            results.append({
                "sc": sc_acc,
                "at": at_acc,
                "dm": dm_acc,
                "sp": sp_acc,
                "hs": hs_acc,
            })

    return results


def validate():
    ensure_tables()
    session = get_session()
    protein_map = load_protein_map(session)

    print("=" * 60)
    print("VALIDATION: v3 pipeline vs v1-web legacy output")
    print("=" * 60)

    # 1. Load legacy results
    legacy = load_legacy_results()
    print(f"\nLegacy results: {len(legacy)} rows")

    # 2. Extract all unique proteins from legacy
    all_legacy_proteins = set()
    legacy_pairs = set()  # (sc_acc, other_acc) pairs

    for result in legacy:
        sc_proteins = result["sc"]
        for sc_acc in sc_proteins:
            all_legacy_proteins.add(sc_acc)
            for species in ["at", "dm", "sp", "hs"]:
                for other_acc in result[species]:
                    all_legacy_proteins.add(other_acc)
                    pair = tuple(sorted([sc_acc, other_acc]))
                    legacy_pairs.add(pair)

    print(f"Legacy unique proteins: {len(all_legacy_proteins)}")
    print(f"Legacy ortholog pairs: {len(legacy_pairs)}")

    # 3. Check how many legacy proteins are in v3 DB
    in_db = sum(1 for p in all_legacy_proteins if p in protein_map)
    print(f"In v3 protein DB: {in_db}/{len(all_legacy_proteins)} ({100*in_db/len(all_legacy_proteins):.1f}%)")

    # 4. Check how many legacy pairs are in v3 ortholog_pairs
    from sqlalchemy import text

    # Build lookup of all v3 pairs
    print("\nLoading v3 ortholog pairs...")
    v3_pairs = set()
    rows = session.execute(text(
        "SELECT p1.uniprot_accession, p2.uniprot_accession "
        "FROM ortholog_pairs op "
        "JOIN proteins p1 ON op.protein_a_id = p1.id "
        "JOIN proteins p2 ON op.protein_b_id = p2.id"
    )).fetchall()
    for r in rows:
        v3_pairs.add(tuple(sorted([r[0], r[1]])))

    print(f"V3 total pairs: {len(v3_pairs):,}")

    # 5. Compare
    matched = legacy_pairs & v3_pairs
    missing = legacy_pairs - v3_pairs
    extra = v3_pairs - legacy_pairs  # pairs in v3 but not in legacy

    print(f"\n{'='*40}")
    print(f"PAIR COVERAGE:")
    print(f"  Legacy pairs found in v3: {len(matched):,}/{len(legacy_pairs):,} ({100*len(matched)/len(legacy_pairs):.1f}%)")
    print(f"  Missing from v3: {len(missing):,}")
    print(f"  Extra in v3 (not in legacy): {len(extra):,}")

    # 6. Analyze missing pairs by species
    if missing:
        missing_by_species = defaultdict(int)
        missing_proteins_not_in_db = 0
        for p1, p2 in list(missing)[:1000]:
            if p1 not in protein_map or p2 not in protein_map:
                missing_proteins_not_in_db += 1

        print(f"\n  Missing pairs where protein not in DB: {missing_proteins_not_in_db}/1000 sampled")

        # Show some examples
        print(f"\n  Sample missing pairs (first 5):")
        for p1, p2 in list(missing)[:5]:
            in_db_1 = "✓" if p1 in protein_map else "✗"
            in_db_2 = "✓" if p2 in protein_map else "✗"
            print(f"    {p1} ({in_db_1}) — {p2} ({in_db_2})")

    # 7. Check group-level: how many legacy SC proteins can build groups with all 5 species?
    print(f"\n{'='*40}")
    print("GROUP-LEVEL VALIDATION:")

    sc_proteins_with_full_coverage = 0
    sc_proteins_with_partial = 0
    sc_proteins_no_orthologs = 0

    for result in legacy[:50]:  # Sample first 50
        sc_acc = result["sc"][0] if result["sc"] else None
        if not sc_acc or sc_acc not in protein_map:
            continue

        sc_pid = protein_map[sc_acc]

        # Find all orthologs for this SC protein in v3
        ortholog_rows = session.execute(text(
            "SELECT p2.uniprot_accession, o.code "
            "FROM ortholog_pairs op "
            "JOIN proteins p2 ON (CASE WHEN op.protein_a_id = :pid THEN op.protein_b_id ELSE op.protein_a_id END) = p2.id "
            "JOIN organisms o ON p2.organism_id = o.id "
            "WHERE op.protein_a_id = :pid OR op.protein_b_id = :pid"
        ), {"pid": sc_pid}).fetchall()

        species_found = {row[1] for row in ortholog_rows}

        if {"at", "dm", "sp", "hs"}.issubset(species_found):
            sc_proteins_with_full_coverage += 1
        elif species_found:
            sc_proteins_with_partial += 1
        else:
            sc_proteins_no_orthologs += 1

    total_checked = sc_proteins_with_full_coverage + sc_proteins_with_partial + sc_proteins_no_orthologs
    print(f"  Sampled {total_checked} SC proteins from legacy results:")
    print(f"    Full coverage (AT+DM+SP+HS): {sc_proteins_with_full_coverage} ({100*sc_proteins_with_full_coverage/max(total_checked,1):.0f}%)")
    print(f"    Partial coverage: {sc_proteins_with_partial}")
    print(f"    No orthologs: {sc_proteins_no_orthologs}")

    print(f"\n{'='*60}")
    print("VALIDATION COMPLETE")
    print(f"{'='*60}")

    session.close()


if __name__ == "__main__":
    validate()
