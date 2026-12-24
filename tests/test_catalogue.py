"""Official list: propose, let the user choose, and say what is not known."""
import json

import pytest

from idara.voice import spoken


def options(r):
    return r["options"][:-1]


def test_covers_the_whole_official_list(store, bot):
    raw = json.loads((store.root / "data/raw/idarati_liste/procedures.json").read_text(encoding="utf-8"))["procedures"]
    assert {p["id"] for p in raw} == set(bot.cat.by_id) and len(raw) > 2500
    assert sum(bool(e["fr"]) for e in bot.cat.entries) / len(bot.cat.entries) > 0.98


@pytest.mark.parametrize("text,title", [
    ("permis de construire Fès", "Permis de construire"), ("بغيت رخصة البناء ففاس", "رخصة البناء"), ("bghit rokhsa dyal lbni f sefrou", "رخصة البناء"),
    ("changer de nom de famille", "Changement de nom de famille"), ("رخصة الهدم", "رخصة الهدم"),
    ("compteur électricité Oujda", "Contrat d'abonnement à l'eau et à l'électricité basse tension"),
    ("بغيت المقاول الذاتي", "الانخراط في نظام المقاول الذاتي")])
def test_proposes_official_titles(bot, text, title):
    r = bot.reply(text)
    assert r["type"] == "question" and title in options(r)


@pytest.mark.parametrize("text", ["remboursement cnss Zagora", "تعويض CNSS فزاكورة"])
def test_excluded_requests_never_get_the_wrong_sheet(bot, text):
    r = bot.reply(text)
    assert r["type"] in ("question", "je_ne_sais_pas") and r["contexte"]["demarche"] is None


def test_partial_answer_is_honest(bot):
    q = bot.reply("permis de construire Fès")
    r = bot.reply("1", q["contexte"])
    assert r["type"] == "reponse_partielle" and r["resultat"] is None and r["contexte"]["commune"] == q["contexte"]["commune"]
    t = r["texte"]
    assert "رخصة البناء" in t and "je ne sais pas" in t and "a7efb3a8-1ef0-4e36-a0b2-cc1bc1482127" in t and "24/12/2026" in t
    assert "Frais : indisponible" in t and "DH" not in t
    assert bot.reply("et le passeport ?", r["contexte"])["type"] == "reponse"  # the commune is kept


def test_none_of_them(bot):
    q = bot.reply("permis de construire Fès")
    for no in (q["options"][-1], str(len(q["options"])), "non"):
        assert bot.reply(no, q["contexte"])["type"] == "je_ne_sais_pas"


def test_same_title_in_several_administrations_asks_which(bot):
    e = next(e for e in bot.cat.entries if len(e["ou"]) > 8)
    q = bot._official(e["id"], None, "fr")
    assert q["type"] == "question" and len(options(q)) == len(e["ou"])
    r = bot.reply("9", q["contexte"])
    assert r["type"] == "reponse_partielle" and e["ou"][8]["administration"] in r["texte"] and e["ou"][8]["id"] in r["texte"]


def test_title_with_a_full_sheet_gives_the_full_answer(bot):
    e = next(e for e in bot.cat.entries if e["fiche"] == "livret_famille")
    assert bot._official(e["id"], None, "fr")["contexte"]["demarche"] == "livret_famille"


def test_every_partial_answer_can_be_written(bot):
    for pid, (e, o) in bot.cat.by_id.items():
        for lang in ("fr", "ar"):
            t = bot.cat.write(pid, lang)
            assert pid in t and e["ar"] in t and o["administration"] in t and len(t) < 4000


def test_unknown_id_in_context_is_ignored(bot):
    assert bot.reply("1", {"choix_catalogue": ["../x", 3], "choix_organisme": "a"})["texte"]


def test_long_titles_are_not_read_aloud(bot):
    q = bot.reply("بغيت التقاعد ديالي")
    assert len(spoken(q)) < 120 and len(spoken(bot.reply("1", q["contexte"]))) < 120


@pytest.mark.parametrize("text,rare", [("retraite cnss", "convention"), ("nationalité marocaine", "navire")])
def test_ordinary_cases_come_first(bot, text, rare):
    assert rare not in options(bot.reply(text))[0]
    assert rare in options(bot.reply(f"{text} {rare}"))[0]


@pytest.mark.parametrize("text", ["congé maternité cnss Fès", "cnss maladie longue durée Zagora", "بغيت نعرف الديون ديال CNSS ففاس"])
def test_vague_word_does_not_open_the_wrong_sheet(bot, text):
    r = bot.reply(text)
    assert r["type"] in ("question", "je_ne_sais_pas") and r["resultat"] is None and r["contexte"]["demarche"] is None


@pytest.mark.parametrize("text", ["cnss Zagora", "inscription d'un salarié à la cnss à Fès", "بغيت نسجل واحد الخدام ف CNSS فزاكورة"])
def test_cnss_registration_still_answers(bot, text):
    assert bot.reply(text)["contexte"]["demarche"] == "cnss"


@pytest.mark.parametrize("text", ["bghit ndewez lpermis f Agadir", "passer le permis de conduire à Fès"])
def test_first_licence_is_not_a_lost_licence(bot, text):
    assert options(bot.reply(text))[0] in ("Obtention du permis de conduire", "الحصول على رخصة السياقة")
