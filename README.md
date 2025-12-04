# Ortholog Finder Tool v3.0

[![License: GPL v2](https://img.shields.io/badge/License-GPL_v2-blue.svg)](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html)
[![Version](https://img.shields.io/badge/version-3.0-green.svg)]()
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg?logo=python&logoColor=white)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?logo=fastapi&logoColor=white)]()
[![React](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=white)]()
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6.svg?logo=typescript&logoColor=white)]()
[![SQLite](https://img.shields.io/badge/SQLite-608MB-003B57.svg?logo=sqlite&logoColor=white)]()

A bioinformatics web tool for finding evolutionarily conserved functional orthologs across model organisms. Modernized version of [orthologfindertool.com](http://www.orthologfindertool.com) and [go.orthologfindertool.com](http://go.orthologfindertool.com).

## Table of Contents

- [Overview](#overview)
- [Analysis Modes](#analysis-modes)
- [Model Organisms](#model-organisms)
- [Data Sources](#data-sources)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Development](#development)
- [Deployment](#deployment)
- [Database Statistics](#database-statistics)
- [Thesis](#thesis)
- [Related Repositories](#related-repositories)
- [Author](#author)
- [License](#license)

## Overview

The Ortholog Finder Tool integrates data from multiple orthology, protein interaction, and functional annotation databases to identify conserved proteins across eukaryotic model organisms. Version 3.0 provides two complementary analysis approaches:

- **MODE A** — Multi-database ortholog search with pathway enrichment and PPI networks
- **MODE B** — GO Slim annotation extension with time series comparison and novel predictions

## Analysis Modes

### MODE A: Multi-Database Ortholog Search

Successor to [orthologfindertool.com](http://www.orthologfindertool.com) (v1, 2015–2025).

Finds orthologs across species using 5 orthology databases, enriched with KEGG/Reactome pathways and STRING protein-protein interaction networks. Supports 5 stringency levels from basic ortholog matching to conserved pathway filtering.

| Feature | v1 (2015) | v3 (2026) |
|---------|:---------:|:---------:|
| Species | 5 | **10** |
| Ortholog databases | 6 | **5 (refreshed)** |
| Ortholog pairs | 71K | **974K** |
| Pathway annotations | KEGG 2014 | **KEGG + Reactome 2026** |
| PPI networks | STRING v9.1 | **STRING v12** |
| GO annotations | — | **1.5M** |

### MODE B: GO Extension Tool

Successor to [go.orthologfindertool.com](http://go.orthologfindertool.com) (v1-go, 2015) and v2 (2016–2024).

Identifies candidate GO annotation extensions using eggNOG KOG ortholog groups and the H/M (Hit/Member) ratio. A high H/M ratio across most species with one missing annotation suggests a candidate for annotation extension — the core finding of the PhD thesis.

| Feature | v2 (2024) | v3 (2026) |
|---------|:---------:|:---------:|
| GO Slim terms | 85 | **85** |
| Data snapshots | 2022, 2024 | **2022, 2024, 2026** |
| Time series comparison | Manual toggle | **Side-by-side** |
| Interactive Venn | SVG + jQuery | **React SVG** |
| Novel prediction criteria | avg H/M > 0.79, total > 0.49 | **Same (validated)** |

## Model Organisms

| Code | Species | Common Name | Taxon ID | Availability |
|------|---------|-------------|----------|:------------:|
| AT | *Arabidopsis thaliana* | Thale cress | 3702 | v1 + v3 |
| CE | *Caenorhabditis elegans* | Nematode | 6239 | v1-go + v3 |
| DM | *Drosophila melanogaster* | Fruit fly | 7227 | v1 + v3 |
| DR | *Danio rerio* | Zebrafish | 7955 | v1-go + v3 |
| HS | *Homo sapiens* | Human | 9606 | v1 + v3 |
| SC | *Saccharomyces cerevisiae* | Budding yeast | 559292 | v1 + v3 |
| SP | *Schizosaccharomyces pombe* | Fission yeast | 4896 | v1 + v3 |
| MM | *Mus musculus* | Mouse | 10090 | **v3 only** |
| RN | *Rattus norvegicus* | Rat | 10116 | **v3 only** |
| XT | *Xenopus tropicalis* | Western clawed frog | 8364 | **v3 only** |

## Data Sources

### Ortholog Databases

| Database | Version | Pairs/Groups | Coverage |
|----------|---------|:------------:|:--------:|
| [OrthoMCL](https://orthomcl.org/) | v7 | 176K pairs | 10 species |
| [OrthoDB](https://www.orthodb.org/) | v11 | 409K pairs | 10 species |
| [OMA](https://omabrowser.org/) | Jul 2024 | 12K pairs | 10 species |
| [InParanoid](https://inparanoid.sbc.su.se/) | v9 | 167K pairs | 10 species (45 pairwise) |
| Legacy (v1 merged) | 2015 | 57K pairs | 5 species |

### Functional Annotation

| Database | Version | Records |
|----------|---------|:-------:|
| [UniProt GOA](https://www.ebi.ac.uk/GOA/) | 2026-03 (GAF 2.2) | 1.5M annotations |
| [KEGG](https://www.kegg.jp/) | 2026-03 (REST API) | Pathways for 10 species |
| [Reactome](https://reactome.org/) | 2026-03 | 93K pathway memberships |
| [STRING](https://string-db.org/) | v12.0 | 2.1M interactions |
| [QuickGO](https://www.ebi.ac.uk/QuickGO/) | GO Slim 2022/2024 | 72K pre-computed results |

## Tech Stack

### Backend

| Package | Version | Purpose |
|---------|---------|---------|
| ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) | 3.12+ | Runtime |
| ![FastAPI](https://img.shields.io/badge/-FastAPI-009688?logo=fastapi&logoColor=white) | ~0.115 | Web framework |
| ![SQLAlchemy](https://img.shields.io/badge/-SQLAlchemy-D71F00?logoColor=white) | ~2.0 | Async ORM |
| SQLite / PostgreSQL | | Database |

### Frontend

| Package | Version | Purpose |
|---------|---------|---------|
| ![React](https://img.shields.io/badge/-React-61DAFB?logo=react&logoColor=black) | 19 | UI framework |
| ![TypeScript](https://img.shields.io/badge/-TypeScript-3178C6?logo=typescript&logoColor=white) | ~5.9 | Type safety |
| ![Vite](https://img.shields.io/badge/-Vite-646CFF?logo=vite&logoColor=white) | ~6 | Build tool |
| ![TailwindCSS](https://img.shields.io/badge/-Tailwind-06B6D4?logo=tailwindcss&logoColor=white) | ~4 | Styling |

## Project Structure

```
orthologfindertool-v3/
├── backend/
│   ├── app/
│   │   ├── api/v1/              # FastAPI route handlers (12 routers)
│   │   ├── integrations/        # External API clients (OMA, QuickGO, STRING, etc.)
│   │   ├── legacy/              # Legacy data importer
│   │   ├── models/              # SQLAlchemy ORM models (13 tables)
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # Business logic (analysis, prediction, venn, etc.)
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Settings via pydantic-settings
│   │   └── database.py          # Async SQLAlchemy engine
│   ├── scripts/                 # Data download, import, and validation scripts
│   ├── tests/                   # pytest test suite
│   └── data/
│       └── ortholog.db          # SQLite database (608 MB, not in git)
├── frontend/
│   ├── src/
│   │   ├── api/                 # Axios API client
│   │   ├── components/          # React components (query, results, layout, ui)
│   │   ├── pages/               # Page components (Landing, Query, GO, Snapshots, etc.)
│   │   ├── stores/              # Zustand state management
│   │   └── types/               # TypeScript type definitions
│   └── package.json
├── deploy/                      # Production deployment config (Passenger, htaccess)
├── docker-compose.yml           # Development Docker setup
└── nginx/                       # Reverse proxy configuration
```

## Installation

### Requirements

- Python 3.12+
- Node.js 20+
- SQLite (development) or PostgreSQL 16 (production)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"

# Import data (requires ortholog.db or raw data files)
python cli.py seed      # Seed organisms + presets
python cli.py import    # Full legacy import
python scripts/import_inparanoid_v9.py   # Add InParanoid v9
python scripts/import_legacy_pairs.py    # Add legacy ortholog pairs
python scripts/import_go_slim_results.py # Import GO Slim pre-computed data
```

### Frontend Setup

```bash
cd frontend
npm install
```

## Development

```bash
# Terminal 1: Backend
cd backend && python -m uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev
```

Open http://localhost:5173 in your browser.

## Deployment

See [deploy/README.md](deploy/README.md) for production deployment instructions (Phusion Passenger on shared hosting).

## Database Statistics

| Table | Records | Description |
|-------|--------:|-------------|
| organisms | 10 | Model species |
| proteins | 161,178 | UniProt entries |
| ortholog_pairs | 974,300 | Cross-species pairs (5 sources) |
| ortholog_groups | 253,914 | Ortholog group definitions |
| go_annotations | 1,532,347 | GO term annotations |
| pathway_memberships | 270,128 | KEGG + Reactome |
| interactions | 2,131,634 | STRING v12 PPI |
| go_slim_results | 72,737 | Pre-computed GO Slim (85 terms × 2 dates) |
| screen_hits | 6,898 | Cell-size screen data |

## Thesis

This tool was developed by **Zoltán Dul** as part of his PhD research at King's College London (2013–2018):

**"A system level approach to identify novel cell size regulators"**

The thesis describes a systems biology strategy combining ortholog analysis, Gene Ontology annotation, protein-protein interaction networks, and high-throughput cell size screening data to identify novel regulators of cell size across eukaryotes.

Thesis: https://kclpure.kcl.ac.uk/portal/en/studentTheses/a-system-level-approach-to-identify-novel-cell-size-regulators/

## Related Repositories

| Repository | Description |
|------------|-------------|
| [Ortholog-Finder-Tool](https://github.com/ZoliQua/Ortholog-Finder-Tool) | v1: PHP/MySQL multi-database ortholog tool (2015) |
| [GO-Extension-Tool](https://github.com/ZoliQua/GO-Extension-Tool) | v1-go: PHP GO annotation extension tool (2015) |
| [orthologs-python](https://github.com/ZoliQua/orthologs-python) | Python analysis pipeline (eggNOG, STRING, QuickGO) |

## Author

**Zoltán Dul, PhD**
- Email: [zoltan.dul@gmail.com](mailto:zoltan.dul@gmail.com)
- GitHub: [ZoliQua](https://github.com/ZoliQua)

## License

This program is free software; you can redistribute it and/or modify it under the terms of the [GNU General Public License v2](LICENSE.md) as published by the Free Software Foundation; either version 2 of the License, or (at your option) any later version.
