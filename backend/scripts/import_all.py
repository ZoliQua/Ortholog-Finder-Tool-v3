"""
Master import script — imports all data sources into SQLite.

Usage:
    python import_all.py                        # Import all
    python import_all.py proteins go pathways   # Import specific steps
    python import_all.py --list                 # List available steps
"""

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Import steps in order (dependencies matter!)
STEPS = {
    "proteins": {
        "module": "import_proteins",
        "func": "import_proteins",
        "desc": "UniProt proteins from GOA files",
    },
    "go": {
        "module": "import_go_annotations",
        "func": "import_go_annotations",
        "desc": "GO annotations from GOA GAF files",
    },
    "orthologs": {
        "module": "import_orthologs",
        "func": "import_orthologs",
        "desc": "Ortholog groups + pairs from eggNOG/OrthoMCL/OrthoDB/OMA",
    },
    "pathways": {
        "module": "import_pathways",
        "func": "import_pathways",
        "desc": "Pathway memberships from Reactome + KEGG",
    },
    "ppi": {
        "module": "import_ppi",
        "func": "import_ppi",
        "desc": "Protein-protein interactions from STRING",
    },
}


def run_step(name: str) -> bool:
    info = STEPS[name]
    logger.info(f"\n{'=' * 60}")
    logger.info(f"  {name.upper()}: {info['desc']}")
    logger.info(f"{'=' * 60}")

    start = time.time()
    try:
        mod = __import__(info["module"])
        func = getattr(mod, info["func"])
        result = func()
        elapsed = time.time() - start
        logger.info(f"  {name.upper()} completed in {elapsed:.0f}s (result: {result})")
        return True
    except Exception as e:
        elapsed = time.time() - start
        logger.error(f"  {name.upper()} FAILED after {elapsed:.0f}s: {e}", exc_info=True)
        return False


def main():
    parser = argparse.ArgumentParser(description="Import data into ortholog database")
    parser.add_argument("steps", nargs="*", help="Specific steps to run (default: all)")
    parser.add_argument("--list", action="store_true", help="List available steps")
    args = parser.parse_args()

    if args.list:
        print("\nAvailable import steps (in order):")
        for name, info in STEPS.items():
            print(f"  {name:12s}  {info['desc']}")
        print(f"\nUsage: python {Path(__file__).name} [step1 step2 ...]")
        return

    steps_to_run = args.steps if args.steps else list(STEPS.keys())
    for s in steps_to_run:
        if s not in STEPS:
            print(f"Unknown step: {s}")
            print(f"Available: {', '.join(STEPS.keys())}")
            sys.exit(1)

    from import_db import DB_PATH, ensure_tables

    ensure_tables()
    logger.info(f"Database: {DB_PATH}")
    logger.info(f"Running {len(steps_to_run)} step(s): {', '.join(steps_to_run)}")

    total_start = time.time()
    results = {}
    for name in steps_to_run:
        results[name] = run_step(name)

    total_elapsed = time.time() - total_start
    succeeded = [k for k, v in results.items() if v]
    failed = [k for k, v in results.items() if not v]

    logger.info(f"\n{'=' * 60}")
    logger.info(f"  IMPORT SUMMARY")
    logger.info(f"{'=' * 60}")
    logger.info(f"  Database: {DB_PATH}")
    logger.info(f"  Total time: {total_elapsed / 60:.1f} minutes")
    logger.info(f"  Succeeded: {len(succeeded)}/{len(results)} ({', '.join(succeeded)})")
    if failed:
        logger.warning(f"  Failed: {len(failed)} ({', '.join(failed)})")


if __name__ == "__main__":
    main()
