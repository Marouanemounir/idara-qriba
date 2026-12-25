"""Attach coordinates and OSM boundaries to the 1,503 HCP communes, then assign guichets to communes spatially.

Geolocation order (geo_source):
1. osm_contour   : OSM admin_level=8 boundary in the same province, matched by French then Arabic name
2. osm_lieu      : OSM place node (city/town/village) in the same province, same name
3. siege_commune : median of Géoportail offices typed "commune" that name-matched this commune
Approximate name matches are kept but flagged geo_a_valider=True; they are never silent.
Manual decisions in data/manual/communes_validees.csv (accepter / rejeter) override the automatic match.
"""
import json

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

from common import INTERIM, PROCESSED, ROOT, match_names, norm_ar, norm_fr

# Verified spelling differences between OSM and HCP province names (same territorial unit).
PROVINCE_ALIASES = {"El Kelâat Es-Sraghna": "El Kelâa Des-Sraghna"}
PROV_PREFIX = r"^(Province|Préfecture|Prefecture|Pr[ée]fecture d'arrondissements?)\s+(de la |de l'|des |du |de |d'|d’)?"


def load_decisions():
    path = ROOT / "data" / "manual" / "communes_validees.csv"
    if not path.exists():
        return pd.DataFrame(columns=["code", "osm_id", "decision"])
    d = pd.read_csv(path, dtype=str, encoding="utf-8")
    bad = set(d.decision) - {"accepter", "rejeter"}
    if bad:
        raise ValueError(f"unknown decision in {path.name}: {bad}")
    return d


def load_osm():
    fc = json.load(open(INTERIM / "osm_admin_areas.geojson", encoding="utf-8"))
    rows = []
    for f in fc["features"]:
        p = dict(f["properties"])
        p["geometry"] = shape(f["geometry"])
        rows.append(p)
    return pd.DataFrame(rows)


