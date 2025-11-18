"""
Download eggNOG v5.0 data (v6 server is unavailable).

Downloads:
- Per-taxonomic-level members (Eukaryota level = 2759)
- Per-taxonomic-level annotations (Eukaryota level)

Then filters to our 10 species.
"""

import gzip
import logging
import urllib.request
from pathlib import Path

from config import ALL_TAXIDS, FILTERED_DIR, RAW_DIR, TAXID_TO_CODE

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "eggnog"
FILTERED = FILTERED_DIR / "eggnog"

# eggNOG v5 base URL (v6 server is down)
EGGNOG_BASE_URL = "http://eggnog5.embl.de/download/eggnog_5.0"

# Key eggNOG files — Eukaryota level (taxid 2759)
EGGNOG_FILES = {
    "members_euk": "per_tax_level/2759/2759_members.tsv.gz",  # Eukaryota-level members (~40 MB)
    "annotations": "per_tax_level/2759/2759_annotations.tsv.gz",  # Eukaryota-level annotations
}


def download_file(url: str, dest: Path) -> bool:
    if dest.exists():
        size_mb = dest.stat().st_size / 1024 / 1024
        logger.info(f"  Already exists: {dest.name} ({size_mb:.1f} MB)")
        return True
    try:
        logger.info(f"  Downloading {url}")
        logger.info(f"  (Large files may take a while...)")
        urllib.request.urlretrieve(url, dest)
        size_mb = dest.stat().st_size / 1024 / 1024
        logger.info(f"  Saved: {dest.name} ({size_mb:.1f} MB)")
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def filter_eggnog_members(raw_path: Path, filtered_path: Path) -> int:
    """
    Filter eggNOG members file to our species.
    Format: tax_level<TAB>OG_name<TAB>n_members<TAB>n_species<TAB>member_ids<TAB>taxids
    Taxids are in column 5 (0-indexed), comma-separated.
    """
    count = 0
    our_taxids_str = {str(t) for t in ALL_TAXIDS}

    opener = gzip.open if raw_path.suffix == ".gz" else open
    writer = gzip.open if filtered_path.suffix == ".gz" else open

    with opener(raw_path, "rt") as fin, writer(filtered_path, "wt") as fout:
        for line in fin:
            if line.startswith("#"):
                fout.write(line)
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 6:
                taxids_in_og = set(parts[5].split(","))
                # Keep OG if at least 2 of our species are members
                overlap = taxids_in_og & our_taxids_str
                if len(overlap) >= 2:
                    fout.write(line)
                    count += 1
            if count % 100_000 == 0 and count > 0:
                logger.info(f"    Kept {count:,} OGs so far...")
    return count


def download_eggnog():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    # Step 1: Download Eukaryota-level members (smaller than full dump)
    logger.info("[eggNOG] Downloading Eukaryota-level members...")
    members_euk_path = RAW / "2759_members.tsv.gz"
    download_file(
        f"{EGGNOG_BASE_URL}/{EGGNOG_FILES['members_euk']}",
        members_euk_path,
    )

    # Step 2: Download Eukaryota-level annotations (GO, KEGG, etc.)
    logger.info("\n[eggNOG] Downloading Eukaryota-level annotations...")
    annotations_path = RAW / "2759_annotations.tsv.gz"
    download_file(
        f"{EGGNOG_BASE_URL}/{EGGNOG_FILES['annotations']}",
        annotations_path,
    )

    # Step 3: Filter members to our 10 species
    if members_euk_path.exists():
        filtered_members = FILTERED / "eggnog_members_filtered.tsv.gz"
        if not filtered_members.exists():
            logger.info("\n[eggNOG] Filtering members to our 10 species...")
            count = filter_eggnog_members(members_euk_path, filtered_members)
            logger.info(f"  Filtered: {count:,} OGs with >= 2 of our species")
        else:
            logger.info(f"  Filtered file already exists: {filtered_members.name}")

    # Step 4: Copy annotations (filter during import, not download)
    if annotations_path.exists():
        import shutil
        filtered_ann = FILTERED / "eggnog_annotations.tsv.gz"
        if not filtered_ann.exists():
            shutil.copy2(annotations_path, filtered_ann)

    logger.info("\neggNOG download complete.")


if __name__ == "__main__":
    download_eggnog()
