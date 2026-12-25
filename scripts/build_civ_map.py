"""Build a high-resolution Civilization-style hex map of India from Survey of India & District GeoJSONs."""

import heapq
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "india_real_data.json"
SOI_GEOJSON = ROOT / "data" / "raw" / "india-soi.geojson"
STATES_GEOJSON = ROOT / "data" / "raw" / "india-states.geojson"
OUT_JSON_PATH = ROOT / "output" / "india_civ_map.json"

COLS = 84
ROWS = 104
HEX_R = 1.0
SQRT3 = math.sqrt(3.0)

RASTER_W = 2400
RASTER_H = 2600

# Continuous continental coast envelope to distinguish sea from neighboring Asian landmass outside India/Sri Lanka.
CONTINENTAL_COAST_BOUNDARY = [
    (25.30, 66.80),
    (24.80, 67.50),
    (23.70, 68.10),
    (22.95, 69.25),
    (22.40, 69.00),
    (21.65, 69.55),
    (20.75, 70.40),
    (21.55, 72.60),
    (19.05, 72.82),
    (16.05, 73.45),
    (13.10, 74.75),
    (10.50, 76.00),
    (8.08, 77.55),
    (10.30, 79.85),
    (13.65, 80.25),
    (16.70, 82.30),
    (19.85, 86.10),
    (21.65, 89.05),
    (22.00, 90.80),
    (21.50, 92.00),
    (18.50, 94.00),
    (16.00, 94.50),
    (14.00, 98.20),
]


def point_in_polygon(lat: float, lon: float, polygon: List[List[float]]) -> bool:
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        yi, xi = polygon[i]
        yj, xj = polygon[j]
        if ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) if (yj != yi) else 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def is_seaward_of_continent(lat: float, lon: float) -> bool:
    if lat < 21.2:
        if lon > 94.2 and lat > 16.0:
            return False
        return True
    if lon < 77.55:
        if lon < 68.10:
            return lat < 25.05
        west_pts = [p for p in CONTINENTAL_COAST_BOUNDARY if p[1] <= 77.55]
        for i in range(len(west_pts) - 1):
            y1, x1 = west_pts[i]
            y2, x2 = west_pts[i + 1]
            if min(y1, y2) <= lat <= max(y1, y2) and abs(y2 - y1) > 1e-6:
                x_coast = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
                if lon < x_coast:
                    return True
        return False
    elif lon <= 92.2:
        east_pts = [p for p in CONTINENTAL_COAST_BOUNDARY if 77.55 <= p[1] <= 92.0]
        for i in range(len(east_pts) - 1):
            y1, x1 = east_pts[i]
            y2, x2 = east_pts[i + 1]
            if min(y1, y2) <= lat <= max(y1, y2) and abs(y2 - y1) > 1e-6:
                x_coast = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
                if lon > x_coast:
                    return True
        return lat < 21.65
    else:
        if lat < 16.2:
            return True
        if lat < 21.5 and lon < 93.8:
            return True
        return False


def hex_center_xy(col: int, row: int) -> Tuple[float, float]:
    x = SQRT3 * (col + 0.5 * (row & 1)) * HEX_R
    y = 1.5 * row * HEX_R
    return x, y


def hex_corners_xy(cx: float, cy: float) -> List[Tuple[float, float]]:
    corners = []
    for k in range(6):
        angle = math.radians(-90 + 60 * k)
        corners.append((cx + HEX_R * math.cos(angle), cy + HEX_R * math.sin(angle)))
    return corners


def xy_to_latlon(x: float, y: float, bounds: Dict[str, float]) -> Tuple[float, float]:
    max_x = SQRT3 * (COLS - 0.5) * HEX_R
    max_y = 1.5 * (ROWS - 1) * HEX_R
    lon = bounds["lon_min"] + (x / max_x) * (bounds["lon_max"] - bounds["lon_min"])
    lat = bounds["lat_max"] - (y / max_y) * (bounds["lat_max"] - bounds["lat_min"])
    return lat, lon


def latlon_to_xy(lat: float, lon: float, bounds: Dict[str, float]) -> Tuple[float, float]:
    max_x = SQRT3 * (COLS - 0.5) * HEX_R
    max_y = 1.5 * (ROWS - 1) * HEX_R
    x = ((lon - bounds["lon_min"]) / (bounds["lon_max"] - bounds["lon_min"])) * max_x
    y = ((bounds["lat_max"] - lat) / (bounds["lat_max"] - bounds["lat_min"])) * max_y
    return x, y


def latlon_to_pixel(lat: float, lon: float, bounds: Dict[str, float]) -> Tuple[float, float]:
    px = (lon - bounds["lon_min"]) / (bounds["lon_max"] - bounds["lon_min"]) * (RASTER_W - 1)
    py = (bounds["lat_max"] - lat) / (bounds["lat_max"] - bounds["lat_min"]) * (RASTER_H - 1)
    return px, py


def oddr_neighbors(col: int, row: int) -> List[Tuple[int, int]]:
    parity = row & 1
    if parity == 0:
        dirs = [(+1, 0), (0, -1), (-1, -1), (-1, 0), (-1, +1), (0, +1)]
    else:
        dirs = [(+1, 0), (+1, -1), (0, -1), (-1, 0), (0, +1), (+1, +1)]
    out = []
    for dc, dr in dirs:
        nc, nr = col + dc, row + dr
        if 0 <= nc < COLS and 0 <= nr < ROWS:
            out.append((nc, nr))
    return out


def oddr_distance(c1: int, r1: int, c2: int, r2: int) -> int:
    x1 = c1 - (r1 - (r1 & 1)) // 2
    z1 = r1
    y1 = -x1 - z1
    x2 = c2 - (r2 - (r2 & 1)) // 2
    z2 = r2
    y2 = -x2 - z2
    return max(abs(x1 - x2), abs(y1 - y2), abs(z1 - z2))


def deterministic_hash(col: int, row: int, salt: int = 0) -> float:
    v = (col * 73856093) ^ (row * 19349663) ^ (salt * 83492791)
    v = ((v >> 16) ^ v) * 0x45D9F3B
    v = ((v >> 16) ^ v) & 0xFFFFFFFF
    return v / 4294967296.0


