"""Embed compact RLE India Civ map JSON into artifact HTML & repo index.html and verify lossless parity."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPACT_PATH = ROOT / "output" / "india_civ_compact.json"
ARTIFACT_HTML = Path(r"C:\Users\arnav\.gemini\antigravity\brain\5a138b6f-48dd-4e1c-85ad-883541bfb6d4\india_civ_map.html")
REPO_HTML = ROOT / "index.html"
PLACEHOLDER = "/*__INDIA_COMPACT_JSON__*/null"


def verify_rle_count(compact: dict) -> int:
    total = 0
    for part in compact["tile_rle"].split(";"):
        if "*" in part:
            cnt, _ = part.split("*", 1)
            total += int(cnt)
        else:
            total += 1
    expected = compact["metadata"]["grid"]["cols"] * compact["metadata"]["grid"]["rows"]
    assert total == expected, f"RLE tile mismatch: {total} != {expected}"
    return total


def main() -> None:
    compact_text = COMPACT_PATH.read_text(encoding="utf-8").strip()
    compact_obj = json.loads(compact_text)
    total_tiles = verify_rle_count(compact_obj)

    html = ARTIFACT_HTML.read_text(encoding="utf-8")
    if PLACEHOLDER in html:
        updated = html.replace(PLACEHOLDER, compact_text, 1)
    else:
        updated, n = re.subn(
            r"const COMPACT = \{.*?\};\n",
            f"const COMPACT = {compact_text};\n",
            html,
            count=1,
            flags=re.DOTALL,
        )
        assert n == 1, "Could not locate COMPACT JSON assignment in HTML"

    ARTIFACT_HTML.write_text(updated, encoding="utf-8")
    REPO_HTML.write_text(updated, encoding="utf-8")

    # Round-trip verification from written files
    for path in (ARTIFACT_HTML, REPO_HTML):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"const COMPACT = (\{.*?\});\s*\n", text, flags=re.DOTALL)
        assert m, f"Missing COMPACT JSON in {path}"
        parsed = json.loads(m.group(1))
        assert parsed == compact_obj, f"Payload mismatch in {path}"
        assert verify_rle_count(parsed) == total_tiles

    print(
        f"Verified & synced {ARTIFACT_HTML.name} and {REPO_HTML.name} "
        f"({len(updated):,} bytes, {total_tiles} hexes, 0 mismatches)"
    )


if __name__ == "__main__":
    main()
