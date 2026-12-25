"""CLI utility to query Indian cities, states, hex coordinates, infrastructure, and wonders."""

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_PATH = ROOT / "output" / "india_civ_map.json"


def load_map() -> dict:
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


def query_city(data: dict, name: str) -> None:
    q = name.strip().lower()
    matches = [c for c in data["cities"] if q in c["name"].lower()]
    if not matches:
        print(f"No city matching '{name}'.")
        return
    c = matches[0]
    owned = [t for t in data["tiles"] if t.get("owner_city") == c["name"]]
    yields = {k: sum(t["yields"].get(k, 0) for t in owned) for k in ("food", "production", "gold", "science", "culture", "faith")}
    dists = [d for d in data.get("districts_civ", []) if d["city"] == c["name"]]
    res_list = [t["resource"]["name"] for t in owned if t.get("resource")]
    print(f"=== {c['name']} ({c['state']}) ===")
    print(f"Role: {c.get('pill')} | Era: {c['era']} | Hex: ({c['col']}, {c['row']}) | Lat/Lon: {c['lat']}, {c['lon']}")
    print(f"Population (2011): {c['population_2011']:,} | Civ Size: {c['civ_population']}")
    if c.get("gdp_usd_b"):
        print(f"Metro GDP: ${c['gdp_usd_b']}B | {c.get('workforce_label')}: {c.get('tech_share_pct')}%")
    print(f"State Benchmarks: Literacy {c.get('state_literacy')}% | NSDP/Cap ₹{c.get('state_nsdp_inr', 0):,} | Density {c.get('state_density')}/km²")
    print(f"Districts ({len(dists)}): {', '.join(d['type'] for d in dists) or 'None'}")
    print(f"Territory ({len(owned)} hexes) Yields: {yields}")
    print(f"Worked Resources: {', '.join(res_list) or 'None'}")


def query_state(data: dict, name: str) -> None:
    q = name.strip().lower()
    st_names = [s for s in data.get("state_stats", {}) if s != "India" and q in s.lower()]
    if not st_names:
        print(f"No state matching '{name}'.")
        return
    st = st_names[0]
    stats = data["state_stats"][st]
    st_tiles = [t for t in data["tiles"] if t.get("state") == st]
    biomes = Counter(f"{t['terrain']}/{t['elevation']}" for t in st_tiles)
    cities = [t["city"]["name"] for t in st_tiles if t.get("city")]
    resources = [f"{t['resource']['name']} ({t['resource']['place']})" for t in st_tiles if t.get("resource")]
    print(f"=== {st} ===")
    print(f"NSDP/Cap: ₹{stats['nsdp_inr']:,} | Literacy: {stats['literacy']}% | Density: {stats['density']}/km² | Rainfall: {stats['rainfall_mm']} mm")
    print(f"Land Hexes: {len(st_tiles)} | Cities: {', '.join(cities) or 'None'}")
    print(f"Top Biomes: {dict(biomes.most_common(5))}")
    print(f"Resources: {', '.join(resources) or 'None'}")


def list_top_states(data: dict, metric: str) -> None:
    key_map = {"nsdp": "nsdp_inr", "literacy": "literacy", "density": "density", "rainfall": "rainfall_mm"}
    k = key_map[metric]
    rows = [(st, st_info) for st, st_info in data["state_stats"].items() if st != "India"]
    rows.sort(key=lambda item: item[1][k], reverse=True)
    print(f"=== Top 12 States/UTs by {metric} ===")
    for i, (st, info) in enumerate(rows[:12], 1):
        print(f"{i:2d}. {st:<30s} {info[k]:,}")


def main() -> None:
    p = argparse.ArgumentParser(description="Query the India Civilization Real-Data Hex Map")
    p.add_argument("--city", help="Inspect a city by name (e.g. Bengaluru, Mumbai)")
    p.add_argument("--state", help="Inspect a state/UT by name (e.g. Kerala, Rajasthan)")
    p.add_argument("--top-states", choices=["nsdp", "literacy", "density", "rainfall"], help="Rank states by indicator")
    p.add_argument("--wonders", action="store_true", help="List all 13 Natural & Cultural Wonders")
    args = p.parse_args()
    data = load_map()

    if args.city:
        query_city(data, args.city)
    elif args.state:
        query_state(data, args.state)
    elif args.top_states:
        list_top_states(data, args.top_states)
    elif args.wonders:
        for w in data["natural_wonders"]:
            print(f"[Natural]  {w['name']} ({w['col']},{w['row']}) - yields {w}")
        for w in data.get("cultural_wonders", []):
            print(f"[Cultural] {w['name']} ({w['state']}, {w['col']},{w['row']}) - {w['description']}")
    else:
        s = data["metadata"]["summary"]
        print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
