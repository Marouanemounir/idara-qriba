"""Territorial hierarchy (region > province/prefecture > commune) from the HCP RGPH 2024 legal population,
joined with the HCP multidimensional poverty base (May 2025) on the HCP geographic code.

Writes data/interim/hierarchy.parquet and data/interim/communes_base.parquet.
"""
import pandas as pd

from common import INTERIM, RAW, norm_fr

POP = RAW / "hcp" / "hcp_population_legale_rgph2024.xlsx"
PAUV = RAW / "hcp" / "hcp_pauvrete_multidimensionnelle_2014_2024_mai2025.xls"
# The 6 big cities whose poverty is published per arrondissement only (Casablanca also at commune level).
CITY_WITH_ARRONDISSEMENTS = {"1511010", "3231010", "4421010", "4441010", "6141010", "7351010"}


def parse_population() -> pd.DataFrame:
    df = pd.read_excel(POP, header=None, dtype=str, skiprows=7)
    df.columns = ["libelle", "marocains", "etrangers", "population", "menages", "libelle_ar", "code"]
    df = df.dropna(subset=["libelle"]).copy()
    df["libelle"], df["code"] = df.libelle.str.strip(), df.code.fillna("").str.strip()
    # The file holds three blocks (urban, rural, total). Only the total block lists provinces and communes.
    start = df.index[df.libelle.eq("Ensemble du territoire national")][0]
    df = df.loc[start:]
    rows, region, province, pref_arr = [], {}, {}, {}
    for _, r in df.iterrows():
        lib, code = r.libelle, r.code
        kind = lib.split()[0]
        if kind == "Région":
            region, province, pref_arr = {"code": code, "fr": lib, "ar": r.libelle_ar}, {}, {}
            level = "region"
        elif kind in ("Province", "Préfecture") and len(code) in (4, 5):
            province, pref_arr = {"code": code, "fr": lib, "ar": r.libelle_ar, "type": kind.lower()}, {}
            level = "province"
        elif kind == "Préfecture":
            pref_arr, level = {"code": code, "fr": lib}, "prefecture_arrondissements"
        elif kind == "Cercle":
            level = "cercle"
        elif kind == "Commune":
            level = "commune"
        elif kind == "Arrondissement":
            level = "arrondissement"
        elif kind == "dont":
            level = "centre"
        else:
            continue
        rows.append({
            "niveau": level, "code": code, "nom_fr_brut": lib, "nom_ar_brut": r.libelle_ar,
            "region_code": region.get("code"), "region": region.get("fr"), "region_ar": region.get("ar"),
            "province_code": province.get("code"), "province": province.get("fr"), "province_ar": province.get("ar"),
            "province_type": province.get("type"), "prefecture_arrondissements": pref_arr.get("fr"),
            "population": pd.to_numeric(r.population, errors="coerce"), "menages": pd.to_numeric(r.menages, errors="coerce"),
            "marocains": pd.to_numeric(r.marocains, errors="coerce"), "etrangers": pd.to_numeric(r.etrangers, errors="coerce"),
        })
    h = pd.DataFrame(rows)
    h["donnee_administration"] = h.nom_fr_brut.str.contains(r"\*", regex=True)  # HCP footnote: figures from the administration
    for col in ("nom_fr_brut", "nom_ar_brut", "region", "region_ar", "province", "province_ar"):
        h[col] = h[col].astype("string").str.replace("*", "", regex=False).str.strip()
    h["nom_fr"] = h.nom_fr_brut.str.replace(r"^(Commune|Arrondissement|Province|Préfecture|Cercle|Région)\s+(de la |de l'|des |du |de |d'|d’)?", "", regex=True)
    h["nom_ar"] = h.nom_ar_brut.str.replace(r"^(جماعة|مقاطعة|عمالة|إقليم|دائرة|جهة)\s+", "", regex=True)
    for col in ("region", "province"):
        h[col] = h[col].str.replace(r"^(Région|Province|Préfecture)\s+(de la |de l'|des |du |de |d'|d’)?", "", regex=True)
    return h


def parse_poverty() -> pd.DataFrame:
    p = pd.read_excel(PAUV, sheet_name="Ensemble", header=None, dtype=str, skiprows=6).iloc[:, :8]
    p.columns = ["libelle", "code", "niveau", "annee", "ipm", "taux_pauvrete", "intensite", "taux_vulnerabilite"]
    p = p.dropna(subset=["code", "annee"])
    for c in ("ipm", "taux_pauvrete", "intensite", "taux_vulnerabilite"):
        p[c] = pd.to_numeric(p[c], errors="coerce")
    p["code"] = p.code.str.strip()
    return p


def main():
    h = parse_population()
    h.to_parquet(INTERIM / "hierarchy.parquet", index=False)
    communes = h[h.niveau == "commune"].copy()
    arr = h[h.niveau == "arrondissement"]

    pov = parse_poverty()
    out = communes.copy()
    for year in ("2024", "2014"):
        py = pov[pov.annee == year]
        direct = py[py.niveau.isin(["commune", "commune casa"])].drop_duplicates("code").set_index("code")
        out[f"pauvrete_taux_{year}"] = out.code.map(direct.taux_pauvrete)
        out[f"pauvrete_ipm_{year}"] = out.code.map(direct.ipm)
        out[f"pauvrete_niveau_geo_{year}"] = out.code.map(lambda c: "commune" if c in direct.index else None)
        # Cities published per arrondissement: population-weighted mean of the arrondissement rates (calculated).
        for city in CITY_WITH_ARRONDISSEMENTS - set(direct.index):
            a = arr[arr.code.str.startswith(city)].copy()
            a["taux"] = a.code.map(direct.taux_pauvrete)
            a = a.dropna(subset=["taux", "population"])
            if not a.empty:
                m = out.code == city
                out.loc[m, f"pauvrete_taux_{year}"] = (a.taux * a.population).sum() / a.population.sum()
                out.loc[m, f"pauvrete_niveau_geo_{year}"] = f"moyenne pondérée de {len(a)} arrondissements"
    out["pauvrete_etiquette"] = out.pauvrete_niveau_geo_2024.map(
        lambda v: "officiel" if v == "commune" else ("calcule" if isinstance(v, str) else "indisponible"))
    out["nom_norm"] = out.nom_fr.map(norm_fr)
    out.to_parquet(INTERIM / "communes_base.parquet", index=False)

    print("niveaux:", h.niveau.value_counts().to_dict())
    print("communes:", len(out), "| régions:", out.region_code.nunique(), "| provinces/préfectures:", out.province_code.nunique())
    print("population communes:", int(out.population.sum()), "| national HCP: 36828330")
    print("pauvreté 2024 par niveau:", out.pauvrete_niveau_geo_2024.fillna("absent").value_counts().to_dict())
    print("noms normalisés dupliqués dans une même province:", int(out.duplicated(["province_code", "nom_norm"]).sum()))


if __name__ == "__main__":
    main()
