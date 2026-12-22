"""Final display tables in data/processed: communes, guichets, demarches, watiqa, pauvrete_territoires
(+ douars summary per commune)."""
import re

import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED, RAW, match_names, norm_ar

DG = RAW / "data_gov_ma"


def build_poverty_levels():
    """Official poverty rates above the commune (province, region, national), used for comparisons."""
    from build_hierarchy import parse_poverty
    p = parse_poverty()
    p = p[p.niveau.isin(["national", "region", "province"])].drop_duplicates(["niveau", "code", "annee"])
    out = p[["niveau", "code", "libelle", "annee", "taux_pauvrete", "ipm"]].copy()
    out["etiquette"] = "officiel"
    out.to_parquet(PROCESSED / "pauvrete_territoires.parquet", index=False)
    return out


# ---------- démarches ----------
WORD_NUMBERS = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8,
                "neuf": 9, "dix": 10, "vingt": 20, "trente": 30, "cinquante": 50, "cent": 100}


def parse_fee(raw):
    """Return (frais_dh, frais_statut). Never guesses: several amounts -> no single value."""
    if not isinstance(raw, str) or not raw.strip():
        return np.nan, "non_renseigne"
    s = raw.strip().lower()
    nums = [float(n.replace(",", ".").replace(" ", "")) for n in re.findall(r"\d[\d\s]*(?:[.,]\d+)?", s)]
    if not nums:  # amounts written in words, e.g. "Deux DH" (only when followed by a currency)
        nums = [float(WORD_NUMBERS[w]) for w in re.findall(r"\b(" + "|".join(WORD_NUMBERS) + r")\s+(?:dh|dirham)", s)]
    free = re.search(r"n[ée]ant|gratuit|sans frais|مجان|بالمجان|مجانا|لا شيء|بدون", s)
    if free and not nums:
        return 0.0, "gratuit"
    if len(set(nums)) == 1:
        return nums[0], "montant_unique"
    if len(nums) > 1:
        return np.nan, "plusieurs_montants"
    return np.nan, "texte_non_chiffre"


def read_list(path, header_hint):
    raw = pd.read_excel(path, header=None, dtype=str)
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip().str.startswith(header_hint)][0]
    df = raw.iloc[hdr + 1:].copy()
    df.columns = ["nom", "administration", "frais_brut", "lieu_depot_brut", "lieu_delivrance_brut"]
    return df[df.nom.notna() & df.nom.str.strip().ne("")]


def build_demarches():
    parts = []
    for path, hint, prefix, source, date, lang in [
        (DG / "listes-des-actes-administratifs__-idarati.gov.ma-version-f.xlsx", "اسم القرار", "IDA", "Idarati (data.gov.ma)", "2025-10-28", "ar"),
        (DG / "listes-des-demarches-administratives__liste-procedures-administratives-fr.xlsx", "Nom Démarche", "D16FR", "Démarches administratives FR (data.gov.ma)", "2016-12-31", "fr"),
        (DG / "listes-des-demarches-administratives__liste-procedures-administratives-ar.xlsx", "اسم الإجراء", "D16AR", "Démarches administratives AR (data.gov.ma)", "2016-12-31", "ar"),
    ]:
        df = read_list(path, hint)
        for c in df.columns:
            df[c] = df[c].str.replace(r"\s+", " ", regex=True).str.strip()
        df.insert(0, "id", [f"{prefix}-{i + 1:04d}" for i in range(len(df))])
        df[["frais_dh", "frais_statut"]] = df.frais_brut.apply(lambda v: pd.Series(parse_fee(v)))
        df["langue"], df["source"], df["date_source"] = lang, source, date
        df["liste_courante"] = prefix == "IDA"
        parts.append(df)
    d = pd.concat(parts, ignore_index=True)
    d.to_parquet(PROCESSED / "demarches.parquet", index=False)
    return d


# ---------- watiqa ----------
def build_watiqa(communes):
    raw = pd.read_excel(DG / "demandes-traitees-par-les-collectivites-territoriales-sur-la-plateforme-watiqa__nombre-de-demandes-traitees-par-les-cts-en-2024-sur-la-plateforme-watiqa.xlsx", header=None, dtype=str)
    c0 = raw.iloc[:, 0].astype(str).str.strip()
    t = c0.index[c0.str.startswith("Total des demandes")][0] + 1
    totals = {"deposees": int(float(raw.iloc[t, 0])), "traitees": int(float(raw.iloc[t, 1]))}
    w = raw.iloc[c0.index[c0.eq("Commune")][0] + 1:, :2].copy()
    w.columns = ["commune_brut", "demandes_traitees_2024"]
    w = w.dropna(subset=["commune_brut"])
    w["demandes_traitees_2024"] = pd.to_numeric(w.demandes_traitees_2024, errors="coerce")
    m = match_names(w, communes, "commune_brut", "nom_fr", right_key="code")  # no province in the file
    w["commune_code"] = m.match_code.where(m.match_method.isin(["exact", "normalise", "approche"]))
    w["match_method"], w["match_score"], w["a_valider"] = m.match_method, m.match_score, m.a_valider
    w["candidats_si_ambigu"] = m.match_code.where(m.match_method == "ambigu")
    # Réseau Watiqa (older list of communes where the service exists; old 16-region names).
    rz = pd.read_excel(DG / "liste-des-communes-dont-le-service-watiqa-ma-est-disponible__reseau-watiqa.xls", dtype=str)
    rz.columns = ["region_ancienne", "province", "commune"]
    rz = rz.ffill().dropna(subset=["commune"])
    rm = match_names(rz, communes, "commune", "nom_fr", right_key="code")
    rz["commune_code"] = rm.match_code.where(rm.match_method.isin(["exact", "normalise"]))
    w["source"], w["annee"] = "data.gov.ma — Demandes traitées par les CT sur Watiqa", 2024
    w.to_parquet(PROCESSED / "watiqa.parquet", index=False)
    rz.to_parquet(INTERIM / "watiqa_reseau.parquet", index=False)
    return w, totals, rz, rm


