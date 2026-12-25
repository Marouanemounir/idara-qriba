"""Build the reference communes table, geocoded offices, name matching and procedure classification."""
import pathlib, re, sys, unicodedata
import geopandas as gpd, pandas as pd
from rapidfuzz import fuzz, process
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from names import basic, norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
I, P = ROOT / "data/interim", ROOT / "data/processed"
FUZZY_MIN, FUZZY_MARGIN = 86, 5


def ascii_(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()).strip()


# --- 1. commune reference -------------------------------------------------
def communes():
    d = pd.read_parquet(I / "population_2024.parquet").dropna(subset=["code"])
    d["n"] = d.code.str.len()
    reg = d[d.nom_fr.str.startswith("Région")].drop_duplicates("code").set_index("code").nom_fr
    prov = d[d.nom_fr.str.match(r"Pro|Pré") & d.n.isin([4, 5])].drop_duplicates("code").set_index("code").nom_fr
    c = d[d.nom_fr.str.match("Commune|Arrondissement")].drop_duplicates("code").copy()
    c["niveau"] = c.nom_fr.str.split().str[0].str.lower()
    c["code_region"] = [x[:2] if len(x) == 9 or (len(x) == 8 and x[:2] in ("10", "11", "12") and x[:5] in prov.index) else x[0] for x in c.code]
    c["code_province"] = [x[:len(r) + 3] for x, r in zip(c.code, c.code_region)]
    c["region"], c["province"] = c.code_region.map(reg), c.code_province.map(prov)
    c["parent"] = [x[:len(p)] + "1010" if t == "arrondissement" else None for x, p, t in zip(c.code, c.code_province, c.niveau)]
    c["parent"] = [next((k for k in c.code[c.niveau.eq("commune")] if k[:4] == x[:4] and len(k) == 7), None) if t == "arrondissement" else None
                   for x, t in zip(c.code, c.niveau)]
    for k in ("population", "menages"):
        c[k] = pd.to_numeric(c[k])
    pv = pd.read_parquet(I / "pauvrete_2024.parquet")
    pv = pv[(pv.annee == "2024") & ~pv.niveau.isin(["cercle", "centre"])].drop_duplicates("code").set_index("code")
    c["taux_pauvrete_2024"] = pd.to_numeric(c.code.map(pv.taux_pauvrete), errors="coerce")
    a = gpd.read_parquet(I / "osm_admin.parquet")
    a["code"] = a.ref.fillna("").str.replace(r"\D", "", regex=True).str.lstrip("0")
    a = a[a.code.isin(c.code)].drop_duplicates("code")
    c = c.merge(a[["code", "geometry"]], on="code", how="left")
    c["nom_affiche"] = c.nom_fr.str.replace(r"^(Commune|Arrondissement)( de | d'| )", "", regex=True).str.replace("*", "")
    return gpd.GeoDataFrame(c[["code", "niveau", "nom_fr", "nom_affiche", "nom_ar", "parent", "code_province", "province", "code_region", "region",
                               "population", "menages", "taux_pauvrete_2024", "geometry"]], crs=4326)


# --- 2. offices -----------------------------------------------------------
OFFICE = [("police", r"police|surete|dgsn"), ("consulat", r"consulat|ambassade"),
          ("tribunal", r"^(le )?tribunal|cour d.?appel|juge resident"), ("cnss", r"cnss|securite sociale"),
          ("conservation_fonciere", r"cadastr|conservation fonc|concervation fonc"),
          ("immatriculation_permis", r"immatricul|transport routier"),
          ("autorite_locale", r"caidat|pachalik|annexe adm|^cercle|arrondissement urbain"),
          ("commune", r"^(commune|municipalite|annexe (de la )?commun|hotel de ville|siege (de la )?commun|arrondissement|\d+\S* ?arrondissement)"),
          ("province", r"^(province|prefecture|wilaya)"), ("douane", r"douane"),
          ("impots_tresor", r"impot|perception|tresorerie|recette"), ("poste", r"poste maroc|al barid"),
          ("gendarmerie", r"gendarmerie"), ("sante", r"hopital|dispensaire|cent\w* de sante|centre hospi")]
KEY = ["commune", "autorite_locale", "police", "tribunal", "cnss", "conservation_fonciere", "immatriculation_permis"]

# Right words, but nobody can do the procedure there: trade union, freight permits, CNSS clinics, rooms run by a commune
NOT_A_DESK = r"conf[ée]d[ée]ration|autorisations bilat[ée]rales|polyclinique|salle sportive|mediatheque"


def office_type(name, name_ar=""):
    n = ascii_(name)
    t = next((t for t, r in OFFICE if re.search(r, n)), "autre")
    # "Service Des Mines" is the everyday name of the vehicle registration centre: only the Arabic name says so
    return "immatriculation_permis" if t == "autre" and "تسجيل السيارات" in str(name_ar) else t


