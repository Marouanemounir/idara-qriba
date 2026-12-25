"""Dashboard computations: map, ranking and simulation. Same engine as /cout, no other formula."""
import json
from functools import cached_property
from statistics import median

import geopandas as gpd
import shapely

from .cost import CALCULE, HYPOTHESE, INDISPONIBLE, labelled
from .data import Store
from .service import NotFound, cost_for

SCENARIOS = {
    "en_ligne": "Démarche entièrement en ligne : aucun déplacement",
    "un_deplacement": "Un seul déplacement au lieu de deux",
    "guichet_local": "Un guichet (fixe ou mobile) au centre de chaque commune visée",
}
NOTE = "Moyennes pondérées par la population 2024, sur les seules communes où le guichet est localisé. Attente au guichet non comptée."


def wmean(pairs: list[tuple[float, float]]) -> float | None:
    """Weighted mean of (value, weight); None when nothing is known."""
    w = sum(p for _, p in pairs)
    return round(sum(v * p for v, p in pairs) / w, 2) if w else None


class Analysis:
    def __init__(self, store: Store):
        self.store = store

    @cached_property
    def shapes(self) -> dict[str, dict]:
        """Simplified shapes: communes of the active regions, provinces for the national view."""
        g = gpd.read_parquet(self.store.root / "data/processed/communes.parquet")
        g = g[g.niveau.eq("commune") & g.geometry.notna()].reset_index(drop=True)
        zone = g[g.code.map(lambda c: self.store.communes[c]["en_zone"])].reset_index(drop=True)
        prov = g.dissolve("code_province").reset_index()
        # Coverage simplification keeps shared borders shared (no gap between neighbours)
        geo = lambda s, tol: [json.loads(x) for x in shapely.to_geojson(shapely.set_precision(shapely.coverage_simplify(s.to_numpy(), tol), 1e-4))]
        return {"regions": dict(zip(zone.code, geo(zone.geometry, 0.004))), "national": dict(zip(prov.code_province, geo(prov.geometry, 0.02)))}

    def _codes(self, region: str | None) -> list[str]:
        if region is not None and region not in self.store.regions:
            raise NotFound("region_inconnue", regions=self.store.regions)
        return [c for c, v in self.store.communes.items() if v["en_zone"] and region in (None, str(v["code_region"]))]

    def _sheet(self, demarche: str | None):
        if demarche not in self.store.sheets:
            raise NotFound("demarche_inconnue", demarches=list(self.store.sheets))
        return self.store.sheets[demarche]

    def _row(self, code: str, demarche: str, overview: bool = True, **s) -> dict:
        r, c = cost_for(self.store, code, demarche, check_zone=False, overview=overview, **s), self.store.communes[code]
        loc = r["guichet"]["localise"]
        return {
            "code": code, "commune": c["nom_affiche"], "commune_ar": c["nom_ar"], "province": c["province"], "region": c["region"],
            "population": c["population"], "taux_pauvrete_2024": c["taux_pauvrete_2024"],
            "cout_dh": r["cout"]["total"]["valeur"], "minutes_aller": r["trajet"]["minutes_aller"]["valeur"], "km_aller": r["trajet"]["km_aller"]["valeur"],
            "guichet": loc["nom"] if loc else None, "etiquette_guichet": r["guichet"]["etiquette"], "etiquette": r["cout"]["total"]["etiquette"],
            "a_confirmer": loc["a_confirmer"] if loc else None,
        }

    def _meta(self, demarche: str, km_rate, hour_value, transport=None) -> dict:
        h, s = self.store.hypotheses, self.store.sheets[demarche]
        pick = lambda v, k: h[k]["valeur"] if v is None else v
        mode = transport or next(iter(h["transports"]))
        km_rate = h["transports"][mode]["tarif_km_dh"] if km_rate is None else km_rate
        return {"demarche": {"id": demarche, **s["nom"]}, "source_fiche": s["source"], "note": NOTE, "transport": {"id": mode, "nom": h["transports"][mode]["nom"]}, "hypotheses": {
            "nb_deplacements": labelled(s["nb_deplacements"], HYPOTHESE), "tarif_km_dh": labelled(pick(km_rate, "tarif_km_dh"), HYPOTHESE, "DH/km"),
            "valeur_heure_dh": labelled(pick(hour_value, "valeur_heure_dh"), HYPOTHESE, "DH/h")}}

    def map(self, demarche: str, zone: str, **s) -> dict:
        self._sheet(demarche)
        feats = []
        if zone == "regions":
            for code in self._codes(None):
                feats.append({"type": "Feature", "id": code, "geometry": self.shapes["regions"].get(code), "properties": self._row(code, demarche, **s)})
        elif zone == "toutes":  # every commune, only with its competent office; the dashboard has its own shapes
            feats = [{"type": "Feature", "id": c, "geometry": None, "properties": self._row(c, demarche, overview=False, **s)} for c in self.store.communes]
        else:
            groups: dict[str, list[dict]] = {}
            for code, c in self.store.communes.items():
                groups.setdefault(c["code_province"], []).append(self._row(code, demarche, **s))
            for pc, rows in groups.items():
                known = [r for r in rows if r["cout_dh"] is not None]
                feats.append({"type": "Feature", "id": pc, "geometry": self.shapes["national"].get(pc), "properties": {
                    "code_province": pc, "province": rows[0]["province"], "region": rows[0]["region"], "population": sum(r["population"] or 0 for r in rows),
                    "cout_dh": wmean([(r["cout_dh"], r["population"] or 0) for r in known]),
                    "minutes_aller": wmean([(r["minutes_aller"], r["population"] or 0) for r in known]),
                    "communes": len(rows), "communes_calculees": len(known), "etiquette": CALCULE if known else INDISPONIBLE}})
        vals = sorted(f["properties"]["cout_dh"] for f in feats if f["properties"]["cout_dh"] is not None)
        return {"type": "FeatureCollection", **self._meta(demarche, **s), "zone": zone, "niveau": "province" if zone == "national" else "commune",
                "legende": {"min": vals[0] if vals else None, "mediane": round(median(vals), 2) if vals else None, "max": vals[-1] if vals else None,
                            "indisponibles": len(feats) - len(vals), "gris": "cout_dh = null : guichet non localisé, à afficher en gris et jamais comme 0"},
                "attribution": "Limites : HCP/OSM ; trajets : © contributeurs OpenStreetMap (ODbL)", "features": feats}

    def rank_communes(self, demarche, region, critere, limite, **s) -> dict:
        self._sheet(demarche)
        k = "cout_dh" if critere == "cout" else "minutes_aller"
        rows = [self._row(c, demarche, **s) for c in self._codes(region)]
        known = sorted((r for r in rows if r[k] is not None), key=lambda r: (-r[k], r["code"]))
        return {**self._meta(demarche, **s), "critere": critere, "region": region, "communes": len(rows), "communes_classees": len(known),
                "communes_indisponibles": len(rows) - len(known), "classement": [{"rang": i, **r} for i, r in enumerate(known[:limite], 1)]}

    def rank_procedures(self, region, every=False, **s) -> dict:
        codes, out = self._codes(region), []
        for d, sheet in (self.store.sheets if every else self.store.main_sheets).items():
            known = [r for r in (self._row(c, d, **s) for c in codes) if r["cout_dh"] is not None]
            fee, m = sheet["frais"]["valeur"], wmean([(r["cout_dh"], r["population"] or 0) for r in known])
            out.append({"id": d, "nom": sheet["nom"], "cout_moyen_dh": m, "frais_dh": fee, "cout_acces_moyen_dh": None if m is None or fee is None else round(m - fee, 2),
                        "minutes_aller_moyennes": wmean([(r["minutes_aller"], r["population"] or 0) for r in known]),
                        "communes_calculees": len(known), "communes": len(codes), "deja_en_ligne": bool(sheet.get("en_ligne")), "etiquette": CALCULE if known else INDISPONIBLE})
        out.sort(key=lambda r: -(r["cout_acces_moyen_dh"] if r["cout_acces_moyen_dh"] is not None else -1))
        return {"note": NOTE + " Le classement porte sur le coût d'accès, hors frais. Les démarches ne couvrent pas toutes les mêmes communes : comparer avec prudence.",
                "region": region, "classement": [{"rang": i, **r} for i, r in enumerate(out, 1)]}

    def simulate(self, demarche, scenario, region, codes, per_1000, **s) -> dict:
        trips = self._sheet(demarche)["nb_deplacements"]
        codes = list(dict.fromkeys(codes)) if codes else self._codes(region)
        if any(not self.store.places[c]["en_zone"] for c in codes):
            raise NotFound("hors_zone")
        fee, rows = self.store.sheets[demarche]["frais"]["valeur"], []
        for c in codes:
            b = self._row(c, demarche, **s)
            if b["cout_dh"] is None:
                continue
            if scenario == "guichet_local":
                after = float(fee)  # office at the starting point: no distance, no travel time
            else:
                n = 0 if scenario == "en_ligne" else min(1, trips)
                after = cost_for(self.store, c, demarche, trips=n, **s)["cout"]["total"]["valeur"]
            rows.append((b, after))
        avg = lambda f: wmean([(f(b, a), b["population"] or 0) for b, a in rows])
        pop = sum(b["population"] or 0 for b, _ in rows)
        total = None if per_1000 is None or not rows else round(sum((b["cout_dh"] - a) * (b["population"] or 0) * per_1000 / 1000 for b, a in rows))
        top = sorted(rows, key=lambda x: -(x[0]["cout_dh"] - x[1]))[:10]
        return {**self._meta(demarche, **s), "scenario": {"id": scenario, "description": SCENARIOS[scenario], "etiquette": HYPOTHESE},
                "communes": len(codes), "communes_calculees": len(rows), "population_calculee": pop,
                "avant_dh": labelled(avg(lambda b, a: b["cout_dh"]), CALCULE, "DH par demande"),
                "apres_dh": labelled(avg(lambda b, a: a), CALCULE, "DH par demande"),
                "gain_dh": labelled(avg(lambda b, a: b["cout_dh"] - a), CALCULE, "DH par demande"),
                "demandes_pour_1000_hab": labelled(per_1000, HYPOTHESE, "demandes par an", "Volume réel inconnu : à fournir par l'utilisateur"),
                "gain_total_annuel_dh": labelled(total, CALCULE, "DH par an", "gain x population x taux de demandes supposé"),
                "communes_qui_gagnent_le_plus": [{"code": b["code"], "commune": b["commune"], "province": b["province"], "avant_dh": b["cout_dh"], "apres_dh": round(a, 2), "gain_dh": round(b["cout_dh"] - a, 2)} for b, a in top],
                "non_compte": "Coût de mise en place de la mesure, accès à internet et attente au guichet."}
