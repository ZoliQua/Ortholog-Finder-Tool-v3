"""
Download UniProt GOA (Gene Ontology Annotation) files for all 10 species.

Per-species GAF files from EBI FTP.
For species without dedicated directories (S.pombe, X.tropicalis),
downloads from the proteomes/ directory.
"""

import gzip
import logging
import urllib.request
from pathlib import Path

from config import FILTERED_DIR, GOA_BASE_URL, GOA_PROTEOME_URL, RAW_DIR, SPECIES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "goa"
FILTERED = FILTERED_DIR / "goa"


def download_file(url: str, dest: Path) -> bool:
    """Download a file if not already present."""
    if dest.exists():
        logger.info(f"  Already exists: {dest.name}")
        return True
    try:
        logger.info(f"  Downloading {url}")
        urllib.request.urlretrieve(url, dest)
        logger.info(f"  Saved: {dest.name} ({dest.stat().st_size / 1024 / 1024:.1f} MB)")
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def download_goa():
    """Download GOA GAF files for all 10 species."""
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    results = {}

    # Fallback URLs for species without dedicated GOA directories
    PROTEOME_FALLBACKS = {
        "sp": f"{GOA_PROTEOME_URL}/78.S_pombe.goa",  # S. pombe
    }

    for code, sp in SPECIES.items():
        logger.info(f"[{code}] {sp['name']} (taxid={sp['taxid']})")

        if sp["goa"]:
            # Species with dedicated GOA directory
            goa_dir = sp["goa"]
            filename = f"goa_{goa_dir.lower()}.gaf.gz"
            url = f"{GOA_BASE_URL}/{goa_dir}/{filename}"
        elif code in PROTEOME_FALLBACKS:
            # Known proteome file on EBI FTP
            url = PROTEOME_FALLBACKS[code]
            filename = url.split("/")[-1]
        else:
            # X. tropicalis — not on GOA FTP, skip (will use QuickGO API later)
            logger.warning(f"  No GOA file available — will use QuickGO API during import")
            results[code] = False
            continue

        dest = RAW / f"{code}_{filename}"
        ok = download_file(url, dest)
        results[code] = ok

        if ok:
            # Verify the file is valid gzip
            try:
                with gzip.open(dest, "rt") as f:
                    line_count = sum(1 for line in f if not line.startswith("!"))
                logger.info(f"  Annotations: {line_count:,} lines")

                # Copy to filtered (already per-species, no filtering needed)
                filtered_dest = FILTERED / f"{code}_goa.gaf.gz"
                if not filtered_dest.exists():
                    import shutil
                    shutil.copy2(dest, filtered_dest)
            except Exception as e:
                logger.error(f"  Invalid file: {e}")
                results[code] = False

    # Summary
    ok_count = sum(1 for v in results.values() if v)
    logger.info(f"\nGOA download complete: {ok_count}/{len(SPECIES)} species")
    for code, ok in results.items():
        status = "OK" if ok else "FAILED"
        logger.info(f"  {code}: {status}")

    return results


if __name__ == "__main__":
    download_goa()
