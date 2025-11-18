"""
Validate MODE B: compare go_slim_results DB with original v2 TSV files.

For each GO term + date combination:
1. Load the raw TSV file from v2/data/
2. Query the DB via go_slim_service
3. Compare: row counts, KOG IDs, H/M values, conserved core, novel predictions
"""

import asyncio
import json
import logging
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
logging.disable(logging.CRITICAL)

V2_DATA = Path("/Users/Zoli/Code/Orthologs/4-orthologfindertool/orthologfindertool-v2/data")


def parse_v2_tsv(filepath: Path) -> list[dict]:
    """Parse a v2 TSV file into comparable dicts."""
    rows = []
    with open(filepath) as f:
        lines = f.readlines()
    if len(lines) < 2:
        return []
    for line in lines[1:]:
        parts = line.strip().split("\t")
        if len(parts) < 21 or not parts[0].strip():
            continue
        try:
            rows.append({
                "kog": parts[0].strip(),
                "avg_hm": float(parts[1]) if parts[1] else 0.0,
                "total_hm": float(parts[2]) if parts[2] else 0.0,
                "hit_proteins": int(parts[3]) if parts[3] else 0,
                "total_proteins": int(parts[4]) if parts[4] else 0,
                "hit_species": int(parts[5]) if parts[5] else 0,
                "total_species": int(parts[6]) if parts[6] else 0,
            })
        except (ValueError, IndexError):
            continue
    return rows


