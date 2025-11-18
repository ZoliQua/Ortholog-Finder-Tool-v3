"""
Shared configuration for data download and import scripts.

All species definitions, taxonomy IDs, URLs, and output paths.
"""

from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
FILTERED_DIR = DATA_DIR / "filtered"

# ── Species ────────────────────────────────────────────────────────────────

SPECIES = {
    "at": {"name": "Arabidopsis thaliana", "taxid": 3702, "kegg": "ath", "goa": "ARABIDOPSIS", "string_taxid": 3702},
    "ce": {"name": "Caenorhabditis elegans", "taxid": 6239, "kegg": "cel", "goa": "WORM", "string_taxid": 6239},
    "dm": {"name": "Drosophila melanogaster", "taxid": 7227, "kegg": "dme", "goa": "FLY", "string_taxid": 7227},
    "dr": {"name": "Danio rerio", "taxid": 7955, "kegg": "dre", "goa": "ZEBRAFISH", "string_taxid": 7955},
    "hs": {"name": "Homo sapiens", "taxid": 9606, "kegg": "hsa", "goa": "HUMAN", "string_taxid": 9606},
    "mm": {"name": "Mus musculus", "taxid": 10090, "kegg": "mmu", "goa": "MOUSE", "string_taxid": 10090},
    "rn": {"name": "Rattus norvegicus", "taxid": 10116, "kegg": "rno", "goa": "RAT", "string_taxid": 10116},
    "sc": {"name": "Saccharomyces cerevisiae", "taxid": 4932, "kegg": "sce", "goa": "YEAST", "string_taxid": 4932},
    "sp": {"name": "Schizosaccharomyces pombe", "taxid": 4896, "kegg": "spo", "goa": None, "string_taxid": 284812},
    "xt": {"name": "Xenopus tropicalis", "taxid": 8364, "kegg": "xtr", "goa": None, "string_taxid": 8364},
}

ALL_TAXIDS = {sp["taxid"] for sp in SPECIES.values()}
TAXID_TO_CODE = {sp["taxid"]: code for code, sp in SPECIES.items()}

# ── Download URLs ──────────────────────────────────────────────────────────

# UniProt GOA
GOA_BASE_URL = "https://ftp.ebi.ac.uk/pub/databases/GO/goa"
GOA_PROTEOME_URL = f"{GOA_BASE_URL}/proteomes"

# Reactome
REACTOME_BASE_URL = "https://reactome.org/download/current"
REACTOME_FILES = {
    "uniprot2reactome": f"{REACTOME_BASE_URL}/UniProt2Reactome.txt",
    "uniprot2reactome_all": f"{REACTOME_BASE_URL}/UniProt2Reactome_All_Levels.txt",
}

# KEGG REST API
KEGG_REST_URL = "https://rest.kegg.jp"

# STRING
STRING_BASE_URL = "https://stringdb-downloads.org/download"
STRING_VERSION = "12.0"

# OMA
OMA_BASE_URL = "https://omabrowser.org/All"

# eggNOG
EGGNOG_BASE_URL = "http://eggnog6.embl.de/download/eggnog_6.0"

# InParanoid
INPARANOID_BASE_URL = "https://inparanoidb.sbc.su.se/download"

# OrthoMCL
ORTHOMCL_BASE_URL = "https://orthomcl.org/common/downloads/release-7"

# OrthoDB
ORTHODB_BASE_URL = "https://data.orthodb.org/v11/download"


# ── Helpers ────────────────────────────────────────────────────────────────

def species_pairs():
    """Generate all unique pairs of species codes (for InParanoid)."""
    codes = sorted(SPECIES.keys())
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            yield a, b
