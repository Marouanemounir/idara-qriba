"""Commune x office type: nearest office overall and nearest office inside the commune's own province."""
import sys, pathlib
import geopandas as gpd, numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_processed import KEY, NOT_A_DESK
from test_routing import P, hav, table

if __name__ == "__main__":
    c = gpd.read_parquet(P / "communes.parquet").merge(pd.read_parquet(P / "points_communes.parquet"), on="code").dropna(subset=["lon"]).reset_index(drop=True)
    o = gpd.read_parquet(P / "guichets.parquet"); o = o[o.coord.eq("valide") & o.type_guichet.isin(KEY)].reset_index(drop=True)
    o = o[~o.nom_fr.str.contains(NOT_A_DESK, case=False)].reset_index(drop=True)
    # Courts of appeal are not the first-instance entry point
    o = o[~(o.type_guichet.eq("tribunal") & ~o.nom_fr.str.contains("instance", case=False))].reset_index(drop=True)
    # Provinces served by the registration centre of a neighbour: used only once somebody has written "sûr"
    n = pd.read_csv(P.parents[1] / "data/corrections/ressort_narsa.csv", encoding="utf-8-sig")
    n = n[n.confiance.eq("sûr")].set_index("province").province_siege.to_dict()
    A, B = c[["lon", "lat"]].to_numpy(), o[["lon", "lat"]].to_numpy()
    T, D, sa, _ = table(A, B); H, rows = hav(A, B), []
    for ty in KEY:
        k = np.where(o.type_guichet.eq(ty))[0]
        for i in range(len(c)):
            for scope, kk in (("pays", k), ("province", k[(o.province[k] == (n.get(c.province[i], c.province[i]) if ty == "immatriculation_permis" else c.province[i])).to_numpy()])):
                if len(kk):
                    j = kk[np.argmin(T[i, kk])]
                    rows.append((c.code[i], ty, scope, int(o.ligne[j]), o.nom_fr[j], o.province[j], T[i, j], D[i, j], H[i, j], sa[i], c.source_point[i]))
    # Competent court by decree 2.23.665: the seat, wherever the nearest court is
    r = pd.read_csv(P.parents[1] / "data/corrections/ressort_tribunaux.csv", dtype=str, encoding="utf-8-sig")
    seat = pd.read_csv(P.parents[1] / "data/corrections/tribunaux_ajoutes.csv", dtype=str, encoding="utf-8-sig").set_index("siege_ar").code_commune.to_dict()
    # Seats already present in the open data
    seat |= {"فاس": "3231010", "تازة": "35610111", "مكناس": "30610101", "الرشيدية": "82010105", "ميدلت": "83630103", "زاكورة": "85870113"}
    pos = {k: i for i, k in enumerate(c.code)}
    for code, s in zip(r.code, r.tribunal_competent_ar):
        near = pos[seat[s]]
        k = np.where(o.type_guichet.eq("tribunal") & (H[near] < 8))[0]
        assert len(k), s
        i, j = pos[code], k[np.argmin(H[near, k])]
        rows.append((code, "tribunal", "ressort", int(o.ligne[j]), o.nom_fr[j], o.province[j], T[i, j], D[i, j], H[i, j], sa[i], c.source_point[i]))
    d = pd.DataFrame(rows, columns=["code", "type_guichet", "portee", "ligne_guichet", "guichet", "province_guichet", "minutes", "route_km", "vol_oiseau_km", "accroche_m", "source_point"])
    d.to_parquet(P / "distances.parquet")
    x = d[d.portee.eq("pays")].merge(c[["code", "province", "region"]], on="code"); x["autre"] = x.province != x.province_guichet
    q = d[d.portee.eq("province")].merge(c[["code", "region"]], on="code")
    has = q[["code", "type_guichet"]].assign(h=1); x = x.merge(has, how="left", on=["code", "type_guichet"])
    y = x[x.h.eq(1)]
    print("nearest in another province although own province has one:"); print((y.groupby("type_guichet").autre.mean() * 100).round(1).to_dict())
    print((y[y.type_guichet.isin(["tribunal", "cnss"])].groupby(["region", "type_guichet"]).autre.mean() * 100).round(0).unstack().to_string())
    print("median minutes inside own province"); print(q.pivot_table(index="region", columns="type_guichet", values="minutes", aggfunc="median").round().to_string())
