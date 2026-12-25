"""Vehicle registration centres (NARSA): only sourced ones, elsewhere "je ne sais pas"."""
import pandas as pd
import pytest

from idara.service import cost_for

SHEET = "vente_vehicule"


def seat(store, province):
    return max((c for c in store.communes.values() if c["province"] == province), key=lambda c: c["population"] or 0)["code"]


@pytest.mark.parametrize("province", ["Province de Kénitra", "Province de Settat", "Province de Berkane", "Province de Guercif", "Province de Chtouka-Aït Baha"])
def test_centres_from_openstreetmap(store, province):
    loc = cost_for(store, seat(store, province), SHEET)["guichet"]["localise"]
    assert loc["province"] == province and "OpenStreetMap" in loc["source"] and loc["a_confirmer"]


def test_centre_named_service_des_mines(store):
    loc = cost_for(store, seat(store, "Province d'Ouarzazate"), SHEET)["guichet"]["localise"]
    assert loc["province"] == "Province d'Ouarzazate" and "Mines" in loc["nom_source"]


@pytest.mark.parametrize("province", ["Préfecture de Fès", "Province de Safi", "Province de Fahs-Anjra", "Préfecture de M'diq-Fnideq"])
def test_unknown_centre_is_said_unknown(store, province):
    r = cost_for(store, seat(store, province), SHEET)
    assert r["guichet"]["localise"] is None and r["cout"]["total"]["valeur"] is None


def test_doubtful_links_are_not_used(store):
    links = pd.read_csv(store.root / "data/corrections/ressort_narsa.csv", encoding="utf-8-sig")
    assert set(links.confiance) <= {"à valider", "sûr"}
    for province in links[links.confiance.ne("sûr")].province:
        assert not any(store.distances.get((c["code"], "immatriculation_permis", "province")) for c in store.communes.values() if c["province"] == province)
