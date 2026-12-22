"""Courts of first instance and judicial centres listed by the Ministry of Justice (data.gov.ma, 2025).

The file gives names only. Each locality is matched to an HCP commune by its Arabic name; the court is
then placed at the commune centre, flagged as an approximation. Unmatched or ambiguous names are kept
with no coordinates and listed in docs/tribunaux_mj_non_apparies.csv.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "justice_tribunaux" / "tribunaux_activite_2025.xlsx"
OUT = ROOT / "data" / "processed" / "tribunaux_mj.parquet"
REPORT = ROOT / "docs" / "tribunaux_mj_non_apparies.csv"
SOURCE = "Activité des tribunaux de première instance et centres de juges résidents 2025 (Ministère de la Justice, data.gov.ma)"

KINDS = [("مركز القاضي المقيم", "centre_juge_resident"), ("المركز القضائي", "centre_judiciaire"),
         ("المحكمة", "tribunal_premiere_instance")]
# Names whose seat differs from the jurisdiction named first ("Court of Boulemane, in Missour").
SEAT = {"المحكمة الإبتدائية لبولمان بميسور": "ميسور", "المحكمة الابتدائية لفكيك ببوعرفة": "بوعرفة",
        "المركز القضائي لبوعرفة بفجيج": "فجيج"}
# Same place, HCP spelling differs (checked by hand against province and French name): locality -> HCP code.
ALIAS = {"ابن سليمان": "61110101", "سوق أربعاء الغرب": "42810111", "تزنيت": "95810107", "طنطان": "105210101",
         "إيمنتانوت": "71610103", "ولماس": "42910511", "زرهون": "30610109", "العيون سيدي ملوك": "25330115",
         "وادي أمليل": "35610105", "حد كورت": "44810103"}


def norm(s: str) -> str:
    s = re.sub(r"[\u064B-\u0652\u0640]", "", str(s))
    s = s.translate(str.maketrans("أإآٱةى", "ااااهي"))
    s = re.sub(r"[\s\-]+", " ", s).strip()
    return " ".join(w[2:] if w.startswith("ال") and len(w) > 3 else w for w in s.split())


def locality(name: str) -> str:
    if name in SEAT:
        return SEAT[name]
    rest = re.sub(r"^(المحكمة ال[اإ]بتدائية( ال(مدنية|[اإ]جتماعية|زجرية))?|المركز القضائي|مركز القاضي المقيم)\s*", "", name)
    rest = re.sub(r"^ب(ال)?", lambda m: "ال" if m.group(1) else "", rest.strip())
    return rest.strip()


def main():
    df = pd.read_excel(RAW, header=None)
    rows = df.iloc[4:].dropna(subset=[0])
    rows = rows[~rows[0].astype(str).str.strip().eq("المجموع")]
    com = pd.read_parquet(ROOT / "data" / "processed" / "communes.parquet")
    com["k"] = com.nom_ar.map(norm)
    out = []
    for _, r in rows.iterrows():
        name = re.sub(r"\s+", " ", str(r[0])).strip()
        kind = next(k for p, k in KINDS if name.startswith(p))
        loc = locality(name)
        hits = com[com.code == ALIAS[loc]] if loc in ALIAS else com[com.k == norm(loc)]
        status = ("graphie_verifiee" if loc in ALIAS else "exact") if len(hits) == 1 else ("ambigu" if len(hits) > 1 else "non_apparie")
        h = hits.iloc[0] if len(hits) == 1 else None
        out.append({"nom_ar": name, "localite_ar": loc, "type_juridiction": kind,
                    "affaires_enregistrees_2025": pd.to_numeric(r[6], errors="coerce"),
                    "commune_code": None if h is None else h.code, "commune_nom": None if h is None else h.nom_fr,
                    "province_code": None if h is None else h.province_code,
                    "lat": None if h is None else h.lat, "lon": None if h is None else h.lon,
                    "appariement": status, "localisation": None if h is None else "centre de la commune (approximation)",
                    "source": SOURCE, "date": "2025"})
    t = pd.DataFrame(out)
    t.to_parquet(OUT, index=False)
    bad = t[t.lat.isna()][["nom_ar", "localite_ar", "type_juridiction", "appariement"]]
    bad.to_csv(REPORT, index=False, encoding="utf-8-sig")
    print(t.groupby(["type_juridiction", "appariement"]).size().to_string())
    print(f"{len(t)} juridictions, {int(t.lat.notna().sum())} placées ; non appariées : {REPORT.name}")


if __name__ == "__main__":
    main()