# ---------- douars (bonus: settlement dispersion per rural commune) ----------
def douars_summary(communes):
    raw = pd.read_excel(RAW / "hcp" / "hcp_population_menages_douars_rgph2024_oct2025.xlsx", sheet_name=0, header=None, dtype=str)
    d = raw.iloc[3:, :10].copy()
    d.columns = ["code_douar", "region_ar", "province_ar", "cercle_ar", "commune_ar", "fraction_ar", "douar_ar", "type_douar", "menages", "population"]
    d = d[d.code_douar.fillna("").str.fullmatch(r"\d{9,}")]
    d["population"] = pd.to_numeric(d.population, errors="coerce")
    d["province_key"] = d.province_ar.map(norm_ar)
    g = d.groupby(["province_ar", "province_key", "commune_ar"], as_index=False).agg(
        nb_douars=("code_douar", "size"), population_douars=("population", "sum"),
        nb_douars_disperses=("type_douar", lambda s: int(s.fillna("").str.contains("مشتت").sum())))
    c = communes.copy()
    c["province_key"] = c.province_ar.map(norm_ar)
    m = match_names(g, c, "commune_ar", "nom_ar", block="province_key", right_key="code", normaliser=norm_ar)
    g["commune_code"] = m.match_code.where(m.match_method.isin(["exact", "normalise"]))
    g["match_method"] = m.match_method
    return g


def main():
    com = pd.read_parquet(INTERIM / "communes_geo.parquet")
    dou = douars_summary(com)
    ok = dou.dropna(subset=["commune_code"]).drop_duplicates("commune_code")
    com = com.merge(ok[["commune_code", "nb_douars", "nb_douars_disperses", "population_douars"]], left_on="code", right_on="commune_code", how="left").drop(columns="commune_code")
    com["part_douars_disperses"] = com.nb_douars_disperses / com.nb_douars

    keep = ["code", "nom_fr", "nom_ar", "province_code", "province", "province_ar", "province_type", "region_code", "region", "region_ar",
            "population", "menages", "marocains", "etrangers", "donnee_administration",
            "pauvrete_taux_2024", "pauvrete_ipm_2024", "pauvrete_niveau_geo_2024", "pauvrete_taux_2014", "pauvrete_niveau_geo_2014", "pauvrete_etiquette",
            "lat", "lon", "geo_source", "geo_match", "geo_a_valider", "geo_etiquette", "geometrie_disponible", "osm_id",
            "nb_douars", "nb_douars_disperses", "part_douars_disperses", "population_douars"]
    communes = com[keep].copy()
    communes["population_etiquette"] = "officiel"
    communes.to_parquet(PROCESSED / "communes.parquet", index=False)

    g = pd.read_parquet(INTERIM / "guichets_located.parquet")
    g = g.merge(communes[["code", "province_code"]].rename(columns={"code": "commune_code", "province_code": "province_code_commune"}), on="commune_code", how="left")
    g["province_code"] = g.province_code_commune.fillna(g.province_code)
    g["commune_nom"] = g.commune_code.map(communes.set_index("code").nom_fr)
    gk = ["id", "type_guichet", "type_source", "est_guichet_public", "nom", "nom_ar", "administration", "site_web",
          "commune_code", "commune_nom", "commune_methode", "commune_brut", "province_code", "province_brut",
          "lat", "lon", "geolocalise", "coord_hors_maroc", "source", "date"]
    g[gk].to_parquet(PROCESSED / "guichets.parquet", index=False)

    d = build_demarches()
    pv = build_poverty_levels()
    print("pauvreté territoires:", pv.groupby(["niveau", "annee"]).size().to_dict())
    w, totals, rz, rm = build_watiqa(communes)

    print("communes:", len(communes), "| avec douars:", int(communes.nb_douars.notna().sum()), "| douars appariés:", dou.match_method.value_counts().to_dict())
    print("guichets:", len(g), "| géolocalisés:", int(g.geolocalise.sum()), "| publics géolocalisés:", int((g.geolocalise & g.est_guichet_public.eq(True)).sum()))
    print("démarches:", d.groupby("source").size().to_dict())
    print("frais:", d.groupby(["source", "frais_statut"]).size().to_dict())
    print("watiqa:", len(w), totals, "| somme lignes:", int(w.demandes_traitees_2024.sum()), "| appariement:", w.match_method.value_counts().to_dict())
    print("réseau watiqa:", len(rz), rm.match_method.value_counts().to_dict())


if __name__ == "__main__":
    main()
