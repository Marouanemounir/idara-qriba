"""Regional completeness table and commune reference points used as routing origins."""
import pathlib, sys
import geopandas as gpd, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_processed import KEY
from names import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
I, P = ROOT / "data/interim", ROOT / "data/processed"


def reference_points(c, o):
    """Seat of each commune: town hall office, else homonymous OSM place, else largest OSM place, else polygon point."""
    com = c[c.niveau.eq("commune")].copy()
    com["k"] = com.nom_affiche.map(norm)
    key = com.set_index("code").k
    t = o[o.type_guichet.eq("commune") & o.coord.eq("valide")].copy()
    t = t[[key[x] in norm(n) or norm(n) in key[x] if norm(n) else False for x, n in zip(t.code, t.nom_fr)]].drop_duplicates("code").set_index("code")
    pl = gpd.read_parquet(I / "osm_places.parquet")
    rank = {"city": 0, "town": 1, "village": 2, "hamlet": 3}
    pl = pl[pl.place.isin(rank)]
    pl = gpd.sjoin(pl, com.loc[com.geometry.notna(), ["code", "k", "geometry"]], predicate="within").drop(columns="index_right")
    pl["r"] = pl.place.map(rank)
    pl["same"] = [norm(a or b or "") == k for a, b, k in zip(pl.name_fr.where(pl.name_fr.notna(), None), pl["name"], pl.k)]
    same = pl[pl.same].sort_values("r").drop_duplicates("code").set_index("code")
    big = pl[pl.r <= 1].sort_values("r").drop_duplicates("code").set_index("code")
    # Communes without a boundary in OpenStreetMap: place checked by hand
    hand = pd.read_csv(ROOT / "data/corrections/points_ajoutes.csv", dtype={"code": str}).set_index("code")
    rows = []
    for r in com.itertuples():
        if r.code in hand.index:
            h = hand.loc[r.code]
            rows.append(dict(code=r.code, lon=h.lon, lat=h.lat, source_point=h.source_point))
            continue
        for src, d in (("guichet commune (Géoportail)", t), ("lieu OSM homonyme", same), ("ville OSM", big)):
            if r.code in d.index:
                g, s = d.loc[r.code].geometry, src
                break
        else:
            g, s = (r.geometry.representative_point(), "point intérieur du polygone (hypothèse)") if r.geometry is not None else (None, "indisponible")
        rows.append(dict(code=r.code, lon=g.x if g else None, lat=g.y if g else None, source_point=s))
    return pd.DataFrame(rows), pl.groupby("code").size()


if __name__ == "__main__":
    c = gpd.read_parquet(P / "communes.parquet"); o = gpd.read_parquet(P / "guichets.parquet")
    m = pd.read_parquet(P / "appariement_communes.parquet")
    pts, nplaces = reference_points(c, o); pts.to_parquet(P / "points_communes.parquet")
    com = c[c.niveau.eq("commune")].merge(pts, on="code")
    v = o[o.coord.eq("valide")]
    k = v[v.type_guichet.isin(KEY)]
    prov = com.groupby("region").code_province.nunique()
    pt = k.drop_duplicates(["province", "type_guichet"]).groupby("region").size()
    reg_of = c.set_index("code").region
    w = m[m.source.eq("watiqa_2024")].merge(pd.read_parquet(I / "watiqa_2024.parquet").assign(n=lambda d: pd.to_numeric(d.demandes_traitees)), left_on="libelle", right_on="commune")
    ok = w.statut.isin(["exact", "normalisé"])
    w["region"] = [reg_of[x] if y else None for x, y in zip(w.code, ok)]
    gm = m[m.source.eq("geoportail_2022")].merge(c.drop_duplicates("province")[["province", "region"]], left_on="province_hcp", right_on="province")
    gm["ok"] = gm.statut.isin(["exact", "normalisé"])
    du = pd.read_parquet(I / "douars_menages_2024.parquet")
    hc, pc = [x for x in du if "santé" in x][0], "Population"
    du["cc"] = du["Code géographique du douar"].str[:-6]
    short = {x[len(y):]: r for x, y, r in zip(com.code, com.code_region, com.region)}
    du["region"] = du.cc.str.zfill(7).map({a.zfill(7): b for a, b in short.items()})
    du[[hc, pc]] = du[[hc, pc]].apply(pd.to_numeric, errors="coerce")
    d2 = du.dropna(subset=[hc, pc, "region"]); d2 = d2.assign(x=d2[hc] * d2[pc]).groupby("region")[["x", pc]].sum()
    a = com.groupby("region")
    pv = pd.read_parquet(I / "pauvrete_2024.parquet")
    pv = pv[pv.niveau.eq("région") & pv.annee.eq("2024")].set_index("code").taux_pauvrete.astype(float)
    official = com.drop_duplicates("region").set_index("region").code_region.map(pv)
    t = pd.DataFrame({
        "communes": a.size(), "population": a.population.sum(), "guichets géolocalisés": v.groupby("region").size(),
        "dont types clés": k.groupby("region").size(),
        "% communes avec ≥1 guichet": v.groupby("region").code.nunique() / a.size() * 100,
        "% communes avec ≥1 guichet clé": k.groupby("region").code.nunique() / a.size() * 100,
        "% (province × type clé) couverts": pt / (prov * len(KEY)) * 100,
        "pauvreté 2024 (%)": official,
        "Watiqa 2024": w.groupby("region").n.sum(),
        "Watiqa / 10 000 hab.": w.groupby("region").n.sum() / a.population.sum() * 1e4,
        "% noms appariés": gm.groupby("region").apply(lambda d: d.ok.mul(d.lignes).sum() / d.lignes.sum() * 100),
        "distance santé rurale (km)": d2.x / d2[pc],
        "% siège localisé": com.assign(s=~com.source_point.str.contains("hypoth|indispo")).groupby("region").s.mean() * 100})
    t["score"] = t[["% communes avec ≥1 guichet clé", "% (province × type clé) couverts", "% noms appariés", "% siège localisé"]].mean(axis=1)
    t = t.sort_values("score", ascending=False); t.to_parquet(P / "regions.parquet")
    pd.set_option("display.width", 250)
    print(t.round(1).T.to_string())
    print(pts.source_point.value_counts().to_dict())
    print("types par province DT:"); x = k[k.region.str.contains("Drâa")]
    print(pd.crosstab(x.province, x.type_guichet).to_string())
    print("commune sans lieu OSM", (~com.code.isin(nplaces.index)).sum(), "| douars avec région", du.region.notna().mean(), len(du))
    print("Watiqa total", w.n.sum(), "rattaché", w[ok].n.sum(), "distribution", w.n.describe().round(1).to_dict(), w.nlargest(5, "n")[["libelle", "n"]].values.tolist())
    nm = m[m.source.eq("geoportail_2022") & m.statut.isin(["exact", "normalisé"])]
    z = o.merge(nm, left_on=["commune_src", "province_src"], right_on=["libelle", "province_src"], suffixes=("", "_n"))
    z = z[z.coord.eq("valide")]; par = c.set_index("code").parent
    z["cn"] = [par.get(x) if isinstance(par.get(x), str) else x for x in z.code_n]
    print("nom = commune spatiale", round((z.cn == z.code).mean(), 4), len(z))
    print("non appariés watiqa", w[~ok][["libelle", "statut", "nom_hcp", "score", "n"]].to_string())
