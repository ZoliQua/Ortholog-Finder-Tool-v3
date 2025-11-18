"""
Download OMA Browser bulk data.

Downloads:
- oma-pairs.txt.gz — all pairwise orthologs (large! ~10-30 GB)
- oma-groups.txt.gz — OMA group definitions
- oma-uniprot.txt.gz — OMA-to-UniProt cross-references

Then filters to our 10 species (by taxonomy ID in the OMA species 5-letter code).
"""

import gzip
import logging
import urllib.request
from pathlib import Path

from config import ALL_TAXIDS, FILTERED_DIR, OMA_BASE_URL, RAW_DIR, SPECIES, TAXID_TO_CODE

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "oma"
FILTERED = FILTERED_DIR / "oma"

# OMA species 5-letter codes for our 10 species
# These need to be verified from oma-species.txt after download
OMA_FILES = {
    "species": "oma-species.txt",
    "groups": "oma-groups.txt.gz",
    "uniprot": "oma-uniprot.txt.gz",
    "pairs": "oma-pairs.txt.gz",
}


def download_file(url: str, dest: Path) -> bool:
    if dest.exists():
        logger.info(f"  Already exists: {dest.name} ({dest.stat().st_size / 1024 / 1024:.1f} MB)")
        return True
    try:
        logger.info(f"  Downloading {url}")
        logger.info(f"  (This may take a while for large files...)")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (OrthologFinderTool/2.0)"})
        with urllib.request.urlopen(req) as resp, open(dest, "wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)  # 1 MB chunks
                if not chunk:
                    break
                out.write(chunk)
        logger.info(f"  Saved: {dest.name} ({dest.stat().st_size / 1024 / 1024:.1f} MB)")
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def load_oma_species_codes(species_file: Path) -> dict[int, str]:
    """Parse oma-species.txt to map taxid -> OMA 5-letter code."""
    # OMA uses strain-level taxids for some species
    ALT_TAXID_MAP = {
        559292: 4932,   # S. cerevisiae S288c -> S. cerevisiae
        284812: 4896,   # S. pombe 972 -> S. pombe
    }
    lookup_taxids = ALL_TAXIDS | set(ALT_TAXID_MAP.keys())

    taxid_to_oma = {}
    with open(species_file, "r") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 3:
                oma_code = parts[0].strip()
                try:
                    taxid = int(parts[1].strip())
                except ValueError:
                    continue
                if taxid in lookup_taxids:
                    # Map strain taxid back to species taxid
                    canonical = ALT_TAXID_MAP.get(taxid, taxid)
                    taxid_to_oma[canonical] = oma_code
                    logger.info(f"  Found: taxid={taxid} (-> {canonical}) -> OMA code={oma_code}")
    return taxid_to_oma


def filter_oma_pairs(raw_path: Path, filtered_path: Path, oma_codes: set[str]) -> int:
    """Filter oma-pairs to only include pairs where both proteins belong to our species."""
    count = 0
    with gzip.open(raw_path, "rt") as fin, gzip.open(filtered_path, "wt") as fout:
        for line in fin:
            if line.startswith("#"):
                fout.write(line)
                continue
            parts = line.split("\t")
            if len(parts) >= 2:
                # OMA IDs start with 5-letter species code
                code1 = parts[0][:5]
                code2 = parts[1][:5]
                if code1 in oma_codes and code2 in oma_codes:
                    fout.write(line)
                    count += 1
            if count % 1_000_000 == 0 and count > 0:
                logger.info(f"    Filtered {count:,} pairs so far...")
    return count


def filter_oma_groups(raw_path: Path, filtered_path: Path, oma_codes: set[str]) -> int:
    """Filter oma-groups to only include groups with at least 2 of our species."""
    count = 0
    with gzip.open(raw_path, "rt") as fin, gzip.open(filtered_path, "wt") as fout:
        for line in fin:
            if line.startswith("#"):
                fout.write(line)
                continue
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                group_id = parts[0]
                members = parts[1:]
                # Check how many of our species are in this group
                species_in_group = {m[:5] for m in members if m[:5] in oma_codes}
                if len(species_in_group) >= 2:
                    fout.write(line)
                    count += 1
    return count


def download_oma():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    # Step 1: Download species list first
    logger.info("[OMA] Downloading species list...")
    species_path = RAW / OMA_FILES["species"]
    download_file(f"{OMA_BASE_URL}/{OMA_FILES['species']}", species_path)

    # Step 2: Parse species codes
    oma_species = {}
    if species_path.exists():
        oma_species = load_oma_species_codes(species_path)
        logger.info(f"  Mapped {len(oma_species)}/{len(ALL_TAXIDS)} of our species to OMA codes")

    if len(oma_species) < len(ALL_TAXIDS):
        missing = ALL_TAXIDS - set(oma_species.keys())
        logger.warning(f"  Missing OMA codes for taxids: {missing}")

    oma_codes = set(oma_species.values())

    # Step 3: Download UniProt cross-references
    logger.info("\n[OMA] Downloading UniProt cross-references...")
    uniprot_path = RAW / OMA_FILES["uniprot"]
    download_file(f"{OMA_BASE_URL}/{OMA_FILES['uniprot']}", uniprot_path)

    # Step 4: Download groups
    logger.info("\n[OMA] Downloading OMA groups...")
    groups_path = RAW / OMA_FILES["groups"]
    download_file(f"{OMA_BASE_URL}/{OMA_FILES['groups']}", groups_path)

    if groups_path.exists() and oma_codes:
        filtered_groups = FILTERED / "oma_groups_filtered.txt.gz"
        if not filtered_groups.exists():
            logger.info("  Filtering groups to our species...")
            count = filter_oma_groups(groups_path, filtered_groups, oma_codes)
            logger.info(f"  Filtered: {count:,} groups with >= 2 of our species")
        else:
            logger.info(f"  Filtered file already exists: {filtered_groups.name}")

    # Step 5: Download pairs (VERY LARGE file ~10-30 GB — skipped by default)
    # The OMA groups already provide ortholog groupings; pairs are optional.
    # To download pairs, run: python download_oma.py --pairs
    import sys
    if "--pairs" in sys.argv:
        logger.info("\n[OMA] Downloading pairwise orthologs (this will take a long time)...")
        pairs_path = RAW / OMA_FILES["pairs"]
        download_file(f"{OMA_BASE_URL}/{OMA_FILES['pairs']}", pairs_path)

        if pairs_path.exists() and oma_codes:
            filtered_pairs = FILTERED / "oma_pairs_filtered.txt.gz"
            if not filtered_pairs.exists():
                logger.info("  Filtering pairs to our species...")
                count = filter_oma_pairs(pairs_path, filtered_pairs, oma_codes)
                logger.info(f"  Filtered: {count:,} pairs between our species")
            else:
                logger.info(f"  Filtered file already exists: {filtered_pairs.name}")
    else:
        logger.info("\n[OMA] Skipping oma-pairs.txt.gz (10-30 GB). Use --pairs flag to download.")

    logger.info("\nOMA download complete.")


if __name__ == "__main__":
    download_oma()
