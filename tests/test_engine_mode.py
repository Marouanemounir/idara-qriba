"""Engine mode: the dashboard computes on the engine's trips, leaves the others null, and can switch back."""
from core import mock_engine as m
from core import reference as ref


def fake_engine():
    codes = ref.communes().code.tolist()
    return {"catalog": [{"id": "casier_judiciaire", "nom": "Extrait du casier judiciaire", "type_guichet": "Tribunal",
                         "types": ["tribunal"], "en_ligne": "partiel", "administration": "Ministère de la Justice",
                         "frais": 10, "nb_deplacements": 1}],
            "trips": {"casier_judiciaire": {codes[0]: (30.0, 20.0, "Tribunal A"), codes[1]: (90.0, 70.0, "Tribunal B")}},
            "communes_servies": 2, "tarif_km": 0.5, "valeur_heure": 17.92, "tarif_min": 6, "a_pied_km": 1,
            "voiture": {"tarif_km": 3.0, "tarif_min": 0, "a_pied_km": 0, "nom": "voiture"}, "source_trajets": "test"}


def test_engine_trips_costs_and_grey():
    m.use_engine(fake_engine())
    try:
        c = m.carte(None, None, "casier_judiciaire", "cout")
        done = [x for x in c["communes"] if x["valeur"] is not None]
        assert len(done) == 2 and all(x["etiquette"] == "calcule" for x in done)
        assert sum(x["etiquette"] == "indisponible" for x in c["communes"]) == len(c["communes"]) - 2
        # Same formula as the engine: fee + trips × (2·max(km·0.5, 6) + 2·min/60·17.92), no waiting time.
        assert round(done[0]["valeur"], 1) == round(10 + 1 * (2 * max(20 * 0.5, 6) + 2 * 30 / 60 * 17.92), 1)
        assert round(done[0]["cout_voiture_dh"], 1) == round(10 + 1 * (2 * 20 * 3.0 + 2 * 30 / 60 * 17.92), 1)
        assert [r["demarche_id"] for r in m.classement()] == ["casier_judiciaire"]
    finally:
        m.use_engine(None)
    assert m.CATALOG[0]["id"].startswith("D16FR") and m.DEFAULT_PARAMS["attente_min"] == 0


def test_snapshot_round_trip(tmp_path, monkeypatch):
    """Saved engine results reload as they were, trips included, with their date."""
    from core import engine_data
    monkeypatch.setattr(engine_data, "SNAPSHOT", tmp_path / "moteur.json")
    data = {"catalog": [{"id": "cnss"}], "trips": {"cnss": {"1": (12.0, 9.5, "Agence CNSS")}}, "charge_le": "22/12/2026 à 11:04"}
    engine_data.save_snapshot(data)
    back = engine_data.load_snapshot()
    assert back["trips"]["cnss"]["1"] == (12.0, 9.5, "Agence CNSS") and back["charge_le"] == data["charge_le"]


def test_fare_rule_matches_engine_example():
    """Imilchil, CNIE (engine's own check): 138.26 km, 173.8 min, 75 DH, 2 trips -> 559.13 DH; by car 1 941.72 DH."""
    p = {"tarif_km": 0.5, "tarif_min": 6, "a_pied_km": 1, "valeur_heure": 17.92, "attente_min": 0, "nb_deplacements": 2}
    assert abs(m.dossier_cost(75, 138.26, 173.8, p) - 559.13) < 0.05
    assert abs(m.dossier_cost(75, 138.26, 173.8, m.car_params(p)) - 1941.72) < 0.05
    assert m.transport_cost(0.4, p) == 0.0 and m.transport_cost(5, p) == 12.0  # on foot; minimum fare 6 DH each way


def test_variable_fee_has_no_total():
    import pandas as pd
    p = {"tarif_km": 0.5, "tarif_min": 6, "a_pied_km": 1, "valeur_heure": 17.92, "attente_min": 0, "nb_deplacements": 2}
    assert m.dossier_cost(None, pd.Series([30.0]), pd.Series([40.0]), p).isna().all()
