"""Means of transport: shared taxi or coach by default, private car as the dearest case."""
import csv
from statistics import median

import pytest

from idara.cost import Assumptions, compute
from idara.service import cost_for


def code(store, name):
    return next(c for c, v in store.communes.items() if v["nom_affiche"] == name)


def test_rate_comes_from_known_fares(store):
    rows = list(csv.DictReader((store.root / "data/corrections/tarifs_transport.csv").open(encoding="utf-8")))
    per_km = median((float(r["prix_min_dh"]) + float(r["prix_max_dh"])) / 2 / float(r["route_km"]) for r in rows)
    m = store.hypotheses["transports"]["partage"]
    assert round(per_km, 1) == m["tarif_km_dh"] == store.hypotheses["tarif_km_dh"]["valeur"]
    assert min(float(r["prix_min_dh"]) for r in rows) == m["minimum_dh"]


def test_minimum_fare_and_walk():
    a = Assumptions(1, 0.5, 0, 6, 1)
    assert compute(0, 100, 0, a)["transport_dh"] == 100 and compute(0, 4, 0, a)["transport_dh"] == 12 and compute(0, 0.5, 0, a)["transport_dh"] == 0


def test_shared_is_default_and_car_is_shown(store, bot):
    i = code(store, "Imilchil")
    r, car = cost_for(store, i, "cnie"), cost_for(store, i, "cnie", transport="individuel")
    km = r["trajet"]["km_aller"]["valeur"]
    assert r["cout"]["transport_aller_retour"]["valeur"] == pytest.approx(km, abs=0.1)
    assert car["cout"]["total"]["valeur"] == r["transport"]["autres"]["individuel"]["valeur"] > 3 * r["cout"]["total"]["valeur"]
    for lang, w in (("fr", ("grand taxi", "Argent à sortir", "voiture personnelle")), ("ar", ("الطاكسي", "الفلوس", "طوموبيلتك"))):
        assert all(x in bot.answer(i, "cnie", lang)["texte"] for x in w)


def test_typed_rate_is_applied_as_is(store):
    r = cost_for(store, code(store, "Imilchil"), "cnie", km_rate=0, hour_value=0)
    assert r["cout"]["total"]["valeur"] == 75 and not r["transport"]["autres"]
