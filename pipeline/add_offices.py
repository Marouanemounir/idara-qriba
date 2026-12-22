"""Add validated offices missing from the open data to guichets.parquet: courts (decree) and OpenStreetMap. Idempotent.

Run after build_processed.py and before build_distances.py. Added rows use line numbers >= 900000 (courts) and >= 910000 (OpenStreetMap).
"""
import geopandas as gpd
import pandas as pd

from test_routing import P, ROOT

BASE, BASE_OSM = 900000, 910000

if __name__ == "__main__":
    o = gpd.read_parquet(P / "guichets.parquet")
    o = o[o.ligne < BASE]
    c = pd.read_parquet(P / "communes.parquet", columns=["code", "nom_affiche", "province", "region"]).set_index("code")
    t = pd.read_csv(ROOT / "data/corrections/tribunaux_ajoutes.csv", dtype={"code_commune": str}, encoding="utf-8-sig")
    new = pd.DataFrame({
        "ligne": BASE + t.index, "nom_fr": "Tribunal de première instance " + t.siege, "nom_ar": "المحكمة الابتدائية " + t.siege_ar,
        "type_guichet": "tribunal", "lon": t.lon, "lat": t.lat, "code": t.code_commune, "coord": "valide",
        **{k: t.code_commune.map(c[k]) for k in ("nom_affiche", "province", "region")}})
    s = pd.read_csv(ROOT / "data/corrections/guichets_osm.csv", dtype={"code_commune": str}, encoding="utf-8-sig")
    new = pd.concat([new, pd.DataFrame({
        "ligne": BASE_OSM + s.index, "nom_fr": s.nom_fr, "nom_ar": s.nom_ar, "type_guichet": s.type_guichet, "lon": s.lon, "lat": s.lat,
        "code": s.code_commune, "coord": "valide", **{k: s.code_commune.map(c[k]) for k in ("nom_affiche", "province", "region")}})], ignore_index=True)
    assert new.province.notna().all()
    new = gpd.GeoDataFrame(new, geometry=gpd.points_from_xy(new.lon, new.lat), crs=o.crs) if "geometry" in o else new
    out = pd.concat([o, new], ignore_index=True)
    out["ligne"] = out.ligne.astype("int64")
    out.to_parquet(P / "guichets.parquet")
    print(len(o), "+", len(new), "=", len(out))
