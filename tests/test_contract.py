"""The stand-in engine must answer exactly like the API contract, so switching to the real API changes nothing.

Run: .venv\\Scripts\\python.exe -m pytest -q
Against the real API: set API_BASE_URL, the same checks run on its answers.
"""
import os

import pytest
import requests

from core import mock_engine as m

LABELS = {"officiel", "calcule", "hypothese", "indisponible"}
BASE = os.environ.get("API_BASE_URL", "").rstrip("/")


def get(path, local, **params):
    if BASE:
        r = requests.get(BASE + path, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    return local()


def has(d, keys):
    missing = set(keys) - set(d)
    assert not missing, f"missing keys: {missing}"


@pytest.fixture(scope="module")
def demarche():
    return get("/demarches", m.demarches)[0]["id"]


@pytest.fixture(scope="module")
def region():
    return get("/regions", m.regions)[0]["code"]


def test_regions():
    rs = get("/regions", m.regions)
    assert len(rs) == 12
    for r in rs:
        has(r, ["code", "nom"])


def test_demarches():
    for d in get("/demarches", m.demarches):
        has(d, ["id", "nom", "administration", "type_guichet", "en_ligne"])
        assert d["en_ligne"] in {"oui", "non", "partiel"}


@pytest.mark.parametrize("metric", ["temps", "cout", "hab60"])
def test_carte(metric, demarche, region):
    for reg in (None, region):
        c = get("/carte", lambda: m.carte(reg, None, demarche, metric), region=reg, demarche=demarche, metric=metric)
        has(c, ["metric", "unite", "communes", "kpis"])
        has(c["kpis"], ["habitants_plus_60min", "cout_moyen", "commune_plus_eloignee", "communes_sans_guichet_60"])
        assert c["communes"]
        for x in c["communes"]:
            has(x, ["code", "nom", "province", "region", "lat", "lon", "population", "valeur", "classe", "etiquette"])
            assert x["etiquette"] in LABELS
            assert x["classe"] in (None, 0, 1, 2, 3)


def test_carte_national_covers_every_commune(demarche):
    c = get("/carte", lambda: m.carte(None, None, demarche, "temps"), demarche=demarche, metric="temps")
    assert len(c["communes"]) == 1503


def test_classement(region):
    rows = get("/classement", lambda: m.classement(region), region=region)
    assert [r["rang"] for r in rows] == list(range(1, len(rows) + 1))
    for r in rows:
        has(r, ["rang", "demarche_id", "nom", "type_guichet", "cout_moyen", "temps_moyen_min", "en_ligne", "population_concernee",
                "score", "etiquettes"])
        assert set(r["etiquettes"].values()) <= LABELS


@pytest.mark.parametrize("scenario", ["en_ligne", "guichet_mobile", "relais"])
def test_simuler(scenario, demarche, region):
    payload = {"demarche_id": demarche, "scenario": scenario, "region": region,
               "params": {"taux_usage": 0.4, "frequence_jours": 30, "nb_relais": 10, "nb_deplacements": 2, "tarif_km": 0.8, "valeur_heure": 15}}
    if BASE:
        r = requests.post(BASE + "/simuler", json=payload, timeout=15)
        r.raise_for_status()
        s = r.json()
    else:
        s = m.simuler(payload)
    has(s, ["avant", "apres", "gain", "delai_attente_jours", "carte_avant", "carte_apres", "etiquettes"])
    has(s["avant"], ["temps_min", "cout_dh"])
    has(s["gain"], ["heures", "dh", "population_concernee"])
    assert s["apres"]["temps_min"] <= s["avant"]["temps_min"]
    assert (s["delai_attente_jours"] > 0) == (scenario == "guichet_mobile")


def test_fiche():
    f = get("/fiche/83631507", lambda: m.fiche("83631507"))
    has(f, ["commune", "population", "pauvrete", "guichet_plus_proche", "ecart_mediane", "top3_demarches", "pistes", "sources"])
    assert f["commune"]["nom"] == "Imilchil"
    assert len(f["top3_demarches"]) <= 3


def test_sources():
    for s in get("/sources", m.sources):
        has(s, ["nom", "date", "niveau", "etiquette"])
        assert s["etiquette"] in LABELS
