# Ortholog Finder Tool v2 — Adat Frissítési Terv

> Cél: A 2018-as legacy adatok lecserélése friss, lokális bulk adatbázisokra.
> 10 faj, 10 adatforrás, automatizált letöltés + import pipeline.

---

## Fajok (10 organizmus)

| Kód | Faj | TaxID | KEGG kód | GOA mappa |
|-----|-----|-------|----------|-----------|
| at | A. thaliana | 3702 | ath | ARABIDOPSIS |
| ce | C. elegans | 6239 | cel | WORM |
| dm | D. melanogaster | 7227 | dme | FLY |
| dr | D. rerio | 7955 | dre | ZEBRAFISH |
| hs | H. sapiens | 9606 | hsa | HUMAN |
| mm | M. musculus | 10090 | mmu | MOUSE |
| rn | R. norvegicus | 10116 | rno | RAT |
| sc | S. cerevisiae | 4932 | sce | YEAST |
| sp | S. pombe | 4896 | spo | (proteomes/) |
| xt | X. tropicalis | 8364 | xtr | (proteomes/) |

---

## Adatforrások és letöltések

### 1. eggNOG v6.0 — Ortológ csoportok + funkcionális annotáció
- **URL:** `http://eggnog6.embl.de/download/eggnog_6.0/`
- **Fájlok:**
  - `e6.og2seqs_and_species.tsv` — OG → szekvenciák + fajok
  - `e6.seq2ogs.tsv` — szekvencia → OG mapping
  - `e6.func_profiles.json` — GO, KEGG, PFAM annotációk
- **Méret:** ~15 GB (teljes), szűrés után ~500 MB
- **Szűrés:** Client-side, 10 TaxID alapján
- **Mit ad:** Ortológ csoportok + GO + KEGG annotáció egyben

### 2. InParanoid v9 — Pairwise ortológok
- **URL:** `https://inparanoidb.sbc.su.se/download/`
- **Fájlok:** 45 pairwise fájl (C(10,2) = 45 fajpár)
- **Formátum:** SQLtable TSV (Group-id, Bitscore, Species, Inparalog-score, Protein)
- **Méret:** ~500 MB összesen
- **Szűrés:** Natív — fajpáronként letölthető
- **Mit ad:** Pairwise ortológok + in-paralog score

### 3. OrthoMCL v7 — Ortológ klaszterek
- **URL:** `https://orthomcl.org/common/downloads/release-7/`
- **Fájlok:** `groups_OrthoMCL-7.txt.gz` (45 MB tömörítve)
- **Formátum:** Group ID + member protein IDs (species prefix-szel)
- **Méret:** ~45 MB tömörítve
- **Szűrés:** Client-side
- **Figyelem:** VEuPathDB fókusz — ellenőrizni, hogy mind a 10 fajunk benne van-e

### 4. OMA — Pairwise ortológok + OMA Groups
- **URL:** `https://omabrowser.org/All/`
- **Fájlok:**
  - `oma-pairs.txt.gz` — pairwise ortológok
  - `oma-groups.txt.gz` — OMA csoportok
  - `oma-uniprot.txt.gz` — UniProt cross-reference
- **Méret:** Pairs fájl nagyon nagy (~10-30 GB). Szűrés után ~1-2 GB.
- **Szűrés:** Client-side, 10 TaxID alapján
- **Mit ad:** Legpontosabb pairwise ortológia + HOG-ok

### 5. OrthoDB v11 — Hierarchikus ortológ csoportok
- **URL:** `https://data.orthodb.org/` vagy `https://www.orthodb.org/`
- **Fájlok:**
  - `odb11v0_OG2genes.tab.gz` — OG → gén mapping
  - `odb11v0_genes.tab.gz` — gén annotációk
  - `odb11v0_species.tab.gz` — faj lista
  - `odb11v0_OGs.tab.gz` — OG funkcionális annotációk
- **Méret:** ~20-50 GB teljes, szűrés után ~1 GB
- **Szűrés:** TaxID alapján
- **Mit ad:** Hierarchikus csoportok, legnagyobb lefedettség

### 6. UniProt GOA — GO annotációk
- **URL:** `https://ftp.ebi.ac.uk/pub/databases/GO/goa/`
- **Fájlok:** Per-species GAF fájlok:
  - `HUMAN/goa_human.gaf.gz`, `MOUSE/goa_mouse.gaf.gz`, stb.
  - S.pombe + X.tropicalis: `proteomes/` mappából
- **Formátum:** GAF (17 oszlop, TSV)
- **Méret:** ~100 MB összesen (10 faj)
- **Szűrés:** Natív — fajonként külön fájl
- **Mit ad:** Friss GO annotációk (havonta frissül)

### 7. Reactome — Pathway mapping
- **URL:** `https://reactome.org/download/current/`
- **Fájlok:**
  - `UniProt2Reactome.txt` (40 MB) — UniProt → pathway (lowest level)
  - `UniProt2Reactome_All_Levels.txt` (110 MB) — teljes hierarchia
- **Formátum:** TSV (acc, pathway_id, URL, name, evidence, species)
- **Méret:** ~150 MB
- **Szűrés:** Species oszlop alapján
- **Mit ad:** UniProt → Reactome pathway mapping

