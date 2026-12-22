"""guichets.parquet: public offices with a provisional keyword-based type.

Sources:
- Géoportail maps.service-public.ma (data.gov.ma, May 2022): 17,500 points with WKT coordinates.
- Adresses des administrations (data.gov.ma): ~14,000 offices WITHOUT coordinates (kept, flagged).
The type is provisional (keywords) until Marouane's classification exists: column type_source says so.
"""
import re

import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED, RAW, match_names, norm_fr

GEO = RAW / "data_gov_ma" / "coordonnees-alphanumeriques-des-administrations-disponibles-sur-le-portail-maps-service-public-ma__donnees-geoportail-open-data-2022.xlsx"
ADR = RAW / "data_gov_ma" / "liste-des-coordonnees-alphanumeriques-des-administrations-publiques__adresses-des-administrations-au-maroc.xlsx"

# (type, is_public_counter, pattern). First match wins: order matters.
RULES = [
    ("hors_guichet_transport", False, r"arr[eê]t de bus|taxi|gare routi|gare ferroviaire|^gare|compagnie de transport|tramway|parking"),
    ("hors_guichet_banque", False, r"^banque|cr[eé]dit (du|agricole)|attijari|bmce|bank of africa|\bcih\b|soci[eé]t[eé] g[eé]n[eé]rale|al barid bank|wafa"),
    ("hors_guichet_sport_jeunesse", False, r"terrain|stade|maison des jeunes|piscine|complexe sportif|salle (de sport|couverte)|foyer f[eé]minin"),
    ("hors_guichet_enseignement", False, r"^(e|é)cole|lyc[eé]e|coll[eè]ge|groupe scolaire|facult[eé]|universit|institut sp[eé]cialis|ofppt|centre de formation|[eé]cole nationale|ensa|encg|cpge"),
    ("hors_guichet_pharmacie", False, r"^pharmacie"),
    ("hors_guichet_autre", False, r"^h[oô]tel|mosqu[eé]e|biblioth[eè]que|^caf[eé]|restaurant"),
    ("representation_etrangere", False, r"ambassade|consulat|repr[eé]sentation diplomatique"),
    ("commune", True, r"^commune|municipalit|arrondissement (urbain|communal)|bureau (d.)?[eé]tat civil|[eé]tat civil|^arrondissement (de |d.)(?!police)"),
    ("autorite_locale", True, r"ca[iï]dat|pachalik|annexe administrative|^annexe\b|^wilaya|^pr[eé]fecture|^province|^cercle|district"),
    ("tribunal", True, r"tribunal|cour d.appel|cour de cassation|juge r[eé]sident|greffe|centre de juge"),
    ("cnss", True, r"s[eé]curit[eé] sociale|\bcnss\b"),
    ("impots", True, r"imp[oô]ts|\bdgi\b|enregistrement et du timbre"),
    ("tresorerie", True, r"tr[eé]sorerie|perception"),
    ("conservation_fonciere", True, r"conservation fonci|ancfcc|cadastre|cartographie"),
    ("douane", True, r"douane|d[eé]douanement"),
    ("police_cnie", True, r"s[uû]ret[eé]|police|dgsn|carte nationale|identit[eé] nationale"),
    ("gendarmerie", True, r"gendarmerie"),
    ("poste", True, r"poste|barid|amana"),
    ("eau_electricite", True, r"onee|onep|\bone\b|distribution d.eau|r[eé]gie|redal|lydec|amendis|radeel|radeef|radeema|radem|ramsa"),
    ("peche_ports", True, r"p[eê]che|\bport\b|portuaire|marine marchande|\bonp\b|\banp\b"),
    ("sante", True, r"sant[eé]|dispensaire|h[oô]pital|\bchu\b|centre hospitalier|clinique|maternit|cnops|amo"),
    ("agriculture", True, r"onssa|agricult|ormva|eaux et for[eê]ts|anef"),
    ("autre_administration", True, r"direction|d[eé]l[eé]gation|agence|office|minist[eè]re|centre r[eé]gional|chambre|entraide|protection civile|tr[eé]sor|coordination|acad[eé]mie|caisse|conseil|haut.commissariat"),
]
_COMPILED = [(t, pub, re.compile(p, re.I)) for t, pub, p in RULES]


def classify(name: str):
    for t, pub, rx in _COMPILED:
        if isinstance(name, str) and rx.search(name):
            return t, pub
    return "non_classe", None


def parse_wkt(wkt):
    m = re.match(r"POINT\s*\(\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*\)", str(wkt))
    return (float(m.group(2)), float(m.group(1))) if m else (np.nan, np.nan)


