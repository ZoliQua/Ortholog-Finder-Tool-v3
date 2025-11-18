"""
Download Reactome UniProt-to-pathway mapping files.

Downloads:
- UniProt2Reactome.txt (lowest-level pathways)
- UniProt2Reactome_All_Levels.txt (full hierarchy)

Then filters to our 10 species.
"""

import logging
import urllib.request
from pathlib import Path

from config import ALL_TAXIDS, FILTERED_DIR, RAW_DIR, REACTOME_FILES, SPECIES, TAXID_TO_CODE

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "reactome"
FILTERED = FILTERED_DIR / "reactome"

# Reactome species names (as they appear in the file)
SPECIES_NAMES = {sp["name"] for sp in SPECIES.values()}


def download_file(url: str, dest: Path) -> bool:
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


def filter_reactome(raw_path: Path, filtered_path: Path) -> int:
    """Filter Reactome file to our 10 species. Returns line count."""
    count = 0
    with open(raw_path, "r") as fin, open(filtered_path, "w") as fout:
        for line in fin:
            parts = line.strip().split("\t")
            if len(parts) >= 6:
                species_name = parts[5]
                if species_name in SPECIES_NAMES:
                    fout.write(line)
                    count += 1
    return count


def download_reactome():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    for name, url in REACTOME_FILES.items():
        logger.info(f"[{name}]")
        raw_path = RAW / f"{name}.txt"

        if not download_file(url, raw_path):
            continue

        # Filter to our species
        filtered_path = FILTERED / f"{name}_filtered.txt"
        if filtered_path.exists():
            logger.info(f"  Filtered file already exists: {filtered_path.name}")
        else:
            count = filter_reactome(raw_path, filtered_path)
            logger.info(f"  Filtered: {count:,} lines for our 10 species")

    logger.info("\nReactome download complete.")


if __name__ == "__main__":
    download_reactome()
