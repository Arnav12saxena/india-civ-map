"""Export a compact lossless RLE-packed JSON of the 84x104 India Civ map."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "output" / "india_civ_map.json"
DST = ROOT / "output" / "india_civ_compact.json"

TERRITORY_CODES = ["india", "sea", "neighbor_land", "neighbor_sri_lanka"]
TERRAIN_CODES = ["grassland", "plains", "desert", "tundra", "snow", "coast", "ocean"]
ELEV_CODES = ["flat", "hills", "mountain"]
FEAT_CODES = [None, "woods", "rainforest", "marsh", "floodplains"]


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    regions, region_idx = [], {}
    states, state_idx = [], {}
    districts, dist_idx = [], {}
    owners, owner_idx = [], {}

    for t in data["tiles"]:
        for val, arr, idx_map in (
            (t.get("region"), regions, region_idx),
            (t.get("state"), states, state_idx),
            (t.get("district"), districts, dist_idx),
            (t.get("owner_city"), owners, owner_idx),
        ):
            if val not in idx_map:
                idx_map[val] = len(arr)
                arr.append(val)

    river_names = [r["name"] for r in data["rivers"]]
    rname_idx = {name: i for i, name in enumerate(river_names)}

    tiles_sorted = sorted(data["tiles"], key=lambda t: (t["row"], t["col"]))
    tokens = []
    river_tile_names = {}
    yield_overrides = {}

    for idx, t in enumerate(tiles_sorted):
        rmask = 0
        for e in t["rivers"]:
            rmask |= 1 << e
        tok = (
            f"{TERRITORY_CODES.index(t['territory'])}"
            f"{TERRAIN_CODES.index(t['terrain'])}"
            f"{ELEV_CODES.index(t['elevation'])}"
            f"{FEAT_CODES.index(t['feature'])}"
            f"{rmask:02x}"
            f"{region_idx[t.get('region')]:02x}"
            f"{state_idx[t.get('state')]:02x}"
            f"{dist_idx[t.get('district')]:03x}"
            f"{owner_idx[t.get('owner_city')]:02x}"
        )
        tokens.append(tok)
        if t["river_names"]:
            river_tile_names[str(idx)] = [rname_idx[rn] for rn in t["river_names"] if rn in rname_idx]
        y = t["yields"]
        if (t["territory"] == "india" or t.get("resource") or t.get("natural_wonder")) and any(y.values()):
            # Only store if yields aren't trivially 0,0,0,0,0,0
            yield_overrides[str(idx)] = [y["food"], y["production"], y["gold"], y["science"], y["culture"], y["faith"]]

    # RLE pack tokens cleanly as compact string: "<count>*<tok>" when count > 1, else "<tok>"
    rle_parts = []
    cur_tok = None
    cur_cnt = 0
    for tok in tokens:
        if tok == cur_tok:
            cur_cnt += 1
        else:
            if cur_tok is not None:
                rle_parts.append(f"{cur_cnt}*{cur_tok}" if cur_cnt > 1 else cur_tok)
            cur_tok = tok
            cur_cnt = 1
    if cur_tok is not None:
        rle_parts.append(f"{cur_cnt}*{cur_tok}" if cur_cnt > 1 else cur_tok)

    compact = {
        "metadata": {
            "title": data["metadata"]["title"],
            "bounds": data["metadata"]["bounds"],
            "sources": data["metadata"]["sources"],
            "grid": data["metadata"]["grid"],
            "summary": data["metadata"]["summary"],
        },
        "lookups": {
            "territory": TERRITORY_CODES,
            "terrain": TERRAIN_CODES,
            "elevation": ELEV_CODES,
            "feature": FEAT_CODES,
            "regions": regions,
            "states": states,
            "districts": districts,
            "owners": owners,
            "river_names": river_names,
        },
        "vector_outlines": data["vector_outlines"],
        "rivers": [
            {"name": r["name"], "length_km": r["length_km"], "basin_note": r["basin_note"]}
            for r in data["rivers"]
        ],
        "state_stats": data.get("state_stats", {}),
        "cities": [
            {
                "name": c["name"],
                "state": c["state"],
                "lat": c["lat"],
                "lon": c["lon"],
                "population_2011": c["population_2011"],
                "civ_population": c["civ_population"],
                "is_capital": c["is_capital"],
                "era": c["era"],
                "specialty": c["specialty"],
                "col": c["col"],
                "row": c["row"],
                "pill": c.get("pill"),
                "gdp_usd_b": c.get("gdp_usd_b"),
                "tech_share_pct": c.get("tech_share_pct"),
                "workforce_label": c.get("workforce_label"),
                "districts_planned": c.get("districts_planned", []),
                "state_literacy": c.get("state_literacy"),
                "state_nsdp_inr": c.get("state_nsdp_inr"),
                "state_density": c.get("state_density"),
            }
            for c in data["cities"]
        ],
        "districts_civ": data.get("districts_civ", []),
        "resources": data["resources"],
        "natural_wonders": [
            {
                **next(t["natural_wonder"] for t in data["tiles"] if t["col"] == nw["col"] and t["row"] == nw["row"]),
                "col": nw["col"],
                "row": nw["row"],
            }
            for nw in data["natural_wonders"]
        ],
        "cultural_wonders": data.get("cultural_wonders", []),
        "infrastructure": data.get("infrastructure", []),
        "trade_corridors": data.get("trade_corridors", []),
        "tile_rle": ";".join(rle_parts),
        "river_tile_names": river_tile_names,
    }

    text = json.dumps(compact, separators=(",", ":"))
    DST.write_text(text, encoding="utf-8")
    print(f"Wrote {DST} ({len(text):,} bytes, RLE runs: {len(rle_parts)})")


if __name__ == "__main__":
    main()