def main():
    communes = pd.read_parquet(INTERIM / "communes_base.parquet")
    hier = pd.read_parquet(INTERIM / "hierarchy.parquet")
    arr = hier[hier.niveau == "arrondissement"].copy()
    arr["commune_code"] = arr.code.str[:7]  # arrondissement 8-digit code -> its 7-digit city commune
    units = pd.concat([
        communes[["code", "nom_fr", "province_code"]].assign(target=communes.code),
        arr[["code", "nom_fr", "province_code"]].assign(target=arr.commune_code),
    ])
    provinces = communes.drop_duplicates("province_code")[["province_code", "province"]]

    g = pd.read_excel(GEO, dtype=str)
    g = g[g["Nom français"].notna() | g["Nom arabe"].notna()].copy()
    g[["lat", "lon"]] = g.WKT.apply(lambda w: pd.Series(parse_wkt(w)))
    out = pd.DataFrame({
        "id": ["GEO-" + str(i + 1).zfill(5) for i in range(len(g))],
        "nom": g["Nom français"].str.strip(), "nom_ar": g["Nom arabe"].str.strip(),
        "site_web": g["Site web"], "commune_brut": g["Commune (fr)"].str.strip(), "province_brut": g["Province (fr)"].str.strip(),
        "lat": g.lat.values, "lon": g.lon.values,
        "source": "data.gov.ma — Géoportail maps.service-public.ma", "date": "2022-05",
    })
    raw = pd.read_excel(ADR, dtype=str, header=None)
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip().eq("nom_fr")][0]
    a = pd.read_excel(ADR, dtype=str, skiprows=hdr)
    a.columns = a.columns.str.strip()
    a = a[a.nom_fr.notna()]
    out = pd.concat([out, pd.DataFrame({
        "id": ["ADR-" + str(i + 1).zfill(5) for i in range(len(a))],
        "nom": a.nom_fr.str.strip(), "nom_ar": a.nom_ar.str.strip(), "administration": a["organisme de tutelle"].str.strip(),
        "site_web": a.siteweb, "commune_brut": a.commune.str.strip(), "province_brut": a.province.str.strip(),
        "lat": np.nan, "lon": np.nan,
        "source": "data.gov.ma — Adresses des administrations (sans coordonnées)", "date": "voir docs/downloads.md",
    })], ignore_index=True)

    out[["type_guichet", "est_guichet_public"]] = out.nom.apply(lambda n: pd.Series(classify(n)))
    out["type_source"] = "provisoire — mots-clés sur le nom (scripts/build_guichets.py)"
    out["geolocalise"] = out.lat.notna()
    # Points must fall in Morocco's bounding box (Tanger to Lagouira).
    bad = out.geolocalise & ~(out.lat.between(20.7, 36.1) & out.lon.between(-17.3, -0.9))
    out.loc[bad, "geolocalise"] = False
    out["coord_hors_maroc"] = bad

    # Province then commune by name (spatial assignment with OSM polygons is done in build_communes.py).
    pm = match_names(out[["province_brut"]].drop_duplicates(), provinces, "province_brut", "province", right_key="province_code", fuzzy_min=88)
    out = out.merge(pm[["province_brut", "match_code", "match_method"]].rename(columns={"match_code": "province_code", "match_method": "province_match"}), on="province_brut", how="left")
    out.loc[out.province_match.isin(["ambigu", "non_apparie"]), "province_code"] = None
    keys = out[["commune_brut", "province_code"]].drop_duplicates()
    cm = match_names(keys, units, "commune_brut", "nom_fr", block="province_code", right_key="target")
    out = out.merge(cm[["commune_brut", "province_code", "match_code", "match_method", "a_valider"]].rename(
        columns={"match_code": "commune_code_nom", "match_method": "commune_match_nom", "a_valider": "commune_a_valider"}),
        on=["commune_brut", "province_code"], how="left")
    out.loc[out.commune_match_nom.isin(["ambigu", "non_apparie"]), "commune_code_nom"] = None
    out.to_parquet(INTERIM / "guichets_base.parquet", index=False)

    geo = out[out.source.str.contains("Géoportail")]
    print("Géoportail:", len(geo), "| géolocalisés:", int(geo.geolocalise.sum()), "| hors Maroc:", int(geo.coord_hors_maroc.sum()))
    print("types (Géoportail):\n", geo.type_guichet.value_counts().to_string())
    print("province appariée (toutes sources):", out.province_match.value_counts(dropna=False).to_dict())
    print("commune par nom:", out.commune_match_nom.value_counts(dropna=False).to_dict())


if __name__ == "__main__":
    main()
