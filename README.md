# India Civilization-Style Real-Data Map (Survey of India High-Res Edition)

A high-resolution (**84×104 pointy-top odd-r hex grid, 8,736 total hexes / 2,692 India land hexes**) Civilization-style map of India built directly from **Survey of India** (`india-soi.geojson`) and **726-district / 36-state & UT** (`india-states.geojson`) GeoJSON boundaries.

## Project Structure

- `data/raw/` — Survey of India country outline (`india-soi.geojson`), composite outline (`india-composite.geojson`), and district/state boundaries (`india-states.geojson`).
- `data/india_real_data.json` — Real-world dataset of 50 Indian cities & capitals (2011 Census), 55 GSI/IBM/Ministry of Agriculture resource deposits (`24` Strategic, `16` Luxury, `15` Bonus), 8 Natural Wonders, and 11 major river systems.
- `scripts/build_civ_map.py` — Rasterizes Survey of India & district polygons onto the `84×104` hex grid, extracts simplified Survey of India vector outlines, assigns district-aware physiographic biomes/elevations/features, traces rivers along shared hex edges via A*, places cities/resources/wonders, and computes Civ yields.
- `scripts/export_compact.py` — Exports RLE-packed `output/india_civ_compact.json` for fast standalone browser rendering.
- `output/india_civ_map.json` — Complete 8,736-hex JSON dataset.
- `index.html` — Self-contained interactive HTML5 Canvas explorer with 4 Map Lenses (`Terrain & Empire`, `States & UTs`, `Yields Heatmap`, `Strategic & Resources`), Survey of India vector border overlay, search across all cities/resources/wonders/districts, tile inspector, and JSON/CSV export.
