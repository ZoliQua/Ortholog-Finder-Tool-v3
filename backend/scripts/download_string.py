"""
Download STRING v12 protein-protein interaction data for all 10 species.

Downloads per-species protein.links files (combined score >= 400 = medium confidence).
Also downloads protein.info for ID mapping.
"""

import logging
import urllib.request
from pathlib import Path

from config import FILTERED_DIR, RAW_DIR, SPECIES, STRING_BASE_URL, STRING_VERSION

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RAW = RAW_DIR / "string"
FILTERED = FILTERED_DIR / "string"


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


def download_string():
    RAW.mkdir(parents=True, exist_ok=True)
    FILTERED.mkdir(parents=True, exist_ok=True)

    results = {}

    for code, sp in SPECIES.items():
        taxid = sp["string_taxid"]
        logger.info(f"[{code}] {sp['name']} (taxid={taxid})")

        # Protein links (combined scores)
        links_file = f"{taxid}.protein.links.v{STRING_VERSION}.txt.gz"
        links_url = f"{STRING_BASE_URL}/protein.links.v{STRING_VERSION}/{links_file}"
        ok1 = download_file(links_url, RAW / f"{code}_{links_file}")

        # Protein info (names, annotations)
        info_file = f"{taxid}.protein.info.v{STRING_VERSION}.txt.gz"
        info_url = f"{STRING_BASE_URL}/protein.info.v{STRING_VERSION}/{info_file}"
        ok2 = download_file(info_url, RAW / f"{code}_{info_file}")

        # Protein aliases (for ID mapping to UniProt)
        aliases_file = f"{taxid}.protein.aliases.v{STRING_VERSION}.txt.gz"
        aliases_url = f"{STRING_BASE_URL}/protein.aliases.v{STRING_VERSION}/{aliases_file}"
        ok3 = download_file(aliases_url, RAW / f"{code}_{aliases_file}")

        results[code] = ok1

        # Copy to filtered (already per-species)
        if ok1:
            import shutil
            for src_name in [f"{code}_{links_file}", f"{code}_{info_file}", f"{code}_{aliases_file}"]:
                src = RAW / src_name
                dst = FILTERED / src_name
                if src.exists() and not dst.exists():
                    shutil.copy2(src, dst)

    # Summary
    ok_count = sum(1 for v in results.values() if v)
    logger.info(f"\nSTRING download complete: {ok_count}/{len(SPECIES)} species")
    for code, ok in results.items():
        status = "OK" if ok else "FAILED"
        logger.info(f"  {code}: {status}")

    return results


if __name__ == "__main__":
    download_string()
