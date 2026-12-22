"""Competent court outside the two checked regions: decree 2.23.665, communes whose name matches exactly. Idempotent.

Run after build_distances.py, with OSRM on port 5000. The same matching gives the 319 validated communes without any difference.
A seat without a court in the open data is placed at the centre of its commune. All these offices are shown as "à confirmer".
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from test_routing import P, ROOT, hav, table

BASE = 920000

if __name__ == "__main__":
    r = pd.read_csv(ROOT / "data/corrections/ressort_national.csv", dtype=str, encoding="utf-8-sig")
    pt = pd.read_parquet(P / "points_communes.parquet").dropna(subset=["lon"]).set_index("code")
    r = r[r.code.isin(pt.index)].reset_index(drop=True)
    c = pd.read_parquet(P / "communes.parquet", columns=["code", "niveau", "nom_affiche", "nom_ar", "province", "region"])
    c = c[c.niveau.eq("commune")].set_index("code")
    o = gpd.read_parquet(P / "guichets.parquet")
    o = o[o.ligne < BASE]
    t = o[o.type_guichet.eq("tribunal") & o.coord.eq("valide") & o.nom_fr.str.contains("instance", case=False)].reset_index(drop=True)
    seats = sorted(r.code_siege.unique())
    S = pt.loc[seats, ["lon", "lat"]].to_numpy(float)
    H = hav(S, t[["lon", "lat"]].to_numpy(float))
    pick, new = {}, []
    for i, s in enumerate(seats):
        j = int(np.argmin(H[i]))
        if H[i, j] < 8:
            pick[s] = (int(t.ligne[j]), t.lon[j], t.lat[j], t.nom_fr[j], t.province[j])
        else:
            line = BASE + len(new)
            new.append({"ligne": line, "nom_fr": "Tribunal de première instance " + c.nom_affiche[s], "type_guichet": "tribunal", "lon": S[i, 0], "lat": S[i, 1],
                        "code": s, "coord": "valide", **{k: c.at[s, k] for k in ("nom_affiche", "province", "region")}})
            pick[s] = (line, S[i, 0], S[i, 1], new[-1]["nom_fr"], c.province[s])
    print(len(seats), "seats,", len(new), "placed at the commune centre")
    A, B = pt.loc[r.code, ["lon", "lat"]].to_numpy(float), np.array([pick[s][1:3] for s in seats], float)
    T, D, snap, _ = table(A, B)
    V, col = hav(A, B), {s: i for i, s in enumerate(seats)}
    rows = [(x.code, "tribunal", "ressort", pick[x.code_siege][0], pick[x.code_siege][3], pick[x.code_siege][4], T[i, col[x.code_siege]], D[i, col[x.code_siege]],
             V[i, col[x.code_siege]], snap[i], pt.source_point[x.code]) for i, x in enumerate(r.itertuples())]
    d = pd.read_parquet(P / "distances.parquet")
    d = d[~(d.portee.eq("ressort") & d.code.isin(r.code))]
    add = pd.DataFrame(rows, columns=d.columns)
    add = add[np.isfinite(add.minutes)]
    pd.concat([d, add], ignore_index=True).to_parquet(P / "distances.parquet")
    n = pd.DataFrame(new)
    n = gpd.GeoDataFrame(n, geometry=gpd.points_from_xy(n.lon, n.lat), crs=o.crs)
    out = pd.concat([o, n], ignore_index=True)
    out["ligne"] = out.ligne.astype("int64")
    out.to_parquet(P / "guichets.parquet")
    print(len(add), "communes, median", round(add.minutes.median()), "min, max", round(add.minutes.max()))
    print(add.assign(k=add.minutes).nlargest(6, "k")[["code", "guichet", "minutes", "route_km", "vol_oiseau_km"]].to_string())
