"""
Download InParanoid v9 pairwise ortholog data.

Downloads SQLtable format files for all 45 species pairs (C(10,2)).
InParanoid organizes data by species pairs.
"""

import logging
import urllib.request
from pathlib import Path

from config import FILTERED_DIR, INPARANOID_BASE_URL, RAW_DIR, SPECIES, species_pairs

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "inparanoid"
FILTERED = FILTERED_DIR / "inparanoid"

# InParanoid species identifiers (need to match their naming convention)
# Format is typically the proteome identifier or species shorthand
INPARANOID_SPECIES = {
    "at": {"taxid": 3702, "name": "Arabidopsis_thaliana"},
    "ce": {"taxid": 6239, "name": "Caenorhabditis_elegans"},
    "dm": {"taxid": 7227, "name": "Drosophila_melanogaster"},
    "dr": {"taxid": 7955, "name": "Danio_rerio"},
    "hs": {"taxid": 9606, "name": "Homo_sapiens"},
    "mm": {"taxid": 10090, "name": "Mus_musculus"},
    "rn": {"taxid": 10116, "name": "Rattus_norvegicus"},
    "sc": {"taxid": 4932, "name": "Saccharomyces_cerevisiae"},
    "sp": {"taxid": 4896, "name": "Schizosaccharomyces_pombe"},
    "xt": {"taxid": 8364, "name": "Xenopus_tropicalis"},
}


def download_file(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        logger.info(f"  Already exists: {dest.name}")
        return True
    try:
        logger.info(f"  Downloading {url}")
        urllib.request.urlretrieve(url, dest)
        logger.info(f"  Saved: {dest.name} ({dest.stat().st_size / 1024:.1f} KB)")
        return True
    except Exception as e:
        logger.error(f"  Failed: {e}")
        return False


def try_download_pair(sp_a: str, sp_b: str) -> bool:
    """
    Try to download an InParanoid pair file.

    InParanoid v9 URL patterns vary — we try multiple naming conventions.
    """
    name_a = INPARANOID_SPECIES[sp_a]["name"]
    name_b = INPARANOID_SPECIES[sp_b]["name"]
    taxid_a = INPARANOID_SPECIES[sp_a]["taxid"]
    taxid_b = INPARANOID_SPECIES[sp_b]["taxid"]

    dest = RAW / f"{sp_a}_{sp_b}_inparanoid.tsv"

    # InParanoid v9 URL pattern: sqltable/[taxIdA]&[taxIdB]&prot
    url_patterns = [
        f"{INPARANOID_BASE_URL}/sqltable/{taxid_a}&{taxid_b}&prot",
        f"{INPARANOID_BASE_URL}/sqltable/{taxid_b}&{taxid_a}&prot",
    ]

    for url in url_patterns:
        if download_file(url, dest):
            # Copy to filtered
            import shutil
            filtered_dest = FILTERED / f"{sp_a}_{sp_b}_inparanoid.tsv"
            if not filtered_dest.exists():
                shutil.copy2(dest, filtered_dest)
            return True

    return False


def download_inparanoid():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    pairs = list(species_pairs())
    logger.info(f"[InParanoid] Downloading {len(pairs)} species pairs...")

    success = 0
    failed = []

    for sp_a, sp_b in pairs:
        logger.info(f"[{sp_a}-{sp_b}] {INPARANOID_SPECIES[sp_a]['name']} vs {INPARANOID_SPECIES[sp_b]['name']}")
        if try_download_pair(sp_a, sp_b):
            success += 1
        else:
            failed.append(f"{sp_a}-{sp_b}")

    logger.info(f"\nInParanoid download complete: {success}/{len(pairs)} pairs")
    if failed:
        logger.warning(f"Failed pairs: {', '.join(failed)}")
        logger.info("Note: InParanoid URL patterns may need adjustment. Check https://inparanoidb.sbc.su.se/download/")

    return success, failed


if __name__ == "__main__":
    download_inparanoid()
