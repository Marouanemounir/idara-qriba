"""Full sheets from the official Idarati records: config/fiches_officielles.yaml + French documents -> data/processed/fiches_officielles.json.

A sheet is refused (error, nothing written) when a document has no translation or when an amount is not in the official text.
"""
import csv
import json
import re
from pathlib import Path

import yaml

from build_catalogue import tidy

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / "config/fiches_officielles.yaml"
OUT = ROOT / "data/processed/fiches_officielles.json"
WORDS = {50: "خمسون"}  # amounts written in letters


def fee_is_official(value, text: str) -> bool:
    if value is None:
        return True
    if value == 0:
        return "مجان" in text
    amounts = [int(n) for n in re.findall(r"\d+", text)]
    return value in amounts or value == sum(amounts) or WORDS.get(value, "\0") in text


def build() -> tuple[list[dict], list[str]]:
    conf = yaml.safe_load(CONF.read_text(encoding="utf-8"))
    with open(ROOT / "data/corrections/pieces_fr.csv", encoding="utf-8", newline="") as f:
        fr = {r["titre_ar"]: r["fr"] for r in csv.DictReader(f)}
    out, errors = [], []
    for key, c in conf["fiches"].items():
        raw = json.loads((ROOT / f"data/raw/idarati_api/{key}.json").read_text(encoding="utf-8"))
        p, g = raw["procedure"], conf["groupes"][c["groupe"]]
        docs = [tidy(d["title"]) for d in sorted(raw["documents"], key=lambda d: d.get("sort", 0))]
        if p["id"] != c["id"]:
            errors.append(f"{key}: the raw record is another procedure")
        errors += [f"{key}: no French for « {d} »" for d in docs if not fr.get(d)]
        if not docs:
            errors.append(f"{key}: no document in the official record")
        if not fee_is_official(c["frais"]["valeur"], tidy(p["price"])):
            errors.append(f"{key}: {c['frais']['valeur']} DH is not in « {tidy(p['price'])} »")
        out.append({
            "id": key, "complementaire": True, "nom": c["nom"], "court": c["nom"], "brut": key,
            "type_guichet": g["type_guichet"], "guichet": g["guichet"], "competence": g["competence"],
            "precision": conf["precisions"][c["precision"]] if "precision" in c else g.get("precision"),
            "frais": {"valeur": c["frais"]["valeur"], "etiquette": "officiel", "detail": c["frais"]["detail"]},
            "delai": c["delai"], "nb_deplacements": c["nb_deplacements"], "pieces": [fr.get(d) for d in docs], "mots_cles": c.get("mots_cles", []), "variantes": c.get("variantes", []), "aussi": c.get("aussi", []),
            "source": {"nom": "Portail national Idarati (ministère de la Transition numérique)", "url": raw["url_page"], "consulte_le": raw["telecharge_le"][:10]},
        })
    return out, errors


if __name__ == "__main__":
    sheets, errors = build()
    if errors:
        raise SystemExit("\n".join(errors))
    OUT.write_text(json.dumps(sheets, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(sheets), "sheets,", sum(len(s["pieces"]) for s in sheets), "documents,", sum(s["frais"]["valeur"] is None for s in sheets), "with a variable fee")