def offices(c):
    g = pd.read_parquet(I / "geoportail_2022.parquet").reset_index(names="ligne")
    xy = g.WKT.str.extract(r"POINT\s*\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s*\)").astype(float)
    g["lon"], g["lat"], g["type_guichet"] = xy[0], xy[1], [office_type(f, a) for f, a in zip(g["Nom français"], g["Nom arabe"])]
    pt = gpd.GeoDataFrame(g[["ligne", "Nom français", "Nom arabe", "type_guichet", "Commune (fr)", "Province (fr)", "lon", "lat"]],
                          geometry=gpd.points_from_xy(g.lon, g.lat), crs=4326)
    pt.columns = ["ligne", "nom_fr", "nom_ar", "type_guichet", "commune_src", "province_src", "lon", "lat", "geometry"]
    com = c[c.niveau.eq("commune") & c.geometry.notna()]
    j = gpd.sjoin(pt[pt.lon.notna()], com[["code", "nom_affiche", "province", "region", "geometry"]], predicate="within", how="left")
    j = j[~j.index.duplicated()].drop(columns="index_right")
    out = pd.concat([j, pt[pt.lon.isna()]]).sort_values("ligne")
    out["coord"] = ["absente" if pd.isna(x) else "hors_maroc" if not (-17.3 < x < -0.9 and 20.7 < y < 36.0) else "hors_commune" if pd.isna(k) else "valide"
                    for x, y, k in zip(out.lon, out.lat, out.code)]
    pmap = province_map(out.province_src, c)
    out["province_declaree"] = out.province_src.map(pmap)
    out["province_coherente"] = [None if pd.isna(a) or pd.isna(b) or not a else a == b for a, b in zip(out.province_declaree, out.province)]
    return out


# --- 3. name matching -----------------------------------------------------
def province_map(series, c):
    ref = {norm(p): p for p in c.province.unique()}
    res = {}
    for v in series.dropna().unique():
        k = norm(v)
        if k in ref:
            res[v] = ref[k]
        else:
            m = process.extractOne(k, list(ref), scorer=fuzz.ratio)
            res[v] = ref[m[0]] if m and m[1] >= 85 else None
    return res


def match(df, com, prov, c, source):
    """One row per distinct (commune, province) label. Fuzzy and ambiguous results are never accepted silently."""
    pmap = province_map(df[prov], c) if prov else {}
    ref = c.assign(b=c.nom_affiche.map(basic), k=c.nom_affiche.map(norm))
    rows = []
    for key, n in df.dropna(subset=[com]).groupby([com] + ([prov] if prov else []), dropna=False).size().items():
        lab, pr = (key[0], key[1]) if prov else (key if isinstance(key, str) else key[0], None)
        P_ = pmap.get(pr)
        pool = ref[ref.province.eq(P_)] if P_ else ref
        status, codes, score = "non apparié", [], None
        ex, nx = pool[pool.b.eq(basic(lab))], pool[pool.k.eq(norm(lab))]
        hit, how = (ex, "exact") if len(ex) else (nx, "normalisé")
        if len(hit) > 1 and hit.niveau.eq("commune").sum() == 1:
            hit = hit[hit.niveau.eq("commune")]
        if len(hit) == 1:
            status, codes = how, [hit.code.iloc[0]]
        elif len(hit) > 1:
            status, codes = "à valider (homonymes)", list(hit.code)
        else:
            m = process.extract(norm(lab), pool.k.tolist(), scorer=fuzz.ratio, limit=2)
            if m and m[0][1] >= FUZZY_MIN and (len(m) < 2 or m[0][1] - m[1][1] >= FUZZY_MARGIN):
                status, codes, score = "à valider (approché)", [pool.code.iloc[m[0][2]]], round(m[0][1], 1)
        rows.append(dict(source=source, libelle=lab, province_src=pr, province_hcp=P_, lignes=n, statut=status, code=";".join(codes),
                         nom_hcp="; ".join(ref.set_index("code").nom_affiche.reindex(codes)), score=score))
    return pd.DataFrame(rows)


# --- 4. procedures --------------------------------------------------------
AR = [("en ligne", r"منصة|لكتروني|www|http|بوابة|عبر الخط"), ("consulat", r"قنصلي|سفار"), ("tribunal", r"محكم|محاكم|النيابة العامة|كتابة الضبط"),
      ("enseignement (établissement)", r"كلية|جامع[ةي]|المدرسة|المدارس|المعهد|معاهد|دكتوراه|المركز الجامعي|المؤسسات التعليمية|أكاديمي"),
      ("autorité locale", r"ملحق|قياد|باشوي|السلطة الإدارية المحلية|السلطة المحلية"), ("commune", r"الجماعة|الجماعات|البلدي|الحالة المدنية"),
      ("police (DGSN)", r"الأمن الوطني"), ("province ou préfecture", r"عمال[ةات]|العمالات|ولاية|الولاية|الأقاليم$"),
      ("service déconcentré (région/province)", r"الإقليمي|الاقليمي|الجهوي|الخارجية|مندوبي|القباضات|وكالات"),
      ("organisme public ou administration centrale", r"مديرية|مكتب|المكتب|الوكالة|الصندوق|صندوق|وزارة|قسم|مصلحة|قطاع|مركز|المركز|إدارة|المندوبية|النظام|المؤسسة")]
