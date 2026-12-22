"""Generate docs/maquette/maquette.html: national reference screens for the dashboard.

Real data: communes (HCP codes, names, population 2024), poverty 2014/2024 at commune, province and national
level (HCP), douars (HCP), OSM boundaries, procedure names and 2016 official fees (data.gov.ma).
EXAMPLE data (labelled on screen): travel time, cost, online status, scores, volumes and every simulated gain.
Travel time is a placeholder: straight-line distance to the most populous commune of the province, x1.35.
"""
import json
import math
import re
import warnings

import numpy as np
import pandas as pd

from build_hierarchy import parse_poverty
from common import PROCESSED, ROOT

warnings.filterwarnings("ignore")
OUT = ROOT / "docs" / "maquette"
REGION_STATE = "Drâa-Tafilalet"   # region used for the "filtered" screen only
FICHE = "83631507"                # Imilchil (Midelt)
DEMARCHE = "D16FR-0020"           # procedure selected in the filter bar (Extrait du casier judiciaire)
BINS = [30, 60, 120]              # fixed, readable travel-time thresholds (minutes)
COST = ["#F3D9A4", "#E3A33B", "#C0601A", "#8E2F12"]
GAIN = ["#E3EEEA", "#9CC7BA", "#4E9483", "#0F5C4D"]
HYP = {"vitesse_kmh": 45, "tarif_km": 0.8, "valeur_heure": 15, "nb_deplacements": 2, "attente_min": 60,
       "taux_usage": 0.40, "dossiers_an": 50000, "frequence_jours": 30, "nb_guichets_mobiles": 20, "mobile_min": 15}
DEMARCHES = [  # id, name, guichet type, official 2016 fee (DH), online status (EXAMPLE), distance factor (EXAMPLE)
    ("D16FR-0020", "Extrait du casier judiciaire", "Tribunal", 10, "non", 1.00),
    ("D16FR-0013", "Passeport biométrique (majeur)", "Annexe administrative", 300, "non", 0.55),
    ("D16FR-0042", "Renouvellement de la CNIE", "Police — CNIE", 75, "non", 0.90),
    ("D16FR-0030", "Certificat de résidence", "Police", 20, "non", 0.80),
    ("D16FR-0025", "Légalisation de signature", "Commune", 2, "non", 0.30),
    ("D16FR-0073", "Extrait d'acte de naissance", "Commune — état civil", 2, "partiel", 0.35),
]


# ---------- formatting ----------
def fr(v, d=0):
    return f"{v:,.{d}f}".replace(",", "\u202f").replace(".", ",")


def dur(m):
    m = int(round(m))
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}"


def big(n):
    return f"{fr(n / 1e6, 1)} M" if n >= 1e6 else fr(n)


def dot(kind, text=None):
    titles = {"off": "officiel", "calc": "calculé", "hyp": "hypothèse", "ind": "indisponible", "ex": "exemple"}
    return f'<span class="lb {kind}" title="{text or titles[kind]}"></span>'


def cls(m, bins=BINS):
    return int(np.searchsorted(bins, m, side="right")) if pd.notna(m) else None


def wmedian(v, w):
    o = np.argsort(v.values)
    cw = np.cumsum(w.values[o])
    return float(v.values[o][np.searchsorted(cw, cw[-1] / 2)])


# ---------- example travel model ----------
def trip_cost(frais, km, minutes, n=HYP["nb_deplacements"]):
    per_trip = 2 * km * HYP["tarif_km"] + (2 * minutes + HYP["attente_min"]) / 60 * HYP["valeur_heure"]
    return frais + n * per_trip


def prepare():
    com = pd.read_parquet(PROCESSED / "communes.parquet")
    geo = com.dropna(subset=["lat"])
    seats = geo.sort_values("population", ascending=False).drop_duplicates("province_code").set_index("province_code")[["lat", "lon", "nom_fr"]]

    def km_to_seat(r):
        if pd.isna(r.lat):
            return np.nan
        s = seats.loc[r.province_code]
        return 111 * math.hypot(r.lat - s.lat, (r.lon - s.lon) * math.cos(math.radians(r.lat))) * 1.35

    com["km"] = com.apply(km_to_seat, axis=1)
    com["minutes"] = 12 + com.km / HYP["vitesse_kmh"] * 60
    com["seat"] = com.province_code.map(seats.nom_fr)
    pv_q3 = com.pauvrete_taux_2024.quantile(.75)
    com["prioritaire"] = (com.minutes > 60) & (com.pauvrete_taux_2024 >= pv_q3)
    return com, pv_q3


