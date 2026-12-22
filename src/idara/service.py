"""Single computation used by /cout and by the bot."""
from .cost import CALCULE, HYPOTHESE, INDISPONIBLE, OFFICIEL, Assumptions, compute, labelled
from .data import TYPE_AR, TYPE_FR, Store

ROUTING = "OSRM sur OpenStreetMap, voiture, sans trafic ; guichets : Géoportail 2022 (data.gov.ma)"


class NotFound(Exception):
    """The answer is 'je ne sais pas'. `reason` is a stable code."""

    def __init__(self, reason: str, **info):
        super().__init__(reason)
        self.reason, self.info = reason, info


GEOPORTAL = "Géoportail des services publics 2022 (data.gov.ma)"
DECREE = "Décret 2.23.665 (carte judiciaire, à jour au 16/03/2026)"
OSM = "OpenStreetMap, extrait du 20/12/2026 (ODbL)"


UNCHECKED = "à confirmer : guichets non vérifiés dans cette région"


def find_office(store: Store, code: str, sheet: dict, overview: bool = False) -> dict | None:
    """Apply the competence rule. Never fall back to a non-competent office."""
    rule, kind = sheet["competence"]["regle"], sheet["type_guichet"]
    scope = {"pays": "pays", "ressort": "ressort"}.get(rule, "province")
    d = store.distances.get((code, kind, scope))
    if not d and overview and rule == "ressort" and not store.communes[code]["en_zone"]:
        d = store.distances.get((code, kind, "pays"))  # national overview only: the decree is matched for active regions
    if not d:
        return None
    office = store.offices[int(d["ligne_guichet"])]
    if rule == "meme_commune" and office["code"] != code:
        return None
    # OSRM returns about -1 m for some same-point trips: rounding artefact, not a distance
    km = 0.0 if d["route_km"] is not None and -0.01 < d["route_km"] < 0 else d["route_km"]
    return {**office, "minutes": d["minutes"], "km": km, "source_point": d["source_point"]}


def cost_for(store: Store, commune: str, demarche: str, trips=None, km_rate=None, hour_value=None, check_zone=True) -> dict:
    c = store.communes.get(commune)
    if not c:
        raise NotFound("commune_inconnue")
    if check_zone and not c["couverte"]:
        raise NotFound("hors_zone", commune=c["nom_affiche"], region=c["region"])
    s = store.sheets.get(demarche)
    if not s:
        raise NotFound("demarche_inconnue")
    h = store.hypotheses
    a = Assumptions(
        s["nb_deplacements"] if trips is None else trips,
        h["tarif_km_dh"]["valeur"] if km_rate is None else km_rate,
        h["valeur_heure_dh"]["valeur"] if hour_value is None else hour_value,
    )
    o = find_office(store, commune, s, overview=not check_zone)
    minutes, km = (o["minutes"], o["km"]) if o else (None, None)
    fee = s["frais"]["valeur"]
    res = compute(fee, km, minutes, a)
    kind = s["type_guichet"]
    here = bool(o and o["code"] == commune)
    return {
        "commune": {k: c[k] for k in ("code", "nom_affiche", "nom_ar", "province", "region")},
        "demarche": {"id": s["id"], **s["nom"], "court_ar": s["court"]["ar"]},
        "guichet": {
            "competent": s["guichet"], "type": kind,
            "localise": None if not o else {
                "nom": f"{TYPE_FR[kind]}, {o['nom_affiche']}", "nom_type_ar": TYPE_AR[kind],
                "commune": o["nom_affiche"], "commune_ar": (store.communes.get(o["code"]) or {}).get("nom_ar") or o["nom_affiche"],
                "province": o["province"], "nom_source": o["nom_fr"], "lon": o["lon"], "lat": o["lat"], "dans_la_commune": here,
                "a_confirmer": store.to_confirm.get(int(o["ligne"])) or (None if c["en_zone"] else UNCHECKED),
                "source": DECREE if o["ligne"] >= 920000 else OSM if o["ligne"] >= 910000 else DECREE if o["ligne"] >= 900000 else GEOPORTAL,
            },
            "etiquette": s["competence"]["etiquette"] if o else INDISPONIBLE,
            "source": s["competence"]["source"],
        },
        "trajet": {
            "minutes_aller": labelled(None if minutes is None else round(minutes), CALCULE, "min", ROUTING),
            "km_aller": labelled(None if km is None else round(km, 1), CALCULE, "km", ROUTING),
            "depart": None if not o else {
                "point": o["source_point"], "etiquette": HYPOTHESE,
                "note": "Départ du centre de la commune : depuis un douar, le trajet peut être plus long."},
        },
        "frais": {**labelled(fee, s["frais"]["etiquette"], "DH", s["source"]["url"]), "detail": s["frais"]["detail"]},
        "hypotheses": {
            "nb_deplacements": labelled(a.trips, HYPOTHESE, "", h["nb_deplacements"]["note"]),
            "tarif_km_dh": labelled(a.km_rate, HYPOTHESE, "DH/km", h["tarif_km_dh"]["note"]),
            "valeur_heure_dh": labelled(a.hour_value, HYPOTHESE, "DH/h", h["valeur_heure_dh"]["note"]),
        },
        "cout": {
            "transport_aller_retour": labelled(res["transport_dh"], CALCULE, "DH"),
            "temps_perdu_aller_retour": labelled(res["temps_perdu_dh"], CALCULE, "DH"),
            "total": labelled(res["total_dh"], CALCULE, "DH", "frais + nb_déplacements x (transport + temps perdu) ; attente au guichet non comptée"),
        },
        "pieces": {
            "fr": s.get("pieces"), "ar": s.get("pieces_ar"),
            "etiquette": OFFICIEL if s.get("pieces") else INDISPONIBLE,
            "note": "Texte arabe officiel ; le français est notre traduction." if s.get("pieces") else "Aucune liste officielle trouvée.",
        },
        "delai": s["delai"], "precision": s.get("precision"), "en_ligne": s.get("en_ligne"), "source": s["source"],
    }
