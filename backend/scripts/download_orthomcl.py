"""
Download OrthoMCL v7 ortholog group data.

Downloads the groups file and filters to our 10 species.
Note: OrthoMCL focuses on VEuPathDB organisms — not all of our species may be present.
"""

import gzip
import logging
import urllib.request
from pathlib import Path

from config import ALL_TAXIDS, FILTERED_DIR, ORTHOMCL_BASE_URL, RAW_DIR, SPECIES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "orthomcl"
FILTERED = FILTERED_DIR / "orthomcl"

ORTHOMCL_FILES = {
    "groups": "groups_OrthoMCL-7.txt.gz",
    "genome_summary": "genomeSummary_OrthoMCL-7.txt.gz",
}

# OrthoMCL uses species abbreviations in protein IDs (e.g., "hsap|P12345")
# We need to discover these from the genome summary
KNOWN_ORTHOMCL_PREFIXES = {
    "at": "arath",
    "ce": "cele",
    "dm": "dmel",
    "dr": "drer",
    "hs": "hsap",
    "mm": "mmus",
    "rn": "rnor",
    "sc": "scer",
    "sp": "spom",
    "xt": "xtro",
}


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


def filter_orthomcl_groups(raw_path: Path, filtered_path: Path, prefixes: set[str]) -> int:
    """Filter OrthoMCL groups to those containing >= 2 of our species."""
    count = 0
    opener = gzip.open if raw_path.suffix == ".gz" else open

    with opener(raw_path, "rt") as fin, open(filtered_path, "w") as fout:
        for line in fin:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            # First field is group ID (e.g., "OG7_000001:")
            # Remaining fields are protein IDs (e.g., "hsap|P12345")
            members = parts[1:]
            species_in_group = set()
            for member in members:
                prefix = member.split("|")[0] if "|" in member else ""
                if prefix in prefixes:
                    species_in_group.add(prefix)

            if len(species_in_group) >= 2:
                fout.write(line)
                count += 1

    return count


def download_orthomcl():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    # Download genome summary
    logger.info("[OrthoMCL] Downloading genome summary...")
    summary_path = RAW / ORTHOMCL_FILES["genome_summary"]
    download_file(f"{ORTHOMCL_BASE_URL}/{ORTHOMCL_FILES['genome_summary']}", summary_path)

    # Download groups
    logger.info("\n[OrthoMCL] Downloading ortholog groups...")
    groups_path = RAW / ORTHOMCL_FILES["groups"]
    ok = download_file(f"{ORTHOMCL_BASE_URL}/{ORTHOMCL_FILES['groups']}", groups_path)

    if ok:
        prefixes = set(KNOWN_ORTHOMCL_PREFIXES.values())
        filtered_path = FILTERED / "orthomcl_groups_filtered.txt"

        if not filtered_path.exists():
            logger.info("\n[OrthoMCL] Filtering groups to our species...")
            count = filter_orthomcl_groups(groups_path, filtered_path, prefixes)
            logger.info(f"  Filtered: {count:,} groups with >= 2 of our species")
        else:
            logger.info(f"  Filtered file already exists: {filtered_path.name}")

    logger.info("\nOrthoMCL download complete.")


if __name__ == "__main__":
    download_orthomcl()
