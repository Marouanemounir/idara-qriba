"""Stand-in for the cost engine API while it is being built.

Every function returns exactly what the matching endpoint of the API contract returns, so the
dashboard can switch to the real API by setting API_BASE_URL. Travel times here are rough
estimates (straight-line distance to the nearest office of the right type, with a detour factor
and a constant speed). The interface shows all of them as "Exemple".
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from core import reference as ref

DETOUR = 1.35          # road distance / straight-line distance
UNCONFIRMED_KM = 100  # straight-line distance beyond which an office outside the province is not assumed
SPEED_KMH = 45         # average door-to-door speed
ACCESS_MIN = 10        # walking, waiting for transport
ONLINE_MIN = 20        # time to complete the procedure online
MOBILE_MIN = 15        # one-way trip to a mobile counter on the day it visits
RELAY_MIN = 25         # one-way trip to a proximity relay
TIME_BINS = [30, 60, 120]
COST_BINS = [100, 200, 400]

DEFAULT_PARAMS = {"taux_usage": 0.40, "frequence_jours": 30, "nb_relais": 20, "nb_deplacements": 2,
                  "tarif_km": 0.5, "tarif_min": 6, "a_pied_km": 1, "valeur_heure": 17.92, "attente_min": 0,
                  "dossiers_an": 50000, "nb_guichets": 20}

# Procedures covered by the demo. Office types follow scripts/build_guichets.py; online status is an example.
CATALOG = [
    {"id": "D16FR-0020", "nom": "Extrait du casier judiciaire", "type_guichet": "Tribunal", "types": ["tribunal"], "en_ligne": "non"},
    {"id": "D16FR-0042", "nom": "Renouvellement de la CNIE", "type_guichet": "Police — CNIE", "types": ["police_cnie"], "en_ligne": "non"},
    {"id": "D16FR-0013", "nom": "Passeport biométrique (majeur)", "type_guichet": "Annexe administrative / caïdat", "types": ["autorite_locale"], "en_ligne": "non"},
    {"id": "D16FR-0030", "nom": "Certificat de résidence", "type_guichet": "Police", "types": ["police_cnie"], "en_ligne": "non"},
    {"id": "D16FR-0025", "nom": "Légalisation de signature", "type_guichet": "Commune", "types": ["commune"], "en_ligne": "non"},
    {"id": "D16FR-0073", "nom": "Extrait d'acte de naissance", "type_guichet": "Commune — état civil", "types": ["commune"], "en_ligne": "partiel"},
]
BY_ID = {d["id"]: d for d in CATALOG}

# Engine mode: trips and assumptions come from the cost engine API (core/engine_data.py).
_MOCK = {"catalog": list(CATALOG), "params": dict(DEFAULT_PARAMS)}
ENGINE: dict | None = None
LABEL = "hypothese"  # label of trips and costs: "hypothese" here (shown as example), "calcule" with the engine


def use_engine(data: dict | None):
    """Switch every endpoint to the engine's trips (data from engine_data.load), or back to the stand-in (None)."""
    global ENGINE, LABEL
    if data is ENGINE:
        return
    ENGINE, LABEL = data, ("calcule" if data else "hypothese")
    CATALOG[:] = data["catalog"] if data else _MOCK["catalog"]
    BY_ID.clear()
    BY_ID.update({d["id"]: d for d in CATALOG})
    DEFAULT_PARAMS.clear()
    DEFAULT_PARAMS.update(_MOCK["params"])
    if data:
        # The engine's own assumptions, so that default costs equal the engine's; no waiting time counted.
        DEFAULT_PARAMS.update({"tarif_km": data["tarif_km"], "valeur_heure": data["valeur_heure"], "attente_min": 0,
                               "tarif_min": data.get("tarif_min", 0), "a_pied_km": data.get("a_pied_km", 0)})
    travel.cache_clear()


