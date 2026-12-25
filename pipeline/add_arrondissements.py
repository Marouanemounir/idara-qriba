"""Trips from the 41 arrondissements of the six big cities. Idempotent.

Run last (after build_distances.py and add_national_courts.py), with OSRM on port 5000.
- Starting point: district of the same name in OpenStreetMap, else the public place closest to all the others inside the boundary.
- Local desks (civil status, caïdat): only those inside the arrondissement, scope "arrondissement". None there = unknown.
- Court: the one of the city. Other offices: nearest in the province, as for the communes.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import yaml

from build_processed import KEY, NOT_A_DESK
from names import norm
from test_routing import P, ROOT, hav, table

LOCAL = ("commune", "autorite_locale")
PLACES = {"suburb": 0, "quarter": 1, "neighbourhood": 2}


def points(a: gpd.GeoDataFrame, o: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """A boundary can be large and half empty: its middle is not where people live, the public places are."""
    p = gpd.read_parquet(ROOT / "data/interim/osm_places.parquet")
    j = gpd.sjoin(p[p.place.isin(PLACES)], a[["code", "nom_affiche", "geometry"]], predicate="within")
    same = [any(isinstance(x, str) and norm(x) and norm(x) == norm(n) for x in (f, m)) for f, m, n in zip(j.name_fr, j["name"], j.nom_affiche)]
    j = j[same].assign(r=lambda d: d.place.map(PLACES)).sort_values(["r", "osm_id"]).drop_duplicates("code").set_index("code").geometry
    s = gpd.sjoin(o[o.coord.eq("valide")][["lon", "lat", "geometry"]], a.loc[~a.code.isin(j.index), ["code", "geometry"]], predicate="within")
    mid = {}
    for code, x in s.groupby("code"):
        xy = x[["lon", "lat"]].to_numpy(float)
        mid[code] = x.geometry.iloc[int(hav(xy, xy).sum(axis=1).argmin())]
    a = a.assign(source_point=["lieu OSM homonyme" if c in j.index else "centre des services publics de l'arrondissement (hypothèse)" for c in a.code])
    pt = [j[c] if c in j.index else mid[c] for c in a.code]
    return a.assign(lon=[p.x for p in pt], lat=[p.y for p in pt])


def local_desks(o: gpd.GeoDataFrame, a: gpd.GeoDataFrame, aliases: dict) -> pd.DataFrame:
    """Desks inside each boundary, without those named after another arrondissement or the city hall."""
    j = gpd.sjoin(o[o.type_guichet.isin(LOCAL)][["ligne", "nom_fr", "type_guichet", "geometry"]], a[["code", "nom_affiche", "ville", "geometry"]], predicate="within")
    names = {c: {norm(x) for x in [n, *(str(y) for y in aliases.get(c, []))]} - {""} for c, n in zip(a.code, a.nom_affiche)}
    city_of = dict(zip(a.code, a.ville))
    keep = []
    for r in j.itertuples():
        n = norm(r.nom_fr)
        others = {x for c, xs in names.items() if city_of[c] == r.ville and c != r.code for x in xs if len(x) >= 4} - names[r.code]
        hall = n == norm(r.ville)
        keep.append(not hall and (any(x in n for x in names[r.code]) or not any(x in n for x in others)))
    return j[keep]


if __name__ == "__main__":
    c = gpd.read_parquet(P / "communes.parquet")
    city = c[c.niveau.eq("commune")].set_index("code").nom_affiche
    a = c[c.niveau.eq("arrondissement")].reset_index(drop=True)
    a["ville"] = a.parent.map(city)
    o = gpd.read_parquet(P / "guichets.parquet")
    a = points(a, o)
    o = o[o.coord.eq("valide") & o.type_guichet.isin(KEY) & ~o.nom_fr.str.contains(NOT_A_DESK, case=False)].reset_index(drop=True)
    d = pd.read_parquet(P / "distances.parquet")
    d = d[~d.code.isin(a.code)]
    court = d[d.type_guichet.eq("tribunal") & d.portee.eq("ressort")].set_index("code").ligne_guichet
    aliases = {str(k): v for k, v in yaml.safe_load((ROOT / "config/arrondissements.yaml").read_text(encoding="utf-8")).items()}
    desks = local_desks(o, a, aliases)
    A, B = a[["lon", "lat"]].to_numpy(float), o[["lon", "lat"]].to_numpy(float)
    T, D, snap, _ = table(A, B)
    V, rows = hav(A, B), []
    # Courts of appeal are not the first-instance entry point
    first = ~(o.type_guichet.eq("tribunal") & ~o.nom_fr.str.contains("instance", case=False)).to_numpy()

    def add(i, kind, scope, k):
        k = k[np.isfinite(T[i, k])]
        if len(k):
            j = k[np.argmin(T[i, k])]
            rows.append((a.code[i], kind, scope, int(o.ligne[j]), o.nom_fr[j], o.province[j], T[i, j], D[i, j], V[i, j], snap[i], a.source_point[i]))

    for i in range(len(a)):
        for kind in KEY:
            same = o.type_guichet.eq(kind).to_numpy() & first
            if kind in LOCAL:
                mine = desks[desks.code.eq(a.code[i]) & desks.type_guichet.eq(kind)]
                add(i, kind, "arrondissement", np.where(o.ligne.isin(mine.ligne))[0])
                continue
            add(i, kind, "pays", np.where(same)[0])
            add(i, kind, "province", np.where(same & o.province.eq(a.province[i]).to_numpy())[0])
        if a.parent[i] in court.index:
            add(i, "tribunal", "ressort", np.where(o.ligne.eq(court[a.parent[i]]))[0])
    new = pd.DataFrame(rows, columns=d.columns)
    pd.concat([d, new], ignore_index=True).to_parquet(P / "distances.parquet")
    print(len(a), "arrondissements,", len(new), "trips;", a.source_point.value_counts().to_dict())
    print("without a known desk:", {k: sorted(set(a.nom_affiche) - set(a.set_index("code").nom_affiche[new[new.type_guichet.eq(k)].code])) for k in LOCAL})
    print(new.merge(a[["code", "nom_affiche"]], on="code").query("portee == 'arrondissement' and type_guichet == 'commune'")[["nom_affiche", "guichet", "minutes", "route_km"]].round(1).to_string())
