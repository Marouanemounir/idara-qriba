"""Generate docs/downloads.md, docs/data_dictionary.md and docs/controle_carte.html (self-contained)."""
import hashlib
import json
from datetime import date

import pandas as pd

from common import INTERIM, PROCESSED, RAW, ROOT

DOCS = ROOT / "docs"
TODAY = date.today().isoformat()

EXTRA_SOURCES = [  # non-CKAN downloads: (file, url, licence, note)
    ("hcp/hcp_population_legale_rgph2024.xlsx", "https://www.hcp.ma/file/242341/", "Non précisée sur hcp.ma (citer : HCP, RGPH 2024)", "Population légale par région, province, commune"),
    ("hcp/hcp_pauvrete_multidimensionnelle_2014_2024_mai2025.xls", "https://www.hcp.ma/file/245096/", "Non précisée sur hcp.ma (citer : HCP, mai 2025)", "Fichier .xls malgré le lien ; 3 feuilles Ensemble/Urbain/Rural"),
    ("hcp/hcp_population_menages_douars_rgph2024_oct2025.xlsx", "https://www.hcp.ma/file/245768/", "Non précisée sur hcp.ma (citer : HCP, RGPH 2024, oct. 2025)", "Population et ménages par douar (sans coordonnées)"),
    ("hdx/mar_admin_boundaries.xlsx", "https://data.humdata.org/dataset/cod-ab-mar", "CC BY-IGO", "Liste des unités COD-AB (régions, provinces)"),
    ("hdx/mar_admin_boundaries.geojson.zip", "https://data.humdata.org/dataset/cod-ab-mar", "CC BY-IGO", "Contours régions/provinces seulement ; provinces du Sud absentes : non utilisé"),
    ("osm/morocco-261220.osm.pbf", "https://download.geofabrik.de/africa/morocco/morocco-261220.osm.pbf", "ODbL 1.0 (© contributeurs OpenStreetMap)", "Extrait Geofabrik du 20/12/2026, MD5 vérifié ; source des contours de communes"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def downloads_md():
    ck = pd.read_csv(INTERIM / "downloads_ckan.csv")
    lines = ["# Journal des téléchargements", "", f"Généré le {TODAY} par `scripts/make_docs.py`. Données brutes dans `data/raw/` (immuables).", "",
             "| Fichier | Jeu de données | URL | Date | Taille (o) | SHA-256 | Licence |", "|---|---|---|---|---|---|---|"]
    for r in ck.itertuples():
        lines.append(f"| `{r.fichier}` | {r.titre} | {r.url} | 2026-12-21 | {r.taille} | `{r.sha256}` | {r.licence} |")
    for f, url, lic, note in EXTRA_SOURCES:
        p = RAW / f
        if p.exists():
            lines.append(f"| `data/raw/{f}` | {note} | {url} | 2026-12-21 | {p.stat().st_size} | `{sha256(p)}` | {lic} |")
    lines += ["", "Aucun téléchargement de plus de 1 Go. Overpass API (OSM) a été essayé puis abandonné (erreurs 406/502) au profit de l'extrait Geofabrik."]
    (DOCS / "downloads.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def profile(df, name, level, note=""):
    rows = [f"### `{name}`", "", f"- Lignes : {len(df):,} · Colonnes : {df.shape[1]} · Lignes en double : {int(df.astype(str).duplicated().sum())}",
            f"- Niveau géographique : {level}", "- Encodage : UTF-8 (français et arabe vérifiés à la lecture)"]
    if note:
        rows.append(f"- {note}")
    rows += ["", "| Colonne | Type | % vides | Exemple |", "|---|---|---|---|"]
    for c in df.columns:
        s = df[c]
        ex = s.dropna().astype(str)
        ex = ex.iloc[0][:40].replace("|", "/") if len(ex) else ""
        rows.append(f"| `{c}` | {s.dtype} | {s.isna().mean() * 100:.1f} | {ex} |")
    return rows + [""]


def dictionary_md():
    out = ["# Dictionnaire des données", "", f"Généré le {TODAY}. Tables prêtes pour l'affichage dans `data/processed/` ; profil des sources brutes en fin de document.", "",
           "Étiquettes de fiabilité : **officiel** (valeur publiée telle quelle), **calculé** (dérivée par nous d'une source officielle), "
           "**hypothèse** (correspondance ou valeur à valider), **indisponible**.", "", "## Tables traitées", ""]
    out += profile(pd.read_parquet(PROCESSED / "communes.parquet"), "communes.parquet", "commune (1 503 communes HCP, code géographique HCP)",
                   "Clé : `code` (code HCP). `geo_source` : osm_contour / osm_lieu / siege_commune. `pauvrete_niveau_geo_*` dit à quel niveau le taux est publié.")
    out += profile(pd.read_parquet(PROCESSED / "guichets.parquet"), "guichets.parquet", "point (guichet), rattaché à une commune",
                   "`type_guichet` est PROVISOIRE (mots-clés), à remplacer par la classification de Marouane. Filtrer `geolocalise & est_guichet_public` pour la carte.")
    out += profile(pd.read_parquet(PROCESSED / "demarches.parquet"), "demarches.parquet", "démarche (pas de niveau géographique)",
                   "`liste_courante=True` : Idarati 2025 (arabe). Les listes 2016 FR/AR sont gardées pour la traduction et la comparaison.")
    out += profile(pd.read_parquet(PROCESSED / "watiqa.parquet"), "watiqa.parquet", "commune (nom seul dans la source, sans province)")
    out += ["## Sources brutes (profil sommaire)", ""]
    for f in sorted(RAW.rglob("*.xls*")):
        for sheet, df in pd.read_excel(f, sheet_name=None, header=None, dtype=str).items():
            df = df.dropna(how="all").dropna(axis=1, how="all")
            out.append(f"- `{f.relative_to(RAW)}` [{sheet}] : {df.shape[0]:,} lignes brutes × {df.shape[1]} colonnes, {df.isna().mean().mean() * 100:.0f} % de cellules vides")
    (DOCS / "data_dictionary.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def control_page():
    c = pd.read_parquet(PROCESSED / "communes.parquet")
    g = pd.read_parquet(PROCESSED / "guichets.parquet")
    g = g[g.geolocalise & g.est_guichet_public.eq(True)]
    gj = json.load(open(PROCESSED / "communes.geojson", encoding="utf-8"))
    com = [{"c": r.code, "n": r.nom_fr, "r": r.region, "p": r.province, "pop": int(r.population),
            "pv": None if pd.isna(r.pauvrete_taux_2024) else round(float(r.pauvrete_taux_2024), 2),
            "la": None if pd.isna(r.lat) else round(r.lat, 4), "lo": None if pd.isna(r.lon) else round(r.lon, 4),
            "s": r.geo_source or "aucune", "v": bool(r.geo_a_valider)} for r in c.itertuples()]
    gui = [[round(r.lat, 4), round(r.lon, 4), r.type_guichet] for r in g.itertuples()]
    outlines = [[[[round(x, 3), round(y, 3)] for x, y in ring] for poly in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]) for ring in poly[:1]] for f in gj["features"]]
    html = (DOCS / "controle_template.html").read_text(encoding="utf-8")
    html = html.replace("__COMMUNES__", json.dumps(com, ensure_ascii=False)).replace("__GUICHETS__", json.dumps(gui)).replace("__OUTLINES__", json.dumps(outlines)).replace("__DATE__", TODAY)
    (DOCS / "controle_carte.html").write_text(html, encoding="utf-8")
    print("page de contrôle :", round((DOCS / "controle_carte.html").stat().st_size / 1e6, 1), "Mo,", len(com), "communes,", len(gui), "guichets")


if __name__ == "__main__":
    downloads_md()
    dictionary_md()
    control_page()
