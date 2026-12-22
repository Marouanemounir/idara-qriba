"""Where the figures come from: the cost engine API, or the local stand-in when it is not reachable.

Set API_BASE_URL (environment variable or .env) to the engine's address. The dashboard then loads
the engine's per-commune trips (core/engine_data.py) and computes key figures, rankings and
scenarios on them, labelled "calculé". Without API_BASE_URL, or if the engine does not answer,
core/mock_engine.py answers on its own estimates and every trip and cost is shown as "Exemple".
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st

from core import engine_data, mock_engine


def _load_env():
    env = Path(__file__).resolve().parents[1] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()
BASE_URL = os.environ.get("API_BASE_URL", "").rstrip("/")


@st.cache_resource(show_spinner="Chargement des trajets du moteur de calcul…", ttl=900)
def _engine(base: str):
    return engine_data.load(base)


def _state():
    return st.session_state.setdefault("_api", {"fallback": False})


def _source():
    """Point the local engine at the API's trips when possible; remember a failure for the banner."""
    data = None
    if BASE_URL:
        try:
            data = _engine(BASE_URL)
            _state()["fallback"] = False
        except (requests.RequestException, ValueError, KeyError):
            _engine.clear()
            _state()["fallback"] = True
    mock_engine.use_engine(data)


def is_example() -> bool:
    """True when the figures on screen come from the stand-in, not the engine."""
    return not BASE_URL or _state()["fallback"]


def engine_coverage() -> int | None:
    """Number of communes the engine computes, or None without the engine."""
    return None if is_example() or mock_engine.ENGINE is None else mock_engine.ENGINE.get("communes_servies")


def regions():
    _source()
    return mock_engine.regions()


def demarches():
    _source()
    return mock_engine.demarches()


def carte(region=None, province=None, demarche=None, metric="temps"):
    _source()
    return mock_engine.carte(region, province, demarche, metric)


def classement(region=None, province=None):
    _source()
    return mock_engine.classement(region, province)


def simuler(payload: dict):
    _source()
    return mock_engine.simuler(payload)


def fiche(code: str, demarche: str | None = None):
    _source()
    return mock_engine.fiche(code, demarche)


def sources():
    _source()
    return mock_engine.sources()