def why_missing(demarche_id: str, row) -> str:
    """Reason shown for a commune with no trip."""
    if ENGINE:
        return BY_ID[demarche_id].get("motif") or "guichet compétent non localisé"
    if pd.isna(row.lat):
        return "commune sans coordonnées"
    return (f"aucun guichet « {BY_ID[demarche_id]['type_guichet']} » dans la province, et le plus proche est à plus de "
            f"{UNCONFIRMED_KM} km : rattachement non confirmé")


def frais(demarche_id: str) -> float | None:
    """Official fee; None when it varies with the case (then no total cost is given)."""
    return BY_ID[demarche_id]["frais"] if ENGINE else ref.frais(demarche_id)


CAR = {"tarif_km": 3.0, "tarif_min": 0, "a_pied_km": 0, "nom": "voiture personnelle ou taxi entier"}


def car_params(p: dict) -> dict:
    """Same assumptions, travelling by private car or a whole taxi (shown only as a comparison)."""
    car = (ENGINE or {}).get("voiture") or CAR
    return {**p, "tarif_km": car["tarif_km"], "tarif_min": car["tarif_min"], "a_pied_km": car["a_pied_km"]}


def trips_per_file(demarche_id: str) -> int:
    """Default number of trips: fixed per procedure by the engine, a single assumption otherwise."""
    return int(BY_ID[demarche_id].get("nb_deplacements") or DEFAULT_PARAMS["nb_deplacements"]) if ENGINE else DEFAULT_PARAMS["nb_deplacements"]


# ---------- travel model ----------
def _haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


@lru_cache(maxsize=None)
def travel(demarche_id: str) -> pd.DataFrame:
    """Per commune: nearest office of the procedure's type, distance (km) and one-way time (min)."""
    if ENGINE:
        return _engine_travel(demarche_id)
    com = ref.communes()
    types = BY_ID[demarche_id]["types"]
    g = ref.guichets()
    g = g[g.type_guichet.isin(types)][["nom", "commune_nom", "province_code", "lat", "lon"]].assign(approx=False)
    if "tribunal" in types:
        g = pd.concat([g, _mj_courts(g)], ignore_index=True)
    g = g.reset_index(drop=True)
    out = com[["code", "nom_fr", "province_code", "province", "region_code", "region", "lat", "lon", "population",
               "pauvrete_taux_2024"]].copy()
    ok = out.lat.notna().to_numpy()
    d = _haversine(out.lat.to_numpy()[ok, None], out.lon.to_numpy()[ok, None], g.lat.to_numpy()[None, :], g.lon.to_numpy()[None, :])
    j = d.argmin(axis=1)
    # Conservative rule: when the province has no office of this type and the nearest one is far away,
    # the attachment cannot be confirmed, so the trip is unavailable instead of routed hundreds of km.
    no_local = ~out.province_code.astype(str).isin(set(g.province_code.dropna().astype(str))).to_numpy()
    far = np.zeros(len(out), dtype=bool)
    far[ok] = d[np.arange(len(j)), j] > UNCONFIRMED_KM
    out["indisponible"] = no_local & far
    km = np.full(len(out), np.nan)
    km[ok] = d[np.arange(len(j)), j] * DETOUR
    km[out.indisponible.to_numpy()] = np.nan
    out["km"] = km
    out["minutes"] = ACCESS_MIN + out.km / SPEED_KMH * 60
    for col in ("nom", "commune_nom", "approx"):
        vals = np.full(len(out), None, dtype=object)
        vals[ok] = g[col].to_numpy()[j]
        vals[out.indisponible.to_numpy()] = None
        out[f"guichet_{col}"] = vals
    return out


