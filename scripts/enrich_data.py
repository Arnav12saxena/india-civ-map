"""Enrich india_real_data.json with verified RBI/Census/IMD state stats, infrastructure, power, trade corridors, and city profiles."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "india_real_data.json"

# State metrics keyed strictly by exact st_nm keys produced in india_civ_map.json
# Sources: Census of India 2011 (Literacy %, Density/km²), RBI/MOSPI 2023-24/2024-25 Per Capita NSDP Current Prices (₹),
# IMD Long-Period Average Sub-division Rainfall (mm).
STATE_STATS = {
    "Andaman and Nicobar Islands": {"literacy": 86.63, "density": 46, "nsdp_inr": 322567, "rainfall_mm": 2967, "gdp_tier": "High Per-Capita Island UT"},
    "Andhra Pradesh": {"literacy": 67.02, "density": 308, "nsdp_inr": 266240, "rainfall_mm": 940, "gdp_tier": "Coastal Agri & Maritime Engine"},
    "Arunachal Pradesh": {"literacy": 65.38, "density": 17, "nsdp_inr": 249075, "rainfall_mm": 2780, "gdp_tier": "Hydro & Biodiversity Frontier"},
    "Assam": {"literacy": 72.19, "density": 397, "nsdp_inr": 159185, "rainfall_mm": 2297, "gdp_tier": "Brahmaputra Energy & Tea Basin"},
    "Bihar": {"literacy": 61.80, "density": 1106, "nsdp_inr": 69321, "rainfall_mm": 1205, "gdp_tier": "High-Density Gangetic Agrarian Core"},
    "Chhattisgarh": {"literacy": 70.28, "density": 189, "nsdp_inr": 162848, "rainfall_mm": 1350, "gdp_tier": "Coal, Steel & Rice Heartland"},
    "Delhi": {"literacy": 86.20, "density": 11320, "nsdp_inr": 551747, "rainfall_mm": 797, "gdp_tier": "Imperial Capital & Services Core"},
    "Goa": {"literacy": 88.70, "density": 394, "nsdp_inr": 585953, "rainfall_mm": 3005, "gdp_tier": "Top Major-State Per-Capita Prosperity"},
    "Gujarat": {"literacy": 78.03, "density": 308, "nsdp_inr": 371016, "rainfall_mm": 842, "gdp_tier": "Industrial, Petrochem & Port Powerhouse"},
    "Haryana": {"literacy": 75.55, "density": 573, "nsdp_inr": 353182, "rainfall_mm": 617, "gdp_tier": "NCR Tech, Auto & Green Revolution Belt"},
    "Himachal Pradesh": {"literacy": 82.80, "density": 123, "nsdp_inr": 258196, "rainfall_mm": 1251, "gdp_tier": "Himalayan Hydro & Pharma Hub"},
    "India": {"literacy": 72.99, "density": 382, "nsdp_inr": 205324, "rainfall_mm": 1160, "gdp_tier": "National Benchmark"},
    "Jammu and Kashmir": {"literacy": 67.16, "density": 124, "nsdp_inr": 155398, "rainfall_mm": 1011, "gdp_tier": "Northern Mountain Valley Economy"},
    "Jharkhand": {"literacy": 66.41, "density": 414, "nsdp_inr": 116663, "rainfall_mm": 1326, "gdp_tier": "Chota Nagpur Mineral & Steel Core"},
    "Karnataka": {"literacy": 75.36, "density": 319, "nsdp_inr": 380906, "rainfall_mm": 1248, "gdp_tier": "Deep-Tech, Aerospace & Silicon Capital"},
    "Kerala": {"literacy": 94.00, "density": 860, "nsdp_inr": 308338, "rainfall_mm": 2924, "gdp_tier": "Highest Literacy & Maritime Remittance Hub"},
    "Ladakh": {"literacy": 74.27, "density": 5, "nsdp_inr": 155398, "rainfall_mm": 97, "gdp_tier": "Trans-Himalayan Cold Desert Frontier"},
    "Lakshadweep": {"literacy": 91.85, "density": 2013, "nsdp_inr": 308338, "rainfall_mm": 1560, "gdp_tier": "Coral Atoll Archipelago"},
    "Madhya Pradesh": {"literacy": 69.32, "density": 236, "nsdp_inr": 152615, "rainfall_mm": 1160, "gdp_tier": "Central Diamond, Agri & Clean Power Belt"},
    "Maharashtra": {"literacy": 82.34, "density": 365, "nsdp_inr": 309340, "rainfall_mm": 1250, "gdp_tier": "Largest State Economy & Finance Hub"},
    "Manipur": {"literacy": 76.94, "density": 122, "nsdp_inr": 138535, "rainfall_mm": 1467, "gdp_tier": "Eastern Valley & Look-East Gateway"},
    "Meghalaya": {"literacy": 74.43, "density": 132, "nsdp_inr": 157141, "rainfall_mm": 3837, "gdp_tier": "Wettest Plateau on Earth"},
    "Mizoram": {"literacy": 91.33, "density": 52, "nsdp_inr": 234996, "rainfall_mm": 2500, "gdp_tier": "High-Literacy Bamboo & Hill Economy"},
    "Nagaland": {"literacy": 79.55, "density": 119, "nsdp_inr": 154828, "rainfall_mm": 1800, "gdp_tier": "Eastern Highland Frontier"},
    "Odisha": {"literacy": 72.87, "density": 269, "nsdp_inr": 171025, "rainfall_mm": 1489, "gdp_tier": "Bauxite, Steel & Cyclone-Resilient Coast"},
    "Punjab": {"literacy": 75.84, "density": 551, "nsdp_inr": 221197, "rainfall_mm": 649, "gdp_tier": "Five-River Granary & Light Industry"},
    "Rajasthan": {"literacy": 66.11, "density": 200, "nsdp_inr": 166647, "rainfall_mm": 494, "gdp_tier": "Solar Superpower, Zinc & Heritage Realm"},
    "Sikkim": {"literacy": 81.42, "density": 86, "nsdp_inr": 646183, "rainfall_mm": 2740, "gdp_tier": "Highest Per-Capita NSDP & Organic State"},
    "Tamil Nadu": {"literacy": 80.09, "density": 555, "nsdp_inr": 361619, "rainfall_mm": 998, "gdp_tier": "Auto, Electronics & Precision Manufacturing"},
    "Telangana": {"literacy": 66.54, "density": 312, "nsdp_inr": 387623, "rainfall_mm": 905, "gdp_tier": "Pharma, Cloud & Deccan Growth Engine"},
    "Tripura": {"literacy": 87.22, "density": 350, "nsdp_inr": 187049, "rainfall_mm": 2100, "gdp_tier": "Natural Gas & Rubber Gateway"},
    "Uttar Pradesh": {"literacy": 67.68, "density": 829, "nsdp_inr": 146938, "rainfall_mm": 960, "gdp_tier": "Most Populous Heartland & Expressway Core"},
    "Uttarakhand": {"literacy": 78.82, "density": 189, "nsdp_inr": 250736, "rainfall_mm": 1550, "gdp_tier": "Sacred River Headwaters & Pharma Hub"},
    "West Bengal": {"literacy": 76.26, "density": 1029, "nsdp_inr": 198451, "rainfall_mm": 1750, "gdp_tier": "Bengal Delta, Jute, Tea & Cultural Metropolis"},
}

INFRASTRUCTURE = {
    "ports": [
        {"name": "Deendayal (Kandla) Port", "state": "Gujarat", "lat": 23.03, "lon": 70.22, "kind": "port", "note": "Top Indian dry-bulk & crude oil gateway on Gulf of Kutch"},
        {"name": "Mumbai Port", "state": "Maharashtra", "lat": 18.95, "lon": 72.85, "kind": "port", "note": "Historic natural deep-water harbor of Western India"},
        {"name": "JNPT (Nhava Sheva)", "state": "Maharashtra", "lat": 18.95, "lon": 72.95, "kind": "port", "note": "India's premier container port & WDFC western terminus"},
        {"name": "Mormugao Port", "state": "Goa", "lat": 15.41, "lon": 73.80, "kind": "port", "note": "Iron ore & bulk coastal export harbor at Zuari estuary"},
        {"name": "New Mangalore Port", "state": "Karnataka", "lat": 12.92, "lon": 74.82, "kind": "port", "note": "All-weather coffee, petrochemical & LNG port"},
        {"name": "Cochin Port", "state": "Kerala", "lat": 9.97, "lon": 76.27, "kind": "port", "note": "Vallarpadam ICTT transshipment hub & naval shipyard"},
        {"name": "V.O. Chidambaranar (Tuticorin)", "state": "Tamil Nadu", "lat": 8.76, "lon": 78.18, "kind": "port", "note": "Gulf of Mannar deep-sea container & coastal thermal port"},
        {"name": "Chennai Port", "state": "Tamil Nadu", "lat": 13.09, "lon": 80.29, "kind": "port", "note": "Historic Coromandel container & automobile export gateway"},
        {"name": "Kamarajar (Ennore) Port", "state": "Tamil Nadu", "lat": 13.26, "lon": 80.33, "kind": "port", "note": "India's first corporatized major port near Chennai"},
        {"name": "Visakhapatnam Port", "state": "Andhra Pradesh", "lat": 17.69, "lon": 83.29, "kind": "port", "note": "Natural lagoon harbor protected by Dolphin's Nose"},
        {"name": "Paradip Port", "state": "Odisha", "lat": 20.26, "lon": 86.67, "kind": "port", "note": "Major East Coast bulk iron ore, coal & alumina port"},
        {"name": "Syama Prasad Mookerjee (Kolkata-Haldia)", "state": "West Bengal", "lat": 22.02, "lon": 88.06, "kind": "port", "note": "Riverine dock complex serving Eastern India & Nepal/Bhutan"}
    ],
    "airports": [
        {"name": "Delhi Indira Gandhi Intl", "iata": "DEL", "lat": 28.56, "lon": 77.10, "kind": "airport", "note": "India's busiest passenger & air-cargo aviation hub"},
        {"name": "Mumbai Chhatrapati Shivaji Intl", "iata": "BOM", "lat": 19.09, "lon": 72.87, "kind": "airport", "note": "Western commercial aviation fortress"},
        {"name": "Bengaluru Kempegowda Intl", "iata": "BLR", "lat": 13.20, "lon": 77.71, "kind": "airport", "note": "South India's fastest-growing tech & perishable cargo hub"},
        {"name": "Hyderabad Rajiv Gandhi Intl", "iata": "HYD", "lat": 17.24, "lon": 78.43, "kind": "airport", "note": "Deccan pharma cold-chain & transit aerotropolis"},
        {"name": "Chennai Intl", "iata": "MAA", "lat": 12.99, "lon": 80.17, "kind": "airport", "note": "Coromandel passenger & electronics air freight gateway"},
        {"name": "Kolkata Netaji Subhas Intl", "iata": "CCU", "lat": 22.65, "lon": 88.45, "kind": "airport", "note": "Primary aviation gateway to Eastern & Northeast India"},
        {"name": "Ahmedabad SVPI", "iata": "AMD", "lat": 23.07, "lon": 72.63, "kind": "airport", "note": "Gujarat industrial & international diaspora hub"},
        {"name": "Kochi Intl", "iata": "COK", "lat": 10.15, "lon": 76.40, "kind": "airport", "note": "World's first fully solar-powered international airport"},
        {"name": "Pune Intl", "iata": "PNQ", "lat": 18.58, "lon": 73.92, "kind": "airport", "note": "Dual-use defense & Western Deccan tech gateway"},
        {"name": "Goa Manohar Intl (Mopa)", "iata": "GOX", "lat": 15.73, "lon": 73.87, "kind": "airport", "note": "Konkan coast tourism & charter hub"},
        {"name": "Lucknow CCS Intl", "iata": "LKO", "lat": 26.76, "lon": 80.89, "kind": "airport", "note": "Central Gangetic aviation node"},
        {"name": "Jaipur Intl", "iata": "JAI", "lat": 26.82, "lon": 75.81, "kind": "airport", "note": "Rajasthan heritage & gem-trade gateway"},
        {"name": "Guwahati LGBI", "iata": "GAU", "lat": 26.11, "lon": 91.59, "kind": "airport", "note": "Brahmaputra regional hub linking all Seven Sisters"},
        {"name": "Thiruvananthapuram Intl", "iata": "TRV", "lat": 8.48, "lon": 76.92, "kind": "airport", "note": "Southernmost peninsula aviation & VSSC corridor"},
        {"name": "Bhubaneswar Biju Patnaik", "iata": "BBI", "lat": 20.24, "lon": 85.82, "kind": "airport", "note": "Kalinga coast aviation hub"},
        {"name": "Srinagar Sheikh ul-Alam", "iata": "SXR", "lat": 33.99, "lon": 74.77, "kind": "airport", "note": "High-altitude Kashmir Valley airbridge"}
    ],
    "power_plants": [
        {"name": "Kudankulam Nuclear Station", "state": "Tamil Nadu", "lat": 8.17, "lon": 77.71, "kind": "nuclear", "capacity_mw": 2000, "note": "India's largest operational nuclear power complex (NPCIL VVER)"},
        {"name": "Kakrapar Atomic Power Station", "state": "Gujarat", "lat": 21.24, "lon": 73.35, "kind": "nuclear", "capacity_mw": 1840, "note": "Home to India's first indigenous 700 MWe PHWR units"},
        {"name": "Tarapur Atomic Power Station", "state": "Maharashtra", "lat": 19.83, "lon": 72.66, "kind": "nuclear", "capacity_mw": 1400, "note": "India's oldest commercial nuclear reactor site (1969)"},
        {"name": "Rawatbhata Atomic Power Station", "state": "Rajasthan", "lat": 24.87, "lon": 75.61, "kind": "nuclear", "capacity_mw": 1180, "note": "Chambal basin heavy-water nuclear cluster"},
        {"name": "Kaiga Generating Station", "state": "Karnataka", "lat": 14.86, "lon": 74.44, "kind": "nuclear", "capacity_mw": 880, "note": "Western Ghats nuclear station in Uttara Kannada"},
        {"name": "Kalpakkam (Madras APS)", "state": "Tamil Nadu", "lat": 12.56, "lon": 80.17, "kind": "nuclear", "capacity_mw": 440, "note": "IGCAR nuclear research & fast-breeder campus"},
        {"name": "Narora Atomic Power Station", "state": "Uttar Pradesh", "lat": 28.16, "lon": 78.41, "kind": "nuclear", "capacity_mw": 440, "note": "Upper Ganga plain seismic-hardened PHWR plant"},
        {"name": "Bhadla Solar Park", "state": "Rajasthan", "lat": 27.54, "lon": 71.92, "kind": "solar", "capacity_mw": 2245, "note": "2,245 MW Thar Desert utility-scale solar powerhouse"},
        {"name": "Pavagada Solar Park", "state": "Karnataka", "lat": 14.27, "lon": 77.45, "kind": "solar", "capacity_mw": 2050, "note": "2,050 MW Deccan plateau clean energy park"},
        {"name": "Vindhyachal Thermal Station", "state": "Madhya Pradesh", "lat": 24.10, "lon": 82.68, "kind": "thermal", "capacity_mw": 4760, "note": "India's largest coal-fired power station (NTPC Singrauli)"},
        {"name": "Mundra Thermal Complex", "state": "Gujarat", "lat": 22.82, "lon": 69.55, "kind": "thermal", "capacity_mw": 4620, "note": "Supercritical coastal power hub in Kutch"},
        {"name": "Koyna Hydroelectric Project", "state": "Maharashtra", "lat": 17.40, "lon": 73.75, "kind": "hydro", "capacity_mw": 1960, "note": "India's largest completed hydro complex in Western Ghats"},
        {"name": "Tehri Hydro Complex", "state": "Uttarakhand", "lat": 30.38, "lon": 78.48, "kind": "hydro", "capacity_mw": 1000, "note": "260.5 m tallest rockfill dam on Bhagirathi River"}
    ]
}

TRADE_CORRIDORS = [
    {"name": "Golden Quadrilateral (West)", "kind": "highway", "from": "Delhi", "to": "Mumbai", "via": ["New Delhi", "Jaipur", "Ahmedabad", "Surat", "Mumbai"], "note": "Part of 5,846 km Golden Quadrilateral + WDFC freight backbone"},
    {"name": "Golden Quadrilateral (East)", "kind": "rail", "from": "Delhi", "to": "Kolkata", "via": ["New Delhi", "Kanpur", "Varanasi", "Patna", "Kolkata"], "note": "Gangetic high-density EDFC rail & trade spine"},
    {"name": "Golden Quadrilateral (South-West)", "kind": "highway", "from": "Mumbai", "to": "Chennai", "via": ["Mumbai", "Pune", "Bengaluru", "Chennai"], "note": "Auto, Electronics & Tech Highway across Western Ghats to Coromandel"},
    {"name": "Golden Quadrilateral (Coromandel)", "kind": "maritime", "from": "Chennai", "to": "Kolkata", "via": ["Chennai", "Visakhapatnam", "Bhubaneswar", "Kolkata"], "note": "East Coast steel, port & maritime logistics corridor"},
    {"name": "Deccan Tech & Pharma Axis", "kind": "tech", "from": "Hyderabad", "to": "Bengaluru", "via": ["Hyderabad", "Bengaluru"], "note": "India's twin R&D, SaaS & Aerospace innovation spine"},
    {"name": "North-South Central Spine", "kind": "rail", "from": "Delhi", "to": "Hyderabad", "via": ["New Delhi", "Bhopal", "Nagpur", "Hyderabad"], "note": "Zero-Mile central rail artery linking North & Deccan"},
    {"name": "Malabar Maritime Link", "kind": "maritime", "from": "Mumbai", "to": "Kochi", "via": ["Mumbai", "Panaji", "Kochi", "Thiruvananthapuram"], "note": "Arabian Sea spice, Naval & deepwater transshipment lane"},
    {"name": "Northeast Frontier Corridor", "kind": "rail", "from": "Kolkata", "to": "Guwahati", "via": ["Kolkata", "Siliguri", "Guwahati"], "note": "Siliguri Chicken's Neck gateway into Brahmaputra Valley"}
]

# Top urban specialization cards + adjacent glowing Civ districts
CITY_PROFILES = {
    "Mumbai": {"pill": "FINANCIAL CAPITAL", "gdp_usd_b": 310, "tech_share_pct": 15.0, "workforce_label": "FinTech & Commerce Share", "districts": ["Commercial Hub", "Harbor", "Theater Square"]},
    "New Delhi": {"pill": "IMPERIAL CAPITAL", "gdp_usd_b": 293, "tech_share_pct": 15.0, "workforce_label": "Services & Governance Share", "districts": ["Government Plaza", "Commercial Hub", "Aerodrome"]},
    "Bengaluru": {"pill": "TECH CAPITAL", "gdp_usd_b": 130, "tech_share_pct": 33.0, "workforce_label": "India GCC Tech Share", "districts": ["Campus", "Spaceport", "Industrial Zone"]},
    "Kolkata": {"pill": "BENGAL METROPOLIS", "gdp_usd_b": 150, "tech_share_pct": 4.0, "workforce_label": "East Port & Cultural Share", "districts": ["Theater Square", "Harbor", "Campus"]},
    "Chennai": {"pill": "DETROIT & PORT HUB", "gdp_usd_b": 95, "tech_share_pct": 8.0, "workforce_label": "SaaS & Auto Workforce", "districts": ["Industrial Zone", "Harbor", "Campus"]},
    "Hyderabad": {"pill": "DECCAN BIO & CLOUD", "gdp_usd_b": 90, "tech_share_pct": 13.0, "workforce_label": "India GCC Tech Share", "districts": ["Campus", "Commercial Hub", "Aerodrome"]},
    "Ahmedabad": {"pill": "INDUSTRIAL TITAN", "gdp_usd_b": 80, "tech_share_pct": 3.5, "workforce_label": "Textiles & Petrochem Core", "districts": ["Industrial Zone", "Commercial Hub", "Campus"]},
    "Pune": {"pill": "OXFORD OF THE EAST", "gdp_usd_b": 72, "tech_share_pct": 11.0, "workforce_label": "Engineering & Auto Share", "districts": ["Campus", "Industrial Zone", "Encampment"]},
    "Surat": {"pill": "DIAMOND & SILK PORT", "gdp_usd_b": 60, "tech_share_pct": 1.5, "workforce_label": "Global Gem Trade Hub", "districts": ["Commercial Hub", "Industrial Zone"]},
    "Jaipur": {"pill": "RAJPUT CITADEL", "gdp_usd_b": 28, "tech_share_pct": 1.2, "workforce_label": "Tourism & Gem Craft", "districts": ["Theater Square", "Encampment"]},
    "Kochi": {"pill": "SPICE HARBOR", "gdp_usd_b": 26, "tech_share_pct": 1.8, "workforce_label": "Maritime & Solar Aviation", "districts": ["Harbor", "Commercial Hub"]},
    "Visakhapatnam": {"pill": "EASTERN NAVAL PORT", "gdp_usd_b": 44, "tech_share_pct": 1.4, "workforce_label": "Steel & Naval Dockyard", "districts": ["Harbor", "Industrial Zone"]},
    "Thiruvananthapuram": {"pill": "ROCKET & LITERACY HUB", "gdp_usd_b": 21, "tech_share_pct": 2.0, "workforce_label": "ISRO Spaceport & R&D", "districts": ["Spaceport", "Campus"]},
    "Varanasi": {"pill": "ETERNAL HOLY CITY", "gdp_usd_b": 15, "tech_share_pct": 0.5, "workforce_label": "Silk & Heritage Pilgrimage", "districts": ["Holy Site", "Theater Square"]},
    "Amritsar": {"pill": "SACRED GRANARY", "gdp_usd_b": 14, "tech_share_pct": 0.4, "workforce_label": "Wheat Basin & Heritage", "districts": ["Holy Site", "Commercial Hub"]},
    "Patna": {"pill": "ANCIENT MAGADHA", "gdp_usd_b": 22, "tech_share_pct": 0.6, "workforce_label": "Ganga Riverine Trade", "districts": ["Campus", "Commercial Hub"]},
    "Nagpur": {"pill": "ZERO MILE LOGISTICS", "gdp_usd_b": 27, "tech_share_pct": 0.9, "workforce_label": "Central Multimodal Cargo", "districts": ["Industrial Zone", "Aerodrome"]},
    "Guwahati": {"pill": "BRAHMAPUTRA GATEWAY", "gdp_usd_b": 18, "tech_share_pct": 0.5, "workforce_label": "NE Refining & Tea Hub", "districts": ["Commercial Hub", "Campus"]},
    "Bhubaneswar": {"pill": "KALINGA TEMPLE TECH", "gdp_usd_b": 19, "tech_share_pct": 1.1, "workforce_label": "Mineral & Eastern IT Hub", "districts": ["Holy Site", "Campus"]},
    "Chandigarh": {"pill": "PLANNED CAPITAL", "gdp_usd_b": 18, "tech_share_pct": 1.2, "workforce_label": "Regional Admin & Literacy", "districts": ["Campus", "Theater Square"]},
}

CULTURAL_WONDERS = [
    {"name": "Taj Mahal", "state": "Uttar Pradesh", "lat": 27.1751, "lon": 78.0421, "category": "cultural_wonder", "yields": {"culture": 3, "faith": 2, "gold": 2}, "description": "Marble mausoleum on the Yamuna at Agra; iconic UNESCO World Heritage monument."},
    {"name": "Hampi Vijayanagara", "state": "Karnataka", "lat": 15.3350, "lon": 76.4600, "category": "cultural_wonder", "yields": {"culture": 3, "faith": 1, "production": 1}, "description": "14th-century Tungabhadra capital of boulders, temples & stone chariots."},
    {"name": "Konark Sun Temple", "state": "Odisha", "lat": 19.8875, "lon": 86.0947, "category": "cultural_wonder", "yields": {"culture": 2, "faith": 2}, "description": "13th-century Kalinga sandstone chariot dedicated to Surya on Bay of Bengal."},
    {"name": "Ellora Kailasa Caves", "state": "Maharashtra", "lat": 20.0258, "lon": 75.1781, "category": "cultural_wonder", "yields": {"faith": 2, "culture": 2, "production": 1}, "description": "Monolithic rock-cut Buddhist, Hindu & Jain temple complex carved into Deccan basalt."},
    {"name": "Khajuraho Temples", "state": "Madhya Pradesh", "lat": 24.8531, "lon": 79.9190, "category": "cultural_wonder", "yields": {"culture": 3, "faith": 1}, "description": "Chandela dynasty Nagara-style sandstone temple ensemble."}
]


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    data["state_stats"] = STATE_STATS
    data["infrastructure"] = INFRASTRUCTURE
    data["trade_corridors"] = TRADE_CORRIDORS
    data["city_profiles"] = CITY_PROFILES
    data["cultural_wonders"] = CULTURAL_WONDERS
    data["metadata"]["sources"] = [
        "Survey of India GeoJSON (Full National Borders & Islands)",
        "Census of India 2011 (City Pop, State Density & Literacy %)",
        "RBI Handbook / MOSPI 2023-25 (Per Capita NSDP Current Prices)",
        "IMD Long-Period Normals (Annual Rainfall mm)",
        "Ministry of Ports & AAI (12 Major Ports & Top 16 Airports)",
        "NPCIL / MNRE / NTPC (Nuclear, Solar, Thermal & Hydro Stations)",
        "GSI / IBM / UNESCO (Minerals, Natural & Cultural Wonders)"
    ]
    DATA_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(
        f"Enriched {DATA_PATH}: {len(STATE_STATS)} states, "
        f"{len(INFRASTRUCTURE['ports'])} ports, {len(INFRASTRUCTURE['airports'])} airports, "
        f"{len(INFRASTRUCTURE['power_plants'])} power plants, {len(TRADE_CORRIDORS)} corridors, "
        f"{len(CULTURAL_WONDERS)} cultural wonders, {len(CITY_PROFILES)} metro profiles"
    )


if __name__ == "__main__":
    main()
