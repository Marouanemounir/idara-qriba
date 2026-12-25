"""Reference tables shared with the cost engine (data/processed). Official data only, read once."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


@lru_cache(maxsize=None)
def communes() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED / "communes.parquet")
    for col in ("code", "province_code", "region_code"):
        df[col] = df[col].astype(str)
    return df


@lru_cache(maxsize=None)
def guichets() -> pd.DataFrame:
    """Public offices with valid coordinates."""
    g = pd.read_parquet(PROCESSED / "guichets.parquet")
    return g[g.geolocalise & g.est_guichet_public.eq(True) & g.lat.notna()].reset_index(drop=True)


@lru_cache(maxsize=None)
def tribunaux_mj() -> pd.DataFrame:
    """Ministry of Justice courts, placed at their commune centre (scripts/build_tribunaux_mj.py)."""
    return pd.read_parquet(PROCESSED / "tribunaux_mj.parquet")


@lru_cache(maxsize=None)
def demarches_officielles() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / "demarches.parquet").set_index("id")


def frais(demarche_id: str) -> float:
    v = demarches_officielles().loc[demarche_id, "frais_dh"]
    return 0.0 if pd.isna(v) else float(v)


@lru_cache(maxsize=None)
def pauvrete_territoires() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED / "pauvrete_territoires.parquet")
    df["code"] = df["code"].astype(str)
    return df


@lru_cache(maxsize=None)
def geojson() -> dict:
    with open(PROCESSED / "communes.geojson", encoding="utf-8") as f:
        return json.load(f)


def provinces(region_code: str | None = None) -> list[tuple[str, str]]:
    c = communes()
    if region_code:
        c = c[c.region_code == region_code]
    p = c[["province_code", "province"]].drop_duplicates().sort_values("province")
    return list(p.itertuples(index=False, name=None))