def douglas_peucker(pts: List[Tuple[float, float]], eps: float) -> List[Tuple[float, float]]:
    if len(pts) < 3:
        return pts
    x1, y1 = pts[0]
    x2, y2 = pts[-1]
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    max_d = -1.0
    max_i = 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        if l2 == 0:
            d = math.hypot(px - x1, py - y1)
        else:
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
            d = math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))
        if d > max_d:
            max_d = d
            max_i = i
    if max_d > eps:
        left = douglas_peucker(pts[: max_i + 1], eps)
        right = douglas_peucker(pts[max_i:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def extract_simplified_soi_outline(soi_data: dict, bounds: Dict[str, float]) -> List[List[List[float]]]:
    """Extract simplified Survey of India coastline & border polylines in map (x, y) coords."""
    rings_xy = []
    for feat in soi_data.get("features", []):
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            outer = poly[0]
            lons = [p[0] for p in outer]
            lats = [p[1] for p in outer]
            span = max(max(lons) - min(lons), max(lats) - min(lats))
            if span < 0.25:
                continue
            pts_ll = [(p[1], p[0]) for p in outer]
            simp_ll = douglas_peucker(pts_ll, eps=0.055 if span > 3.0 else 0.03)
            if len(simp_ll) >= 4:
                ring_xy = [
                    [round(xy[0], 2), round(xy[1], 2)]
                    for lat, lon in simp_ll
                    for xy in [latlon_to_xy(lat, lon, bounds)]
                ]
                rings_xy.append(ring_xy)
    return rings_xy


def rasterize_india_geojsons(bounds: Dict[str, float]):
    """Rasterize Survey of India country mask + 760 Indian district polygons onto high-res integer rasters."""
    soi_data = json.loads(SOI_GEOJSON.read_text(encoding="utf-8"))
    states_data = json.loads(STATES_GEOJSON.read_text(encoding="utf-8"))

    soi_img = Image.new("L", (RASTER_W, RASTER_H), 0)
    soi_draw = ImageDraw.Draw(soi_img)

    for feat in soi_data["features"]:
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            for ring_idx, ring in enumerate(poly):
                pts = [latlon_to_pixel(p[1], p[0], bounds) for p in ring]
                if len(pts) >= 3:
                    soi_draw.polygon(pts, fill=1 if ring_idx == 0 else 0)

    dist_img = Image.new("I", (RASTER_W, RASTER_H), 0)
    dist_draw = ImageDraw.Draw(dist_img)
    dist_meta = [None]  # 1-indexed

    # Draw state-level summary features first as fallback, then draw all 726 district features on top
    state_only_feats = [f for f in states_data["features"] if not f["properties"].get("district")]
    district_feats = [f for f in states_data["features"] if f["properties"].get("district")]

    for feat in state_only_feats + district_feats:
        props = feat["properties"]
        st_nm = props.get("st_nm") or "India"
        dist_nm = props.get("district") or st_nm
        did = len(dist_meta)
        dist_meta.append({"state": st_nm, "district": dist_nm})
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            for ring_idx, ring in enumerate(poly):
                pts = [latlon_to_pixel(p[1], p[0], bounds) for p in ring]
                if len(pts) >= 3:
                    dist_draw.polygon(pts, fill=did if ring_idx == 0 else 0)

    soi_arr = np.array(soi_img, dtype=np.uint8)
    dist_arr = np.array(dist_img, dtype=np.int32)
    soi_outline_xy = extract_simplified_soi_outline(soi_data, bounds)
    return soi_arr, dist_arr, dist_meta, soi_outline_xy


def assign_india_biome_terrain(state: str, district: str, lat: float, lon: float, col: int, row: int) -> Tuple[str, str, str, Optional[str]]:
    """Return (physiographic_region, terrain, elevation, feature) from real state, district & coordinates."""
    r1 = deterministic_hash(col, row, 1)
    r2 = deterministic_hash(col, row, 2)
    dl = (district or "").lower()

    if state == "Ladakh":
        reg = "Ladakh & Karakoram"
        if lat > 34.9 or "leh" in dl or "kargil" in dl:
            if r1 < 0.56:
                return reg, "snow", "mountain", None
            elif r1 < 0.88:
                return reg, "snow", "hills", None
            return reg, "tundra", "hills", None
        return reg, "tundra", "hills", None

    if state == "Jammu and Kashmir":
        if lat > 34.45 or any(k in dl for k in ("gilgit", "skardu", "kupwara", "bandipora", "ganderbal", "kishtwar", "doda")):
            reg = "Kashmir & Northern Himalayas"
            if r1 < 0.44:
                return reg, "snow" if lat > 35.1 else "tundra", "mountain", None
            return reg, "tundra", "hills", "woods" if r2 < 0.45 else None
        if any(k in dl for k in ("jammu", "samba", "kathua")):
            return "Jammu Shivalik Foothills", "plains" if r1 < 0.6 else "grassland", "hills" if r2 < 0.35 else "flat", None
        return "Kashmir Valley & Pir Panjal", "grassland", "hills" if r1 < 0.55 else "flat", "woods" if r2 < 0.6 else None

    if state in ("Himachal Pradesh", "Uttarakhand"):
        reg = "Western Himalayas"
        high_dist = any(k in dl for k in ("lahaul", "kinnaur", "chamba", "kullu", "chamoli", "uttarkashi", "pithoragarh", "rudraprayag", "bageshwar"))
        if high_dist and lat > 30.3:
            if r1 < 0.52:
                return reg, "snow" if lat > 31.3 else "tundra", "mountain", None
            return reg, "tundra", "hills", "woods" if r2 < 0.4 else None
        if any(k in dl for k in ("udham singh", "haridwar", "una")):
            return "Terai & Doon Foothills", "grassland", "flat", "woods" if r2 < 0.25 else None
        return reg, "grassland" if r2 < 0.5 else "plains", "hills" if r1 < 0.72 else "mountain", "woods"

    if state == "Sikkim":
        reg = "Eastern Himalayas (Sikkim)"
        if lat > 27.6 or r1 < 0.45:
            return reg, "snow" if lat > 27.7 else "tundra", "mountain", None
        return reg, "grassland", "hills", "rainforest" if r2 < 0.5 else "woods"

    if state == "Arunachal Pradesh":
        reg = "Eastern Himalayas"
        if lat > 28.4 or r1 < 0.42:
            return reg, "tundra" if lat > 28.6 else "grassland", "mountain", None
        return reg, "grassland", "hills", "rainforest" if r2 < 0.75 else "woods"

    if state in ("Punjab", "Haryana", "Chandigarh", "Delhi"):
        reg = "Punjab-Haryana Plains"
        if any(k in dl for k in ("panchkula", "pathankot", "rupnagar", "hoshiarpur", "yamunanagar")) and r1 < 0.35:
            return "Shivalik Foothills", "plains", "hills", "woods" if r2 < 0.4 else None
        return reg, "plains" if r1 < 0.52 else "grassland", "flat", None

    if state in ("Uttar Pradesh", "Bihar"):
        if any(k in dl for k in ("jhansi", "lalitpur", "mahoba", "banda", "hamirpur", "jalaun", "chitrakoot", "sonbhadra", "mirzapur", "kaimur", "rohtas", "nawada", "jamui", "banka")):
            return "Vindhya-Kaimur Uplands", "plains", "hills" if r1 < 0.52 else "flat", "woods" if r2 < 0.42 else None
        return "Indo-Gangetic Alluvial Plain", "grassland" if r1 < 0.76 else "plains", "flat", "woods" if r2 < 0.08 else None

    if state == "West Bengal":
        if any(k in dl for k in ("darjeeling", "kalimpong")):
            return "Darjeeling Himalayan Hills", "grassland", "hills" if r1 < 0.7 else "mountain", "rainforest" if r2 < 0.5 else "woods"
        if any(k in dl for k in ("south 24 parganas", "north 24 parganas")) and lat < 22.35:
            return "Sundarbans & Lower Delta", "grassland", "flat", "marsh"
        if any(k in dl for k in ("purulia", "bankura", "jhargram", "paschim bardhaman", "birbhum")):
            return "Rarh & Chota Nagpur Fringe", "plains", "hills" if r1 < 0.38 else "flat", "woods" if r2 < 0.35 else None
        return "Lower Gangetic Plain", "grassland", "flat", "marsh" if r1 < 0.14 else None

    if state == "Assam":
        if any(k in dl for k in ("karbi anglong", "dima hasao")):
            return "Karbi-Cachar Hills", "grassland", "hills", "rainforest"
        return "Brahmaputra & Barak Valley", "grassland", "flat", "marsh" if r1 < 0.22 else ("rainforest" if r2 < 0.25 else None)

    if state in ("Meghalaya", "Nagaland", "Manipur", "Mizoram", "Tripura"):
        reg = "Northeastern Hills (Purvanchal)"
        if state == "Manipur" and any(k in dl for k in ("imphal", "bishnupur", "thoubal")):
            return "Imphal Valley & Loktak Basin", "grassland", "flat", "marsh" if r1 < 0.3 else None
        return reg, "grassland", "hills" if r1 < 0.82 else "mountain", "rainforest" if r2 < 0.75 else "woods"

    if state == "Rajasthan":
        if any(k in dl for k in ("jaisalmer", "barmer", "bikaner", "jodhpur", "churu", "nagaur", "jalore", "hanumangarh", "ganganagar", "phalodi", "balotra")):
            return "Thar Desert (Marusthali)", "desert", "hills" if r1 < 0.22 else "flat", None
        if any(k in dl for k in ("udaipur", "sirohi", "rajsamand", "pali", "ajmer", "alwar", "jaipur", "banswara", "dungarpur", "pratapgarh")):
            return "Aravalli & Mewar Uplands", "plains", "hills" if r1 < 0.56 else "flat", "woods" if r2 < 0.22 else None
        return "Eastern Rajasthan Plains", "plains", "flat", None

    if state in ("Gujarat", "Dadra and Nagar Haveli and Daman and Diu"):
        if "kachchh" in dl and (lat > 23.45 or lon < 70.6):
            return "Rann of Kutch", "desert", "flat", "marsh" if r1 < 0.65 else None
        if any(k in dl for k in ("dang", "valsad", "navsari", "tapi", "narmada")):
            return "South Gujarat & Sahyadri Edge", "grassland", "hills" if r1 < 0.45 else "flat", "woods"
        return "Gujarat Plains & Kathiawar", "plains" if r1 < 0.8 else "desert", "hills" if r2 < 0.14 else "flat", None

    if state == "Madhya Pradesh":
        if any(k in dl for k in ("balaghat", "mandla", "dindori", "betul", "chhindwara", "seoni", "shahdol", "anuppur", "umaria", "sidhi", "singrauli", "panna", "sheopur", "shivpuri")):
            return "Vindhya-Satpura Highlands", "plains", "hills" if r1 < 0.58 else "flat", "woods" if r2 < 0.62 else None
        return "Malwa & Narmada Basin", "plains" if r1 < 0.72 else "grassland", "hills" if r2 < 0.18 else "flat", "woods" if r1 < 0.15 else None

    if state in ("Jharkhand", "Chhattisgarh"):
        reg = "Chota Nagpur & Bastar Plateau"
        if any(k in dl for k in ("raipur", "durg", "bilaspur", "janjgir", "mahasamund", "baloda bazar", "bemetara")):
            return "Chhattisgarh Mahanadi Basin", "grassland", "flat", None
        return reg, "plains" if r1 < 0.45 else "grassland", "hills" if r1 < 0.62 else "flat", "woods" if r2 < 0.64 else None

    if state == "Odisha":
        if any(k in dl for k in ("puri", "khordha", "kendrapara", "jagatsinghpur", "bhadrak", "balasore", "cuttack", "ganjam")):
            return "Odisha Coastal Plains & Chilika", "grassland", "flat", "marsh" if r1 < 0.24 else None
        return "Eastern Ghats & Garhjat Hills", "plains" if r1 < 0.45 else "grassland", "hills" if r1 < 0.65 else "flat", "woods" if r2 < 0.58 else None

    if state in ("Maharashtra", "Goa"):
        if state == "Goa" or any(k in dl for k in ("mumbai", "thane", "palghar", "raigad", "ratnagiri", "sindhudurg")):
            return "Konkan & Western Ghats", "grassland", "hills" if r1 < 0.55 else "flat", "rainforest" if r2 < 0.72 else "woods"
        if lon < 74.15 and lat < 20.5:
            return "Western Ghats (Sahyadri)", "grassland", "mountain" if r1 < 0.25 else "hills", "rainforest"
        if any(k in dl for k in ("gadchiroli", "gondia", "chandrapur", "amravati", "bhandara")):
            return "Vidarbha & Satpura Forests", "plains", "hills" if r1 < 0.4 else "flat", "woods" if r2 < 0.55 else None
        return "Deccan Trap Plateau", "plains", "hills" if r1 < 0.35 else "flat", None

    if state in ("Telangana", "Andhra Pradesh"):
        if any(k in dl for k in ("east godavari", "west godavari", "krishna", "guntur", "eluru", "kakinada", "konaseema", "bapatla", "nellore", "srikakulam", "visakhapatnam", "vizianagaram")):
            if "alluri" in dl or "parvathipuram" in dl:
                return "Eastern Ghats", "grassland", "hills", "woods"
            return "Andhra Coastal Plains & Deltas", "grassland", "flat", "marsh" if r1 < 0.14 else None
        if any(k in dl for k in ("adilabad", "komaram", "mulugu", "bhadradri", "nagarkurnool", "kurnool", "nandyal", "kadapa", "chittoor", "tirupati")):
            return "Deccan & Nallamala Hills", "plains", "hills" if r1 < 0.52 else "flat", "woods" if r2 < 0.42 else None
        return "Telangana & Rayalaseema Plateau", "plains", "hills" if r1 < 0.32 else "flat", None

    if state == "Karnataka":
        if any(k in dl for k in ("uttara kannada", "udupi", "dakshina kannada", "kodagu", "chikkamagaluru", "shivamogga", "hassan")):
            return "Malnad & Western Ghats", "grassland", "mountain" if r1 < 0.2 else "hills", "rainforest"
        return "Karnataka Plateau (Deccan)", "plains" if r1 < 0.68 else "grassland", "hills" if r2 < 0.34 else "flat", "woods" if r2 < 0.15 else None

    if state == "Kerala":
        if any(k in dl for k in ("idukki", "wayanad", "palakkad", "pathanamthitta")):
            return "Western Ghats (Cardamom Hills)", "grassland", "mountain" if r1 < 0.22 else "hills", "rainforest"
        return "Malabar Coast & Backwaters", "grassland", "hills" if r1 < 0.25 else "flat", "rainforest" if r2 < 0.55 else "marsh"

    if state in ("Tamil Nadu", "Puducherry"):
        if any(k in dl for k in ("nilgiris", "coimbatore", "theni", "dindigul", "tenkasi", "kanniyakumari", "kanyakumari")):
            return "Nilgiris & Southern Ghats", "grassland", "hills" if r1 < 0.7 else "mountain", "rainforest" if r2 < 0.65 else "woods"
        if any(k in dl for k in ("thanjavur", "tiruvarur", "nagapattinam", "mayiladuthurai", "cuddalore", "puducherry")):
            return "Coromandel & Kaveri Delta", "grassland", "flat", None
        return "Tamil Nadu Plains & Uplands", "plains" if r1 < 0.7 else "grassland", "hills" if r2 < 0.28 else "flat", None

    if state in ("Andaman and Nicobar Islands", "Lakshadweep"):
        return state, "grassland", "hills" if (state.startswith("Andaman") and r1 < 0.45) else "flat", "rainforest"

    return state or "India", "plains", "flat", None


def compute_yields(tile: dict) -> Dict[str, int]:
    y = {"food": 0, "production": 0, "gold": 0, "science": 0, "culture": 0, "faith": 0}
    t = tile["terrain"]
    e = tile["elevation"]
    f = tile["feature"]

    if t == "ocean":
        y["food"] += 1
    elif t == "coast":
        y["food"] += 1
        y["gold"] += 1
    elif e != "mountain":
        if t == "grassland":
            y["food"] += 2
        elif t == "plains":
            y["food"] += 1
            y["production"] += 1
        elif t == "tundra":
            y["food"] += 1

        if e == "hills":
            y["production"] += 1

        if f == "woods":
            y["production"] += 1
        elif f == "rainforest":
            y["food"] += 1
        elif f == "marsh":
            if tile.get("region") == "Rann of Kutch":
                y["gold"] += 1
            else:
                y["food"] += 1
        elif f == "floodplains":
            y["food"] += 1

    if tile.get("rivers") and t not in ("ocean", "coast") and e != "mountain":
        y["gold"] += 1

    res = tile.get("resource")
    if res:
        bonuses = {
            "Iron": {"science": 1, "production": 1},
            "Coal": {"production": 2},
            "Oil": {"production": 3},
            "Uranium": {"science": 2, "production": 1},
            "Aluminum": {"science": 1, "production": 1},
            "Lithium": {"science": 2, "gold": 1},
            "Copper": {"gold": 2},
            "Horses": {"food": 1, "production": 1},
            "Niter": {"food": 1, "production": 1},
            "Spices": {"food": 2, "gold": 1},
            "Tea": {"science": 1, "gold": 2},
            "Coffee": {"culture": 1, "gold": 2},
            "Silk": {"culture": 2, "gold": 1},
            "Cotton": {"gold": 3},
            "Diamonds": {"gold": 3, "culture": 1},
            "Marble": {"culture": 1, "gold": 2},
            "Salt": {"food": 1, "gold": 2},
            "Gems": {"gold": 3},
            "Pearls": {"gold": 2, "faith": 1},
            "Sugar": {"food": 2, "gold": 1},
            "Rice": {"food": 1},
            "Wheat": {"food": 1},
            "Cattle": {"food": 1},
            "Fish": {"food": 1},
            "Bananas": {"food": 1},
            "Stone": {"production": 1},
        }
        for k, v in bonuses.get(res["name"], {}).items():
            y[k] += v

    nw = tile.get("natural_wonder")
    if nw:
        for k, v in nw["yields"].items():
            y[k] += v

    cw = tile.get("cultural_wonder")
    if cw:
        for k, v in cw["yields"].items():
            y[k] += v

    dc = tile.get("district_civ")
    if dc:
        dc_bonus = {
            "Campus": {"science": 3},
            "Industrial Zone": {"production": 3},
            "Commercial Hub": {"gold": 3},
            "Harbor": {"gold": 2, "food": 1},
            "Theater Square": {"culture": 3},
            "Holy Site": {"faith": 3},
            "Aerodrome": {"production": 2, "gold": 1},
            "Spaceport": {"science": 3, "production": 2},
            "Government Plaza": {"culture": 2, "gold": 2},
            "Encampment": {"production": 2},
        }
        for k, v in dc_bonus.get(dc, {}).items():
            y[k] += v

    st_stats = tile.get("state_stats")
    if st_stats and t not in ("ocean", "coast") and e != "mountain":
        if st_stats.get("nsdp_inr", 0) >= 300000 and (tile.get("city") or dc):
            y["gold"] += 1
        if st_stats.get("literacy", 0) >= 82.0 and (tile.get("city") or dc == "Campus"):
            y["science"] += 1
        if st_stats.get("rainfall_mm", 0) >= 2000 and t in ("grassland", "plains") and f in ("floodplains", "rainforest", "marsh"):
            y["food"] += 1

    if tile.get("city"):
        y["food"] = max(2, y["food"])
        y["production"] = max(1, y["production"])
        y["gold"] += 2
        if tile["city"]["is_capital"]:
            y["culture"] += 2
            y["science"] += 2
            y["production"] += 1

    return y


def trace_rivers(tiles: List[dict], rivers: List[dict], bounds: Dict[str, float]) -> None:
    tile_map = {(t["col"], t["row"]): t for t in tiles}
    vertex_coords: Dict[Tuple[int, int], Tuple[float, float]] = {}
    edge_to_hex_sides: Dict[Tuple[Tuple[int, int], Tuple[int, int]], List[Tuple[int, int, int]]] = {}
    adj: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}

    def vkey(vx: float, vy: float) -> Tuple[int, int]:
        return (round(vx * 100), round(vy * 100))

    for t in tiles:
        corners = hex_corners_xy(t["x"], t["y"])
        keys = [vkey(px, py) for px, py in corners]
        for k, (px, py) in zip(keys, corners):
            vertex_coords[k] = (px, py)
        for edge_idx in range(6):
            k1 = keys[edge_idx]
            k2 = keys[(edge_idx + 1) % 6]
            ek = (k1, k2) if k1 < k2 else (k2, k1)
            edge_to_hex_sides.setdefault(ek, []).append((t["col"], t["row"], edge_idx))
            adj.setdefault(k1, [])
            adj.setdefault(k2, [])
            if k2 not in adj[k1]:
                adj[k1].append(k2)
            if k1 not in adj[k2]:
                adj[k2].append(k1)

    all_vertices = list(vertex_coords.keys())
    v_arr = np.array([vertex_coords[k] for k in all_vertices])

    def nearest_vertex(x: float, y: float) -> Tuple[int, int]:
        d2 = (v_arr[:, 0] - x) ** 2 + (v_arr[:, 1] - y) ** 2
        return all_vertices[int(np.argmin(d2))]

    def dist_point_to_seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 == 0:
            return math.hypot(px - x1, py - y1)
        u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + u * dx), py - (y1 + u * dy))

    for river in rivers:
        pts_xy = [latlon_to_xy(lat, lon, bounds) for lat, lon in river["waypoints"]]
        for idx in range(len(pts_xy) - 1):
            x1, y1 = pts_xy[idx]
            x2, y2 = pts_xy[idx + 1]
            start_v = nearest_vertex(x1, y1)
            goal_v = nearest_vertex(x2, y2)
            if start_v == goal_v:
                continue

            pq = [(0.0, 0.0, start_v)]
            dist_map = {start_v: 0.0}
            parent: Dict[Tuple[int, int], Tuple[int, int]] = {}
            gx, gy = vertex_coords[goal_v]

            while pq:
                _, cost, u = heapq.heappop(pq)
                if u == goal_v:
                    break
                if cost > dist_map.get(u, 1e18):
                    continue
                ux, uy = vertex_coords[u]
                for v in adj.get(u, []):
                    vx, vy = vertex_coords[v]
                    sides = edge_to_hex_sides.get((u, v) if u < v else (v, u), [])
                    if all(tile_map[(c, r)]["terrain"] == "ocean" for c, r, _ in sides):
                        continue
                    mx, my = 0.5 * (ux + vx), 0.5 * (uy + vy)
                    seg_pen = dist_point_to_seg(mx, my, x1, y1, x2, y2)
                    step = math.hypot(vx - ux, vy - uy) + seg_pen * 1.4
                    nc = cost + step
                    if nc < dist_map.get(v, 1e18):
                        dist_map[v] = nc
                        parent[v] = u
                        heapq.heappush(pq, (nc + 0.3 * math.hypot(gx - vx, gy - vy), nc, v))

            cur = goal_v
            while cur in parent:
                prev = parent[cur]
                ek = (prev, cur) if prev < cur else (cur, prev)
                sides = edge_to_hex_sides.get(ek, [])
                if any(tile_map[(c, r)]["territory"] == "india" for c, r, _ in sides):
                    for c, r, edge_idx in sides:
                        t = tile_map[(c, r)]
                        if edge_idx not in t["rivers"]:
                            t["rivers"].append(edge_idx)
                        if river["name"] not in t["river_names"]:
                            t["river_names"].append(river["name"])
                        if (
                            t["territory"] == "india"
                            and t["elevation"] == "flat"
                            and t["feature"] is None
                            and t["terrain"] in ("grassland", "plains")
                            and river["name"] in ("Ganga", "Yamuna", "Brahmaputra", "Sutlej & Beas", "Godavari", "Krishna", "Kaveri", "Mahanadi")
                        ):
                            t["feature"] = "floodplains"
                cur = prev


