"""Shared helpers: paths, name normalisation and conservative name matching."""
import re
import unicodedata
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"

# Administrative prefixes removed before comparing names (French, transliterated, Arabic).
_PREFIXES_FR = r"^(COMMUNE( URBAINE| RURALE)?|CU|CR|MUNICIPALITE|ARRONDISSEMENT|PREFECTURE|PROVINCE)( DE LA| DE L| DES| DU| DE| D)?\s+"
_PREFIXES_AR = r"^(جماعة|الجماعة الترابية|الجماعة|مقاطعة|عمالة|إقليم|اقليم)\s+"
_AR_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "ـ": "", "ڭ": "ك", "گ": "ك", "ک": "ك", "ی": "ي"})


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def norm_fr(name) -> str:
    """Upper-case Latin key: no accents, no admin prefix, no punctuation, folded spellings."""
    if not isinstance(name, str) or not name.strip():
        return ""
    s = strip_accents(name).upper().replace("*", " ")
    s = re.sub(r"[’'`´\-_/.,()]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(_PREFIXES_FR, "", s)
    s = re.sub(r"\b(EL|AL|ES|ER|ED|EN|AS|AD|ET|AT|AZ|EZ|ECH|ACH)\s+(?=\w)", "", s)  # article "El/Al/Es..."
    s = re.sub(r"\bBENI\b", "BNI", s)
    s = re.sub(r"\bOULED\b", "OULAD", s)
    s = re.sub(r"\bSIDI\b", "SIDI", s)
    s = s.replace("OU", "U").replace("KH", "K").replace("GH", "G").replace("CH", "S").replace("SS", "S")
    s = s.replace("EE", "E").replace("AA", "A").replace("II", "I").replace("Y", "I").replace("Q", "K")
    return re.sub(r"\s+", "", s)


def norm_ar(name) -> str:
    if not isinstance(name, str) or not name.strip():
        return ""
    s = re.sub(r"[\u064B-\u0652\u0670*]", "", name)  # diacritics and footnote star
    s = s.translate(_AR_FOLD)
    s = re.sub(r"[\s\-–—_.,()'\"]+", " ", s).strip()
    s = re.sub(_PREFIXES_AR, "", s)
    s = re.sub(r"\bال", "", s)
    return s.replace(" ", "")


def match_names(left: pd.DataFrame, right: pd.DataFrame, left_name: str, right_name: str,
                block: str | None = None, right_key: str = "code", fuzzy_min: int = 92, margin: int = 4,
                normaliser=norm_fr) -> pd.DataFrame:
    """Match each left row to one right row.

    Returns left with columns: match_code, match_method (exact | normalise | approche | ambigu | non_apparie),
    match_score, a_valider (bool). An ambiguous or approximate match is never silently accepted.
    """
    out = left.copy()
    out["match_code"], out["match_method"], out["match_score"], out["a_valider"] = None, "non_apparie", 0.0, False
    r = right.copy()
    r["_raw"] = r[right_name].astype(str).str.strip().str.upper()
    r["_key"] = r[right_name].map(normaliser)
    groups = {k: g for k, g in r.groupby(block)} if block else {None: r}
    for idx, row in out.iterrows():
        cand = groups.get(row[block]) if block else groups[None]
        if cand is None or not isinstance(row[left_name], str):
            continue
        raw, key = row[left_name].strip().upper(), normaliser(row[left_name])
        hit = cand[cand._raw == raw]
        method = "exact"
        if hit.empty and key:
            hit, method = cand[cand._key == key], "normalise"
        if len(hit) == 1:
            out.loc[idx, ["match_code", "match_method", "match_score"]] = [hit.iloc[0][right_key], method, 100.0]
            continue
        if len(hit) > 1:
            out.loc[idx, ["match_method", "a_valider"]] = ["ambigu", True]
            out.loc[idx, "match_code"] = "|".join(map(str, hit[right_key]))
            continue
        if not key:
            continue
        best = process.extract(key, cand._key.tolist(), scorer=fuzz.ratio, limit=2)
        if best and best[0][1] >= fuzzy_min and (len(best) == 1 or best[0][1] - best[1][1] >= margin):
            code = cand.iloc[best[0][2]][right_key]
            out.loc[idx, ["match_code", "match_method", "match_score", "a_valider"]] = [code, "approche", best[0][1], True]
    return out
