"""Seed data for organisms and research area presets."""

ORGANISMS = [
    {"code": "at", "code_upper": "AT", "name_short": "A.thaliana", "name_full": "Arabidopsis thaliana", "taxonomy_id": 3702, "is_original": True},
    {"code": "ce", "code_upper": "CE", "name_short": "C.elegans", "name_full": "Caenorhabditis elegans", "taxonomy_id": 6239, "is_original": True},
    {"code": "dm", "code_upper": "DM", "name_short": "D.melanogaster", "name_full": "Drosophila melanogaster", "taxonomy_id": 7227, "is_original": True},
    {"code": "dr", "code_upper": "DR", "name_short": "D.rerio", "name_full": "Danio rerio", "taxonomy_id": 7955, "is_original": True},
    {"code": "hs", "code_upper": "HS", "name_short": "H.sapiens", "name_full": "Homo sapiens", "taxonomy_id": 9606, "is_original": True},
    {"code": "sc", "code_upper": "SC", "name_short": "S.cerevisiae", "name_full": "Saccharomyces cerevisiae", "taxonomy_id": 559292, "is_original": True},
    {"code": "sp", "code_upper": "SP", "name_short": "S.pombe", "name_full": "Schizosaccharomyces pombe", "taxonomy_id": 4896, "is_original": True},
    # New organisms for v2.0
    {"code": "mm", "code_upper": "MM", "name_short": "M.musculus", "name_full": "Mus musculus", "taxonomy_id": 10090, "is_original": False},
    {"code": "rn", "code_upper": "RN", "name_short": "R.norvegicus", "name_full": "Rattus norvegicus", "taxonomy_id": 10116, "is_original": False},
    {"code": "xt", "code_upper": "XT", "name_short": "X.tropicalis", "name_full": "Xenopus tropicalis", "taxonomy_id": 8364, "is_original": False},
]

# Maps legacy species name format (from CSV files) to organism code
LEGACY_SPECIES_MAP = {
    "A.thaliana": "at",
    "C.elegans": "ce",
    "D.melanogaster": "dm",
    "D.rerio": "dr",
    "H.sapiens": "hs",
    "S.cerevisiae": "sc",
    "S.pombe": "sp",
}

PRESETS = [
    {
        "name": "Cell Size Regulation",
        "slug": "cell-size",
        "description": "Evolutionarily conserved regulators of cell size — the original focus of the Ortholog Finder Tool PhD project (Dul, 2018).",
        "go_terms": [
            "GO:0008361",  # regulation of cell size
            "GO:0007049",  # cell cycle (overlap)
            "GO:0051726",  # regulation of cell cycle
            "GO:0000902",  # cell morphogenesis
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "at", "ce", "dr"],
        "display_order": 1,
    },
    {
        "name": "Autophagy",
        "slug": "autophagy",
        "description": "Conserved autophagy machinery — strongly conserved from yeast to human. Nobel Prize 2016 (Yoshinori Ohsumi).",
        "go_terms": [
            "GO:0006914",  # autophagy
            "GO:0016236",  # macroautophagy
            "GO:0000422",  # autophagy of mitochondrion (mitophagy)
            "GO:0061912",  # selective autophagy
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "ce", "mm"],
        "display_order": 2,
    },
    {
        "name": "Cell Cycle",
        "slug": "cell-cycle",
        "description": "Cell cycle regulation — CDK/cyclin networks, checkpoints, and cell division control across species.",
        "go_terms": [
            "GO:0007049",  # cell cycle
            "GO:0051726",  # regulation of cell cycle
            "GO:0051301",  # cell division
            "GO:0007059",  # chromosome segregation
            "GO:0000910",  # cytokinesis
            "GO:0000082",  # G1/S transition
            "GO:0000086",  # G2/M transition
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "at", "ce", "dr"],
        "display_order": 3,
    },
    {
        "name": "mTOR/TORC Signaling",
        "slug": "mtor-signaling",
        "description": "Target of rapamycin signaling — central nutrient sensing and cell growth pathway, directly linked to cell size.",
        "go_terms": [
            "GO:0031929",  # TOR signaling
            "GO:0032008",  # positive regulation of TOR signaling
            "GO:0032007",  # negative regulation of TOR signaling
            "GO:0016242",  # negative regulation of macroautophagy
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "ce", "mm"],
        "display_order": 4,
    },
    {
        "name": "DNA Damage Response",
        "slug": "dna-damage",
        "description": "DNA damage sensing, repair, and checkpoint signaling — among the most conserved pathways across eukaryotes.",
        "go_terms": [
            "GO:0006974",  # cellular response to DNA damage stimulus
            "GO:0006281",  # DNA repair
            "GO:0000077",  # DNA damage checkpoint signaling
            "GO:0006284",  # base-excision repair
            "GO:0006289",  # nucleotide-excision repair
            "GO:0006302",  # double-strand break repair
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "at", "ce", "mm"],
        "display_order": 5,
    },
    {
        "name": "Proteostasis",
        "slug": "proteostasis",
        "description": "Protein quality control — chaperones, ubiquitin-proteasome system, and unfolded protein response.",
        "go_terms": [
            "GO:0006457",  # protein folding
            "GO:0030433",  # ubiquitin-dependent ERAD pathway
            "GO:0006986",  # response to unfolded protein
            "GO:0010498",  # proteasomal protein catabolic process
            "GO:0061077",  # chaperone-mediated protein folding
        ],
        "default_organisms": ["sc", "sp", "hs", "dm", "ce", "mm"],
        "display_order": 6,
    },
]

# Screen datasets from the original publications (for legacy import)
SCREEN_DATASETS = [
    {
        "name": "Jorgensen et al., 2002",
        "organism_code": "sc",
        "pubmed_id": "12089449",
        "description": "Systematic Identification of Pathways That Couple Cell Growth and Division in Yeast",
        "screen_type": "cell_size",
    },
    {
        "name": "Moretto et al., 2013",
        "organism_code": "sc",
        "pubmed_id": "24217298",
        "description": "A pharmaco-epistasis strategy reveals a new cell size controlling pathway in yeast",
        "screen_type": "cell_size",
    },
    {
        "name": "Hayles et al., 2013",
        "organism_code": "sp",
        "pubmed_id": "23697806",
        "description": "A genome-wide resource of cell cycle and cell shape genes of fission yeast",
        "screen_type": "cell_size",
    },
    {
        "name": "Graml et al., 2014",
        "organism_code": "sp",
        "pubmed_id": "25373780",
        "description": "A genomic Multiprocess survey of machineries that control and link cell shape, microtubule organization, and cell-cycle progression",
        "screen_type": "cell_size",
    },
    {
        "name": "Björklund et al., 2006",
        "organism_code": "dm",
        "pubmed_id": "16496002",
        "description": "Identification of pathways regulating cell size and cell-cycle progression by RNAi",
        "screen_type": "cell_size",
    },
    {
        "name": "Neumann et al., 2010",
        "organism_code": "hs",
        "pubmed_id": "20360735",
        "description": "Phenotypic profiling of the human genome by time-lapse microscopy reveals cell division genes",
        "screen_type": "cell_size",
    },
    {
        "name": "Ashburner et al., 2000 (GO cell size)",
        "organism_code": "at",
        "pubmed_id": "10802651",
        "description": "Gene Ontology cell size annotations for A. thaliana",
        "screen_type": "cell_size",
    },
]
