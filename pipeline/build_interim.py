"""Convert every raw workbook to parquet (values kept as text) and write the data dictionary."""
import pathlib, re, warnings
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
G, H, OUT = ROOT / "data/raw/data_gov_ma", ROOT / "data/raw/hcp", ROOT / "data/interim"
MPI = ["nom", "code", "niveau", "annee", "ipm", "taux_pauvrete", "intensite", "taux_vulnerabilite"]
# name: (glob, sheet, header row or None, first data row, column names or None, source date)
SPEC = {
    "idarati_2025": (G, "listes-des-actes*/*.xlsx", 0, 4, ["nom", "administration", "frais", "lieu_depot", "lieu_delivrance"], "28/10/2025"),
    "demarches_fr_2016": (G, "listes-des-dem*/*-fr.xlsx", 0, 3, ["nom", "administration", "frais", "lieu_depot", "lieu_delivrance"], "31/12/2016"),
    "demarches_ar_2016": (G, "listes-des-dem*/*-ar.xlsx", 0, 3, ["nom", "administration", "frais", "lieu_depot", "lieu_delivrance"], "31/12/2016"),
    "geoportail_2022": (G, "coordonnees-alpha*/*.xlsx", 0, 1, None, "05/2022"),
    "adresses_administrations": (G, "liste-des-coord*/*.xlsx", 0, 3, None, "voir ligne 2 du fichier"),
    "watiqa_2024": (G, "demandes-*/*.xlsx", 0, 5, ["commune", "demandes_traitees"], "2024"),
    "watiqa_reseau": (G, "liste-des-communes*/*.xls", 0, 1, ["region", "province", "commune"], "publié 12/2017"),
    "cnss_agences_2011": (G, "les-listes*/*.xls", 0, 1, None, "2011"),
    "poste_agences_geo": (G, "liste-des-agences-de-poste*/*.xls", 0, 1, None, "publié 12/2017"),
    "poste_agences_2011": (G, "liste-des-agences-postales/*.xls", 0, 1, None, "02/2011"),
    "codes_postaux_2018": (G, "codes-postaux*/codes-postaux-localites-2018.xlsx", 0, 1, None, "2018"),
    "codes_postaux_villes_2018": (G, "codes-postaux*/codes-postaux-des-villes-2018.xlsx", 0, 1, None, "2018"),
    "codes_postaux_2011_xls": (G, "codes-postaux*/*2011.xls", 0, 1, None, "02/2011"),
    "population_2024": (H, "population*", 0, 7, ["nom_fr", "marocains", "etrangers", "population", "menages", "nom_ar", "code"], "01/09/2024"),
    "pauvrete_2024": (H, "pauvrete*", 0, 6, None, "05/2025"),
    "douars_2024": (H, "douars*", 0, 4, None, "10/2025"),
    "douars_menages_2024": (H, "douars*", 1, 4, None, "10/2025"),
}


def clean(c):
    return re.sub(r"\s+", " ", str(c)).strip()


def load(name):
    base, pat, sheet, first, cols, _ = SPEC[name]
    path = next(base.glob(pat))
    d = pd.read_excel(path, sheet_name=sheet, header=None, dtype=str)
    head = d.iloc[first - 1]
    if name.startswith("douars"):
        head = [f"{b if pd.notna(b) else a}" for a, b in zip(d.iloc[1].ffill(), d.iloc[2])]
        head = [clean(h.split("——")[-1].strip("—")) for h in head]
    if name == "pauvrete_2024":
        head = MPI + [f"col_{i}" for i in range(8, d.shape[1])]
    d = d.iloc[first:].copy()
    d.columns = cols or [clean(h) for h in head]
    d.columns = [c if list(d.columns).count(c) == 1 else f"{c}_{i}" for i, c in enumerate(d.columns)]
    d = d.apply(lambda s: s.str.strip()).replace({"": None, "N-D": None, "nan": None})
    if name.startswith("douars"):  # drop the footnote rows below the table
        d = d[d.iloc[:, 0].fillna("").str.fullmatch(r"\d{11,13}")]
    return path, d.dropna(how="all").reset_index(drop=True)


def kind(s):
    s = s.dropna()
    if s.empty:
        return "vide"
    n = pd.to_numeric(s, errors="coerce").notna().mean()
    return "numérique" if n > .98 else f"mixte ({n:.0%} num.)" if n > .3 else "texte"


if __name__ == "__main__":
    md = ["# Dictionnaire de données", "", "Généré par `pipeline/build_interim.py`. Les parquet de `data/interim` gardent les valeurs en texte.",
          "« Vide » compte aussi `N-D`. « Encodage suspect » compte les cellules avec le caractère U+FFFD ou des séquences de type `Ã©`.", ""]
    for name in SPEC:
        path, d = load(name)
        d.to_parquet(OUT / f"{name}.parquet")
        sheets = pd.ExcelFile(path).sheet_names
        bad = int(d.apply(lambda s: s.str.contains("\ufffd|Ã.|Ø.Ù", na=False)).sum().sum())
        md += [f"## {name}", "", f"- Fichier : `{path.relative_to(ROOT).as_posix()}`", f"- Feuilles : {', '.join(sheets)}",
               f"- Lignes : {len(d)} ; lignes strictement en double : {int(d.duplicated().sum())} ; encodage suspect : {bad}",
               f"- Mise à jour de la source : {SPEC[name][5]}", "", "| Colonne | Type | Vide | Valeurs distinctes | Exemple |", "|---|---|---|---|---|"]
        for c in d:
            ex = d[c].dropna()
            perso = re.search("mail|ele?phone|TEL|fax", c, re.I)
            e = "" if ex.empty else "(masqué)" if perso else clean(ex.iloc[0])[:50].replace("|", "/")
            md.append(f"| {c.replace('|', '/')} | {kind(d[c])} | {d[c].isna().mean():.1%} | {d[c].nunique()} | {e} |")
        md.append("")
        print(name, d.shape, "dup", int(d.duplicated().sum()), "bad", bad)
    (ROOT / "docs/data_dictionary.md").write_text("\n".join(md), encoding="utf8")
