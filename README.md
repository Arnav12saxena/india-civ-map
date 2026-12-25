# India Civilization Real-Data Atlas

[![Verify Data & Integrity](https://github.com/Arnav12saxena/india-civ-map/actions/workflows/verify.yml/badge.svg)](https://github.com/Arnav12saxena/india-civ-map/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-amber.svg)](LICENSE)

An interactive **Civilization-style `84 × 104` hex atlas of India** built from complete, uncut **Survey of India** national borders & **India Districts** GeoJSON geometry and populated with real Indian demographic, economic, meteorological, infrastructure, energy, and mineral datasets.

> Inspired by Andrej Karpathy's interactive Civilization atlas (`usaciv`) aesthetic: dark-navy & metallic-gold strategic styling, 9 real-data choropleth lenses, floating gold legend cards, adjacent Civ districts, animated freight/trade corridors, City View workforce comparisons, and a map-linked Data Explorer.

**Live Interactive App:** [`https://arnav12saxena.github.io/india-civ-map/`](https://arnav12saxena.github.io/india-civ-map/) *(or open `index.html` directly in any browser — 100% self-contained, zero backend required)*

---

## Screenshots

| Terrain & Biomes · Full India + Bengaluru City View | Economy · Per Capita NSDP (₹) + Mumbai View |
| :---: | :---: |
| ![Terrain & Biomes Full India and Bengaluru City View](assets/screenshots/01-terrain-bengaluru.png) | ![Economy Per Capita NSDP Choropleth and Mumbai View](assets/screenshots/02-wealth-nsdp-mumbai.png) |

| Freight Corridors & Adjacent Districts · New Delhi (`2.1×`) | Linked Data Explorer · Scatter Plot & State Table |
| :---: | :---: |
| ![Freight Corridors Infrastructure and New Delhi Districts](assets/screenshots/03-corridors-new-delhi.png) | ![States Development Scatter Plot and Sortable Table](assets/screenshots/04-data-explorer.png) |

---

## Ready-to-Use Datasets & Tools

Whether you want to explore India visually, load clean CSV/GeoJSON files into Pandas/QGIS, or query territories from the terminal:

### 1. Pre-Built CSV & GeoJSON Exports (`output/exports/`)
- [`output/exports/india_states.csv`](output/exports/india_states.csv) — 33 States & UTs mapped with Census 2011 Literacy %, Population Density (`/km²`), RBI/MOSPI Per Capita NSDP (`₹`), IMD Annual Rainfall (`mm`), and hex counts.
- [`output/exports/india_cities.csv`](output/exports/india_cities.csv) — 50 Indian cities with Census 2011 populations, coordinates, Metro GDP estimates (`$B`), NASSCOM GCC tech share (`%`), roles, and adjacent Civ districts.
- [`output/exports/india_resources.csv`](output/exports/india_resources.csv) — 55 GSI/Agriculture Strategic (`24`), Luxury (`16`), and Bonus (`15`) resource locations.
- [`output/exports/india_infrastructure.csv`](output/exports/india_infrastructure.csv) — 41 major hubs: 12 Major Ports, Top 16 AAI Airports, 7 NPCIL Nuclear stations, Mega Solar Parks, Thermal & Hydro dams.
- [`output/exports/india_hexes.csv`](output/exports/india_hexes.csv) — All 2,692 India land hexes with state, district, biome, elevation, feature, rivers, city ownership, and Civ yield breakdown.
- [`output/exports/india_civ_points.geojson`](output/exports/india_civ_points.geojson) — GitHub-previewable GeoJSON combining cities, natural & cultural wonders, ports, airports, and power complexes.

### 2. Terminal Query CLI (`scripts/query_map.py`)

```bash
# Inspect any city's Census stats, Metro GDP, districts & territory yields
python scripts/query_map.py --city Bengaluru

# Inspect state indicators, terrain biomes, cities & resources
python scripts/query_map.py --state "Tamil Nadu"

# Rank Indian states & UTs by Per Capita NSDP, Literacy %, Density, or Rainfall
python scripts/query_map.py --top-states nsdp
python scripts/query_map.py --top-states literacy

# List all 13 Natural & Cultural UNESCO Wonders
python scripts/query_map.py --wonders
```

### 3. Rebuild Pipeline & Integrity Tests

```bash
pip install -r requirements.txt

python scripts/enrich_data.py     # Merge RBI, Census, IMD, infra & corridor data
python scripts/build_civ_map.py   # Rasterize Survey of India & district GeoJSONs into 84x104 hexes
python scripts/export_compact.py  # Pack compact RLE dataset
python scripts/export_datasets.py # Export analysis-ready CSVs & GeoJSON
python scripts/sync_html.py       # Embed dataset into index.html & verify 0 mismatches

python -m unittest discover -s tests -v
```

---

## Real Data Sources Included

- **Boundaries (`8,736` hexes, `2,692` India land hexes):** Survey of India National Boundary (`6.76°N–37.08°N`, `68.10°E–97.42°E`) + **34 States/UTs** + **679 covered districts**, including Jammu & Kashmir, Ladakh, Arunachal Pradesh, Andaman & Nicobar Islands, and Lakshadweep.
- **Demographics & Economy:** Census of India 2011 (`City Pop`, `Literacy %`, `Density /km²`), RBI Handbook of Statistics / MOSPI (`2023–25` Current-Price Per Capita NSDP `₹`), NASSCOM/GCC workforce concentrations.
- **Climate, Energy & Infrastructure:** IMD Long-Period Average rainfall (`mm`), Ministry of Ports, Shipping & Waterways (12 Major Ports), AAI (Top 16 Airports), NPCIL/MNRE/NTPC (7 Nuclear + Solar/Thermal/Hydro), NHAI/DFCCIL (Golden Quadrilateral, WDFC, EDFC corridors), GSI/IBM minerals, and UNESCO World Heritage wonders.

## Repository Structure

```text
india-civ-map/
├── index.html                  # Standalone interactive Civilization Atlas web app
├── assets/screenshots/         # Captured UI screenshots across map lenses & Data Explorer
├── data/
│   ├── raw/                    # Survey of India & India Districts source GeoJSONs
│   └── india_real_data.json    # Structured real Indian datasets
├── output/
│   ├── india_civ_map.json      # Full 8,736-hex dataset with yields & state metrics
│   ├── india_civ_compact.json  # Compact RLE-packed map bundle
│   └── exports/                # Ready-to-use CSV tables & GitHub-renderable GeoJSON
├── scripts/                    # Data enrichment, hex builder, exporters, HTML sync & query CLI
└── tests/                      # Dataset & HTML round-trip integrity unit tests
```
