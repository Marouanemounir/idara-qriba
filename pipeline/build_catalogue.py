"""Catalogue of every procedure published on Idarati: official title, administration, fee, place, link.

Sources: open file of data.gov.ma (28/10/2025, ODbL) for fee and place; the public list of the Idarati portal for title,
administration and link only. Documents to bring are NOT here: they stay unknown until a full sheet is written.
"""
import datetime as dt
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "data/raw/idarati_liste/procedures.json"
URL = "https://procedures.idarati.ma/esapi/informational/v2/procedures"
OUT = ROOT / "data/processed/catalogue.json"


def tidy(s) -> str:
    """One line, without elongation marks or invisible characters. Words are untouched."""
    s = re.sub(r"[\u0640\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", "", "" if s is None or pd.isna(s) else str(s))
    return re.sub(r"\s+", " ", s).strip(" .")


def download():
    if LIST.exists():  # raw data is immutable
        return
    req = urllib.request.Request(URL, headers={"Content-Language": "ar", "Accept": "application/json", "User-Agent": "idara-qriba (projet open data)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.load(r)
    LIST.parent.mkdir(parents=True, exist_ok=True)
    LIST.write_text(json.dumps({"url_api": URL, "telecharge_le": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "procedures": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


def build() -> dict:
    raw = json.loads(LIST.read_text(encoding="utf-8"))
    d = pd.read_parquet(ROOT / "data/processed/demarches.parquet")
    d = d[d.source.eq("idarati_2025")]
    opened: dict[tuple, list] = {}
    for r in d.itertuples():
        opened.setdefault((tidy(r.nom), tidy(r.administration)), []).append(
            {"frais_texte": tidy(r.frais), "frais_statut": r.frais_statut, "frais_dh": None if pd.isna(r.frais_dh) else float(r.frais_dh), "lieu_depot": tidy(r.lieu_depot)})
    fr = pd.read_csv(ROOT / "data/corrections/catalogue_fr.csv", encoding="utf-8-sig", keep_default_na=False).drop_duplicates("titre_ar").set_index("titre_ar").to_dict("index")
    # Titles that only the portal list has: French written by hand, by procedure id
    hand = pd.read_csv(ROOT / "data/corrections/catalogue_fr_communes.csv", keep_default_na=False).set_index("id").to_dict("index")
    sheets = {json.loads(p.read_text(encoding="utf-8"))["procedure"]["id"]: p.stem for p in (ROOT / "data/raw/idarati_api").glob("*.json")}
    out: dict[str, dict] = {}
    for p in raw["procedures"]:
        title, admin = tidy(p["title"]), tidy(p["administrationTitle"])
        t = hand.get(p["id"][:8]) or fr.get(title, {})
        e = out.setdefault(title, {"id": p["id"], "ar": title, "fr": t.get("fr") or None, "mots": [m for m in t.get("mots", "").split(" | ") if m], "brut": None, "ou": []})
        e["brut"] = e["brut"] or sheets.get(p["id"])
        rows = opened.get((title, admin), [])
        # Several rows with different fees or places under one name: we cannot tell which is which
        same = rows and all(x == rows[0] for x in rows)
        info = rows[0] if same else {"frais_texte": "", "frais_statut": "indisponible", "frais_dh": None, "lieu_depot": ""}
        e["ou"].append({"id": p["id"], "administration": admin, **info})
    return {"liste_consultee_le": raw["telecharge_le"][:10], "fichier_ouvert_du": "2025-10-28", "demarches": list(out.values())}


if __name__ == "__main__":
    download()
    c = build()
    OUT.write_text(json.dumps(c, ensure_ascii=False, indent=0), encoding="utf-8")
    e = c["demarches"]
    print(len(e), "titles,", sum(len(x["ou"]) for x in e), "procedures;", sum(bool(x["fr"]) for x in e), "with a French title;", sum(x["brut"] is not None for x in e), "already have a raw record;",
          sum(o["frais_statut"] == "indisponible" for x in e for o in x["ou"]), "without fee data")