def _engine_travel(demarche_id: str) -> pd.DataFrame:
    """The engine's road trip to the competent office; null where the engine does not compute it."""
    trips = ENGINE["trips"].get(demarche_id, {})
    out = ref.communes()[["code", "nom_fr", "province_code", "province", "region_code", "region", "lat", "lon", "population",
                          "pauvrete_taux_2024"]].copy()
    got = [tuple(trips.get(c) or ()) + (None,) * 5 for c in out.code]
    out["minutes"] = pd.to_numeric(pd.Series([g[0] for g in got], index=out.index), errors="coerce")
    out["km"] = pd.to_numeric(pd.Series([g[1] for g in got], index=out.index), errors="coerce")
    out.loc[out.minutes.isna(), "km"] = np.nan
    out["guichet_nom"] = [g[2] if g[0] is not None else None for g in got]
    out["cout_moteur"] = pd.to_numeric(pd.Series([g[3] if g[0] is not None else None for g in got], index=out.index), errors="coerce")
    out["a_confirmer"] = [g[4] if g[0] is not None else None for g in got]
    out["guichet_commune_nom"] = None
    out["guichet_approx"] = False
    out["indisponible"] = out.minutes.isna()
    return out


def _mj_courts(geo: pd.DataFrame) -> pd.DataFrame:
    """Courts of first instance from the Ministry of Justice list that are missing from the 2022 geoportal.

    They are placed at their commune centre (approximation); a court within 5 km of a geoportal court
    is taken to be the same one.
    """
    t = ref.tribunaux_mj()
    t = t[(t.type_juridiction == "tribunal_premiere_instance") & t.lat.notna()]
    if len(geo):
        d = _haversine(t.lat.to_numpy()[:, None], t.lon.to_numpy()[:, None], geo.lat.to_numpy()[None, :], geo.lon.to_numpy()[None, :])
        t = t[d.min(axis=1) > 5]
    return pd.DataFrame({"nom": "Tribunal de première instance · " + t.commune_nom.astype(str), "commune_nom": t.commune_nom,
                         "province_code": t.province_code, "lat": t.lat, "lon": t.lon, "approx": True})


def transport_cost(km, p):
    """Round-trip fare: 2 x max(km x rate, minimum fare); on foot (0 DH) under the walking distance."""
    fare = 2 * np.maximum(km * p["tarif_km"], p.get("tarif_min", 0))
    walk = km < p.get("a_pied_km", 0)
    if np.isscalar(km):
        return 0.0 if walk else float(fare)
    return fare.where(~walk, 0.0)


def dossier_cost(frais, km, minutes, p):
    """Estimated cost of one file: fee + trips x (round-trip fare + time lost). No total when the fee varies."""
    if frais is None or (isinstance(frais, float) and np.isnan(frais)):
        return km * np.nan
    lost = (2 * minutes + p["attente_min"]) / 60 * p["valeur_heure"]
    return frais + p["nb_deplacements"] * (transport_cost(km, p) + lost)


COST_KEYS = ("tarif_km", "tarif_min", "a_pied_km", "valeur_heure", "attente_min", "nb_deplacements")


def cost_of(did, t, p):
    """Estimated cost per commune; with the engine's own assumptions, the engine's exact figure."""
    computed = dossier_cost(frais(did), t.km, t.minutes, p)
    if ENGINE and "cout_moteur" in t and all(p.get(k) == _params(None, did).get(k) for k in COST_KEYS):
        return t.cout_moteur.where(t.cout_moteur.notna() & t.minutes.notna(), computed)
    return computed


def dossier_time(minutes, p):
    return p["nb_deplacements"] * (2 * minutes + p["attente_min"])


def _params(p=None, demarche_id=None):
    q = dict(DEFAULT_PARAMS)
    if demarche_id in BY_ID:
        q["nb_deplacements"] = trips_per_file(demarche_id)
    q.update({k: v for k, v in (p or {}).items() if v is not None})
    return q


def _select(df, region=None, province=None):
    if region:
        df = df[df.region_code == str(region)]
    if province:
        df = df[df.province_code == str(province)]
    return df


def _classe(v, bins):
    return None if pd.isna(v) else int(np.searchsorted(bins, v, side="right"))


def _wmean(v, w):
    m = v.notna() & w.notna()
    return float(np.average(v[m], weights=w[m])) if m.any() else None


