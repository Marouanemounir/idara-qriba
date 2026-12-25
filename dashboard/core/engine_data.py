"""Per-commune results of the cost engine API (Marouane's), turned into the tables the dashboard uses.

The dashboard reads, for each procedure, the trip computed by the engine (OSRM road time and distance
to the competent office) and the engine's own assumptions. Key figures, rankings and scenarios are
then computed here on those trips, with the same cost formula as the engine. A commune the engine
does not compute stays null and is shown in grey.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import requests

TIMEOUT = 30
SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "engine_snapshot" / "moteur.json"

# Engine office types -> label shown, and office types of data/processed/guichets.parquet for the map layer.
TYPES = {
    "tribunal": ("Tribunal", ["tribunal"]),
    "police": ("Police", ["police_cnie"]),
    "autorite_locale": ("Annexe administrative / caïdat", ["autorite_locale"]),
    "commune": ("Commune — état civil", ["commune"]),
    "cnss": ("Agence CNSS", []),
    "conservation_fonciere": ("Conservation foncière", []),
    "immatriculation_permis": ("Centre d'immatriculation", []),
}

# Display order: the procedures where distance weighs most come first.
ORDER = ["cnss", "casier_judiciaire", "cnie", "certificat_propriete", "passeport", "acte_naissance", "acte_deces",
         "registre_commerce", "duplicata_titre_foncier", "perte_emploi"]

# Why the engine leaves a commune without a trip, from the procedure's competence rule (the engine never
# falls back to an office that is not competent).
WHY = {
    "ressort": "tribunal du ressort pas encore rattaché à cette commune dans le moteur (décret 2.23.665)",
    "meme_commune": "la démarche se fait dans la commune de résidence, et aucun guichet « {type} » n'y est recensé (Géoportail 2022)",
    "province": "aucun guichet « {type} » recensé dans la province (Géoportail 2022)",
    "pays": "aucun guichet « {type} » localisé",
}


def _get(base: str, path: str, **params):
    r = requests.get(base + path, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def load(base: str) -> dict:
    """Catalog, assumptions and per-commune trips for every procedure the engine knows."""
    health = _get(base, "/sante")
    communes = _get(base, "/communes")
    if not communes:
        raise ValueError("engine serves no commune")
    sample = communes[0]["code"]
    online = {r["id"]: r.get("deja_en_ligne", False) for r in _get(base, "/classement", par="demarche")["classement"]}
    src = _get(base, "/sources")
    hyp, rules = src["hypotheses"], src.get("fiches", {})
    catalog, trips = [], {}
    for d in _get(base, "/demarches"):
        did = d["id"]
        detail = _get(base, "/cout", commune=sample, demarche=did)
        kind = detail["guichet"]["type"]
        label, types = TYPES.get(kind, (kind, []))
        catalog.append({"id": did, "nom": d["nom"]["fr"], "type_guichet": label, "types": types,
                        "en_ligne": "partiel" if online.get(did) else "non",
                        "administration": (d.get("source") or {}).get("nom", ""),
                        "frais": detail["frais"]["valeur"],
                        "nb_deplacements": detail["hypotheses"]["nb_deplacements"]["valeur"],
                        "competent": detail["guichet"].get("competent", {}).get("fr", ""),
                        "motif": WHY.get(((rules.get(did) or {}).get("competence") or {}).get("regle"), "guichet compétent non localisé").format(type=label)})
        geo = _get(base, "/carte", demarche=did, zone="toutes")
        # The engine's own cost is kept: it is computed on unrounded km and minutes.
        trips[did] = {f["properties"]["code"]: (f["properties"].get("minutes_aller"), f["properties"].get("km_aller"),
                                                 f["properties"].get("guichet"), f["properties"].get("cout_dh"), f["properties"].get("a_confirmer"))
                      for f in geo["features"]}
    catalog.sort(key=lambda c: (ORDER.index(c["id"]) if c["id"] in ORDER else len(ORDER), c["nom"]))
    # Default transport: a seat in a shared taxi or coach; the private car is only a comparison.
    modes = hyp.get("transports") or {}
    shared, car = modes.get("partage") or {}, modes.get("individuel") or {}
    return {"catalog": catalog, "trips": trips, "communes_servies": health.get("communes"),
            "tarif_km": shared.get("tarif_km_dh", hyp["tarif_km_dh"]["valeur"]), "valeur_heure": hyp["valeur_heure_dh"]["valeur"],
            "tarif_min": shared.get("minimum_dh", 0), "a_pied_km": shared.get("a_pied_km", 0),
            "transport_nom": (shared.get("nom") or {}).get("fr", "grand taxi partagé ou car"),
            "voiture": {"tarif_km": car.get("tarif_km_dh", 3.0), "tarif_min": car.get("minimum_dh", 0), "a_pied_km": car.get("a_pied_km", 0),
                        "nom": (car.get("nom") or {}).get("fr", "voiture personnelle ou taxi entier")},
            "tarif_note": (hyp.get("tarif_km_dh") or {}).get("note", ""),
            "source_trajets": "Moteur Idara Qriba : OSRM sur OpenStreetMap, guichet compétent (Géoportail 2022, décret 2.23.665)",
            "charge_le": datetime.now().strftime("%d/%m/%Y à %H:%M")}


def save_snapshot(data: dict) -> None:
    """Keep the last valid engine results, so that a failure of the engine never shows invented figures."""
    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    tmp = SNAPSHOT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SNAPSHOT)


def load_snapshot() -> dict | None:
    if not SNAPSHOT.exists():
        return None
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    data["trips"] = {d: {c: tuple(v) for c, v in t.items()} for d, t in data["trips"].items()}
    return data
