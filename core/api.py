"""Client for the cost engine API, with the local stand-in when no API is configured.

Set API_BASE_URL (environment variable or .env) to use the real API. If it is not set, or if a
call fails, the stand-in in core/mock_engine.py answers instead and every engine value is shown
as "Exemple".
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st

from core import mock_engine

TIMEOUT = 8


def _load_env():
    env = Path(__file__).resolve().parents[1] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()
BASE_URL = os.environ.get("API_BASE_URL", "").rstrip("/")


def _state():
    return st.session_state.setdefault("_api", {"fallback": False})


def is_example() -> bool:
    """True when the figures on screen come from the stand-in, not the engine."""
    return not BASE_URL or _state()["fallback"]


@st.cache_data(show_spinner=False, ttl=300)
def _http(method: str, path: str, params=None, body=None):
    r = requests.request(method, BASE_URL + path, params=params, json=body, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def _call(method: str, path: str, local, params=None, body=None):
    """Real API when configured and reachable; otherwise the stand-in (never cached as if it were real)."""
    if BASE_URL:
        try:
            data = _http(method, path, params, body)
            _state()["fallback"] = False
            return data
        except (requests.RequestException, ValueError):
            _state()["fallback"] = True
    return local()


def _clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "")}


def regions():
    return _call("GET", "/regions", mock_engine.regions)


def demarches():
    return _call("GET", "/demarches", mock_engine.demarches)


def carte(region=None, province=None, demarche=None, metric="temps"):
    q = _clean({"region": region, "province": province, "demarche": demarche, "metric": metric})
    return _call("GET", "/carte", lambda: mock_engine.carte(region, province, demarche, metric), params=q)


def classement(region=None, province=None):
    q = _clean({"region": region, "province": province})
    return _call("GET", "/classement", lambda: mock_engine.classement(region, province), params=q)


def simuler(payload: dict):
    return _call("POST", "/simuler", lambda: mock_engine.simuler(payload), body=payload)


def fiche(code: str, demarche: str | None = None):
    q = _clean({"demarche": demarche})
    return _call("GET", f"/fiche/{code}", lambda: mock_engine.fiche(code, demarche), params=q)


def sources():
    return _call("GET", "/sources", mock_engine.sources)
