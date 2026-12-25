"""Read-only access to the processed tables, procedure sheets and settings."""
import json
import re
from functools import cached_property
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
TYPE_FR = {
    "autorite_locale": "Caïdat ou annexe administrative", "police": "Poste de police (DGSN)",
    "tribunal": "Tribunal de première instance", "cnss": "Agence CNSS",
    "conservation_fonciere": "Service de la conservation foncière", "immatriculation_permis": "Service provincial de la sécurité routière (NARSA)", "commune": "Commune, bureau d'état civil",
}
TYPE_AR = {
    "autorite_locale": "القيادة ولا الملحقة الإدارية", "police": "مركز الأمن الوطني",
    "tribunal": "المحكمة الابتدائية", "cnss": "وكالة CNSS",
    "conservation_fonciere": "المحافظة العقارية", "immatriculation_permis": "المصلحة الإقليمية للسلامة الطرقية", "commune": "الجماعة، مكتب الحالة المدنية",
}


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def none(v):
    return None if v is None or pd.isna(v) else v


class Store:
    def __init__(self, root: Path = ROOT):
        self.root = root

    @cached_property
    def regions(self) -> dict[str, str]:
        names = load_yaml(self.root / "config/app.yaml")["regions"]
        conf = [load_yaml(self.root / f"config/regions/{n}.yaml") for n in names]
        return {str(c["code_hcp"]): c["nom"] for c in conf}

    @cached_property
    def hypotheses(self) -> dict:
        return load_yaml(self.root / "config/hypotheses.yaml")

    @cached_property
    def communes(self) -> dict[str, dict]:
        cols = ["code", "niveau", "nom_affiche", "nom_ar", "province", "code_province", "code_region", "region", "population", "menages", "taux_pauvrete_2024"]
        df = pd.read_parquet(self.root / "data/processed/communes.parquet", columns=cols)
        df = df[df.niveau.eq("commune")]
        out = {}
        national = bool(load_yaml(self.root / "config/app.yaml").get("couverture_nationale"))
        routed = {code for code, _, _ in self.distances} if national else set()
        for r in df.to_dict("records"):
            r = {k: none(v) for k, v in r.items()}
            r["nom_ar"] = re.sub(r"^جماعة\s+", "", r["nom_ar"] or "").strip()
            r["en_zone"] = str(r["code_region"]) in self.regions  # offices checked: dashboard and bot
            r["couverte"] = r["en_zone"] or r["code"] in routed  # answered too, offices to confirm
            out[r["code"]] = r
        return out

    @cached_property
    def arrondissements(self) -> dict[str, dict]:
        """Districts of the six big cities. Kept apart: their people are already counted in the city."""
        cols = ["code", "niveau", "nom_affiche", "nom_ar", "parent", "province", "code_province", "code_region", "region", "population", "menages", "taux_pauvrete_2024"]
        df = pd.read_parquet(self.root / "data/processed/communes.parquet", columns=cols)
        out, names = {}, load_yaml(self.root / "config/arrondissements.yaml")
        for r in df[df.niveau.eq("arrondissement")].to_dict("records"):
            r, city = {k: none(v) for k, v in r.items()}, self.communes[r["parent"]]
            ar = re.sub(r"^مقاطعة\s+", "", r["nom_ar"] or "").strip()
            r["noms"] = [r["nom_affiche"], ar, *map(str, names.get(r["code"], []))]
            r["nom_court"], r["ville"] = r["nom_affiche"], city["nom_affiche"]
            if city["nom_affiche"].lower() not in r["nom_affiche"].lower():
                r["nom_affiche"], ar = f"{r['nom_affiche']} ({city['nom_affiche']})", f"{ar} ({city['nom_ar']})"
            out[r["code"]] = {**r, "nom_ar": ar, "en_zone": False, "couverte": city["couverte"]}  # desks chosen from open data, not checked
        return out

    @cached_property
    def places(self) -> dict[str, dict]:
        """Everything the bot can answer about."""
        return self.communes | self.arrondissements

    @cached_property
    def offices(self) -> dict[int, dict]:
        df = pd.read_parquet(self.root / "data/processed/guichets.parquet", columns=["ligne", "nom_fr", "code", "nom_affiche", "province", "lon", "lat"])
        return {int(r["ligne"]): {k: none(v) for k, v in r.items()} for r in df.to_dict("records")}

    @cached_property
    def to_confirm(self) -> dict[int, str]:
        """Added offices whose position or opening is not certain yet: line number -> reason."""
        out = {}
        for base, name in ((900000, "tribunaux_ajoutes"), (910000, "guichets_osm")):
            df = pd.read_csv(self.root / f"data/corrections/{name}.csv", encoding="utf-8-sig")
            out |= {base + i: c for i, c in df.confiance.items() if c != "sûr"}
        return out

    @cached_property
    def distances(self) -> dict[tuple, dict]:
        df = pd.read_parquet(self.root / "data/processed/distances.parquet")
        return {(r["code"], r["type_guichet"], r["portee"]): {k: none(v) for k, v in r.items()} for r in df.to_dict("records")}

    @cached_property
    def sheets(self) -> dict[str, dict]:
        out = {}
        for path in sorted((self.root / "data/fiches").glob("*.yaml")):
            s = load_yaml(path)
            out[s["id"]] = s
        # Then the sheets built by pipeline/build_sheets.py: found through the official list, not by keywords
        for s in json.loads((self.root / "data/processed/fiches_officielles.json").read_text(encoding="utf-8")):
            if s["id"] in out:
                raise ValueError(f"two sheets named {s['id']}")
            out[s["id"]] = s
        for s in out.values():
            if s.get("brut"):  # Arabic list = official wording, untouched
                raw = json.loads((self.root / f"data/raw/idarati_api/{s['brut']}.json").read_text(encoding="utf-8"))
                docs = sorted(raw["documents"], key=lambda d: d.get("sort", 0))
                s["pieces_ar"] = [re.sub(r"\s+", " ", d["title"]).strip(" .؛") + ("…" if len(d["title"]) >= 255 else "") for d in docs]  # the portal cuts at 255 characters
        return out

    @cached_property
    def main_sheets(self) -> dict[str, dict]:
        """The most requested procedures: listed by the bot, known by the language model, compared on the dashboard."""
        return {k: s for k, s in self.sheets.items() if not s.get("complementaire")}
