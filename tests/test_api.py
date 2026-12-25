import re

from fastapi.testclient import TestClient

from idara.api import app

c = TestClient(app)


def test_cost_same_as_bot():
    a = c.get("/cout", params={"commune": "Imilchil", "demarche": "casier_judiciaire"}).json()
    b = c.post("/chat", json={"message": "casier judiciaire Imilchil"}).json()["resultat"]
    assert a == b and a["cout"]["total"]["valeur"] > 0


def test_assumptions_are_adjustable():
    p = {"commune": "Imilchil", "demarche": "casier_judiciaire"}
    r = c.get("/cout", params={**p, "nb_deplacements": 0}).json()
    assert r["cout"]["total"]["valeur"] == r["frais"]["valeur"]
    assert c.get("/cout", params={**p, "tarif_km": -1}).status_code == 422


def test_unknown_is_404_and_explicit():
    for commune, dem, why in (("Zzz", "cnie", "commune_inconnue"), ("Zagora", "mariage", "demarche_inconnue"), ("Casablanca", "mariage", "demarche_inconnue"), ("Tazarine", "cnie", "commune_ambigue")):
        r = c.get("/cout", params={"commune": commune, "demarche": dem})
        assert r.status_code == 404 and r.json()["raison"] == why


def test_other_routes():
    assert len(c.get("/communes").json()) == 319
    assert len(c.get("/fiche/Imilchil").json()["demarches"]) == len(c.get("/demarches").json()) == 28
    assert len(c.get("/fiche/Imilchil?toutes=true").json()["demarches"]) == len(c.get("/demarches?toutes=true").json()) == 109
    assert "hypotheses" in c.get("/sources").json() and c.get("/sante").json()["ok"] and "Idara" in c.get("/").text
    assert c.post("/chat", json={"message": "x" * 501}).status_code == 422


def test_page_files_are_served():
    """Everything the page asks for exists, and the originals of the project stay out of reach."""
    html = c.get("/").text
    files = set(re.findall(r'(?:href|src)="(/static/[^"]+)"', html))
    assert len(files) >= 5 and {f: c.get(f).status_code for f in files} == dict.fromkeys(files, 200)
    assert "Aucun message n'est enregistré par notre serveur" in c.get("/static/app.js").text
    assert c.get("/static/../.env").status_code == 404 and c.get("/static/%2e%2e/.env").status_code == 404


def test_every_sheet_opens_from_the_list():
    """The page sends the identifier of the sheet, because its title is not always understood as a message."""
    for d in c.get("/demarches", params={"toutes": True}).json():
        for lang in ("fr", "ar"):
            r = c.post("/chat", json={"message": "1", "contexte": {"demarche": None, "commune": None, "choix_demarche": [d["id"]], "langue": lang}}).json()
            assert r["contexte"]["demarche"] == d["id"] and r["langue"] == lang
