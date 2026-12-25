"""Where the figures come from: the cost engine API, or its last saved results.

Set API_BASE_URL (environment variable or .env) to the engine's address. The dashboard loads the
engine's per-commune trips (core/engine_data.py), saves them with their date, and computes key
figures, rankings and scenarios on them, labelled "calculé".

If the engine does not answer, the dashboard shows the last saved results with their date. It never
replaces them with example figures. Only without API_BASE_URL (development) does core/mock_engine.py
answer on its own estimates, all shown as "exemple".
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
# Public address of the assistant (chat page). The engine serves it, so its address is the default.
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/") or BASE_URL


@st.cache_resource(show_spinner="Chargement des trajets du moteur de calcul…", ttl=900)
def _engine(base: str):
    data = engine_data.load(base)
    engine_data.save_snapshot(data)
    return data


@st.cache_resource(show_spinner=False)
def _snapshot(mtime: float):  # the file date is the cache key
    return engine_data.load_snapshot()


def _state():
    return st.session_state.setdefault("_api", {"mode": None})


def _source():
    """Point the local engine at the engine's trips, live or saved; never at example figures when an engine is configured."""
    if not BASE_URL:
        _state()["mode"] = "exemple"
        mock_engine.use_engine(None)
        return
    try:
        data, mode = _engine(BASE_URL), "moteur"
    except (requests.RequestException, ValueError, KeyError):
        _engine.clear()
        snap = engine_data.SNAPSHOT
        data, mode = (_snapshot(snap.stat().st_mtime) if snap.exists() else None), "sauvegarde"
        if data is None:
            _state()["mode"] = "indisponible"
            st.error("Le moteur de calcul ne répond pas et aucune sauvegarde de ses résultats n'existe. "
                     "Lancez-le (Lancer_Idara_Qriba.bat), puis rechargez la page.")
            st.stop()
    _state()["mode"] = mode
    mock_engine.use_engine(data)


def mode() -> str:
    """'moteur' (live), 'sauvegarde' (last saved results), 'exemple' (no engine configured)."""
    if _state()["mode"] is None:
        _source()
    return _state()["mode"]


def is_example() -> bool:
    """True when the figures on screen are example values, not the engine's."""
    return mode() == "exemple"


def saved_on() -> str | None:
    return (mock_engine.ENGINE or {}).get("charge_le")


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