def build_map() -> dict:
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    bounds = raw["metadata"]["bounds"]
    sri_lanka = raw["sri_lanka_polygon"]

    soi_arr, dist_arr, dist_meta, soi_outline_xy = rasterize_india_geojsons(bounds)
    sri_lanka_xy = [
        [round(xy[0], 2), round(xy[1], 2)]
        for lat, lon in sri_lanka
        for xy in [latlon_to_xy(lat, lon, bounds)]
    ]

    # Sample offsets inside each hex (center + 6 hex-ring points at 0.45*R)
    sample_offsets = [(0.0, 0.0)] + [
        (0.45 * HEX_R * math.cos(math.radians(a)), 0.45 * HEX_R * math.sin(math.radians(a)))
        for a in range(0, 360, 60)
    ]

    tiles: List[dict] = []
    tile_map: Dict[Tuple[int, int], dict] = {}

    for row in range(ROWS):
        for col in range(COLS):
            cx, cy = hex_center_xy(col, row)
            lat, lon = xy_to_latlon(cx, cy, bounds)

            soi_hits = 0
            dist_hits = []
            for ox, oy in sample_offsets:
                slat, slon = xy_to_latlon(cx + ox, cy + oy, bounds)
                px, py = latlon_to_pixel(slat, slon, bounds)
                ix = max(0, min(RASTER_W - 1, int(round(px))))
                iy = max(0, min(RASTER_H - 1, int(round(py))))
                if soi_arr[iy, ix]:
                    soi_hits += 1
                did = int(dist_arr[iy, ix])
                if did > 0:
                    dist_hits.append(did)

            cpx, cpy = latlon_to_pixel(lat, lon, bounds)
            cix = max(0, min(RASTER_W - 1, int(round(cpx))))
            ciy = max(0, min(RASTER_H - 1, int(round(cpy))))
            center_soi = bool(soi_arr[ciy, cix])
            center_dist = int(dist_arr[ciy, cix])

            is_island_hit = any(
                dist_meta[d]["state"] in ("Andaman and Nicobar Islands", "Lakshadweep")
                for d in dist_hits
            )
            is_india = center_soi or center_dist > 0 or soi_hits >= 3 or len(dist_hits) >= 3 or is_island_hit

            state = None
            district = None
            if is_india:
                territory = "india"
                if center_dist > 0:
                    chosen = dist_meta[center_dist]
                elif dist_hits:
                    chosen_id = max(set(dist_hits), key=dist_hits.count)
                    chosen = dist_meta[chosen_id]
                else:
                    # Search small pixel neighborhood if SOI border extended slightly past district raster
                    chosen = None
                    for rad in (4, 10, 20):
                        sub = dist_arr[max(0, ciy - rad):min(RASTER_H, ciy + rad + 1),
                                       max(0, cix - rad):min(RASTER_W, cix + rad + 1)]
                        nz = sub[sub > 0]
                        if len(nz) > 0:
                            vals, counts = np.unique(nz, return_counts=True)
                            chosen = dist_meta[int(vals[np.argmax(counts)])]
                            break
                    if chosen is None:
                        chosen = {"state": "Ladakh" if lat > 33 else "India", "district": "Frontier"}
                state = chosen["state"]
                district = chosen["district"]
            elif point_in_polygon(lat, lon, sri_lanka):
                territory = "neighbor_sri_lanka"
            elif is_seaward_of_continent(lat, lon):
                territory = "sea"
            else:
                territory = "neighbor_land"

            tile = {
                "id": f"{col},{row}",
                "col": col,
                "row": row,
                "x": round(cx, 4),
                "y": round(cy, 4),
                "lat": round(lat, 3),
                "lon": round(lon, 3),
                "territory": territory,
                "state": state,
                "district": district,
                "region": None,
                "terrain": "ocean",
                "elevation": "flat",
                "feature": None,
                "rivers": [],
                "river_names": [],
                "resource": None,
                "natural_wonder": None,
                "cultural_wonder": None,
                "district_civ": None,
                "city": None,
                "owner_city": None,
                "state_stats": None,
                "yields": {},
            }

            if territory == "india":
                reg, terrain, elev, feat = assign_india_biome_terrain(state, district, lat, lon, col, row)
                tile["region"] = reg
                tile["terrain"] = terrain
                tile["elevation"] = elev
                tile["feature"] = feat
            elif territory in ("neighbor_land", "neighbor_sri_lanka"):
                if lat > 29.0 and lon > 76.0:
                    tile["terrain"] = "snow" if lat > 32.0 else "tundra"
                    tile["elevation"] = "mountain" if deterministic_hash(col, row, 3) < 0.55 else "hills"
                elif lon < 71.5 and lat > 24.5:
                    tile["terrain"] = "desert"
                elif territory == "neighbor_sri_lanka":
                    tile["terrain"] = "grassland"
                    tile["elevation"] = "hills" if deterministic_hash(col, row, 3) < 0.35 else "flat"
                    tile["feature"] = "rainforest" if deterministic_hash(col, row, 4) < 0.5 else None
                else:
                    tile["terrain"] = "plains" if lat > 24.5 else "grassland"
                    tile["elevation"] = "hills" if deterministic_hash(col, row, 3) < 0.2 else "flat"

            tiles.append(tile)
            tile_map[(col, row)] = tile

    # Coast vs Ocean classification (2-ring shallow shelf + immediate coast)
    for t in tiles:
        if t["territory"] == "sea":
            adj_land = any(tile_map[(nc, nr)]["territory"] != "sea" for nc, nr in oddr_neighbors(t["col"], t["row"]))
            t["terrain"] = "coast" if adj_land else "ocean"
            if t["lon"] < 77.5:
                t["region"] = "Arabian Sea"
            elif t["lon"] > 91.5 and t["lat"] < 15.5:
                t["region"] = "Andaman Sea"
            elif t["lat"] < 8.5:
                t["region"] = "Indian Ocean"
            else:
                t["region"] = "Bay of Bengal"

    # Trace real rivers along hex edges
    trace_rivers(tiles, raw["rivers"], bounds)

    def find_nearest_tile(lat: float, lon: float, predicate) -> Optional[dict]:
        tx, ty = latlon_to_xy(lat, lon, bounds)
        candidates = []
        for t in tiles:
            if predicate(t):
                d = (t["x"] - tx) ** 2 + (t["y"] - ty) ** 2
                candidates.append((d, t))
        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]

    state_stats_map = raw.get("state_stats", {})
    city_profiles_map = raw.get("city_profiles", {})
    for t in tiles:
        if t["territory"] == "india" and t.get("state"):
            t["state_stats"] = state_stats_map.get(t["state"], state_stats_map.get("India"))

    # Place Natural Wonders
    placed_wonders = []
    for nw in raw["natural_wonders"]:
        target = find_nearest_tile(
            nw["lat"],
            nw["lon"],
            lambda t: t["territory"] == "india" and t["natural_wonder"] is None,
        )
        if target:
            target["natural_wonder"] = nw
            if nw["name"] == "Kangchenjunga":
                target["elevation"] = "mountain"
            elif nw["name"] in ("Chilika Lagoon", "Lonar Impact Crater", "Loktak Floating Lake"):
                target["terrain"] = "coast"
                target["elevation"] = "flat"
                target["feature"] = None
            elif nw["name"] == "Sundarbans":
                target["terrain"] = "grassland"
                target["feature"] = "marsh"
            elif nw["name"] == "Thar Great Dunes":
                target["terrain"] = "desert"
                target["elevation"] = "hills"
            placed_wonders.append({"name": nw["name"], "col": target["col"], "row": target["row"], "lat": nw["lat"], "lon": nw["lon"]})

    # Place Cities (avoid overlaps & mountains)
    placed_cities = []
    for city in sorted(raw["cities"], key=lambda c: c["population_2011"], reverse=True):
        target = find_nearest_tile(
            city["lat"],
            city["lon"],
            lambda t: (
                t["territory"] == "india"
                and t["city"] is None
                and t["natural_wonder"] is None
                and t["elevation"] != "mountain"
                and all(oddr_distance(t["col"], t["row"], pc["col"], pc["row"]) >= 2 for pc in placed_cities)
            ),
        )
        if not target:
            target = find_nearest_tile(
                city["lat"],
                city["lon"],
                lambda t: t["territory"] == "india" and t["city"] is None and t["natural_wonder"] is None,
            )
        if target:
            civ_pop = max(2, min(14, round(math.log10(max(10000, city["population_2011"])) * 3.1 - 11.5)))
            prof = city_profiles_map.get(city["name"], {})
            st_st = state_stats_map.get(target.get("state"), state_stats_map.get("India", {}))
            city_obj = {
                **city,
                "civ_population": civ_pop,
                "col": target["col"],
                "row": target["row"],
                "x": target["x"],
                "y": target["y"],
                "pill": prof.get("pill") or ("NATIONAL CAPITAL" if city["is_capital"] else "STATE HUB" if city["population_2011"] >= 1000000 else "REGIONAL CITY"),
                "gdp_usd_b": prof.get("gdp_usd_b"),
                "tech_share_pct": prof.get("tech_share_pct"),
                "workforce_label": prof.get("workforce_label"),
                "districts_planned": prof.get("districts", []),
                "state_literacy": st_st.get("literacy"),
                "state_nsdp_inr": st_st.get("nsdp_inr"),
                "state_density": st_st.get("density"),
            }
            target["city"] = city_obj
            target["owner_city"] = city["name"]
            placed_cities.append(city_obj)

    # Place Civ Districts adjacent to major cities
    placed_districts = []
    for c in placed_cities:
        if not c["districts_planned"]:
            continue
        nbrs = [tile_map[n] for n in oddr_neighbors(c["col"], c["row"])]
        for dtype in c["districts_planned"]:
            chosen_tile = None
            if dtype == "Harbor":
                sea_nbrs = [nt for nt in nbrs if nt["terrain"] == "coast" and nt["district_civ"] is None and nt["city"] is None]
                if sea_nbrs:
                    chosen_tile = sea_nbrs[0]
            if chosen_tile is None:
                land_nbrs = [
                    nt for nt in nbrs
                    if nt["territory"] == "india"
                    and nt["city"] is None
                    and nt["natural_wonder"] is None
                    and nt["elevation"] != "mountain"
                    and nt["district_civ"] is None
                ]
                if land_nbrs:
                    land_nbrs.sort(key=lambda nt: deterministic_hash(nt["col"], nt["row"], len(dtype)))
                    chosen_tile = land_nbrs[0]
            if chosen_tile is not None:
                chosen_tile["district_civ"] = dtype
                if chosen_tile["owner_city"] is None:
                    chosen_tile["owner_city"] = c["name"]
                placed_districts.append({"city": c["name"], "type": dtype, "col": chosen_tile["col"], "row": chosen_tile["row"]})

    # Place Cultural Wonders (UNESCO Heritage Landmarks)
    placed_cultural_wonders = []
    for cw in raw.get("cultural_wonders", []):
        target = find_nearest_tile(
            cw["lat"],
            cw["lon"],
            lambda t: t["territory"] == "india" and t["city"] is None and t["natural_wonder"] is None and t["cultural_wonder"] is None,
        )
        if target:
            target["cultural_wonder"] = cw
            placed_cultural_wonders.append({**cw, "col": target["col"], "row": target["row"]})

    # Assign cultural territory borders around cities (nearest-city Voronoi up to radius 4/3/2)
    for t in tiles:
        if t["territory"] != "india" or t["owner_city"] is not None:
            continue
        best_city = None
        best_d = 999
        for c in placed_cities:
            max_r = 4 if c["population_2011"] >= 4000000 else (3 if c["population_2011"] >= 1000000 else 2)
            d = oddr_distance(c["col"], c["row"], t["col"], t["row"])
            if d <= max_r and d < best_d:
                best_d = d
                best_city = c["name"]
        if best_city:
            t["owner_city"] = best_city

    # Place Real Infrastructure (Ports, Airports, Power Plants) with minimal overlap
    placed_infra = []
    used_infra_hexes = set()
    infra_raw = raw.get("infrastructure", {})
    for group_key in ("ports", "airports", "power_plants"):
        for item in infra_raw.get(group_key, []):
            if item["kind"] == "port":
                pred = lambda t: (t["terrain"] == "coast" or (t["territory"] == "india" and any(tile_map[n]["terrain"] == "coast" for n in oddr_neighbors(t["col"], t["row"])))) and (t["col"], t["row"]) not in used_infra_hexes
            else:
                pred = lambda t: t["territory"] == "india" and t["elevation"] != "mountain" and (t["col"], t["row"]) not in used_infra_hexes
            target = find_nearest_tile(item["lat"], item["lon"], pred)
            if not target:
                target = find_nearest_tile(item["lat"], item["lon"], lambda t: t["territory"] != "neighbor_land")
            if target:
                used_infra_hexes.add((target["col"], target["row"]))
                placed_infra.append({**item, "col": target["col"], "row": target["row"], "x": target["x"], "y": target["y"]})

    # Resolve Trade Corridors via placed cities
    city_by_name = {c["name"]: c for c in placed_cities}
    placed_corridors = []
    for corr in raw.get("trade_corridors", []):
        pts = []
        for cname in corr["via"]:
            cobj = city_by_name.get(cname)
            if cobj:
                pts.append({"city": cname, "col": cobj["col"], "row": cobj["row"], "x": cobj["x"], "y": cobj["y"]})
        if len(pts) >= 2:
            placed_corridors.append({**corr, "nodes": pts})

    # Place Real Resources
    placed_resources = []
    for res in raw["resources"]:
        is_marine = res["name"] in ("Fish", "Pearls") or "Offshore" in res["place"]
        if is_marine:
            pred = lambda t: t["terrain"] in ("coast", "ocean") and t["resource"] is None and t["city"] is None
        else:
            pred = lambda t: (
                t["territory"] == "india"
                and t["resource"] is None
                and t["city"] is None
                and t["natural_wonder"] is None
                and t["elevation"] != "mountain"
            )
        target = find_nearest_tile(res["lat"], res["lon"], pred)
        if not target and is_marine:
            target = find_nearest_tile(res["lat"], res["lon"], lambda t: t["resource"] is None and t["city"] is None)
        if target:
            target["resource"] = res
            placed_resources.append({**res, "col": target["col"], "row": target["row"]})

    for t in tiles:
        t["yields"] = compute_yields(t)

    for nw_info in placed_wonders:
        nw_tile = tile_map[(nw_info["col"], nw_info["row"])]
        nw_yields = nw_tile["natural_wonder"]["yields"]
        for nc, nr in oddr_neighbors(nw_info["col"], nw_info["row"]):
            nt = tile_map[(nc, nr)]
            if nt["territory"] == "india" and nt["elevation"] != "mountain":
                for k, v in nw_yields.items():
                    nt["yields"][k] += max(1, v // 2)

    india_tiles = [t for t in tiles if t["territory"] == "india"]
    summary = {
        "cols": COLS,
        "rows": ROWS,
        "total_hexes": len(tiles),
        "india_land_hexes": len(india_tiles),
        "states_count": len({t["state"] for t in india_tiles if t["state"]}),
        "districts_count": len({t["district"] for t in india_tiles if t["district"]}),
        "cities_count": len(placed_cities),
        "districts_civ_count": len(placed_districts),
        "resources_count": len(placed_resources),
        "natural_wonders_count": len(placed_wonders),
        "cultural_wonders_count": len(placed_cultural_wonders),
        "infra_count": len(placed_infra),
        "corridors_count": len(placed_corridors),
        "rivers_count": len(raw["rivers"]),
        "river_hexes": sum(1 for t in india_tiles if t["rivers"]),
        "terrain_breakdown": {},
        "resource_breakdown": {"strategic": 0, "luxury": 0, "bonus": 0},
    }
    for t in india_tiles:
        key = f"{t['terrain']}_{t['elevation']}"
        summary["terrain_breakdown"][key] = summary["terrain_breakdown"].get(key, 0) + 1
    for r in placed_resources:
        summary["resource_breakdown"][r["category"]] += 1

    return {
        "metadata": {
            **raw["metadata"],
            "grid": {"type": "pointy_top_odd_r", "cols": COLS, "rows": ROWS, "hex_radius": HEX_R},
            "summary": summary,
        },
        "vector_outlines": {
            "india_soi": soi_outline_xy,
            "sri_lanka": [sri_lanka_xy],
        },
        "state_stats": state_stats_map,
        "rivers": raw["rivers"],
        "cities": placed_cities,
        "districts_civ": placed_districts,
        "natural_wonders": placed_wonders,
        "cultural_wonders": placed_cultural_wonders,
        "infrastructure": placed_infra,
        "trade_corridors": placed_corridors,
        "resources": placed_resources,
        "tiles": tiles,
    }


def main() -> None:
    OUT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    result = build_map()
    OUT_JSON_PATH.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    s = result["metadata"]["summary"]
    print(f"Generated {OUT_JSON_PATH}")
    print(f"Grid: {s['cols']}x{s['rows']} = {s['total_hexes']} hexes | India land: {s['india_land_hexes']} hexes")
    print(f"States: {s['states_count']} | Districts covered: {s['districts_count']} | Cities: {s['cities_count']} | Civ Districts: {s['districts_civ_count']} | Resources: {s['resources_count']} | Wonders: {s['natural_wonders_count']}+{s['cultural_wonders_count']} | Infra: {s['infra_count']} | Corridors: {s['corridors_count']} | River hexes: {s['river_hexes']}")


if __name__ == "__main__":
    main()