# ---------- SVG maps ----------
def load_shapes():
    gj = json.load(open(PROCESSED / "communes.geojson", encoding="utf-8"))
    out = {}
    for f in gj["features"]:
        g = f["geometry"]
        out[f["properties"]["code"]] = [p[0] for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]
    return out


def svg_map(shapes, codes, fill, W, H, pad=10, selected=None, hatched=(), outline_only=False, markers=()):
    rings = [r for c in codes if c in shapes for r in shapes[c]]
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    kx = math.cos(math.radians((y0 + y1) / 2))
    k = min((W - 2 * pad) / ((x1 - x0) * kx), (H - 2 * pad) / (y1 - y0))
    ox = (W - (x1 - x0) * kx * k) / 2
    oy = (H - (y1 - y0) * k) / 2
    proj = lambda x, y: (ox + (x - x0) * kx * k, oy + (y1 - y) * k)
    parts, top = [], []
    for c in codes:
        if c not in shapes:
            continue
        d = " ".join("M" + "L".join("%.1f,%.1f" % proj(x, y) for x, y in ring) + "Z" for ring in shapes[c])
        if outline_only:
            parts.append(f'<path d="{d}" class="o{" sel" if c == selected else ""}"/>')
            continue
        parts.append(f'<path d="{d}" fill="{fill(c)}" class="c"/>')
        if c in hatched:
            top.append(f'<path d="{d}" class="h"/>')
        if c == selected:
            top.append(f'<path d="{d}" class="sel"/>')
    pts = "".join(f'<circle cx="{proj(lo, la)[0]:.1f}" cy="{proj(lo, la)[1]:.1f}" r="5" class="mk"/>' for la, lo in markers)
    sx = sy = None
    if selected in shapes:
        ring = shapes[selected][0]
        sx, sy = proj(sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    return "".join(parts) + "".join(top) + pts, (sx, sy)


# ---------- screens ----------
def kpis(sub, nat, frais):
    def calc(s):
        g = s.dropna(subset=["minutes"])
        return {"p60": g.loc[g.minutes > 60, "population"].sum() / g.population.sum(), "n60": g.loc[g.minutes > 60, "population"].sum(),
                "med": wmedian(g.minutes, g.population),
                "cost": np.average([trip_cost(frais, k, m) for k, m in zip(g.km, g.minutes)], weights=g.population),
                "prio": int(s.prioritaire.sum()), "n": len(s)}
    return calc(sub), calc(nat)


def delta(a, b, kind):
    d = a - b
    if kind == "pct":
        s = f"{fr(abs(d) * 100)} pts"
    elif kind == "min":
        s = dur(abs(d))
    else:
        s = f"{fr(abs(d))} DH"
    return f'<span class="delta {"up" if d > 0 else "down"}">{"▲" if d > 0 else "▼"} {s} vs Maroc</span>'


def kpi_html(a, b, frais, national):
    dl = (lambda x, y, k: "") if national else delta
    return f"""
    <div class="card kpi"><div class="lab">Habitants à plus de 1 h du guichet {dot('ex')}</div>
      <div class="val">{fr(a['p60'] * 100)} %</div><div class="sub">{big(a['n60'])} habitants</div>{dl(a['p60'], b['p60'], 'pct')}</div>
    <div class="card kpi"><div class="lab">Temps de trajet médian {dot('ex')}</div>
      <div class="val">{dur(a['med'])}</div><div class="sub">aller simple, pour l'habitant médian</div>{dl(a['med'], b['med'], 'min')}</div>
    <div class="card kpi accent"><div class="lab">Coût réel d'un dossier {dot('ex')}</div>
      <div class="val">{fr(a['cost'])} DH</div><div class="sub">dont seulement <b>{frais} DH</b> de frais officiels {dot('off', 'frais officiels, liste 2016')}</div>{dl(a['cost'], b['cost'], 'dh')}</div>
    <div class="card kpi"><div class="lab">Communes prioritaires {dot('ex', 'exemple : temps de trajet × pauvreté officielle')}</div>
      <div class="val">{a['prio']} <small>/ {fr(a['n'])}</small></div><div class="sub">à plus de 1 h <b>et</b> parmi les 25 % les plus pauvres</div></div>"""


def top_far(sub, n=10):
    rows = sub.dropna(subset=["minutes"]).sort_values("minutes", ascending=False).head(n)
    return "".join(
        f'<a class="li" href="#fiche"><span class="rk">{i}</span><span class="nm"><b>{r.nom_fr}</b><small>{r.province}</small></span>'
        f'<span class="tm" style="--c:{COST[cls(r.minutes)]}">{dur(r.minutes)}</span><span class="pv">{fr(r.pauvrete_taux_2024, 1)} %</span></a>'
        for i, r in enumerate(rows.itertuples(), 1))


def ranking(sub):
    g = sub.dropna(subset=["minutes"])
    rows = []
    for did, nom, typ, frais, enl, fac in DEMARCHES:
        m, km = g.minutes * fac, g.km * fac
        cost = np.average([trip_cost(frais, k, t) for k, t in zip(km, m)], weights=g.population)
        hab = int(g.loc[m > 60, "population"].sum())
        rows.append({"id": did, "nom": nom, "type": typ, "frais": frais, "enl": enl, "cost": cost, "med": wmedian(m, g.population), "hab": hab,
                     "prio": cost * hab * (1 if enl == "non" else .6)})
    rows.sort(key=lambda r: -r["prio"])
    mx = max(r["cost"] for r in rows)
    html = []
    for i, r in enumerate(rows, 1):
        r["rang"], r["score"] = i, round(100 * r["prio"] / rows[0]["prio"])
        alert = r["enl"] == "non" and r["score"] >= 50
        w_f, w_h = 100 * r["frais"] / mx, 100 * (r["cost"] - r["frais"]) / mx
        html.append(
            f'<tr class="{"alert" if alert else ""}{" picked" if r["id"] == DEMARCHE else ""}"><td class="num rk">{i}</td>'
            f'<td><b title="{r["id"]} · liste officielle 2016">{r["nom"]}</b>{"<span class=al>Coûteuse et pas en ligne</span>" if alert else ""}</td>'
            f'<td>{r["type"]}</td>'
            f'<td><div class="stack"><i class="f" style="width:{max(w_f, 1.2):.1f}%"></i><i class="h" style="width:{w_h:.1f}%"></i></div>'
            f'<div class="stk"><b>{fr(r["cost"])} DH</b><span>dont {r["frais"]} DH de frais</span></div></td>'
            f'<td class="num">{dur(r["med"])}</td>'
            f'<td><span class="pill {r["enl"]}">{ {"non": "Non", "partiel": "Partiel", "oui": "Oui"}[r["enl"]] }</span></td>'
            f'<td class="num"><b>{big(r["hab"])}</b></td>'
            f'<td class="num"><div class="score"><i style="width:{r["score"]}%"></i></div>{r["score"]}</td>'
            f'<td><a class="btn small{" primary" if r["id"] == DEMARCHE else ""}" href="#simulateur">Simuler</a></td></tr>')
    return "".join(html), rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    com, pv_q3 = prepare()
    shapes = load_shapes()
    pov = parse_poverty()
    p24 = pov[pov.annee == "2024"]
    nat_pv = float(p24[p24.niveau == "national"].taux_pauvrete.iloc[0])
    prov_pv = p24[p24.niveau == "province"].drop_duplicates("code").set_index("code").taux_pauvrete

    d = next(x for x in DEMARCHES if x[0] == DEMARCHE)
    frais = d[3]
    reg = com[com.region == REGION_STATE]
    by = com.set_index("code")
    fill_t = lambda c: COST[cls(by.minutes[c])] if pd.notna(by.minutes[c]) else "#D9DDD6"

    # Map screens (national, then one region filtered)
    nat_svg, _ = svg_map(shapes, com.code.tolist(), fill_t, 640, 600, hatched=set(com.code[com.prioritaire]))
    reg_svg, _ = svg_map(shapes, reg.code.tolist(), fill_t, 760, 600, selected=FICHE, hatched=set(reg.code[reg.prioritaire]))
    k_nat, _ = kpis(com, com, frais)
    k_reg, k_nat2 = kpis(reg, com, frais)
    ranking_html, rows = ranking(com)

    # Simulator — online scenario (national)
    g = com.dropna(subset=["minutes"]).copy()
    t = HYP["taux_usage"]
    g["avant_min"] = 2 * g.minutes + HYP["attente_min"]
    g["apres_min"] = (1 - t) * g.avant_min + t * 20
    g["gain_min"] = g.avant_min - g.apres_min
    b_min, a_min = np.average(g.avant_min, weights=g.population), np.average(g.apres_min, weights=g.population)
    b_dh = np.average([trip_cost(frais, k, m) for k, m in zip(g.km, g.minutes)], weights=g.population)
    a_dh = (1 - t) * b_dh + t * frais
    gby = g.set_index("code")
    gain_svg, _ = svg_map(shapes, com.code.tolist(), lambda c: GAIN[cls(gby.gain_min[c], [15, 30, 60])] if c in gby.index else "#D9DDD6", 520, 440)
    top_gain = g.sort_values("gain_min", ascending=False).head(8)
    top_gain_html = "".join(f'<div class="li"><span class="rk">{i}</span><span class="nm"><b>{r.nom_fr}</b><small>{r.province}</small></span><span class="tm g">− {dur(r.gain_min)}</span></div>'
                            for i, r in enumerate(top_gain.itertuples(), 1))
    gain_h = (b_min - a_min) / 60 * HYP["dossiers_an"]
    gain_dh = (b_dh - a_dh) * HYP["dossiers_an"]

    # Simulator — mobile counter: one monthly stop in the N farthest priority communes
    mob = g[g.prioritaire].sort_values("minutes", ascending=False).head(HYP["nb_guichets_mobiles"])
    mb_b = np.average(mob.avant_min, weights=mob.population)
    mb_a = 2 * HYP["mobile_min"] + HYP["attente_min"]
    mb_b_dh = np.average([trip_cost(frais, k, m) for k, m in zip(mob.km, mob.minutes)], weights=mob.population)
    mb_a_dh = trip_cost(frais, 8, HYP["mobile_min"])
    mob_set = set(mob.code)
    mob_svg, _ = svg_map(shapes, com.code.tolist(), lambda c: "#0F5C4D" if c in mob_set else "#E9ECE6", 520, 440, markers=list(zip(mob.lat, mob.lon)))
    mob_list = "".join(f'<div class="li"><span class="rk">{i}</span><span class="nm"><b>{r.nom_fr}</b><small>{r.province}</small></span><span class="tm">{dur(r.minutes)}</span></div>'
                       for i, r in enumerate(mob.head(6).itertuples(), 1))

    # Fiche commune (official figures where available)
    f = by.loc[FICHE]
    prov = com[com.province_code == f.province_code]
    rank = int((prov.pauvrete_taux_2024 > f.pauvrete_taux_2024).sum()) + 1
    fiche_svg, _ = svg_map(shapes, prov.code.tolist(), None, 300, 230, selected=FICHE, outline_only=True)
    rg = reg.dropna(subset=["minutes"])
    med_reg = wmedian(rg.minutes, rg.population)
    fiche_dem = "".join(
        f'<tr><td><b>{nom}</b></td><td>{typ}</td><td class="num">{dur(f.minutes * fac)}</td><td class="num">{fr(trip_cost(fe, f.km * fac, f.minutes * fac))} DH</td>'
        f'<td class="num">{fe} DH</td><td><span class="pill {enl}">{"Non" if enl == "non" else "Partiel"}</span></td></tr>'
        for _, nom, typ, fe, enl, fac in sorted(DEMARCHES, key=lambda x: -trip_cost(x[3], f.km * x[5], f.minutes * x[5]))[:3])
    pvmax = max(f.pauvrete_taux_2024, f.pauvrete_taux_2014, prov_pv[f.province_code], nat_pv)
    bars = "".join(f'<div class="pb"><span>{lab}</span><i style="width:{230 * v / pvmax:.0f}px;background:{col}"></i><b>{fr(v, 1)} %</b></div>'
                   for lab, v, col in [(f"{f.nom_fr} 2014", f.pauvrete_taux_2014, "#C0601A"), (f"{f.nom_fr} 2024", f.pauvrete_taux_2024, "#E3A33B"),
                                       (f"Province de {f.province}", prov_pv[f.province_code], "#7D8A85"), ("Maroc", nat_pv, "#B8C1BC")])

    rep = {
        "__NAT_SVG__": nat_svg, "__REG_SVG__": reg_svg, "__GAIN_SVG__": gain_svg, "__MOB_SVG__": mob_svg, "__FICHE_SVG__": fiche_svg,
        "__KPI_NAT__": kpi_html(k_nat, k_nat, frais, True), "__KPI_REG__": kpi_html(k_reg, k_nat2, frais, False),
        "__TOP_FAR_NAT__": top_far(com), "__TOP_FAR_REG__": top_far(reg, 5), "__RANKING__": ranking_html,
        "__N_COM__": fr(len(com)), "__POP_NAT__": big(com.population.sum()), "__N_MISSING__": str(int(com.lat.isna().sum())),
        "__REG__": REGION_STATE, "__N_REG__": fr(len(reg)), "__POP_REG__": big(reg.population.sum()), "__N_PROV_REG__": str(reg.province_code.nunique()),
        "__DEM__": d[1], "__FRAIS__": str(frais), "__PVQ3__": fr(pv_q3, 1),
        "__F_NOM__": f.nom_fr, "__F_AR__": f.nom_ar, "__F_PROV__": f.province, "__F_REG__": f.region, "__F_CODE__": FICHE,
        "__F_POP__": fr(f.population), "__F_MEN__": fr(f.menages), "__F_PV24__": fr(f.pauvrete_taux_2024, 1), "__F_PV14__": fr(f.pauvrete_taux_2014, 1),
        "__F_DOU__": fr(f.nb_douars), "__F_DISP__": fr(100 * f.part_douars_disperses), "__F_MIN__": dur(f.minutes), "__F_KM__": fr(f.km),
        "__F_SEAT__": f.seat, "__F_ECART__": dur(f.minutes - med_reg), "__F_MEDREG__": dur(med_reg), "__F_COUT__": fr(trip_cost(frais, f.km, f.minutes)),
        "__F_RANK__": str(rank), "__F_RANK_TXT__": (f"la plus pauvre des {len(prov)} communes de la province" if rank == 1 else f"{rank}e sur {len(prov)} communes de la province"), "__F_NPROV__": str(len(prov)), "__F_BARS__": bars, "__F_DEM__": fiche_dem,
        "__F_PVPROV__": fr(prov_pv[f.province_code], 1), "__PV_NAT__": fr(nat_pv, 1), "__F_RATIO__": fr(f.pauvrete_taux_2024 / nat_pv, 0),
        "__SB_MIN__": dur(b_min), "__SA_MIN__": dur(a_min), "__SG_MIN__": dur(b_min - a_min), "__SG_PCT__": fr(100 * (b_min - a_min) / b_min),
        "__SB_DH__": fr(b_dh), "__SA_DH__": fr(a_dh), "__SG_DH__": fr(b_dh - a_dh),
        "__GAIN_H__": big(gain_h), "__GAIN_DH__": big(gain_dh), "__TOP_GAIN__": top_gain_html,
        "__MB_B__": dur(mb_b), "__MB_A__": dur(mb_a), "__MB_G__": dur(mb_b - mb_a), "__MB_POP__": big(mob.population.sum()),
        "__MB_B_DH__": fr(mb_b_dh), "__MB_A_DH__": fr(mb_a_dh), "__MB_N__": str(len(mob)), "__MB_LIST__": mob_list,
        "__FREQ__": str(HYP["frequence_jours"]), "__FREQ2__": str(HYP["frequence_jours"] // 2),
        "__TAUX__": str(int(t * 100)), "__DOSSIERS__": fr(HYP["dossiers_an"]), "__ND__": str(HYP["nb_deplacements"]), "__TKM__": fr(HYP["tarif_km"], 1),
        "__VH__": str(HYP["valeur_heure"]), "__VKMH__": str(HYP["vitesse_kmh"]), "__ATT__": str(HYP["attente_min"]),
        "__DOT_OFF__": dot("off"), "__DOT_CALC__": dot("calc"), "__DOT_HYP__": dot("hyp"), "__DOT_IND__": dot("ind"), "__DOT_EX__": dot("ex"),
    }
    tpl = (OUT / "maquette_template.html").read_text(encoding="utf-8")
    for k, v in rep.items():
        tpl = tpl.replace(k, v)
    (OUT / "maquette.html").write_text(tpl, encoding="utf-8")
    print("maquette.html:", round((OUT / "maquette.html").stat().st_size / 1024), "Ko | non remplis:", sorted(set(re.findall(r"__[A-Z0-9_]+__", tpl))))
    print(f"national: {k_nat['p60']:.1%} >1h, médiane {dur(k_nat['med'])}, coût {k_nat['cost']:.0f} DH, prioritaires {k_nat['prio']}")
    print(f"région: {k_reg['p60']:.1%}, {dur(k_reg['med'])}, {k_reg['cost']:.0f} DH, {k_reg['prio']} | fiche rang {rank}/{len(prov)}")


if __name__ == "__main__":
    main()