def priority_mask(df):
    """Far (> 1 h) and among the 25 % poorest communes of the country (official 2024 rate)."""
    q3 = ref.communes().pauvrete_taux_2024.quantile(0.75)
    return (df.minutes > 60) & (df.pauvrete_taux_2024 >= q3)


# ---------- endpoints ----------
def regions():
    c = ref.communes()
    r = c[["region_code", "region"]].drop_duplicates().sort_values("region")
    return [{"code": str(a), "nom": b} for a, b in r.itertuples(index=False)]


def demarches():
    if ENGINE:
        return [{k: x[k] for k in ("id", "nom", "administration", "type_guichet", "en_ligne")} | {"nb_deplacements": trips_per_file(x["id"])}
                for x in CATALOG]
    d = ref.demarches_officielles()
    return [{"id": x["id"], "nom": x["nom"], "administration": d.loc[x["id"], "administration"],
             "type_guichet": x["type_guichet"], "en_ligne": x["en_ligne"]} for x in CATALOG]


def carte(region=None, province=None, demarche=None, metric="temps", params=None):
    did = demarche if demarche in BY_ID else CATALOG[0]["id"]
    p = _params(params, did)
    t = _select(travel(did), region, province).copy()
    frais_ = frais(did)
    t["cout"] = cost_of(did, t, p)
    t["cout_voiture"] = dossier_cost(frais_, t.km, t.minutes, car_params(p))
    if metric == "cout":
        valeur, bins, unite = t.cout, COST_BINS, "DH"
    elif metric == "hab60":
        valeur, bins, unite = t.population.where(t.minutes > 60, 0).where(t.minutes.notna()), [1, 1, 1], "habitants"
    else:
        valeur, bins, unite = t.minutes, TIME_BINS, "min"
    communes = []
    for r, v in zip(t.itertuples(), valeur):
        communes.append({"code": r.code, "nom": r.nom_fr, "province": r.province, "region": r.region,
                         "lat": None if pd.isna(r.lat) else float(r.lat), "lon": None if pd.isna(r.lon) else float(r.lon),
                         "population": int(r.population), "valeur": None if pd.isna(v) else round(float(v), 1),
                         "classe": _classe(v, bins) if metric != "hab60" else (None if pd.isna(v) else (3 if v > 0 else 0)),
                         "etiquette": LABEL if pd.notna(v) else "indisponible",
                         "temps_min": None if pd.isna(r.minutes) else round(float(r.minutes), 1),
                         "cout_dh": None if pd.isna(r.cout) else round(float(r.cout), 1),
                         "cout_voiture_dh": None if pd.isna(r.cout_voiture) else round(float(r.cout_voiture), 1),
                         "km": None if pd.isna(r.km) else round(float(r.km), 1),
                         "guichet": None if pd.isna(r.minutes) else r.guichet_nom,
                         "a_confirmer": getattr(r, "a_confirmer", None) or None,
                         "motif": None if pd.notna(r.minutes) else why_missing(did, r)})
    geo = t.dropna(subset=["minutes"])
    far = geo.sort_values("minutes", ascending=False).head(1)
    order = np.argsort(geo.minutes.to_numpy())
    cw = np.cumsum(geo.population.to_numpy()[order])
    median = float(geo.minutes.to_numpy()[order][np.searchsorted(cw, cw[-1] / 2)]) if len(geo) else None
    return {"metric": metric, "unite": unite, "communes": communes,
            "kpis": {"habitants_plus_60min": int(geo.loc[geo.minutes > 60, "population"].sum()),
                     "cout_moyen": None if geo.cout.isna().all() else round(_wmean(geo.cout, geo.population), 1),
                     "commune_plus_eloignee": {"nom": far.nom_fr.iloc[0], "valeur": round(float(far.minutes.iloc[0]), 1)} if len(far) else None,
                     "communes_sans_guichet_60": int((geo.minutes > 60).sum()),
                     # Proposed additions to the contract:
                     "temps_median_min": None if median is None else round(median, 1),
                     "population_totale": int(geo.population.sum()),
                     "communes_prioritaires": int(priority_mask(geo).sum())}}


