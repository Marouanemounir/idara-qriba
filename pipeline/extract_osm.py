"""Extract administrative boundaries and place nodes from the Morocco OSM extract."""
import collections, pathlib
import geopandas as gpd, osmium, shapely

ROOT = pathlib.Path(__file__).resolve().parents[1]
PBF = next((ROOT / "data/raw/osm").glob("*.osm.pbf"))
OUT = ROOT / "data/interim"

if __name__ == "__main__":
    wkb = osmium.geom.WKBFactory()
    areas, places, bad = [], [], 0
    fp = osmium.FileProcessor(str(PBF)).with_areas(osmium.filter.TagFilter(("boundary", "administrative"))) \
        .with_filter(osmium.filter.KeyFilter("boundary", "place"))
    for o in fp:
        t = o.tags
        if o.is_area() and t.get("boundary") == "administrative":
            try:
                g = shapely.from_wkb(wkb.create_multipolygon(o))
            except Exception:
                bad += 1
                continue
            areas.append(dict(osm_id=o.orig_id(), level=t.get("admin_level"), name=t.get("name"), name_fr=t.get("name:fr"),
                              name_ar=t.get("name:ar"), ref=t.get("ref") or t.get("ref:HCP") or t.get("ref:MA:HCP"),
                              tags=str(dict(t))[:600], geometry=g))
        elif o.is_node() and "place" in t:
            places.append(dict(osm_id=o.id, place=t["place"], name=t.get("name"), name_fr=t.get("name:fr"),
                               name_ar=t.get("name:ar"), geometry=shapely.Point(o.location.lon, o.location.lat)))
    a, p = gpd.GeoDataFrame(areas, crs=4326), gpd.GeoDataFrame(places, crs=4326)
    a.to_parquet(OUT / "osm_admin.parquet"); p.to_parquet(OUT / "osm_places.parquet")
    print("invalid areas", bad); print(a.level.value_counts().to_string()); print(p.place.value_counts().head(12).to_string())
    print(a[a.level == "8"].head(5)[["name", "name_fr", "name_ar", "ref", "tags"]].to_string())
    print(collections.Counter(k for s in a[a.level == "8"].tags for k in eval(s, {}) if s.endswith("}")).most_common(20) if False else "")
