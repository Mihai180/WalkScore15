"""Colectarea, prelucrarea și importarea punctelor de interes din OpenStreetMap (T14 / F18).

Pași:
  1. descarcă din Overpass API obiectivele din București pentru cele 5 categorii;
  2. le transformă în GeoJSON (puncte; pentru clădiri/parcuri se folosește centrul geometriei),
     cu nume implicit pentru obiectivele fără nume și eliminarea duplicatelor apropiate;
  3. salvează fișierul GeoJSON (implicit data/pois_osm.geojson);
  4. le importă în tabela points_of_interest (source = 'osm'), într-o singură tranzacție.

Rulare (din folderul backend, cu .venv activat):
  python -m scripts.import_osm                    # descarcă + salvează + importă
  python -m scripts.import_osm --dry-run          # doar descarcă și salvează GeoJSON-ul
  python -m scripts.import_osm --from-file data/pois_osm.geojson   # importă un fișier existent

Date © contribuitorii OpenStreetMap, licență ODbL (https://www.openstreetmap.org/copyright).
"""
import argparse
import io
import json
import math
import sys
import time
from pathlib import Path

import requests

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
USER_AGENT = "WalkScore15-osm-import/1.0"
DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "pois_osm.geojson"
SOURCE = "osm"
DEDUP_METERS = 60  # obiective cu același nume și categorie la sub 60 m sunt considerate duplicate

# Etichete OSM -> (id categorie, nume implicit). Ordinea contează: prima potrivire câștigă.
CATEGORY_TAGS: list[tuple[str, str, int, str]] = [
    # 1 - Educație
    ("amenity", "kindergarten", 1, "Grădiniță"),
    ("amenity", "school", 1, "Școală"),
    ("amenity", "college", 1, "Colegiu"),
    ("amenity", "university", 1, "Universitate"),
    # 2 - Comerț
    ("shop", "supermarket", 2, "Supermarket"),
    ("shop", "convenience", 2, "Magazin alimentar"),
    ("shop", "greengrocer", 2, "Legume și fructe"),
    ("shop", "bakery", 2, "Brutărie"),
    ("shop", "butcher", 2, "Măcelărie"),
    ("amenity", "marketplace", 2, "Piață"),
    # 3 - Recreere
    ("leisure", "park", 3, "Parc"),
    ("leisure", "garden", 3, "Grădină"),
    ("leisure", "playground", 3, "Loc de joacă"),
    # 4 - Sănătate
    ("amenity", "hospital", 4, "Spital"),
    ("amenity", "clinic", 4, "Clinică"),
    ("amenity", "doctors", 4, "Cabinet medical"),
    ("amenity", "pharmacy", 4, "Farmacie"),
    # 5 - Transport public
    ("station", "subway", 5, "Stație de metrou"),
    ("railway", "tram_stop", 5, "Stație de tramvai"),
    ("highway", "bus_stop", 5, "Stație de autobuz"),
]


def build_query() -> str:
    """Interogarea Overpass: toate obiectivele din aria administrativă București."""
    by_key: dict[str, list[str]] = {}
    for key, value, _, _ in CATEGORY_TAGS:
        by_key.setdefault(key, []).append(value)
    selectors = "\n".join(
        f'  nwr["{key}"~"^({"|".join(values)})$"](area.b);' for key, values in by_key.items()
    )
    return (
        "[out:json][timeout:180];\n"
        'area["name"="București"]["boundary"="administrative"]["admin_level"="4"]->.b;\n'
        f"(\n{selectors}\n);\n"
        "out center tags;"
    )


def fetch_overpass(query: str, rounds: int = 4) -> list[dict]:
    """Serverele publice Overpass sunt des ocupate (429/502/504): se reîncearcă pe rând
    fiecare server, cu pauză dublată după fiecare rundă (backoff exponențial)."""
    last_error = None
    wait = 15
    for round_no in range(1, rounds + 1):
        for url in OVERPASS_URLS:
            try:
                print(f"Overpass: {url} (runda {round_no})...", flush=True)
                res = requests.post(url, data={"data": query}, timeout=240,
                                    headers={"User-Agent": USER_AGENT})
                if res.status_code != 200:
                    last_error = f"HTTP {res.status_code}: {res.text[:120].strip()}"
                    print(f"  {last_error}")
                    continue
                return res.json()["elements"]
            except (requests.RequestException, ValueError, KeyError) as exc:
                last_error = exc
                print(f"  {exc}")
        if round_no < rounds:
            print(f"  aștept {wait} s...", flush=True)
            time.sleep(wait)
            wait *= 2
    raise RuntimeError(f"Overpass API indisponibil: {last_error}")


def classify(tags: dict) -> tuple[int, str] | None:
    """Categoria obiectivului sau None dacă nu e un serviciu public relevant."""
    if tags.get("access") in ("private", "no"):
        return None
    # leisure=garden fără nume = de obicei grădini private / spații verzi ornamentale
    if tags.get("leisure") == "garden" and not tags.get("name"):
        return None
    for key, value, category_id, default_name in CATEGORY_TAGS:
        if tags.get(key) == value:
            return category_id, default_name
    return None


def element_point(el: dict) -> tuple[float, float] | None:
    if "lon" in el and "lat" in el:
        return el["lon"], el["lat"]
    if "center" in el:
        return el["center"]["lon"], el["center"]["lat"]
    return None


