import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML_PATH = ROOT / "index.html"
SPOTS_CSV = ROOT / "spots.csv"
RECS_CSV = ROOT / "recs.csv"


def parse_list(val: str) -> list[str]:
    if not val or not str(val).strip():
        return []
    return [p.strip() for p in re.split(r"[,、\n]+", str(val)) if p.strip()]


def parse_catch(val: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for item in parse_list(val):
        if ":" in item or "：" in item:
            k, v = re.split(r"[:：]", item, maxsplit=1)
            k = k.strip()
            if k:
                result[k] = int(float(v.strip()))
    return result


def load_spots(path: Path) -> tuple[list[dict], dict[str, tuple[float, float]]]:
    spots: list[dict] = []
    coords: dict[str, tuple[float, float]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            k = (row.get("k") or "").strip()
            if not k:
                continue
            lon = float(row["lon"])
            lat = float(row["lat"])
            spots.append({
                "k": k,
                "n": (row.get("n") or "").strip(),
                "a": (row.get("a") or "").strip(),
                "lon": lon,
                "lat": lat,
            })
            coords[k] = (lon, lat)
    return spots, coords


def load_recs(path: Path, coords: dict[str, tuple[float, float]]) -> list[dict]:
    recs: list[dict] = []
    next_id = 1
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            s_key = (row.get("s") or "").strip()
            if not s_key:
                continue

            raw_id = (row.get("id") or "").strip()
            rec_id = int(float(raw_id)) if raw_id else next_id
            next_id = max(next_id, rec_id + 1)

            def_lon, def_lat = coords.get(s_key, (0.0, 0.0))
            raw_lon = (row.get("lon") or "").strip()
            raw_lat = (row.get("lat") or "").strip()
            lon = float(raw_lon) if raw_lon else def_lon
            lat = float(raw_lat) if raw_lat else def_lat

            item: dict = {
                "id": rec_id,
                "s": s_key,
                "lon": lon,
                "lat": lat,
                "t": (row.get("t") or "").strip(),
                "note": (row.get("note") or "").strip(),
            }

            d_val = (row.get("d") or "").strip()
            if d_val:
                item["d"] = d_val

            is_memo = (row.get("memo") or "").strip() in ("1", "true", "True", "TRUE", "はい")
            if is_memo:
                item["memo"] = 1
            else:
                item["c"] = parse_catch(row.get("c") or "")

            x_list = parse_list(row.get("x") or "")
            o_list = parse_list(row.get("o") or "")
            hm_list = [int(float(v)) for v in parse_list(row.get("hm") or "")]

            if x_list:
                item["x"] = x_list
            if o_list:
                item["o"] = o_list
            if hm_list:
                item["hm"] = hm_list

            recs.append(item)
    return recs


def main():
    spots, coords = load_spots(SPOTS_CSV)
    recs = load_recs(RECS_CSV, coords)
    payload = {"spots": spots, "recs": recs}
    json_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    html_text = HTML_PATH.read_text(encoding="utf-8")
    new_html, count = re.subn(
        r"const DATA = \{.*?\};",
        lambda _: f"const DATA = {json_str};",
        html_text,
        count=1,
    )
    if count == 0:
        raise RuntimeError("index.html 内の const DATA が見つかりませんでした。")

    HTML_PATH.write_text(new_html, encoding="utf-8")
    print(f"Updated index.html: spots={len(spots)}, recs={len(recs)}")


if __name__ == "__main__":
    main()
