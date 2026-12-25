"""The 41 arrondissements, and the commune that had no position."""
import json

import pytest

from idara.bot import Bot
from idara.service import cost_for
from idara.voice import spoken


@pytest.fixture(scope="module")
def quiet(store):
    return Bot(store, llm=lambda *_: None)


def place(store, reply):
    code = reply["contexte"]["commune"]
    return store.places[code]["nom_affiche"] if code else None


def test_added_without_counting_people_twice(store):
    assert len(store.arrondissements) == 41 and len(store.communes) == 1503
    assert not set(store.arrondissements) & set(store.communes)
    assert all(a["parent"] in store.communes and a["couverte"] and not a["en_zone"] for a in store.arrondissements.values())


@pytest.mark.parametrize("text, expected", [
    ("acte de naissance à Hay Hassani Casablanca", "Hay-Hassani (Casablanca)"),
    ("acte de naissance casa anfa", "Anfa (Casablanca)"),
    ("passeport Zouagha Fès", "Zouagha (Fès)"),
    ("الباسبور فزواغة فاس", "Zouagha (Fès)"),
    ("عقد الازدياد فالمدينة القديمة ففاس", "Fès-Médina"),
    ("passeport Agdal Rabat", "Agdal Riyad (Rabat)"),
    ("passeport à Youssoufia Rabat", "El Youssoufia (Rabat)"),
    ("passeport à Youssoufia", "Youssoufia"),
    ("passeport à Fès", "Fès"),
    ("passeport hay hassani oujda", "Oujda"),
    ("passeport à Sidi Mohamed Benmansour", "Sidi Mohamed Benmansour"),
])
def test_place_understood(store, quiet, text, expected):
    r = quiet.reply(text)
    assert r["type"] == "reponse" and place(store, r) == expected


def test_district_without_city_is_never_assumed(quiet):
    assert "Casablanca" in quiet.reply("passeport Hay Mohammadi")["texte"]
    for text, n in (("passeport Hay Mohammadi", 1), ("passeport Agdal", 2), ("acte de naissance médina", 6)):
        r = quiet.reply(text)
        assert r["type"] == "question" and len(r["contexte"]["choix"]) == n and r["contexte"]["demarche"], text


def test_city_of_the_conversation_is_enough(store, quiet):
    r = quiet.reply("passeport à Fès")
    assert "arrondissement" in r["texte"]
    r = quiet.reply("Zouagha", r["contexte"])
    assert place(store, r) == "Zouagha (Fès)"
    assert place(store, quiet.reply("w agdal", r["contexte"])) == "Agdal (Fès)"


def test_local_desk_is_inside_the_arrondissement_or_unknown(store):
    for code, a in store.arrondissements.items():
        r = cost_for(store, code, "acte_naissance")
        loc = r["guichet"]["localise"]
        if loc is None:
            assert r["cout"]["total"]["valeur"] is None, a["nom_affiche"]
        else:
            assert loc["a_confirmer"] and loc["meme_ville"], a["nom_affiche"]
    anfa = next(c for c, a in store.arrondissements.items() if a["nom_court"] == "Anfa")
    assert cost_for(store, anfa, "acte_naissance")["guichet"]["localise"] is None


def test_court_is_the_one_of_the_city(store):
    for code, a in store.arrondissements.items():
        mine, city = (store.distances.get((c, "tribunal", "ressort")) for c in (code, a["parent"]))
        assert (mine or {}).get("ligne_guichet") == (city or {}).get("ligne_guichet")


def test_wrong_desks_are_gone(store):
    names = " ".join(str(d["guichet"]) for d in store.distances.values()).lower()
    assert not any(w in names for w in ("confédération", "autorisations bilatérales", "polyclinique", "salle sportive"))


def test_every_answer_can_be_written_and_spoken(store, quiet):
    for a in store.arrondissements.values():
        for q in (f"passeport {a['nom_court']} {a['ville']}", f"casier judiciaire {a['nom_court']} {a['ville']}"):
            r = quiet.reply(q)
            assert r["type"] == "reponse" and r["contexte"]["commune"] == a["code"], q
            assert spoken(r) and "None" not in r["texte"] and json.dumps(r, ensure_ascii=False)