### 8. KEGG — Pathway adatok (REST API)
- **URL:** `https://rest.kegg.jp/`
- **API hívások per faj:**
  - `https://rest.kegg.jp/link/{org}/pathway` — gén → pathway linkek
  - `https://rest.kegg.jp/conv/uniprot/{org}` — KEGG → UniProt ID mapping
  - `https://rest.kegg.jp/list/pathway/{org}` — pathway lista
- **Formátum:** TSV
- **Méret:** ~10-20 MB összesen
- **Szűrés:** Natív — per organism code
- **Ingyenes:** Igen, akadémiai használatra (REST API)
- **Figyelem:** FTP bulk letöltés fizetős. REST API-t használjuk.

### 9. STRING v12 — Protein-protein interakciók
- **URL:** `https://string-db.org/cgi/download`
- **Fájlok per faj:** `{taxid}.protein.links.v12.0.txt.gz`
- **Formátum:** Space-delimited TXT
- **Méret:** ~300-500 MB összesen (10 faj)
- **Szűrés:** Natív — TaxID alapján per-species fájl
- **Mit ad:** PPI hálózat confidence score-ral

### 10. Screen hit listák (Legacy — megtartjuk)
- **Forrás:** Eredeti kísérleti adatok (Jorgensen et al., stb.)
- **Fájlok:** `{species}_interact_deg2_exp.csv` (5 faj: AT, DM, HS, SC, SP)
- **Nem frissítendő** — kísérleti adat, nem avul el

---

## Implementáció: 3 fázis

### Fázis A: Letöltő scriptek (`backend/scripts/`)

```
backend/scripts/
├── download_all.py          # Orchestrátor
├── download_eggnog.py       # eggNOG v6 (szűrt)
├── download_inparanoid.py   # InParanoid v9 (45 pár)
├── download_orthomcl.py     # OrthoMCL v7
├── download_oma.py          # OMA pairs + groups
├── download_orthodb.py      # OrthoDB v11
├── download_goa.py          # UniProt GOA (10 GAF)
├── download_reactome.py     # Reactome mappings
├── download_kegg.py         # KEGG REST API
├── download_string.py       # STRING v12 (10 faj)
└── config.py                # TaxID-k, URL-ek, output mappák
```

Minden script:
- Letölti a fájlokat → `backend/data/raw/{source}/`
- Szűri a 10 fajra → `backend/data/filtered/{source}/`
- Logolja a dátumot, verziót → `backend/data/manifest.json`

### Fázis B: Import pipeline (`backend/scripts/import_*.py`)

```
backend/scripts/
├── import_all.py             # Orchestrátor
├── import_orthologs.py       # eggNOG + InParanoid + OrthoMCL + OMA + OrthoDB → unified orthologs
├── import_go_annotations.py  # UniProt GOA → go_annotations tábla
├── import_pathways.py        # Reactome + KEGG → pathways tábla
├── import_ppi.py             # STRING → interactions tábla
└── import_proteins.py        # UniProt referencia proteinek
```

**Ortológ confidence scoring:**
```
1 DB-ben → confidence = "low"
2 DB-ben → confidence = "medium"
3+ DB-ben → confidence = "high"
```

### Fázis C: DB séma + pipeline frissítés

**Új/módosított táblák:**
- `ortholog_pairs` — új oszlop: `sources` (JSON list), `confidence` (low/medium/high)
- `go_annotations` — frissítve GOA adatokkal (nem csak legacy)
- `pathway_memberships` — frissítve Reactome + KEGG
- `data_versions` — új tábla: source, version, download_date, file_hash

**Pipeline változás:**
- `_resolve_seed_proteins()` → mindig lokális DB (nem kell QuickGO API)
- `build_ortholog_groups()` → lokális DB (nem kell OMA API)
- `enrich_groups_with_pathways()` → lokális DB (nem kell Reactome API)
- Élő API-k → opcionális kiegészítés / egyedi protein lookup

---

## Becsült méretek

| Lépés | Nyers letöltés | Szűrt (10 faj) | SQLite-ban |
|-------|---------------|----------------|------------|
| Ortológok (5 DB) | ~50 GB | ~3 GB | ~2 GB |
| GO annotációk | ~100 MB | ~100 MB | ~200 MB |
| Pathways | ~200 MB | ~50 MB | ~100 MB |
| PPI (STRING) | ~500 MB | ~500 MB | ~400 MB |
| **Összesen** | **~51 GB letöltés** | **~3.7 GB szűrt** | **~2.7 GB DB** |

---

## Ütemezés

| Lépés | Becsült idő | Függőség |
|-------|-------------|----------|
| Fázis A: Letöltő scriptek | 1-2 session | - |
| Fázis A: Letöltés futtatása | ~2-4 óra (háttérben) | Scriptek kész |
| Fázis B: Import scriptek | 1-2 session | - |
| Fázis B: Import futtatása | ~30-60 perc | Letöltés kész |
| Fázis C: DB séma + pipeline | 1 session | Import kész |
| Tesztelés | 1 session | Minden kész |

---

## Frissítési ciklus (jövőbeli)

```bash
# Negyedéves frissítés (cron vagy manuális):
python scripts/download_all.py    # ~2-4 óra
python scripts/import_all.py      # ~30-60 perc
# Kész — az elemzések automatikusan a friss adatokat használják
```