def classement(region=None, province=None, params=None):
    rows = []
    for d in CATALOG:
        p = _params(params, d["id"])
        t = _select(travel(d["id"]), region, province).dropna(subset=["minutes"])
        if t.empty:
            continue
        cost = _wmean(cost_of(d["id"], t, p), t.population)
        hab = int(t.loc[t.minutes > 60, "population"].sum())
        rows.append({"demarche_id": d["id"], "nom": d["nom"], "type_guichet": d["type_guichet"],
                     "cout_moyen": None if cost is None else round(cost, 1), "temps_moyen_min": round(_wmean(t.minutes, t.population), 1),
                     "en_ligne": d["en_ligne"], "population_concernee": hab, "frais": frais(d["id"]),
                     "communes_calculees": int(len(t)),
                     "_prio": None if cost is None else
                     cost * max(hab, 1) * (1.0 if d["en_ligne"] == "non" else 0.6 if d["en_ligne"] == "partiel" else 0.2)})
    rows.sort(key=lambda r: (r["_prio"] is None, -(r["_prio"] or 0)))
    top = (rows[0]["_prio"] if rows else 1) or 1
    for i, r in enumerate(rows, 1):
        prio = r.pop("_prio")
        r["rang"], r["score"] = i, None if prio is None else round(100 * prio / top)
        r["etiquettes"] = {"cout_moyen": LABEL, "temps_moyen_min": LABEL, "en_ligne": "officiel" if ENGINE else "hypothese",
                           "population_concernee": LABEL, "score": LABEL}
    return rows


def simuler(payload: dict):
    did = payload["demarche_id"] if payload.get("demarche_id") in BY_ID else CATALOG[0]["id"]
    p = _params(payload.get("params"), did)
    scenario = payload.get("scenario", "en_ligne")
    t = _select(travel(did), payload.get("region"), payload.get("province")).dropna(subset=["minutes"]).copy()
    frais_ = frais(did)
    t["avant_min"] = dossier_time(t.minutes, p)
    t["avant_dh"] = cost_of(did, t, p)
    delai = 0
    if scenario == "en_ligne":
        u = p["taux_usage"]
        t["apres_min"] = (1 - u) * t.avant_min + u * ONLINE_MIN
        t["apres_dh"] = (1 - u) * t.avant_dh + u * (frais_ if frais_ is not None else np.nan)
        served = t.index
    else:
        n = int(p["nb_guichets"] if scenario == "guichet_mobile" else p["nb_relais"])
        one_way = MOBILE_MIN if scenario == "guichet_mobile" else RELAY_MIN
        cand = t[priority_mask(t)] if scenario == "guichet_mobile" else t
        rank_by = cand.minutes if scenario == "guichet_mobile" else cand.minutes * cand.population
        served = rank_by.sort_values(ascending=False).head(n).index
        new_min = t.minutes.copy()
        new_min.loc[served] = np.minimum(t.minutes.loc[served], one_way)
        new_km = t.km.copy()
        new_km.loc[served] = np.minimum(t.km.loc[served], one_way / 60 * SPEED_KMH / DETOUR)
        t["apres_min"] = dossier_time(new_min, p)
        t["apres_dh"] = dossier_cost(frais_, new_km, new_min, p)
        if scenario == "guichet_mobile":
            delai = p["frequence_jours"] / 2
    w = t.population
    share = w / w.sum()
    dossiers = p["dossiers_an"] * share
    gain_h = float(((t.avant_min - t.apres_min) / 60 * dossiers).sum())
    gain_dh = float(((t.avant_dh - t.apres_dh) * dossiers).sum())
    sub = t.loc[served]
    # Before/after per file: everyone for the online scenario, only the communes served otherwise.
    ws = sub.population
    as_map = lambda col: [{"code": c, "valeur": round(float(v), 1)} for c, v in zip(t.code, t[col])]
    money = frais_ is not None
    rnd = lambda v: None if v is None else round(v, 1)
    return {"avant": {"temps_min": rnd(_wmean(sub.avant_min, ws)), "cout_dh": rnd(_wmean(sub.avant_dh, ws)) if money else None},
            "apres": {"temps_min": rnd(_wmean(sub.apres_min, ws)), "cout_dh": rnd(_wmean(sub.apres_dh, ws)) if money else None},
            "gain": {"heures": round(gain_h), "dh": round(gain_dh) if money else None, "population_concernee": int(sub.population.sum())},
            "delai_attente_jours": delai,
            "carte_avant": as_map("avant_min"), "carte_apres": as_map("apres_min"),
            "etiquettes": {"avant": LABEL, "apres": "hypothese", "gain": "hypothese", "delai_attente_jours": "hypothese"},
            # Proposed addition: which communes the scenario serves (mobile counter, relays).
            "communes_desservies": [] if scenario == "en_ligne" else sub.code.tolist(),
            "dossiers_an": p["dossiers_an"]}


