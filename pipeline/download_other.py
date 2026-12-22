"""Download HCP and boundary files in parallel. Existing raw files are never overwritten."""
import csv, datetime, hashlib, pathlib, concurrent.futures as cf
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
GB = "https://www.geoboundaries.org/api/current/gbOpen/MAR/{}/"
HCP_LIC = "non précisée sur la page HCP"
SRC = [
    ("hcp/population_legale_rgph2024.xlsx", "https://www.hcp.ma/file/242341/", HCP_LIC, "2024-11"),
    ("hcp/pauvrete_multidimensionnelle_2025.xls", "https://www.hcp.ma/file/245096/", HCP_LIC, "2025-05"),
    ("hcp/douars_rgph2024.xlsx", "https://www.hcp.ma/file/245768/", HCP_LIC, "2025-10"),
]


def fetch(job):
    rel, url, lic, src_date = job
    out = ROOT / "data/raw" / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    status = "ok"
    try:
        if not out.exists():
            r = requests.get(url, timeout=90)
            r.raise_for_status()
            if r.content[:4] not in (b"PK\x03\x04", b"\xd0\xcf\x11\xe0") and not rel.endswith("json"):
                raise ValueError(f"unexpected content {r.content[:20]!r}")
            out.write_bytes(r.content)
        b = out.read_bytes()
        size, sha = len(b), hashlib.sha256(b).hexdigest()
    except Exception as e:
        size, sha, status = 0, "", f"FAILED: {e}"
    return dict(file=f"data/raw/{rel}", url=url, downloaded=datetime.date.today().isoformat(), size=size,
                sha256=sha, license=lic, source_date=src_date, status=status)


if __name__ == "__main__":
    jobs = list(SRC)
    for lvl in ("ADM1", "ADM2", "ADM3", "ADM4"):
        r = requests.get(GB.format(lvl), timeout=30)
        if r.ok and r.headers.get("content-type", "").startswith("application/json"):
            m = r.json()
            print(lvl, m["admUnitCount"], m["boundarySource"], m["boundaryYearRepresented"], m["boundaryLicense"])
            if lvl in ("ADM3", "ADM4"):
                jobs.append((f"boundaries/geoboundaries_{lvl}.geojson", m["gjDownloadURL"], m["boundaryLicense"],
                             str(m["boundaryYearRepresented"])))
        else:
            print(lvl, "absent", r.status_code)
    with cf.ThreadPoolExecutor(5) as ex:
        rows = list(ex.map(fetch, jobs))
    with open(ROOT / "docs/downloads_other.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r["status"], r["size"], r["file"])
