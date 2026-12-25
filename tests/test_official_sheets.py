"""Sheets built from the official records: same documents, same amounts, found with ordinary words."""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import build_sheets
from build_catalogue import tidy
from idara.catalogue import tokens


def extra(store):
    return {k: s for k, s in store.sheets.items() if s.get("complementaire")}


def test_generated_file_is_up_to_date(store):
    sheets, errors = build_sheets.build()
    assert not errors and len(sheets) == len(extra(store)) >= 80
    assert sheets == json.loads(build_sheets.OUT.read_text(encoding="utf-8"))


def test_amounts_delays_and_forms_come_from_the_official_text(store):
    """Every number we wrote in French (fee, delay, form reference) is in the Arabic record."""
    letters = {"1": "يوم|على الفور", "2": "يوم", "3": "ثلات|ثلاث", "15": "خمسة عشر", "30": "شهر|ثلاثون", "50": "خمسون", "350": "250.*100"}
    for k, s in extra(store).items():
        p = json.loads((store.root / f"data/raw/idarati_api/{k}.json").read_text(encoding="utf-8"))["procedure"]
        price, delay = (re.sub(r"(?<=\d)[ .](?=\d{3}\b)", "", tidy(p[f])) for f in ("price", "delay"))
        for text, raw in ((s["frais"]["detail"], price), (s["delai"]["fr"].replace("« immédiat » dans le texte officiel, mais 60 jours dans son calendrier", ""), delay)):
            for n in re.findall(r"\d+(?:,\d+)?", re.sub(r"(?<=\d) (?=\d{3}\b)", "", text)):
                assert re.search(rf"(?<!\d){n}(?!\d)", raw) or re.search(letters.get(n, "$^"), raw), (k, n, raw)
        for ar, fr in zip(s["pieces_ar"], s["pieces"]):
            refs = lambda t: {tuple(sorted(x)) for x in (re.findall(r"\d+", m) for m in re.findall(r"\d+(?:[-.]\d+){2}", t))}
            assert refs(fr) <= refs(ar), (k, fr, ar)


def test_main_list_is_unchanged(store, bot):
    assert len(store.main_sheets) == 28 and "retraite_cnss" not in store.main_sheets
    seen = []
    from idara.bot import Bot
    Bot(store, lambda text, sheets: seen.append(len(sheets))).reply("truc bizarre introuvable")
    assert seen == [28]


def test_every_usual_wording_opens_its_sheet(store, bot):
    wrong = []
    for k, s in extra(store).items():
        for w in s["aussi"]:
            e = bot.cat.exact(w)
            if not e or e["fiche"] != k or not tokens(w):
                wrong.append((k, w, e and e["fiche"]))
            elif (got := bot.reply(w)["contexte"]["demarche"]) != k:
                wrong.append((k, w, "bot", got))
    assert not wrong, wrong


@pytest.mark.parametrize("text,want", [
    ("permis de construire à Fès", "permis_construire"), ("بغيت رخصة البناء ففاس", "permis_construire"), ("bghit rokhsa dyal lbni f sefrou", "permis_construire"),
    ("retraite cnss à Zagora", "retraite_cnss"), ("congé maternité cnss Fès", "indemnite_accouchement"), ("congé de naissance à Taza", "conge_naissance"),
    ("التعويضات العائلية فصفرو", "allocations_familiales"), ("j'ai perdu ma carte cnss à Fès", "carte_cnss_duplicata"), ("changer de nom de famille à Taza", "changer_nom"),
    ("permis de démolir à Midelt", "permis_demolir"), ("contester une amende à Fès", "infraction_reclamation"), ("carte grise voiture neuve à Fès", "vehicule_neuf")])
def test_direct_answer(bot, text, want):
    r = bot.reply(text)
    assert r["type"] == "reponse" and r["contexte"]["demarche"] == want
    assert r["resultat"]["pieces"]["fr"] and "[officiel]" in r["texte"] or "[رسمي]" in r["texte"]


def test_the_commune_is_asked_then_the_answer_is_full(bot):
    q = bot.reply("allocations familiales")
    assert q["type"] == "question" and q["contexte"] == {"demarche": "allocations_familiales", "commune": None, "langue": "fr"}
    assert bot.reply("Rissani", q["contexte"])["type"] == "reponse"


def test_permis_alone_proposes_the_first_licence_too(bot):
    r = bot.reply("permis à Fès")
    assert set(r["contexte"]["choix_demarche"]) == {"permis_perdu", "permis_renouvellement", "permis_conduire"}


def test_a_mistake_in_a_birth_act_is_not_a_copy_of_the_act(bot):
    r = bot.reply("corriger une erreur dans mon acte de naissance à Fès")
    assert r["contexte"]["choix_demarche"] == ["rectifier_erreur_materielle", "rectifier_erreur_substantielle"]


def test_text_cut_by_the_portal_is_marked(store):
    cut = [(ar, fr) for s in extra(store).values() for ar, fr in zip(s["pieces_ar"], s["pieces"]) if ar.endswith("…")]
    assert len(cut) > 10 and all(fr.endswith("…") for _, fr in cut), [fr for _, fr in cut if not fr.endswith("…")]