def fiche(code: str, demarche: str | None = None):
    """`demarche` (proposed query parameter) picks the procedure used for the access block; default: the first one."""
    did = demarche if demarche in BY_ID else CATALOG[0]["id"]
    c = ref.communes().set_index("code").loc[code]
    pv = ref.pauvrete_territoires()
    by_dem = []
    for d in CATALOG:
        tt = travel(d["id"])
        t = tt.set_index("code").loc[code]
        if pd.isna(t.minutes):
            continue
        own_cost = cost_of(d["id"], tt[tt.code == code], _params(None, d["id"])).iloc[0]
        by_dem.append({"demarche_id": d["id"], "nom": d["nom"], "type_guichet": d["type_guichet"], "en_ligne": d["en_ligne"],
                       "temps_min": round(float(t.minutes), 1), "km": round(float(t.km), 1),
                       "cout_dh": _num1(own_cost),
                       "cout_voiture_dh": _num1(dossier_cost(frais(d["id"]), t.km, t.minutes, car_params(_params(None, d["id"])))),
                       "guichet": t.guichet_nom, "guichet_commune": t.guichet_commune_nom, "a_confirmer": t.get("a_confirmer") or None})
    by_dem.sort(key=lambda r: (r["cout_dh"] is None, -(r["cout_dh"] or 0)))
    first = next((d for d in by_dem if d["demarche_id"] == did), None)
    reg = travel(did)
    reg = reg[(reg.region_code == c.region_code) & reg.minutes.notna()]
    o = np.argsort(reg.minutes.to_numpy())
    cw = np.cumsum(reg.population.to_numpy()[o])
    med = float(reg.minutes.to_numpy()[o][np.searchsorted(cw, cw[-1] / 2)]) if len(reg) else None
    own = travel(did).set_index("code").loc[code]
    prov = pv[(pv.niveau == "province") & (pv.code == c.province_code) & (pv.annee == "2024")]
    nat = pv[(pv.niveau == "national") & (pv.annee == "2024")]
    pistes = []
    if pd.notna(own.minutes) and own.minutes > 60:
        pistes.append("Inscrire la commune dans la tournée d'un guichet mobile (scénario à simuler).")
    if any(d["en_ligne"] == "partiel" for d in by_dem):
        pistes.append("Orienter les habitants vers Watiqa pour les extraits d'état civil.")
    pistes.append("Vérifier sur place les guichets absents du fichier de 2022.")
    return {"commune": {"code": code, "nom": c.nom_fr, "nom_ar": c.nom_ar, "province": c.province, "province_code": c.province_code,
                        "region": c.region, "region_code": c.region_code},
            "population": {"valeur": int(c.population), "menages": None if pd.isna(c.menages) else int(c.menages), "etiquette": "officiel"},
            "pauvrete": {"taux_2024": _num(c.pauvrete_taux_2024), "taux_2014": _num(c.pauvrete_taux_2014),
                         "province_2024": _num(prov.taux_pauvrete.iloc[0]) if len(prov) else None,
                         "national_2024": _num(nat.taux_pauvrete.iloc[0]) if len(nat) else None, "etiquette": "officiel"},
            "guichet_plus_proche": None if first is None else {"demarche_id": did, "type": first["type_guichet"], "nom": first["guichet"], "commune": first["guichet_commune"],
                                                                "distance_km": first["km"], "temps_min": first["temps_min"], "etiquette": LABEL,
                                                                "a_confirmer": first["a_confirmer"], "cout_dh": first["cout_dh"], "cout_voiture_dh": first["cout_voiture_dh"]},
            "ecart_mediane": None if pd.isna(own.minutes) or med is None else {"valeur_min": round(float(own.minutes - med), 1), "mediane_region_min": round(med, 1), "etiquette": LABEL},
            "top3_demarches": [d for d in by_dem if d["cout_dh"] is not None][:3],
            "pistes": pistes,
            "sources": [s["nom"] for s in sources() if s["niveau"] != "Démarche"]}