def build_address(tags: dict) -> str | None:
    street, number = tags.get("addr:street"), tags.get("addr:housenumber")
    if street and number:
        return f"{street} {number}"[:255]
    address = street or tags.get("addr:full")
    return address[:255] if address else None


def distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distanța aproximativă (equirectangulară) în metri – suficientă la scară de oraș."""
    lat = math.radians((a[1] + b[1]) / 2)
    dx = math.radians(b[0] - a[0]) * math.cos(lat)
    dy = math.radians(b[1] - a[1])
    return 6_371_000 * math.hypot(dx, dy)


def to_features(elements: list[dict]) -> list[dict]:
    """Elemente Overpass -> GeoJSON Features (fără duplicate)."""
    features: list[dict] = []
    kept: dict[tuple[int, str], list[tuple[float, float]]] = {}
    seen_ids: set[str] = set()
    for el in elements:
        osm_id = f"{el['type']}/{el['id']}"
        tags = el.get("tags") or {}
        match = classify(tags)
        point = element_point(el)
        if not match or not point or osm_id in seen_ids:
            continue
        seen_ids.add(osm_id)
        category_id, default_name = match
        name = (tags.get("name:ro") or tags.get("name") or "").strip()

        # Același obiectiv cartografiat de mai multe ori (ex. nod + clădire, stație pe ambele sensuri)
        if name:
            key = (category_id, name.lower())
            if any(distance_m(point, p) < DEDUP_METERS for p in kept.get(key, [])):
                continue
            kept.setdefault(key, []).append(point)

        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(point[0], 7), round(point[1], 7)]},
            "properties": {
                "osm_id": osm_id,
                "category_id": category_id,
                "name": (name or default_name)[:255],
                "address": build_address(tags),
            },
        })
    return features


def save_geojson(features: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    collection = {
        "type": "FeatureCollection",
        "attribution": "© OpenStreetMap contributors, ODbL",
        "features": features,
    }
    path.write_text(json.dumps(collection, ensure_ascii=False), encoding="utf-8")


def load_geojson(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("type") != "FeatureCollection":
        raise ValueError(f"{path} nu este un GeoJSON FeatureCollection")
    return data["features"]


def import_features(features: list[dict], database_url: str, keep_seed: bool) -> int:
    """Înlocuiește punctele importate anterior din OSM (și, implicit, pe cele de test 'seed').
    Punctele adăugate de administrator (alte surse) nu sunt atinse."""
    import psycopg

    sources = [SOURCE] if keep_seed else [SOURCE, "seed"]
    buf = io.StringIO()
    for f in features:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        row = [str(p["category_id"]), p["name"], p.get("address") or None,
               f"SRID=4326;POINT({lon} {lat})", SOURCE]
        buf.write("\t".join(_copy_escape(v) for v in row) + "\n")

    with psycopg.connect(database_url, connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM categories")
        known = {r[0] for r in cur.fetchall()}
        missing = {f["properties"]["category_id"] for f in features} - known
        if missing:
            raise RuntimeError(f"Categorii lipsă în baza de date: {sorted(missing)} (rulați seed.sql)")
        cur.execute("DELETE FROM points_of_interest WHERE source = ANY(%s)", (sources,))
        print(f"Șterse {cur.rowcount} puncte vechi (surse: {', '.join(sources)})")
        with cur.copy("COPY points_of_interest (category_id, name, address, location, source) "
                      "FROM STDIN") as copy:
            copy.write(buf.getvalue())
        cur.execute("ANALYZE points_of_interest")
    return len(features)


def _copy_escape(value: str | None) -> str:
    if value is None:
        return r"\N"
    return (value.replace("\\", "\\\\").replace("\t", " ").replace("\n", " ").replace("\r", " "))


def summary(features: list[dict]) -> str:
    counts: dict[int, int] = {}
    for f in features:
        counts[f["properties"]["category_id"]] = counts.get(f["properties"]["category_id"], 0) + 1
    names = {1: "Educație", 2: "Comerț", 3: "Recreere", 4: "Sănătate", 5: "Transport public"}
    return ", ".join(f"{names.get(k, k)}: {v}" for k, v in sorted(counts.items()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-file", type=Path, help="importă un GeoJSON existent (fără Overpass)")
    parser.add_argument("--output", type=Path, default=DEFAULT_FILE, help="unde se salvează GeoJSON-ul")
    parser.add_argument("--dry-run", action="store_true", help="nu scrie în baza de date")
    parser.add_argument("--keep-seed", action="store_true", help="păstrează punctele de test din seed.sql")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # diacritice în consola Windows

    if args.from_file:
        features = load_geojson(args.from_file)
        print(f"Citite {len(features)} puncte din {args.from_file}")
    else:
        elements = fetch_overpass(build_query())
        features = to_features(elements)
        save_geojson(features, args.output)
        print(f"Overpass: {len(elements)} elemente -> {len(features)} puncte, salvate în {args.output}")
    print(f"Pe categorii: {summary(features)}")

    if args.dry_run:
        return 0

    from app.config import Config
    if not Config.DATABASE_URL:
        print("DATABASE_URL nu este setat în backend/.env", file=sys.stderr)
        return 1
    n = import_features(features, Config.DATABASE_URL, args.keep_seed)
    print(f"[OK] Importate {n} puncte de interes (source = '{SOURCE}')")
    return 0


if __name__ == "__main__":
    sys.exit(main())
