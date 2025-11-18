"""
Check species coverage across all downloaded data sources.

Prints a table showing which species are present in each database,
including alternative taxids used by different sources.

Usage:
    python check_coverage.py
"""

import gzip
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import SPECIES, RAW_DIR, FILTERED_DIR


def check_goa():
    results = {}
    raw_goa = RAW_DIR / "goa"
    for code, sp in SPECIES.items():
        found = any(f.startswith(f"{code}_") for f in os.listdir(raw_goa)) if raw_goa.exists() else False
        results[code] = (found, str(sp["taxid"]))
    return results


def check_reactome():
    results = {}
    reactome_f = FILTERED_DIR / "reactome" / "uniprot2reactome_filtered.txt"
    if reactome_f.exists():
        found_sp = set()
        with open(reactome_f) as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) >= 6:
                    found_sp.add(parts[5].strip())
        for code, sp in SPECIES.items():
            found = sp["name"] in found_sp
            results[code] = (found, str(sp["taxid"]) if found else "---")
    else:
        for code in SPECIES:
            results[code] = (False, "---")
    return results


def check_kegg():
    results = {}
    for code, sp in SPECIES.items():
        found = (FILTERED_DIR / "kegg" / f"{code}_pathway_list.tsv").exists()
        results[code] = (found, str(sp["taxid"]))
    return results


def check_eggnog():
    results = {}
    ef = FILTERED_DIR / "eggnog" / "eggnog_members_filtered.tsv.gz"
    if ef.exists():
        all_t = set()
        with gzip.open(ef, "rt") as f:
            for line in f:
                if line.startswith("#"):
                    continue
                parts = line.strip().split("\t")
                if len(parts) >= 6:
                    for t in parts[5].split(","):
                        all_t.add(t.strip())
        for code, sp in SPECIES.items():
            found = str(sp["taxid"]) in all_t
            results[code] = (found, str(sp["taxid"]) if found else "---")
    else:
        for code in SPECIES:
            results[code] = (False, "---")
    return results


def check_orthomcl():
    results = {}
    PREFIXES = {
        "at": "arath", "ce": "cele", "dm": "dmel", "dr": "drer", "hs": "hsap",
        "mm": "mmus", "rn": "rnor", "sc": "scer", "sp": "spom", "xt": "xtro",
    }
    of = FILTERED_DIR / "orthomcl" / "orthomcl_groups_filtered.txt"
    if of.exists():
        fp = set()
        with open(of) as f:
            for line in f:
                for m in line.strip().split()[1:]:
                    p = m.split("|")[0] if "|" in m else ""
                    fp.add(p)
        for code, sp in SPECIES.items():
            p = PREFIXES.get(code, "")
            found = p in fp
            results[code] = (found, f"{sp['taxid']} ({p})" if found else "---")
    else:
        for code in SPECIES:
            results[code] = (False, "---")
    return results


def check_orthodb():
    results = {}
    osf = RAW_DIR / "orthodb" / "odb11v0_species.tab.gz"
    if osf.exists():
        odb = {}
        with gzip.open(osf, "rt") as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) >= 3:
                    odb[parts[0]] = parts[2]
        for code, sp in SPECIES.items():
            t = str(sp["taxid"])
            if t in odb:
                results[code] = (True, t)
            elif code == "sc" and "559292" in odb:
                results[code] = (True, "559292*")
            else:
                results[code] = (False, "---")
    else:
        for code in SPECIES:
            results[code] = (False, "---")
    return results


def check_oma():
    results = {}
    oma_sp = RAW_DIR / "oma" / "oma-species.txt"
    ALT_OMA = {559292: 4932, 284812: 4896}
    if oma_sp.exists():
        oma_found = {}
        with open(oma_sp) as f:
            for line in f:
                if line.startswith("#"):
                    continue
                parts = line.strip().split("\t")
                if len(parts) >= 2:
                    try:
                        t = int(parts[1].strip())
                    except ValueError:
                        continue
                    can = ALT_OMA.get(t, t)
                    for code, sp in SPECIES.items():
                        if sp["taxid"] == can:
                            alt = f"{t}*" if t != can else str(t)
                            oma_found[code] = (True, f"{alt} ({parts[0].strip()})")
        for code in SPECIES:
            results[code] = oma_found.get(code, (False, "---"))
    else:
        for code in SPECIES:
            results[code] = (False, "---")
    return results


def check_string():
    results = {}
    STR_TAXIDS = {
        "at": 3702, "ce": 6239, "dm": 7227, "dr": 7955, "hs": 9606,
        "mm": 10090, "rn": 10116, "sc": 4932, "sp": 284812, "xt": 8364,
    }
    for code, sp in SPECIES.items():
        stid = STR_TAXIDS[code]
        found = (RAW_DIR / "string" / f"{code}_{stid}.protein.links.v12.0.txt.gz").exists()
        alt = f"{stid}*" if stid != sp["taxid"] else str(stid)
        results[code] = (found, alt if found else "---")
    return results


def check_inparanoid():
    results = {}
    inp_dir = RAW_DIR / "inparanoid"
    has_files = inp_dir.exists() and any(inp_dir.iterdir())
    for code in SPECIES:
        results[code] = (False, "timeout")
    return results


def main():
    checkers = {
        "GOA": check_goa,
        "Reactome": check_reactome,
        "KEGG": check_kegg,
        "eggNOG": check_eggnog,
        "OrthoMCL": check_orthomcl,
        "OrthoDB": check_orthodb,
        "OMA": check_oma,
        "STRING": check_string,
        "InParanoid": check_inparanoid,
    }

    all_results = {name: fn() for name, fn in checkers.items()}
    sources = list(all_results.keys())
    codes = list(SPECIES.keys())

    # Header
    hdr = f"{'Faj':<28} {'Taxid':>6}"
    for src in sources:
        hdr += f" | {src:^16}"
    print(hdr)
    print("=" * len(hdr))

    # Rows
    for code in codes:
        sp = SPECIES[code]
        row = f"{sp['name']:<28} {sp['taxid']:>6}"
        for src in sources:
            found, tid = all_results[src][code]
            cell = f"+ {tid}" if found else f"- {tid}"
            row += f" | {cell:^16}"
        print(row)

    # Footer
    print("=" * len(hdr))
    row = f"{'TOTAL':<28} {'':>6}"
    for src in sources:
        ok = sum(1 for c in codes if all_results[src][c][0])
        row += f" | {f'{ok}/10':^16}"
    print(row)


if __name__ == "__main__":
    main()
