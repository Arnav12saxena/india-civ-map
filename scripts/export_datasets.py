"""Export analysis-ready CSV tables and a GitHub-renderable GeoJSON from output/india_civ_map.json."""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "output" / "india_civ_map.json"
OUT_DIR = ROOT / "output" / "exports"


def write_csv(path: Path, fieldnames: list, rows: list) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    tiles = data["tiles"]
    india_tiles = [t for t in tiles if t["territory"] == "india"]

    # 1. States CSV
    state_hexes = Counter(t["state"] for t in india_tiles if t.get("state"))
    state_cities = Counter(t["state"] for t in india_tiles if t.get("city"))
    state_rows = []
    for st, stats in sorted(data.get("state_stats", {}).items()):
        if st == "India":
            continue
        state_rows.append({
            "state": st,
            "literacy_pct_2011": stats.get("literacy"),
            "density_per_sqkm_2011": stats.get("density"),
            "nsdp_per_capita_inr": stats.get("nsdp_inr"),
            "annual_rainfall_mm": stats.get("rainfall_mm"),
            "land_hexes": state_hexes.get(st, 0),
            "mapped_cities": state_cities.get(st, 0),
            "economic_profile": stats.get("gdp_tier", ""),
        })
    write_csv(
        OUT_DIR / "india_states.csv",
        ["state", "literacy_pct_2011", "density_per_sqkm_2011", "nsdp_per_capita_inr", "annual_rainfall_mm", "land_hexes", "mapped_cities", "economic_profile"],
        state_rows,
    )

    # 2. Cities CSV
    city_rows = [
        {
            "name": c["name"],
            "state": c["state"],
            "lat": c["lat"],
            "lon": c["lon"],
            "col": c["col"],
            "row": c["row"],
            "population_2011": c["population_2011"],
            "civ_population": c["civ_population"],
            "is_capital": c["is_capital"],
            "role": c.get("pill", ""),
            "metro_gdp_usd_b": c.get("gdp_usd_b") or "",
            "tech_share_pct": c.get("tech_share_pct") or "",
            "districts": "; ".join(c.get("districts_planned", [])),
            "era": c["era"],
            "specialty": c["specialty"],
        }
        for c in data["cities"]
    ]
    write_csv(
        OUT_DIR / "india_cities.csv",
        ["name", "state", "lat", "lon", "col", "row", "population_2011", "civ_population", "is_capital", "role", "metro_gdp_usd_b", "tech_share_pct", "districts", "era", "specialty"],
        city_rows,
    )

    # 3. Resources CSV
    res_rows = [
        {
            "name": r["name"],
            "category": r["category"],
            "place": r["place"],
            "lat": r["lat"],
            "lon": r["lon"],
            "col": r["col"],
            "row": r["row"],
            "note": r["note"],
        }
        for r in data["resources"]
    ]
    write_csv(
        OUT_DIR / "india_resources.csv",
        ["name", "category", "place", "lat", "lon", "col", "row", "note"],
        res_rows,
    )

    # 4. Infrastructure CSV (Ports, Airports, Power Stations)
    infra_rows = [
        {
            "name": inf["name"],
            "kind": inf["kind"],
            "state": inf.get("state", ""),
            "iata": inf.get("iata", ""),
            "capacity_mw": inf.get("capacity_mw", ""),
            "lat": inf["lat"],
            "lon": inf["lon"],
            "col": inf["col"],
            "row": inf["row"],
            "note": inf["note"],
        }
        for inf in data.get("infrastructure", [])
    ]
    write_csv(
        OUT_DIR / "india_infrastructure.csv",
        ["name", "kind", "state", "iata", "capacity_mw", "lat", "lon", "col", "row", "note"],
        infra_rows,
    )

    # 5. All India Land Hexes CSV
    hex_rows = [
        {
            "col": t["col"],
            "row": t["row"],
            "lat": t["lat"],
            "lon": t["lon"],
            "state": t.get("state", ""),
            "district": t.get("district", ""),
            "region": t.get("region", ""),
            "terrain": t["terrain"],
            "elevation": t["elevation"],
            "feature": t.get("feature") or "",
            "rivers": "; ".join(t.get("river_names", [])),
            "city": t["city"]["name"] if t.get("city") else "",
            "district_civ": t.get("district_civ") or "",
            "resource": t["resource"]["name"] if t.get("resource") else "",
            "owner_city": t.get("owner_city") or "",
            "food": t["yields"].get("food", 0),
            "production": t["yields"].get("production", 0),
            "gold": t["yields"].get("gold", 0),
            "science": t["yields"].get("science", 0),
            "culture": t["yields"].get("culture", 0),
            "faith": t["yields"].get("faith", 0),
        }
        for t in india_tiles
    ]
    write_csv(
        OUT_DIR / "india_hexes.csv",
        ["col", "row", "lat", "lon", "state", "district", "region", "terrain", "elevation", "feature", "rivers", "city", "district_civ", "resource", "owner_city", "food", "production", "gold", "science", "culture", "faith"],
        hex_rows,
    )

    # 6. GitHub-renderable GeoJSON of key strategic points
    features = []
    for c in data["cities"]:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [c["lon"], c["lat"]]},
            "properties": {
                "type": "city",
                "name": c["name"],
                "state": c["state"],
                "population_2011": c["population_2011"],
                "role": c.get("pill", ""),
                "marker-color": "#fbbf24" if c["is_capital"] else "#38bdf8",
            },
        })
    for nw in data["natural_wonders"]:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [nw["lon"], nw["lat"]]},
            "properties": {"type": "natural_wonder", "name": nw["name"], "marker-color": "#f59e0b"},
        })
    for cw in data.get("cultural_wonders", []):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [cw["lon"], cw["lat"]]},
            "properties": {"type": "cultural_wonder", "name": cw["name"], "state": cw["state"], "marker-color": "#a855f7"},
        })
    for inf in data.get("infrastructure", []):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [inf["lon"], inf["lat"]]},
            "properties": {"type": inf["kind"], "name": inf["name"], "marker-color": "#10b981"},
        })
    geojson = {"type": "FeatureCollection", "features": features}
    (OUT_DIR / "india_civ_points.geojson").write_text(json.dumps(geojson, indent=2), encoding="utf-8")

    print(
        f"Exported CSVs & GeoJSON to {OUT_DIR}: "
        f"{len(state_rows)} states, {len(city_rows)} cities, {len(res_rows)} resources, "
        f"{len(infra_rows)} infra, {len(hex_rows)} hexes, {len(features)} GeoJSON points"
    )


if __name__ == "__main__":
    main()