def _num1(v):
    return None if v is None or pd.isna(v) else round(float(v), 1)


def _num(v):
    return None if pd.isna(v) else round(float(v), 4)  # rounded once, on display


def sources():
    return [
        {"nom": "Population légale, RGPH 2024 (HCP)", "date": "2024-11", "niveau": "Commune", "etiquette": "officiel"},
        {"nom": "Pauvreté multidimensionnelle (HCP)", "date": "2025-05", "niveau": "Commune", "etiquette": "officiel"},
        {"nom": "Population et ménages par douars (HCP)", "date": "2025-10", "niveau": "Douar", "etiquette": "officiel"},
        {"nom": "Démarches Idarati (data.gov.ma)", "date": "2025-10-28", "niveau": "Démarche", "etiquette": "officiel"},
        {"nom": "Démarches administratives (data.gov.ma)", "date": "2016-12", "niveau": "Démarche", "etiquette": "officiel"},
        {"nom": "Géoportail des administrations (data.gov.ma)", "date": "2022-05", "niveau": "Point", "etiquette": "officiel"},
        {"nom": "Tribunaux de première instance et centres judiciaires, 2025 (Ministère de la Justice, data.gov.ma)", "date": "2025", "niveau": "Juridiction", "etiquette": "officiel"},
        {"nom": "Demandes traitées sur Watiqa (data.gov.ma)", "date": "2024", "niveau": "Commune", "etiquette": "officiel"},
        {"nom": "Contours des communes (OpenStreetMap)", "date": "2026-12-20", "niveau": "Commune", "etiquette": "calcule"},
        *([{"nom": "Ressort des tribunaux, décret 2.23.665 (Bulletin officiel)", "date": "2026-03", "niveau": "Commune", "etiquette": "officiel"},
           {"nom": f"Transport : {ENGINE['tarif_km']:g} DH/km, une place en {ENGINE.get('transport_nom', 'grand taxi partagé ou car')} "
                   f"(médiane de 16 trajets connus), {ENGINE.get('tarif_min', 0):g} DH minimum par trajet, à pied sous {ENGINE.get('a_pied_km', 0):g} km — source secondaire",
            "date": "2026-12", "niveau": "National", "etiquette": "hypothese"},
           {"nom": f"Temps perdu : {ENGINE['valeur_heure']:g} DH/h, SMIG horaire 2026 — source secondaire", "date": "2026-12", "niveau": "National", "etiquette": "hypothese"},
           {"nom": f"Comparaison : {(ENGINE.get('voiture') or CAR)['nom']}, {(ENGINE.get('voiture') or CAR)['tarif_km']:g} DH/km sans minimum — source secondaire",
            "date": "2026-12", "niveau": "National", "etiquette": "hypothese"}] if ENGINE else []),
        {"nom": ENGINE["source_trajets"] if ENGINE else "Temps de trajet et coût par dossier", "date": "2026-12" if ENGINE else "—",
         "niveau": "Commune", "etiquette": LABEL},
    ]
