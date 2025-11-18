"""
Download OrthoDB v11 data.

Downloads flat files and filters to our 10 species.
OrthoDB provides hierarchical ortholog groups with gene-to-OG mappings.
"""

import gzip
import logging
import urllib.request
from pathlib import Path

from config import ALL_TAXIDS, FILTERED_DIR, ORTHODB_BASE_URL, RAW_DIR, TAXID_TO_CODE

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "orthodb"
FILTERED = FILTERED_DIR / "orthodb"

# OrthoDB v11 flat files
# Note: exact URLs may need verification — OrthoDB download page sometimes returns 403
ORTHODB_FILES = {
    "species": "odb11v0_species.tab.gz",
    "genes": "odb11v0_genes.tab.gz",
    "og2genes": "odb11v0_OG2genes.tab.gz",
    "ogs": "odb11v0_OGs.tab.gz",
    "og_xrefs": "odb11v0_OG_xrefs.tab.gz",
}

# Alternative download locations
ALT_URLS = {
    "species": "https://data.orthodb.org/v11/download/odb11v0_species.tab.gz",
    "genes": "https://data.orthodb.org/v11/download/odb11v0_genes.tab.gz",
    "og2genes": "https://data.orthodb.org/v11/download/odb11v0_OG2genes.tab.gz",
    "ogs": "https://data.orthodb.org/v11/download/odb11v0_OGs.tab.gz",
}


def download_file(url: str, dest: Path) -> bool:
    if dest.exists():
        size_mb = dest.stat().st_size / 1024 / 1024
        logger.info(f"  Already exists: {dest.name} ({size_mb:.1f} MB)")
        return True
    try:
        logger.info(f"  Downloading {url}")
        urllib.request.urlretrieve(url, dest)
        size_mb = dest.stat().st_size / 1024 / 1024
        logger.info(f"  Saved: {dest.name} ({size_mb:.1f} MB)")
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def find_species_internal_ids(species_file: Path) -> set[str]:
    """Parse OrthoDB species file to find internal IDs for our 10 species."""
    our_ids = set()
    # OrthoDB uses strain-level taxids for some species (e.g. S. cerevisiae S288C = 559292)
    ORTHODB_ALT_TAXIDS = {"559292": "4932"}  # S288C -> S. cerevisiae
    taxid_strs = {str(t) for t in ALL_TAXIDS} | set(ORTHODB_ALT_TAXIDS.keys())

    with gzip.open(species_file, "rt") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                taxid = parts[0]      # Column 0: NCBI taxid
                internal_id = parts[1] # Column 1: OrthoDB internal ID (e.g. "3702_0")
                if taxid in taxid_strs:
                    our_ids.add(internal_id)
                    logger.info(f"  Found: taxid={taxid} -> OrthoDB ID={internal_id}")
    return our_ids


def filter_genes(raw_path: Path, filtered_path: Path, species_ids: set[str]) -> int:
    """Filter genes file to our species."""
    count = 0
    with gzip.open(raw_path, "rt") as fin, gzip.open(filtered_path, "wt") as fout:
        for line in fin:
            parts = line.split("\t")
            if len(parts) >= 2:
                # Column 1 is species/organism internal ID (e.g. "9606_0")
                if parts[1].strip() in species_ids:
                    fout.write(line)
                    count += 1
            if count % 100_000 == 0 and count > 0:
                logger.info(f"    Filtered {count:,} genes so far...")
    return count


def filter_og2genes(raw_path: Path, filtered_path: Path, gene_ids: set[str]) -> int:
    """Filter OG-to-gene mappings to our genes."""
    count = 0
    with gzip.open(raw_path, "rt") as fin, gzip.open(filtered_path, "wt") as fout:
        for line in fin:
            parts = line.split("\t")
            if len(parts) >= 2:
                gene_id = parts[1].strip()
                if gene_id in gene_ids:
                    fout.write(line)
                    count += 1
            if count % 100_000 == 0 and count > 0:
                logger.info(f"    Filtered {count:,} OG-gene links so far...")
    return count


def download_orthodb():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    # Step 1: Download species list
    logger.info("[OrthoDB] Downloading species list...")
    species_path = RAW / ORTHODB_FILES["species"]
    if not download_file(ALT_URLS["species"], species_path):
        logger.error("Cannot download species file. OrthoDB may require browser access.")
        logger.info("Try manually downloading from: https://www.orthodb.org/?page=filelist")
        return

    # Step 2: Find our species IDs
    species_ids = find_species_internal_ids(species_path)
    logger.info(f"  Found {len(species_ids)}/{len(ALL_TAXIDS)} of our species in OrthoDB")

    if not species_ids:
        logger.error("No species matched. Check OrthoDB species file format.")
        return

    # Step 3: Download and filter genes
    logger.info("\n[OrthoDB] Downloading genes...")
    genes_path = RAW / ORTHODB_FILES["genes"]
    if download_file(ALT_URLS["genes"], genes_path):
        filtered_genes = FILTERED / "orthodb_genes_filtered.tab.gz"
        if not filtered_genes.exists():
            logger.info("  Filtering genes to our species...")
            count = filter_genes(genes_path, filtered_genes, species_ids)
            logger.info(f"  Filtered: {count:,} genes for our species")

    # Step 4: Download and filter OG-to-gene mappings
    logger.info("\n[OrthoDB] Downloading OG-to-gene mappings...")
    og2genes_path = RAW / ORTHODB_FILES["og2genes"]
    if download_file(ALT_URLS["og2genes"], og2genes_path):
        # First collect our gene IDs from filtered genes
        our_gene_ids = set()
        filtered_genes = FILTERED / "orthodb_genes_filtered.tab.gz"
        if filtered_genes.exists():
            with gzip.open(filtered_genes, "rt") as f:
                for line in f:
                    parts = line.split("\t")
                    if parts:
                        our_gene_ids.add(parts[0].strip())

        filtered_og2genes = FILTERED / "orthodb_og2genes_filtered.tab.gz"
        if not filtered_og2genes.exists() and our_gene_ids:
            logger.info(f"  Filtering OG-gene links ({len(our_gene_ids):,} genes)...")
            count = filter_og2genes(og2genes_path, filtered_og2genes, our_gene_ids)
            logger.info(f"  Filtered: {count:,} OG-gene links")

    # Step 5: Download OG annotations
    logger.info("\n[OrthoDB] Downloading OG annotations...")
    ogs_path = RAW / ORTHODB_FILES["ogs"]
    download_file(ALT_URLS["ogs"], ogs_path)

    logger.info("\nOrthoDB download complete.")


if __name__ == "__main__":
    download_orthodb()
