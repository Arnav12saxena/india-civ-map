# India Civilization Real-Data Map

An interactive **Civilization-style `84 × 104` hex atlas of India** built from complete, uncut **Survey of India** national borders & **India Districts** GeoJSON geometry and populated with real Indian demographic, economic, meteorological, infrastructure, energy, and mineral datasets.

> Inspired by Andrej Karpathy's interactive Civilization atlas (`usaciv`) aesthetic: dark navy & metallic gold strategic styling, multi-lens choropleths, floating gold-bordered legend cards, adjacent Civ districts, animated trade route arcs, City View workforce comparisons, and a linked Data Explorer.

## Real Datasets Included

- **Geometry (`8,736` hexes, `2,692` India land hexes):** Survey of India National Boundary (`6.76°N–37.08°N`, `68.10°E–97.42°E`) + **34 States/UTs** + **679 covered districts**, including Jammu & Kashmir, Ladakh, Arunachal Pradesh, Andaman & Nicobar Islands, and Lakshadweep.
- **Cities (`50`):** Census of India 2011 populations, state capitals, top metro GDP estimates, NASSCOM GCC/tech workforce shares, and **48 adjacent glowing Civ Districts** (`Campus`, `Spaceport`, `Harbor`, `Industrial Zone`, `Commercial Hub`, `Theater Square`, `Holy Site`, `Aerodrome`, `Government Plaza`, `Encampment`).
- **State Economic, Demographic & Monsoon Indicators (`34`):**
  - **Census 2011:** Literacy Rate (`%`) and Population Density (`/km²`)
  - **RBI Handbook / MOSPI (2023–25 Current Prices):** Per Capita NSDP (`₹`)
  - **IMD Normals:** Sub-divisional Annual Rainfall (`mm`)
- **Infrastructure & Power Grid (`41` stations):**
  - **12 Major Ports of India** (Ministry of Ports, Shipping & Waterways)
  - **Top 16 AAI Airports** (`DEL`, `BOM`, `BLR`, `HYD`, `MAA`, `CCU`, etc.)
  - **7 NPCIL Nuclear Power Complexes** (`Kudankulam`, `Kakrapar`, `Tarapur`, `Rawatbhata`, `Kaiga`, `Kalpakkam`, `Narora`) + **Bhadla & Pavagada Solar Parks**, **Vindhyachal & Mundra Thermal**, **Koyna & Tehri Hydro**
- **Trade & Freight Corridors (`8`):** Golden Quadrilateral spines, WDFC/EDFC arteries, Deccan Tech & Pharma Axis, Coastal Maritime routes, and Northeast Corridor.
- **Resources & Wonders:** **55 GSI/Agriculture resources** (`24` Strategic, `16` Luxury, `15` Bonus), **11 major River systems** traced along hex edges, **8 Natural Wonders**, and **5 UNESCO Cultural Wonders**.

## Map Lenses & Views

- **9 Map Lenses:** Terrain & Biomes, Economy (Per Capita NSDP `₹`), Literacy Rate (`%`), Population Density (`/km²`), Monsoon Rainfall (`mm`), Freight Corridors & Infrastructure, Power Grid & Minerals, States & UTs Mosaic, and Civ Total Yields.
- **City View Inspector:** Click any city for a 3-KPI strip, **Citizens · Workforce Silhouette Ratio**, built adjacent Districts, and territory yield sums.
- **Data Explorer:** Linked State Scatter Plot (`NSDP` vs `Literacy` / `Density` / `Rainfall`) + sortable State & City tables.
- **Empire & Advisors:** Browse all power stations, major ports, airports, trade corridors, and wonders with click-to-focus zoom.

## Project Structure

- `index.html` — Self-contained interactive HTML application (no backend required; open directly in any browser).
- `scripts/enrich_data.py` — Adds verified RBI/Census/IMD state metrics, ports, airports, power stations, trade corridors, and metro profiles into `data/india_real_data.json`.
- `scripts/build_civ_map.py` — Rasterizes Survey of India & District GeoJSONs, places cities/districts/infrastructure/wonders/resources, traces rivers, computes yields, and outputs `output/india_civ_map.json`.
- `scripts/export_compact.py` — Encodes the `8,736` hexes into a compact RLE dataset (`output/india_civ_compact.json`).
- `scripts/sync_html.py` — Embeds `output/india_civ_compact.json` into standalone HTML and verifies lossless JSON & RLE round-trip parity.

## Rebuild Locally

```bash
pip install numpy pillow
python scripts/enrich_data.py
python scripts/build_civ_map.py
python scripts/export_compact.py
python scripts/sync_html.py
```
