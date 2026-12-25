"""Download the official Idarati records used by the procedure sheets (raw JSON, idempotent)."""
import datetime as dt
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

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
    "amo_tadamon": "4421e78a-38ee-4383-b2be-49bfd3cac76e",
    "carte_grise_duplicata": "aa17c88b-f2f5-4527-80bd-3435ecef383b",
    "certificat_naissance_admin": "1a09de22-86ae-4e94-8948-768365f3de09",
    "declaration_deces": "9cc510a6-a243-46c1-b540-064c031a5266",
    "declaration_naissance": "c194b385-ef80-4b12-9bd4-4f577d9003c2",
    "duplicata_titre_foncier": "72bbc0dc-bb6c-4be4-8e0d-41eccadcceaa",
    "eau_electricite": "6d9563a2-f9b0-4be2-9878-9e25aa8a0bab",
    "fiche_individuelle": "76065c25-7fdd-423f-a86e-c1862027a9bb",
    "indigence": "5c49b355-96e7-4aae-947f-14d33ae7abfa",
    "listes_electorales": "6542acae-59a9-43b6-a264-a011c65bcd78",
    "livret_famille": "00b893bd-4858-4996-b485-2fc6248132c5",
    "livret_famille_abime": "7848e781-2aa4-40b4-862d-67470349804f",
    "livret_famille_perdu": "beb225c5-99b5-453b-a7ab-737748fd6d81",
    "permis_construire": "a7efb3a8-1ef0-4e36-a0b2-cc1bc1482127",
    "permis_habiter": "a9b06ee6-1231-4a97-87a8-2099fd5fe352",
    "permis_inhumer": "3d7d203a-733e-439f-9d21-b9c9995e07b0",
    "permis_perdu": "31e7e316-4f36-4f60-a68a-8e2295dcb5c5",
    "permis_reparation": "fe28dcab-0520-4fe7-9bcb-a477fcc479d0",
    "perte_emploi": "ccae907c-8c8e-4db1-8b58-3627bb132b7b",
    "registre_commerce": "c2d6e436-d428-4958-beb9-a6f80d8f0ada",
    "vente_vehicule": "dad0e046-d2c4-4721-8329-2e9a292ee584",
    "permis_renouvellement": "e043c7c8-9793-401e-bbcb-20d5c25ba96a",
}

MORE = Path(__file__).resolve().parents[1] / "config/fiches_officielles.yaml"
IDS |= {k: v["id"] for k, v in yaml.safe_load(MORE.read_text(encoding="utf-8"))["fiches"].items() if k not in IDS}


def fetch(url: str) -> object:
    req = urllib.request.Request(url, headers={"Content-Language": "ar", "Accept": "application/json", "User-Agent": "idara-qriba (projet open data)"})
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
    with ThreadPoolExecutor(2) as pool:
        print("\n".join(pool.map(one, IDS.items())))
