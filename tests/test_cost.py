import pytest

from idara.cost import Assumptions, compute, labelled


def test_formula():
    # 10 + 2 x (2x30x1.5 + 2x45/60x20) = 10 + 2 x (90 + 30) = 250
    r = compute(10, 30, 45, Assumptions(2, 1.5, 20))
    assert r == {"transport_dh": 90, "temps_perdu_dh": 30, "total_dh": 250}


def test_free_and_on_site_is_zero_not_missing():
    assert compute(0, 0, 0, Assumptions(1, 3, 18))["total_dh"] == 0


@pytest.mark.parametrize("args", [
    (None, 1, 1, Assumptions(1, 1, 1)), (1, None, 1, Assumptions(1, 1, 1)), (1, 1, None, Assumptions(1, 1, 1)),
    (1, 1, 1, Assumptions(None, 1, 1)), (1, 1, 1, Assumptions(1, None, 1)), (1, 1, 1, Assumptions(1, 1, None))])
def test_missing_input_gives_no_total(args):
    assert compute(*args)["total_dh"] is None


def test_negative_rejected():
    with pytest.raises(ValueError):
        compute(-1, 1, 1, Assumptions(1, 1, 1))


def test_missing_value_is_labelled_unavailable():
    assert labelled(None, "officiel")["etiquette"] == "indisponible"
