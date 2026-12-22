"""Generate docs/maquette/maquette.html: the interactive mock-up of the dashboard.

The page is self-contained: the data below is embedded as JSON and every view is computed in the browser,
with the same formulas as core/mock_engine.py (the stand-in for the cost engine API).

Real data: the 1,503 HCP communes (codes, names, population 2024), poverty 2014/2024 at commune, province and
national level, douars, OSM boundaries, public offices from Géoportail 2022, procedure names and official fees.
EXAMPLE data (shown as such on screen): travel times, costs, online status, scores and every simulated gain.

Run: .venv\\Scripts\\python.exe scripts\\make_maquette.py
"""
import json
import sys
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

from core import mock_engine as m  # noqa: E402
from core import reference as ref  # noqa: E402

OUT = ROOT / "docs" / "maquette"
SCALE = 1000  # coordinates stored as integers, 1/1000 of a degree (about 100 m)


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    out = []
    for poly in polys:
        for ring in poly:
            flat, prev = [], None
            for lon, lat in ring:
                pt = (round(lon * SCALE), round(lat * SCALE))
                if pt != prev:
                    flat.extend(pt)
                    prev = pt
            if len(flat) >= 6:
                out.append(flat)
    return out


def num(v, d=2):
    return None if pd.isna(v) else round(float(v), d)


def build():
    com = ref.communes().reset_index(drop=True)
    idx = {c: i for i, c in enumerate(com.code)}
    shapes = [None] * len(com)
    for f in ref.geojson()["features"]:
        i = idx.get(str(f["properties"]["code"]))
        if i is not None:
            shapes[i] = rings(f["geometry"])

    office_names, office_idx = [], {}

    def office(name, commune, approx):
        key = f"{name or ''}|{commune or ''}"
        if key not in office_idx:
            office_idx[key] = len(office_names)
            office_names.append([name or "", commune or "", 1 if approx is True else 0])
        return office_idx[key]

    dems = []
    for d in m.CATALOG:
        t = m.travel(d["id"]).set_index("code").loc[com.code]
        dems.append({"id": d["id"], "nom": d["nom"], "type": d["type_guichet"], "types": d["types"], "en_ligne": d["en_ligne"],
                     "administration": ref.demarches_officielles().loc[d["id"], "administration"], "frais": ref.frais(d["id"]),
                     "min": [num(v, 1) for v in t.minutes], "km": [num(v, 1) for v in t.km],
                     "office": [None if pd.isna(n) else office(n, c, a) for n, c, a in zip(t.guichet_nom, t.guichet_commune_nom, t.guichet_approx)],
                     "ind": [1 if v else 0 for v in t.indisponible]})

    # Public offices of the procedure types: map layer and per-commune counts ("aucun guichet recensé").
    g = ref.guichets()
    types = sorted({t for d in m.CATALOG for t in d["types"]})
    gt = g[g.type_guichet.isin(types)]
    counts = {t: gt[gt.type_guichet == t].groupby("commune_code").size() for t in types}
    allpub = g.groupby("commune_code").size()
    pv = ref.pauvrete_territoires()
    pv24 = pv[pv.annee.astype(str) == "2024"]
    return {
        "generated": pd.Timestamp.now().strftime("%Y-%m-%d"),
        "regions": m.regions(),
        "provinces": [{"code": str(a), "nom": b, "region": str(r)}
                      for a, b, r in com[["province_code", "province", "region_code"]].drop_duplicates().itertuples(index=False)],
        "communes": {
            "code": com.code.tolist(), "nom": com.nom_fr.tolist(), "ar": com.nom_ar.fillna("").tolist(),
            "prov": com.province_code.tolist(), "reg": com.region_code.tolist(),
            "pop": com.population.astype(int).tolist(), "men": [None if pd.isna(v) else int(v) for v in com.menages],
            "pv24": [num(v, 1) for v in com.pauvrete_taux_2024], "pv14": [num(v, 1) for v in com.pauvrete_taux_2014],
            "pvlab": com.pauvrete_etiquette.fillna("indisponible").tolist(),
            "dou": [None if pd.isna(v) else int(v) for v in com.nb_douars], "disp": [num(v, 3) for v in com.part_douars_disperses],
            "lat": [num(v, 4) for v in com.lat], "lon": [num(v, 4) for v in com.lon],
            "geolab": com.geo_etiquette.tolist(), "valider": com.geo_a_valider.astype(bool).tolist(),
            "nb_public": [int(allpub.get(c, 0)) for c in com.code],
            "nb_type": {t: [int(counts[t].get(c, 0)) for c in com.code] for t in types},
            "shape": shapes,
        },
        "offices": office_names,
        "guichets": {t: [[round(lo * SCALE), round(la * SCALE)] for la, lo in zip(gt[gt.type_guichet == t].lat, gt[gt.type_guichet == t].lon)]
                     for t in types},
        "demarches": dems,
        "pv_prov": {str(r.code): num(r.taux_pauvrete, 1) for r in pv24[pv24.niveau == "province"].itertuples()},
        "pv_nat": num(pv24[pv24.niveau == "national"].taux_pauvrete.iloc[0], 1),
        "pv_q3": num(com.pauvrete_taux_2024.quantile(0.75), 1),
        "params": m.DEFAULT_PARAMS,
        "consts": {"unconfirmed_km": m.UNCONFIRMED_KM, "detour": m.DETOUR, "speed": m.SPEED_KMH, "access": m.ACCESS_MIN, "online": m.ONLINE_MIN,
                   "mobile": m.MOBILE_MIN, "relay": m.RELAY_MIN, "time_bins": m.TIME_BINS, "cost_bins": m.COST_BINS},
        "sources": m.sources(),
    }


def main():
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = (OUT / "maquette_template.html").read_text(encoding="utf-8")
    assert "__DATA__" in tpl
    (OUT / "maquette.html").write_text(tpl.replace("__DATA__", payload), encoding="utf-8")
    c = data["communes"]
    print(f"maquette.html : {len(payload) / 1e6:.1f} Mo de données, {len(c['code'])} communes, "
          f"{sum(s is not None for s in c['shape'])} contours, {len(data['demarches'])} démarches")


if __name__ == "__main__":
    main()
