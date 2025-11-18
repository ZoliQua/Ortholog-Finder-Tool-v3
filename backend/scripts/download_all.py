"""
Master download script — runs all 9 data source downloaders in order.

Usage:
    python download_all.py              # Download all sources
    python download_all.py goa kegg     # Download only specific sources
    python download_all.py --list       # List available sources
"""

import argparse
import logging
import sys
import time
from pathlib import Path

# Ensure scripts dir is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import DATA_DIR, FILTERED_DIR, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Download functions in recommended order (small/fast first, large/slow last)
SOURCES = {
    "goa": {"module": "download_goa", "func": "download_goa", "desc": "UniProt GOA annotations (~200 MB)"},
    "reactome": {"module": "download_reactome", "func": "download_reactome", "desc": "Reactome pathways (~100 MB)"},
    "kegg": {"module": "download_kegg", "func": "download_kegg", "desc": "KEGG pathways via REST API (~10 MB, slow)"},
    "eggnog": {"module": "download_eggnog", "func": "download_eggnog", "desc": "eggNOG v6.0 ortholog groups (~2 GB)"},
    "orthomcl": {"module": "download_orthomcl", "func": "download_orthomcl", "desc": "OrthoMCL v7 ortholog groups (~500 MB)"},
    "orthodb": {"module": "download_orthodb", "func": "download_orthodb", "desc": "OrthoDB v11 flat files (~5 GB)"},
    "inparanoid": {"module": "download_inparanoid", "func": "download_inparanoid", "desc": "InParanoid v9 pairwise orthologs (45 pairs)"},
    "string": {"module": "download_string", "func": "download_string", "desc": "STRING v12 PPI networks (~5 GB)"},
    "oma": {"module": "download_oma", "func": "download_oma", "desc": "OMA pairwise orthologs (~10-30 GB, slowest)"},
}


def ensure_dirs():
    """Create the data directory tree."""
    for source in SOURCES:
        (RAW_DIR / source).mkdir(parents=True, exist_ok=True)
        (FILTERED_DIR / source).mkdir(parents=True, exist_ok=True)
    logger.info(f"Data directories ready at {DATA_DIR}")


def run_source(name: str) -> bool:
    """Import and run a single download module."""
    info = SOURCES[name]
    logger.info(f"\n{'='*60}")
    logger.info(f"  {name.upper()}: {info['desc']}")
    logger.info(f"{'='*60}")

    start = time.time()
    try:
        mod = __import__(info["module"])
        func = getattr(mod, info["func"])
        func()
        elapsed = time.time() - start
        logger.info(f"  {name.upper()} completed in {elapsed:.0f}s")
        return True
    except Exception as e:
        elapsed = time.time() - start
        logger.error(f"  {name.upper()} FAILED after {elapsed:.0f}s: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Download ortholog data from all 9 sources")
    parser.add_argument("sources", nargs="*", help="Specific sources to download (default: all)")
    parser.add_argument("--list", action="store_true", help="List available data sources")
    args = parser.parse_args()

    if args.list:
        print("\nAvailable data sources:")
        for name, info in SOURCES.items():
            print(f"  {name:12s}  {info['desc']}")
        print(f"\nUsage: python {Path(__file__).name} [source1 source2 ...]")
        return

    # Validate source names
    sources_to_run = args.sources if args.sources else list(SOURCES.keys())
    for s in sources_to_run:
        if s not in SOURCES:
            print(f"Unknown source: {s}")
            print(f"Available: {', '.join(SOURCES.keys())}")
            sys.exit(1)

    ensure_dirs()

    logger.info(f"\nDownloading {len(sources_to_run)} source(s): {', '.join(sources_to_run)}")
    total_start = time.time()

    results = {}
    for name in sources_to_run:
        results[name] = run_source(name)

    # Summary
    total_elapsed = time.time() - total_start
    succeeded = [k for k, v in results.items() if v]
    failed = [k for k, v in results.items() if not v]

    logger.info(f"\n{'='*60}")
    logger.info(f"  DOWNLOAD SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"  Total time: {total_elapsed/60:.1f} minutes")
    logger.info(f"  Succeeded: {len(succeeded)}/{len(results)} ({', '.join(succeeded) if succeeded else 'none'})")
    if failed:
        logger.warning(f"  Failed: {len(failed)} ({', '.join(failed)})")
    logger.info(f"  Raw data: {RAW_DIR}")
    logger.info(f"  Filtered data: {FILTERED_DIR}")


if __name__ == "__main__":
    main()
