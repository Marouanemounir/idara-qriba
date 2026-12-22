"""Per-commune results of the cost engine API (Marouane's), turned into the tables the dashboard uses.

The dashboard reads, for each procedure, the trip computed by the engine (OSRM road time and distance
to the competent office) and the engine's own assumptions. Key figures, rankings and scenarios are
then computed here on those trips, with the same cost formula as the engine. A commune the engine
does not compute stays null and is shown in grey.
"""
from __future__ import annotations

import requests

TIMEOUT = 30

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
ORDER = ["casier_judiciaire", "cnie", "passeport", "certificat_propriete", "cnss", "acte_naissance", "acte_deces"]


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
    hyp = _get(base, "/sources")["hypotheses"]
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
                        "nb_deplacements": detail["hypotheses"]["nb_deplacements"]["valeur"]})
        geo = _get(base, "/carte", demarche=did, zone="regions")
        trips[did] = {f["properties"]["code"]: (f["properties"].get("minutes_aller"), f["properties"].get("km_aller"),
                                                 f["properties"].get("guichet"))
                      for f in geo["features"]}
    catalog.sort(key=lambda c: ORDER.index(c["id"]) if c["id"] in ORDER else len(ORDER))
    return {"catalog": catalog, "trips": trips, "communes_servies": health.get("communes"),
            "tarif_km": hyp["tarif_km_dh"]["valeur"], "valeur_heure": hyp["valeur_heure_dh"]["valeur"],
            "source_trajets": "Moteur Idara Qriba : OSRM sur OpenStreetMap, guichet compétent (Géoportail 2022, décret 2.23.665)"}
