"""
Download KEGG pathway data via REST API for all 10 species.

Uses the free academic REST API (not FTP which requires subscription).
Downloads:
- Gene-to-pathway links
- KEGG-to-UniProt ID conversion
- Pathway list per organism
"""

import logging
import time
import urllib.request
from pathlib import Path

from config import FILTERED_DIR, KEGG_REST_URL, RAW_DIR, SPECIES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "kegg"
FILTERED = FILTERED_DIR / "kegg"

# Be polite: max ~3 requests per second
REQUEST_DELAY = 0.5


def fetch_kegg(endpoint: str, dest: Path) -> bool:
    """Fetch a KEGG REST API endpoint to a file."""
    if dest.exists() and dest.stat().st_size > 0:
        logger.info(f"  Already exists: {dest.name}")
        return True
    url = f"{KEGG_REST_URL}/{endpoint}"
    try:
        logger.info(f"  Fetching {url}")
        urllib.request.urlretrieve(url, dest)
        size = dest.stat().st_size
        logger.info(f"  Saved: {dest.name} ({size / 1024:.1f} KB)")
        time.sleep(REQUEST_DELAY)
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def download_kegg():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    results = {}

    for code, sp in SPECIES.items():
        kegg_org = sp["kegg"]
        logger.info(f"[{code}] {sp['name']} (KEGG: {kegg_org})")

        # 1. Pathway list
        ok1 = fetch_kegg(
            f"list/pathway/{kegg_org}",
            RAW / f"{code}_pathway_list.tsv"
        )

        # 2. Gene-to-pathway links
        ok2 = fetch_kegg(
            f"link/{kegg_org}/pathway",
            RAW / f"{code}_gene_pathway.tsv"
        )

        # 3. KEGG-to-UniProt ID conversion
        ok3 = fetch_kegg(
            f"conv/uniprot/{kegg_org}",
            RAW / f"{code}_kegg_uniprot.tsv"
        )

        results[code] = ok1 and ok2 and ok3

        # Copy raw to filtered (already per-species)
        if results[code]:
            for suffix in ["pathway_list", "gene_pathway", "kegg_uniprot"]:
                src = RAW / f"{code}_{suffix}.tsv"
                dst = FILTERED / f"{code}_{suffix}.tsv"
                if not dst.exists():
                    import shutil
                    shutil.copy2(src, dst)

    # Summary
    ok_count = sum(1 for v in results.values() if v)
    logger.info(f"\nKEGG download complete: {ok_count}/{len(SPECIES)} species")
    for code, ok in results.items():
        status = "OK" if ok else "FAILED"
        logger.info(f"  {code}: {status}")

    return results


if __name__ == "__main__":
    download_kegg()
