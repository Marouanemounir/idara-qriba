"""National coverage, new sheets and links between procedures."""
import json

import pytest

from idara import llm
from idara.bot import Bot
from idara.service import cost_for
from idara.voice import spoken


def code(store, name):
    return next(c for c, v in store.communes.items() if v["nom_affiche"] == name)


def test_coverage(store):
    covered = [c for c in store.communes.values() if c["couverte"]]
    assert len(covered) > 1450 and sum(c["en_zone"] for c in covered) == 319 and len(store.sheets) >= 25


def test_offices_outside_checked_regions_are_always_to_confirm(store, bot):
    seen = 0
    for c in [k for k, v in store.communes.items() if v["couverte"] and not v["en_zone"]][::60]:
        for d in store.sheets:
            loc = cost_for(store, c, d)["guichet"]["localise"]
            if loc:
                seen += 1
                assert loc["a_confirmer"] and "confirmer" in bot.answer(c, d, "fr")["texte"]
    assert seen > 50


def test_competent_court_outside_checked_regions(store):
    assert cost_for(store, code(store, "Rabat"), "casier_judiciaire")["guichet"]["localise"]["commune"] == "Rabat"
    for c, v in store.communes.items():  # no decree match: unknown, never the nearest court
        if v["couverte"] and (c, "tribunal", "ressort") not in store.distances:
            assert cost_for(store, c, "casier_judiciaire")["guichet"]["localise"] is None


def test_sheets_match_the_official_record(store):
    for s in store.sheets.values():
        assert s["source"]["url"].startswith("https://") and s["court"]["fr"] and s["court"]["ar"]
        if s.get("brut"):
            raw = json.loads((store.root / f"data/raw/idarati_api/{s['brut']}.json").read_text(encoding="utf-8"))
            assert len(raw["documents"]) == len(s["pieces"]), s["id"]
            assert s["source"]["url"] == raw["url_page"]


@pytest.mark.parametrize("text,want", [
    ("j'ai perdu mon livret de famille à Sefrou", "livret_famille_perdu"), ("الدفتر العائلي ضاع ليا فميدلت", "livret_famille_perdu"),
    ("livret de famille à Sefrou", "livret_famille"), ("déclarer une naissance à Zagora", "declaration_naissance"),
    ("acte de naissance à Zagora", "acte_naissance"), ("ضاع ليا البيرمي ففاس", "permis_perdu"), ("بغيت أمو تضامن فزاكورة", "amo_tadamon"), ("mon permis est expiré, Oujda", "permis_renouvellement"),
    ("بغيت نبدل لاكارط ناسيونال فالناظور", "cnie"), ("passeport à Mohammedia", "passeport")])
def test_close_procedures(bot, text, want):
    r = bot.reply(text)
    assert r["type"] == "reponse" and r["contexte"]["demarche"] == want


def test_child_passport_asks_the_age(bot):
    r = bot.reply("passeport pour mon enfant à Fès")
    assert r["type"] == "question" and r["contexte"]["choix_demarche"] == ["passeport_enfant_moins_12", "passeport_enfant_12_18"]
    assert bot.reply("1", r["contexte"])["contexte"]["demarche"] == "passeport_enfant_moins_12"


def test_variable_fee_is_never_a_total(store, bot):
    r = bot.answer(code(store, "Taza"), "permis_renouvellement", "fr")
    assert r["resultat"]["cout"]["total"]["valeur"] is None and "montant variable" in r["texte"] and "hors frais" in r["texte"] and "Coût total" not in r["texte"]
    assert spoken(bot.answer(code(store, "Taza"), "permis_renouvellement", "ar"))


@pytest.mark.parametrize("text", ["permis de construire à Fès", "رخصة البناء ففاس", "شهادة السكنى فمراكش", "carte grise neuve à Fès"])
def test_no_full_sheet_means_no_full_answer(bot, text):
    r = bot.reply(text)  # titles of the official list may be proposed, never a cost
    assert r["type"] in ("question", "je_ne_sais_pas") and r["resultat"] is None and r["contexte"]["demarche"] is None and "DH" not in r["texte"]


def test_backup_model_asks_before_answering(store):
    b = Bot(store, lambda *_: {"langue": "fr", "commune": "Settat", "demarche": "listes_electorales", "sur": False})
    r = b.reply("rsu inscription Settat")
    assert r["type"] == "question" and r["resultat"] is None and len(r["options"]) == 1
    assert b.reply("oui", r["contexte"])["contexte"]["demarche"] == "listes_electorales"
    assert b.reply("non", r["contexte"])["type"] == "je_ne_sais_pas"


def test_limits_of_the_free_service_have_a_backup(monkeypatch):
    for k in ("GROQ_API_KEY", "MISTRAL_API_KEY", "NVIDIA_API_KEY"):
        monkeypatch.setenv(k, "k")
    assert ["groq", "mistral", "nvidia"] == [next(n for n in ("groq", "mistral", "nvidia") if n in p["url"]) for p in llm.providers()]


def test_free_is_said_free(bot):
    assert "فابور" in spoken(bot.reply("بغيت نسجل ولدي ففاس")) and "gratuit" in spoken(bot.reply("déclarer une naissance à Fès"))
