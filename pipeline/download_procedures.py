"""Download the official Idarati records used by the procedure sheets (raw JSON, idempotent)."""
import datetime as dt
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://procedures.idarati.ma/esapi/informational/v2/procedures"
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "idarati_api"
IDS = {
    "passeport_majeur": "580ffdaa-2206-4650-8cde-ec5d47888789",
    "passeport_mineur_12_18": "0cf1de79-b581-4efe-8c97-cee3e6d3ff5e",
    "passeport_mineur_moins_12": "0de22737-c069-4cb8-8bd8-3a80e3e8728c",
    "cnie": "eb22a3f6-95fb-423f-8964-39c6bcedc13c",
    "cnss_salarie": "3357d2c5-cdd1-478d-a135-12a515b17841",
    "acte_naissance": "dfea8b5a-719c-4dc2-b269-0996748b808b",
    "acte_deces": "62b8342e-570e-4d74-b180-7c830793d97f",
    "permis_renouvellement": "e043c7c8-9793-401e-bbcb-20d5c25ba96a",
}


def fetch(url: str) -> object:
    req = urllib.request.Request(url, headers={"Content-Language": "ar", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.load(resp)


def one(item: tuple[str, str]) -> str:
    key, pid = item
    path = OUT / f"{key}.json"
    if path.exists():  # raw data is immutable
        return f"{key}: already there"
    url = f"{BASE}/{pid}"
    record = {
        "url_api": url,
        "url_page": f"https://www.idarati.ma/idarati-procedures/procedures/procedure/{pid}",
        "telecharge_le": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "procedure": fetch(url),
        "documents": fetch(f"{url}/documents"),
        "durations": fetch(f"{url}/durations"),
    }
    body = json.dumps(record, ensure_ascii=False, indent=1).encode("utf-8")
    path.write_bytes(body)
    return f"{key}: {len(body)} bytes sha256={hashlib.sha256(body).hexdigest()[:16]}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        print("\n".join(pool.map(one, IDS.items())))