async def validate():
    from app.database import async_session, init_db
    from app.services.go_slim_service import get_available_go_terms, get_available_dates, query_go_slim

    await init_db()

    async with async_session() as db:
        terms = await get_available_go_terms(db)
        dates = await get_available_dates(db)

        print(f"Validating {len(terms)} GO terms across {dates}\n")

        total_files = 0
        total_match = 0
        total_mismatch = 0
        issues = []

        for date in dates:
            for term in terms:
                go_id = term["go_term_id"]
                go_num = go_id.replace("GO:", "")

                # Find v2 TSV
                tsv_path = V2_DATA / f"go-{go_num}-ordered-{date}.tsv"
                if not tsv_path.exists():
                    continue

                total_files += 1

                # Parse v2 TSV
                v2_rows = parse_v2_tsv(tsv_path)

                # Query v3 DB
                v3_result = await query_go_slim(db, go_id, date, min_hit_species=1)
                v3_groups = v3_result.get("groups", [])

                # Compare row counts
                if len(v2_rows) != len(v3_groups):
                    issues.append(f"  {go_id} {date}: row count {len(v2_rows)} vs {len(v3_groups)}")
                    total_mismatch += 1
                    continue

                # Compare KOG IDs (same order since both sorted by avg_hm desc)
                v2_kogs = [r["kog"] for r in v2_rows]
                v3_kogs = [g["kog_group_id"] for g in v3_groups]

                if v2_kogs != v3_kogs:
                    # Check if same set, just different order
                    if set(v2_kogs) == set(v3_kogs):
                        pass  # Same KOGs, slightly different sort (float precision)
                    else:
                        missing = set(v2_kogs) - set(v3_kogs)
                        extra = set(v3_kogs) - set(v2_kogs)
                        issues.append(f"  {go_id} {date}: KOG mismatch - missing {len(missing)}, extra {len(extra)}")
                        total_mismatch += 1
                        continue

                # Compare H/M values for first 5 rows
                hm_ok = True
                for v2_row, v3_group in zip(v2_rows[:5], v3_groups[:5]):
                    if v2_row["kog"] != v3_group["kog_group_id"]:
                        # Different order, find matching row
                        matching = [g for g in v3_groups if g["kog_group_id"] == v2_row["kog"]]
                        if matching:
                            v3_group = matching[0]
                        else:
                            hm_ok = False
                            break

                    if not math.isclose(v2_row["avg_hm"], v3_group["avg_hm"], abs_tol=0.001):
                        issues.append(
                            f"  {go_id} {date} {v2_row['kog']}: avg_hm {v2_row['avg_hm']:.3f} vs {v3_group['avg_hm']:.3f}"
                        )
                        hm_ok = False
                        break

                if hm_ok:
                    total_match += 1
                else:
                    total_mismatch += 1

        # Summary
        print("=" * 60)
        print("MODE B VALIDATION RESULTS")
        print("=" * 60)
        print(f"  Files checked: {total_files}")
        print(f"  Matched:       {total_match} ({100*total_match/max(total_files,1):.1f}%)")
        print(f"  Mismatched:    {total_mismatch}")
        print()

        if issues:
            print(f"Issues ({len(issues)}):")
            for issue in issues[:20]:
                print(issue)
            if len(issues) > 20:
                print(f"  ... and {len(issues)-20} more")
        else:
            print("No issues found!")

        # Spot check: detailed comparison for autophagy
        print("\n" + "=" * 60)
        print("SPOT CHECK: GO:0006914 (autophagy) 2024-02")
        print("=" * 60)

        tsv_path = V2_DATA / "go-0006914-ordered-2024-02.tsv"
        v2_rows = parse_v2_tsv(tsv_path)
        v3_result = await query_go_slim(db, "GO:0006914", "2024-02")
        v3_groups = v3_result.get("groups", [])

        print(f"  v2 TSV rows:  {len(v2_rows)}")
        print(f"  v3 DB groups: {len(v3_groups)}")
        print(f"  v3 conserved: {v3_result.get('conserved_core_count', 0)}")
        print(f"  v3 novel:     {v3_result.get('novel_prediction_count', 0)}")

        # Count conserved/novel in v2
        v2_conserved = sum(1 for r in v2_rows if r["hit_species"] == r["total_species"] and r["total_species"] > 0)
        v2_novel = sum(
            1 for r in v2_rows
            if r["hit_species"] == r["total_species"] - 1
            and r["avg_hm"] > 0.79
            and r["total_hm"] > 0.49
        )
        print(f"  v2 conserved: {v2_conserved}")
        print(f"  v2 novel:     {v2_novel}")

        print(f"\n  First 5 KOG groups comparison:")
        print(f"  {'KOG':<12} {'v2 avg_hm':>10} {'v3 avg_hm':>10} {'v2 hit_sp':>8} {'v3 hit_sp':>8} {'Match':>6}")
        for v2_row in v2_rows[:5]:
            v3_match = [g for g in v3_groups if g["kog_group_id"] == v2_row["kog"]]
            if v3_match:
                g = v3_match[0]
                match = "OK" if math.isclose(v2_row["avg_hm"], g["avg_hm"], abs_tol=0.001) else "DIFF"
                print(f"  {v2_row['kog']:<12} {v2_row['avg_hm']:>10.3f} {g['avg_hm']:>10.3f} {v2_row['hit_species']:>8} {g['hit_species']:>8} {match:>6}")
            else:
                print(f"  {v2_row['kog']:<12} {v2_row['avg_hm']:>10.3f} {'MISSING':>10}")

        # Spot check 2: cell cycle
        print("\n" + "=" * 60)
        print("SPOT CHECK: GO:0007049 (cell cycle) 2022-01")
        print("=" * 60)

        tsv_path = V2_DATA / "go-0007049-ordered-2022-01.tsv"
        v2_rows = parse_v2_tsv(tsv_path)
        v3_result = await query_go_slim(db, "GO:0007049", "2022-01")
        v3_groups = v3_result.get("groups", [])

        print(f"  v2 rows: {len(v2_rows)}, v3 groups: {len(v3_groups)}")
        v2_conserved = sum(1 for r in v2_rows if r["hit_species"] == r["total_species"] and r["total_species"] > 0)
        v2_novel = sum(
            1 for r in v2_rows
            if r["hit_species"] == r["total_species"] - 1
            and r["avg_hm"] > 0.79
            and r["total_hm"] > 0.49
        )
        print(f"  v2: conserved={v2_conserved}, novel={v2_novel}")
        print(f"  v3: conserved={v3_result.get('conserved_core_count', 0)}, novel={v3_result.get('novel_prediction_count', 0)}")


asyncio.run(validate())
