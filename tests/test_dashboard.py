import pytest
from fastapi.testclient import TestClient

from idara.api import app

c = TestClient(app)
D = {"demarche": "casier_judiciaire"}


def get(url, **p):
    r = c.get(url, params=p)
    assert r.status_code == 200, r.text
    return r.json()


def test_map_regions_matches_cost_route():
    m = get("/carte", **D)
    assert len(m["features"]) == 319 and all(f["geometry"] for f in m["features"])
    p = next(f["properties"] for f in m["features"] if f["properties"]["commune"] == "Imilchil")
    r = get("/cout", commune="Imilchil", **D)
    assert p["cout_dh"] == r["cout"]["total"]["valeur"] and p["minutes_aller"] == r["trajet"]["minutes_aller"]["valeur"]


def test_map_missing_is_null_never_zero():
    m = get("/carte", demarche="cnie")
    missing = [f["properties"] for f in m["features"] if f["properties"]["guichet"] is None]
    assert len(missing) == m["legende"]["indisponibles"] == 36
    assert all(p["cout_dh"] is None and p["etiquette"] == "indisponible" for p in missing)


def test_map_national():
    m = get("/carte", zone="national", **D)
    assert len(m["features"]) == 75 and all(f["geometry"] for f in m["features"])
    assert sum(f["properties"]["communes"] for f in m["features"]) == 1503


def test_ranking_sorted_and_counts():
    r = get("/classement", limite=400, demarche="cnie")
    v = [x["cout_dh"] for x in r["classement"]]
    assert v == sorted(v, reverse=True) and None not in v and len(v) == r["communes_classees"] == 283
    assert get("/classement", region="8", limite=400, **D)["communes"] == 125
    assert {x["region"] for x in get("/classement", region="8", limite=400, **D)["classement"]} == {"Région de Drâa-Tafilalet"}


def test_ranking_procedures():
    r = get("/classement", par="demarche")["classement"]
    assert len(r) == 28
    known = [x["cout_acces_moyen_dh"] for x in r if x["cout_acces_moyen_dh"] is not None]
    assert known == sorted(known, reverse=True) and len(known) >= 20


def test_simulation_online_leaves_only_the_fee():
    r = get("/simuler", communes="Imilchil", **D)
    assert r["apres_dh"]["valeur"] == 10 and r["gain_dh"]["valeur"] == pytest.approx(r["avant_dh"]["valeur"] - 10)
    assert r["gain_total_annuel_dh"]["etiquette"] == "indisponible"  # no invented volume
    r2 = get("/simuler", communes="Imilchil", demandes_pour_1000_hab=10, **D)
    assert r2["gain_total_annuel_dh"]["valeur"] == round(r["gain_dh"]["valeur"] * r["population_calculee"] / 100)


def test_simulation_one_trip():
    r = get("/simuler", communes="Imilchil", demarche="cnss", scenario="un_deplacement")
    assert r["apres_dh"]["valeur"] == pytest.approx(r["avant_dh"]["valeur"] / 2, abs=0.02)
    assert get("/simuler", scenario="un_deplacement", **D)["gain_dh"]["valeur"] == 0  # already one trip


def test_assumptions_change_results():
    assert get("/simuler", tarif_km=0, valeur_heure=0, **D)["avant_dh"]["valeur"] == 10


@pytest.mark.parametrize("url,code", [
    ("/carte?demarche=mariage", 404), ("/classement", 404), ("/classement?demarche=cnie&region=6", 404), ("/simuler?demarche=cnie&communes=Casablanca", 404),
    ("/carte?demarche=cnie&zone=x", 422), ("/simuler?demarche=cnie&tarif_km=-1", 422)])
def test_errors(url, code):
    assert c.get(url).status_code == code


def test_every_commune_with_its_competent_office_only():
    """The dashboard covers the country: no replacement office, and what was not checked says so."""
    m = get("/carte", zone="toutes", **D)
    rows = {f["properties"]["code"]: f["properties"] for f in m["features"]}
    assert len(rows) == 1503 and all(f["geometry"] is None for f in m["features"])
    for code in list(rows)[::40]:
        r = c.get("/cout", params={"commune": code, **D})
        if r.status_code == 200:  # same answer as the bot, which never falls back to the nearest court
            loc = r.json()["guichet"]["localise"]
            assert rows[code]["guichet"] == (loc and loc["nom"]) and rows[code]["cout_dh"] == r.json()["cout"]["total"]["valeur"]
    zone = {f["properties"]["code"] for f in get("/carte", **D)["features"]}
    assert all(p["a_confirmer"] for k, p in rows.items() if p["guichet"] and k not in zone)


def test_link_to_dashboard_only_when_set(monkeypatch):
    monkeypatch.delenv("DASHBOARD_URL", raising=False)
    assert get("/liens") == {"tableau_de_bord": None}
    monkeypatch.setenv("DASHBOARD_URL", "javascript:alert(1)")
    assert get("/liens") == {"tableau_de_bord": None}
    monkeypatch.setenv("DASHBOARD_URL", "http://127.0.0.1:8501/")
    assert get("/liens") == {"tableau_de_bord": "http://127.0.0.1:8501"}
