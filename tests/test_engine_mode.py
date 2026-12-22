"""Engine mode: the dashboard computes on the engine's trips, leaves the others null, and can switch back."""
from core import mock_engine as m
from core import reference as ref


def fake_engine():
    codes = ref.communes().code.tolist()
    return {"catalog": [{"id": "casier_judiciaire", "nom": "Extrait du casier judiciaire", "type_guichet": "Tribunal",
                         "types": ["tribunal"], "en_ligne": "partiel", "administration": "Ministère de la Justice",
                         "frais": 10, "nb_deplacements": 1}],
            "trips": {"casier_judiciaire": {codes[0]: (30.0, 20.0, "Tribunal A"), codes[1]: (90.0, 70.0, "Tribunal B")}},
            "communes_servies": 2, "tarif_km": 3.0, "valeur_heure": 18.0, "source_trajets": "test"}


def test_engine_trips_costs_and_grey():
    m.use_engine(fake_engine())
    try:
        c = m.carte(None, None, "casier_judiciaire", "cout")
        done = [x for x in c["communes"] if x["valeur"] is not None]
        assert len(done) == 2 and all(x["etiquette"] == "calcule" for x in done)
        assert sum(x["etiquette"] == "indisponible" for x in c["communes"]) == len(c["communes"]) - 2
        # Same formula as the engine: fee + trips × (2·km·rate + 2·min/60·hour value), no waiting time.
        assert round(done[0]["valeur"], 1) == round(10 + 1 * (2 * 20 * 3.0 + 2 * 30 / 60 * 18.0), 1)
        assert [r["demarche_id"] for r in m.classement()] == ["casier_judiciaire"]
    finally:
        m.use_engine(None)
    assert m.CATALOG[0]["id"].startswith("D16FR") and m.DEFAULT_PARAMS["attente_min"] == 60


def test_snapshot_round_trip(tmp_path, monkeypatch):
    """Saved engine results reload as they were, trips included, with their date."""
    from core import engine_data
    monkeypatch.setattr(engine_data, "SNAPSHOT", tmp_path / "moteur.json")
    data = {"catalog": [{"id": "cnss"}], "trips": {"cnss": {"1": (12.0, 9.5, "Agence CNSS")}}, "charge_le": "22/12/2026 à 11:04"}
    engine_data.save_snapshot(data)
    back = engine_data.load_snapshot()
    assert back["trips"]["cnss"]["1"] == (12.0, 9.5, "Agence CNSS") and back["charge_le"] == data["charge_le"]
