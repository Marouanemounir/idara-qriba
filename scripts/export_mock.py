"""Write one example answer per endpoint to mock/, for the cost-engine developer.

These files show the exact shape the dashboard expects. Their values are examples, not results.
Run: .venv\\Scripts\\python.exe scripts\\export_mock.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import mock_engine as m  # noqa: E402

OUT = ROOT / "mock"


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    dem = m.CATALOG[0]["id"]
    region = m.regions()[0]["code"]
    dump("regions.json", m.regions())
    dump("demarches.json", m.demarches())
    carte = m.carte(region, None, dem, "temps")
    dump("carte.json", {"_requete": f"GET /carte?region={region}&demarche={dem}&metric=temps", **carte})
    dump("classement.json", m.classement(region))
    payload = {"demarche_id": dem, "scenario": "en_ligne", "region": region,
               "params": {"taux_usage": 0.4, "frequence_jours": 30, "nb_relais": 20, "nb_deplacements": 2, "tarif_km": 0.8, "valeur_heure": 15}}
    sim = m.simuler(payload)
    sim["carte_avant"], sim["carte_apres"] = sim["carte_avant"][:5], sim["carte_apres"][:5]
    dump("simuler.json", {"_requete": payload, **sim})
    dump("fiche_83631507.json", m.fiche("83631507", dem))
    dump("sources.json", m.sources())
    print("mock/:", sorted(p.name for p in OUT.glob("*.json")))


if __name__ == "__main__":
    main()
