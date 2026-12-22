"""Shared cost engine (bot and dashboard).

cost = fee + trips x (transport + lost time)
Transport and lost time cover one round trip. Waiting time at the office is NOT included.
"""
from dataclasses import dataclass

OFFICIEL, CALCULE, HYPOTHESE, INDISPONIBLE = "officiel", "calculé", "hypothèse", "indisponible"


@dataclass(frozen=True)
class Assumptions:
    trips: float | None
    km_rate: float | None
    hour_value: float | None
    min_fare: float = 0  # one way, one seat
    walk_km: float = 0  # shorter than this: on foot, no fare


def labelled(value, label: str, unit: str = "", source: str = "") -> dict:
    """Every displayed value carries its label; a missing value is always 'indisponible'."""
    if value is None:
        label = INDISPONIBLE
    return {"valeur": value, "unite": unit, "etiquette": label, "source": source}


def compute(fee: float | None, km_one_way: float | None, minutes_one_way: float | None, a: Assumptions) -> dict:
    """Return the detail and the total. A missing input makes the total None, never zero."""
    for v in (fee, km_one_way, minutes_one_way, a.trips, a.km_rate, a.hour_value):
        if v is not None and v < 0:
            raise ValueError("negative input")
    transport = None if None in (km_one_way, a.km_rate) else 0.0 if km_one_way < a.walk_km else 2 * max(km_one_way * a.km_rate, a.min_fare)
    lost = None if None in (minutes_one_way, a.hour_value) else 2 * minutes_one_way / 60 * a.hour_value
    total = None if None in (fee, a.trips, transport, lost) else fee + a.trips * (transport + lost)
    r = lambda x: None if x is None else round(x, 2)
    return {"transport_dh": r(transport), "temps_perdu_dh": r(lost), "total_dh": r(total)}