FR = [("en ligne", r"www|http|en ligne|portail"), ("consulat", r"consul|diplomati|ambassade"), ("tribunal", r"tribuna|greffe|justice|parquet"),
      ("police (DGSN)", r"carte nationale d.identite|police|surete"), ("autorité locale", r"annexe admin|caid|pacha|autorite locale|autorite administrative"),
      ("arrondissement", r"^l?.?arrondissement"), ("commune", r"commun|etat.civil|collectivite locale|municip"),
      ("service déconcentré (région/province)", r"provincia|regional|delegation|fonciere|subdivision"),
      ("province ou préfecture", r"province|prefecture|wilaya"),
      ("enseignement (établissement)", r"faculte|ecole|institut|universit|academie|etablissement scol"),
      ("organisme public ou administration centrale", r"direction|division|service|agence|office|caisse|ministere|bureau|centre|departement|secretariat")]


def depot_class(v, rules, f=str):
    if pd.isna(v):
        return "vide"
    return next((t for t, r in rules if re.search(r, f(v))), "autre")


def fee_class(v):
    if pd.isna(v):
        return "vide", None
    s = ascii_(v) + " " + str(v)
    nums = [float(x.replace(" ", "").replace(",", ".")) for x in re.findall(r"(\d[\d ]*(?:[.,]\d+)?)\s*(?:درهم|دراهم|dh|dirham|mad)", s, re.I)]
    nums = sorted(set(nums))
    if nums:
        return ("montant unique", nums[0]) if len(nums) == 1 else ("plusieurs montants", None)
    if re.search(r"مجان|gratuit|neant|بدون|لا شيء", s):
        return "gratuit", 0.0
    return "texte sans montant exploitable", None


def procedures():
    out, corr = [], []
    for name, rules, f in (("idarati_2025", AR, str), ("demarches_fr_2016", FR, ascii_)):
        d = pd.read_parquet(I / f"{name}.parquet")
        d["type_guichet_depot"] = [depot_class(v, rules, f) for v in d.lieu_depot]
        fc = [fee_class(v) for v in d.frais]
        d["frais_statut"], d["frais_dh"] = [x[0] for x in fc], [x[1] for x in fc]
        d.insert(0, "source", name); out.append(d)
        t = d.groupby(["lieu_depot", "type_guichet_depot"]).size().reset_index(name="occurrences")
        t.insert(0, "source", name); corr.append(t.sort_values("occurrences", ascending=False))
    t = pd.concat(corr); t["correction"] = ""
    t.to_csv(ROOT / "docs/correspondance_lieux_depot.csv", index=False, encoding="utf-8-sig")
    return pd.concat(out)


if __name__ == "__main__":
    c = communes(); c.to_parquet(P / "communes.parquet")
    o = offices(c); o.to_parquet(P / "guichets.parquet")
    r = lambda n: pd.read_parquet(I / f"{n}.parquet")
    wr = r("watiqa_reseau"); wr[["region", "province"]] = wr[["region", "province"]].ffill()
    po = r("poste_agences_geo")
    m = pd.concat([match(r("watiqa_2024"), "commune", None, c, "watiqa_2024"), match(wr, "commune", "province", c, "watiqa_reseau"),
                   match(r("geoportail_2022"), "Commune (fr)", "Province (fr)", c, "geoportail_2022"),
                   match(r("adresses_administrations"), "commune", "province", c, "adresses_administrations"),
                   match(po, "COMMUNE", "PROVINCE", c, "poste_agences_geo")])
    m.to_parquet(P / "appariement_communes.parquet"); m.to_csv(ROOT / "docs/appariement_communes.csv", index=False, encoding="utf-8-sig")
    d = procedures(); d.to_parquet(P / "demarches.parquet")
    print("communes", len(c), c.niveau.value_counts().to_dict(), "sans region", c.region.isna().sum(), "sans province", c.province.isna().sum(),
          "sans pauvrete", c.taux_pauvrete_2024.isna().sum(), "sans geom", c.geometry.isna().sum(), "pop", c[c.niveau.eq("commune")].population.sum())
    print(c[c.niveau.eq("commune")].groupby("region").code.count().to_string())
    print(o.coord.value_counts().to_dict()); print(o.type_guichet.value_counts().to_dict()); print("province cohérente", o.province_coherente.value_counts(dropna=False).to_dict())
    print(pd.crosstab(m.source, m.statut).to_string())
    for s in ("idarati_2025", "demarches_fr_2016"):
        x = d[d.source.eq(s)]; print(s, x.type_guichet_depot.value_counts().to_dict(), x.frais_statut.value_counts().to_dict())
        print("  AUTRE:", x[x.type_guichet_depot.eq("autre")].lieu_depot.str.slice(0, 60).value_counts().head(14).to_dict())