def main():
    com = pd.read_parquet(INTERIM / "communes_base.parquet")
    osm = load_osm()

    # 1. OSM provinces (admin_level 5) -> HCP province codes, by name.
    prov_hcp = com.drop_duplicates("province_code")[["province_code", "province"]]
    op = osm[osm.admin_level == "5"].copy()
    op["pname"] = op.name_fr.where(op.name_fr != "", op.name).str.replace(PROV_PREFIX, "", regex=True).replace(PROVINCE_ALIASES)
    pm = match_names(op, prov_hcp, "pname", "province", right_key="province_code", fuzzy_min=85)
    op["province_code"] = pm.match_code.where(pm.match_method.isin(["exact", "normalise", "approche"]))
    prov_report = pm[["pname", "match_code", "match_method", "match_score"]]
    op = op.dropna(subset=["province_code"])
    ptree = STRtree(op.geometry.tolist())

    def province_of(pt):
        hits = ptree.query(pt, predicate="within")
        return op.iloc[hits[0]].province_code if len(hits) else None

    # 2. OSM communes (admin_level 8) located in a province, matched by FR name then AR name.
    oc = osm[osm.admin_level == "8"].copy().reset_index(drop=True)
    oc["province_code"] = [province_of(Point(lo, la)) for la, lo in zip(oc.lat, oc.lon)]
    oc["name_fr_eff"] = oc.name_fr.where(oc.name_fr != "", oc.name)
    oc["oid"] = oc.index
    m_fr = match_names(com, oc, "nom_fr", "name_fr_eff", block="province_code", right_key="oid")
    m_ar = match_names(com, oc, "nom_ar", "name_ar", block="province_code", right_key="oid", normaliser=norm_ar)
    pick = []
    for (_, a), (_, b) in zip(m_fr.iterrows(), m_ar.iterrows()):
        if a.match_method in ("exact", "normalise"):
            pick.append((a.match_code, f"nom_fr_{a.match_method}", False))
        elif b.match_method in ("exact", "normalise"):
            pick.append((b.match_code, f"nom_ar_{b.match_method}", False))
        elif a.match_method == "approche":
            pick.append((a.match_code, "nom_fr_approche", True))
        elif b.match_method == "approche":
            pick.append((b.match_code, "nom_ar_approche", True))
        else:
            pick.append((None, a.match_method if a.match_method == "ambigu" else b.match_method, a.match_method == "ambigu" or b.match_method == "ambigu"))
    com["osm_oid"] = [p[0] for p in pick]
    com["geo_match"] = [p[1] for p in pick]
    com["geo_a_valider"] = [p[2] for p in pick]

    # Manual decisions: an accepted OSM boundary replaces the automatic pick; a rejected one is dropped.
    oid_of = {f"{t}/{i}": o for t, i, o in zip(oc.osm_type, oc.osm_id, oc.oid)}
    for d in load_decisions().itertuples():
        idx = com.index[com.code == d.code]
        if idx.empty:
            raise ValueError(f"commune {d.code} not found")
        if d.decision == "accepter":
            if d.osm_id not in oid_of:
                raise ValueError(f"{d.osm_id} not found in OSM extract")
            com.loc[idx, ["osm_oid", "geo_match", "geo_a_valider"]] = [oid_of[d.osm_id], "validation_manuelle", False]
        else:
            com.loc[idx, ["osm_oid", "geo_match", "geo_a_valider"]] = [None, "rejet_manuel", False]
    # One OSM polygon must not serve two communes: keep the best, flag the others.
    dup = com.osm_oid.notna() & com.duplicated("osm_oid", keep=False)
    com.loc[dup & com.geo_a_valider, "osm_oid"] = None
    dup = com.osm_oid.notna() & com.duplicated("osm_oid", keep=False)
    com.loc[dup, ["osm_oid", "geo_match", "geo_a_valider"]] = [None, "conflit_polygone", True]

    by_oid = oc.set_index("oid")
    com["geometrie_disponible"] = com.osm_oid.notna()
    com["lat"] = com.osm_oid.map(lambda o: by_oid.lat.get(int(o)) if pd.notna(o) else np.nan)
    com["lon"] = com.osm_oid.map(lambda o: by_oid.lon.get(int(o)) if pd.notna(o) else np.nan)
    com["osm_id"] = com.osm_oid.map(lambda o: f"{by_oid.osm_type.get(int(o))}/{by_oid.osm_id.get(int(o))}" if pd.notna(o) else None)
    com["geo_source"] = np.where(com.geometrie_disponible, "osm_contour", None)

    # 3. Fallback: OSM place nodes within the province, exact/normalised name only.
    places = pd.read_csv(INTERIM / "osm_places.csv", dtype={"osm_id": str})
    places["province_code"] = [province_of(Point(lo, la)) for la, lo in zip(places.lat, places.lon)]
    places["name_eff"] = places.name_fr.where(places.name_fr.notna() & (places.name_fr != ""), places.name)
    places["pid"] = places.index
    todo = com[com.lat.isna()]
    if not todo.empty:
        mp = match_names(todo, places, "nom_fr", "name_eff", block="province_code", right_key="pid", fuzzy_min=101)
        for idx, r in mp[mp.match_method.isin(["exact", "normalise"])].iterrows():
            pl = places.loc[int(r.match_code)]
            com.loc[idx, ["lat", "lon", "geo_source", "geo_match", "osm_id"]] = [pl.lat, pl.lon, "osm_lieu", f"lieu_{r.match_method}", f"node/{pl.osm_id}"]

    # 4. Fallback: Géoportail offices typed "commune" whose commune name matched.
    g = pd.read_parquet(INTERIM / "guichets_base.parquet")
    seats = g[(g.type_guichet == "commune") & g.geolocalise & g.commune_match_nom.isin(["exact", "normalise"])]
    med = seats.groupby("commune_code_nom")[["lat", "lon"]].median()
    for idx in com.index[com.lat.isna()]:
        c = com.at[idx, "code"]
        if c in med.index:
            com.loc[idx, ["lat", "lon", "geo_source", "geo_match"]] = [med.at[c, "lat"], med.at[c, "lon"], "siege_commune", "nom_bureau_commune"]
    com["geo_etiquette"] = com.geo_source.map({"osm_contour": "calcule", "osm_lieu": "calcule", "siege_commune": "calcule"}).fillna("indisponible")
    com.loc[com.geo_a_valider & com.lat.notna(), "geo_etiquette"] = "hypothese"

    # 5. Light GeoJSON of matched commune boundaries.
    feats = []
    for _, r in com[com.geometrie_disponible].iterrows():
        geom = shapely.set_precision(by_oid.geometry[int(r.osm_oid)].simplify(0.004, preserve_topology=True), 0.0001)
        feats.append({"type": "Feature", "properties": {"code": r.code, "nom_fr": r.nom_fr, "a_valider": bool(r.geo_a_valider)},
                      "geometry": shapely.geometry.mapping(geom)})
    with open(PROCESSED / "communes.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False, separators=(",", ":"))

    # 6. Guichets: commune by point-in-polygon when the point falls in a matched polygon, else by name.
    poly = com[com.geometrie_disponible]
    ctree = STRtree([by_oid.geometry[int(o)] for o in poly.osm_oid])
    codes = poly.code.tolist()
    spatial = []
    for la, lo, ok in zip(g.lat, g.lon, g.geolocalise):
        hits = ctree.query(Point(lo, la), predicate="within") if ok else []
        spatial.append(codes[hits[0]] if len(hits) else None)
    g["commune_code_spatial"] = spatial
    g["commune_code"] = g.commune_code_spatial.fillna(g.commune_code_nom)
    g["commune_methode"] = np.where(g.commune_code_spatial.notna(), "point_dans_contour",
                                    np.where(g.commune_code_nom.notna(), "nom_" + g.commune_match_nom.fillna(""), "non_rattache"))
    g.to_parquet(INTERIM / "guichets_located.parquet", index=False)

    # Candidates for manual validation: unlocated communes and approximate matches (never applied automatically).
    from rapidfuzz import fuzz, process
    rows = []
    for _, r in com[com.lat.isna() | com.geo_a_valider].iterrows():
        cand = oc[(oc.province_code == r.province_code) & ~oc.oid.isin(com.osm_oid.dropna().astype(int)) | (oc.oid == r.osm_oid)]
        names = cand.name_fr_eff.fillna("").map(norm_fr).tolist()
        for _, score, i in process.extract(norm_fr(r.nom_fr), names, scorer=fuzz.ratio, limit=2):
            c = cand.iloc[i]
            rows.append({"code": r.code, "nom_fr_hcp": r.nom_fr, "nom_ar_hcp": r.nom_ar, "province": r.province,
                         "statut": r.geo_match, "candidat_osm": c.name_fr_eff, "candidat_osm_ar": c.name_ar,
                         "osm_id": f"{c.osm_type}/{c.osm_id}", "score_nom": round(score, 1), "lat": c.lat, "lon": c.lon})
    pd.DataFrame(rows).to_csv(ROOT / "docs" / "communes_a_valider.csv", index=False, encoding="utf-8-sig")

    com.drop(columns=["osm_oid"]).to_parquet(INTERIM / "communes_geo.parquet", index=False)
    unmatched_osm = oc[~oc.oid.isin(com.osm_oid.dropna().astype(int))][["name_fr_eff", "name_ar", "province_code", "lat", "lon", "osm_id"]]
    unmatched_osm.to_csv(INTERIM / "osm_communes_non_appariees.csv", index=False, encoding="utf-8")
    prov_report.to_csv(INTERIM / "appariement_provinces_osm.csv", index=False, encoding="utf-8")

    print("provinces OSM appariées:", prov_report.match_method.value_counts().to_dict())
    print("OSM communes sans province:", int(oc.province_code.isna().sum()))
    print("geo_match:", com.geo_match.value_counts(dropna=False).to_dict())
    print("geo_source:", com.geo_source.value_counts(dropna=False).to_dict())
    print("sans coordonnées:", int(com.lat.isna().sum()), "| à valider:", int(com.geo_a_valider.sum()))
    print("OSM communes non utilisées:", len(unmatched_osm))
    print("guichets rattachement:", g.commune_methode.value_counts().to_dict())


if __name__ == "__main__":
    main()
