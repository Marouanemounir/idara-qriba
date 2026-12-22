"""Extract administrative boundaries and populated places from the Geofabrik Morocco extract.

Output (data/interim):
- osm_admin_areas.geojson : boundary=administrative areas, admin_level 4-10, simplified geometry
- osm_places.csv          : place=city/town/village/suburb nodes with names and coordinates
"""
import csv
import json
import sys
from pathlib import Path

import osmium
import shapely.wkb

ROOT = Path(__file__).resolve().parents[1]
PBF = ROOT / "data" / "raw" / "osm" / "morocco-261220.osm.pbf"
OUT = ROOT / "data" / "interim"
KEEP_TAGS = ("name", "name:fr", "name:ar", "name:en", "name:zgh", "admin_level", "ref", "ref:hcp", "wikidata", "official_name")
PLACE_TYPES = {"city", "town", "village", "suburb"}


class Handler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.wkb = osmium.geom.WKBFactory()
        self.areas = []
        self.places = []
        self.errors = 0

    def node(self, n):
        place = n.tags.get("place")
        if place in PLACE_TYPES and n.location.valid():
            self.places.append({
                "osm_id": n.id, "place": place,
                "name": n.tags.get("name", ""), "name_fr": n.tags.get("name:fr", ""), "name_ar": n.tags.get("name:ar", ""),
                "lat": n.location.lat, "lon": n.location.lon,
            })

    def area(self, a):
        if a.tags.get("boundary") != "administrative":
            return
        level = a.tags.get("admin_level")
        if level not in {"4", "5", "6", "7", "8", "9", "10"}:
            return
        try:
            geom = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        except Exception:
            self.errors += 1
            return
        props = {k.replace(":", "_"): a.tags.get(k, "") for k in KEEP_TAGS}
        props["osm_type"] = "relation" if not a.from_way() else "way"
        props["osm_id"] = a.orig_id()
        c = geom.representative_point()
        props["lat"], props["lon"] = round(c.y, 6), round(c.x, 6)
        props["area_km2_approx"] = round(geom.area * 111.32 * 111.32 * 0.85, 1)  # rough, display only
        simple = geom.simplify(0.003, preserve_topology=True)
        self.areas.append({"type": "Feature", "properties": props, "geometry": shapely.geometry.mapping(simple)})


def main():
    h = Handler()
    h.apply_file(str(PBF), locations=True, idx="flex_mem")
    with open(OUT / "osm_admin_areas.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": h.areas}, f, ensure_ascii=False)
    with open(OUT / "osm_places.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(h.places[0].keys()))
        w.writeheader()
        w.writerows(h.places)
    levels = {}
    for ft in h.areas:
        levels[ft["properties"]["admin_level"]] = levels.get(ft["properties"]["admin_level"], 0) + 1
    print("areas by admin_level:", dict(sorted(levels.items())), "| geometry errors:", h.errors, "| places:", len(h.places))


if __name__ == "__main__":
    sys.exit(main())
