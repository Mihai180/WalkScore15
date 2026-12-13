"""Conversii de geometrie între formatul ArcGIS JSON și GeoJSON / PostGIS."""
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.validation import make_valid


def _signed_area(ring: list[list[float]]) -> float:
    """Aria cu semn (formula Shoelace): > 0 sens trigonometric, < 0 sens orar."""
    return sum(x1 * y2 - x2 * y1 for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:] + ring[:1])) / 2


def arcgis_rings_to_multipolygon(rings: list[list[list[float]]]) -> MultiPolygon | None:
    """Poligon ArcGIS (rings) -> MultiPolygon shapely.

    În ArcGIS JSON inelele exterioare sunt în sens orar, iar golurile (holes) în sens trigonometric;
    fiecare gol se atașează inelului exterior care îl conține.
    """
    outers: list[list] = []
    holes: list[list] = []
    for ring in rings:
        if len(ring) < 4:
            continue
        (outers if _signed_area(ring) < 0 else holes).append([tuple(p[:2]) for p in ring])
    if not outers:
        return None

    shells = [Polygon(r) for r in outers]
    interiors: list[list] = [[] for _ in shells]
    for hole in holes:
        probe = Point(hole[0])
        for i, shell in enumerate(shells):
            if shell.contains(probe):
                interiors[i].append(hole)
                break

    polygons = [Polygon(r, interiors[i]) for i, r in enumerate(outers)]
    geom = make_valid(MultiPolygon(polygons))
    if geom.geom_type == "Polygon":
        return MultiPolygon([geom])
    if geom.geom_type == "MultiPolygon":
        return geom
    # GeometryCollection după make_valid: păstrăm doar suprafețele
    parts = [g for g in getattr(geom, "geoms", []) if g.geom_type in ("Polygon", "MultiPolygon")]
    flat = [p for g in parts for p in (g.geoms if g.geom_type == "MultiPolygon" else [g])]
    return MultiPolygon(flat) if flat else None
