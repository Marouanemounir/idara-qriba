"""Download data.gov.ma resources in parallel. Idempotent: existing raw files are never overwritten."""
import csv, hashlib, pathlib, datetime, concurrent.futures as cf
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/data_gov_ma"
API = "https://data.gov.ma/data/api/3/action/package_show"
SLUGS = """listes-des-actes-administratifs
listes-des-demarches-administratives
coordonnees-alphanumeriques-des-administrations-disponibles-sur-le-portail-maps-service-public-ma
liste-des-coordonnees-alphanumeriques-des-administrations-publiques
demandes-traitees-par-les-collectivites-territoriales-sur-la-plateforme-watiqa
liste-des-communes-dont-le-service-watiqa-ma-est-disponible
les-listes-des-agences-cnss
liste-des-agences-de-poste-maroc-avec-coordonnees-spatiales
liste-des-agences-postales
codes-postaux-des-localites""".split()


def fetch(job):
    slug, res, lic = job
    out = RAW / slug / res["url"].rsplit("/", 1)[-1]
    out.parent.mkdir(parents=True, exist_ok=True)
    status = "ok"
    try:
        if not out.exists():
            r = requests.get(res["url"], timeout=60)
            r.raise_for_status()
            if r.content[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
                raise ValueError("HTML page instead of a file")
            out.write_bytes(r.content)
        data = out.read_bytes()
        size, sha = len(data), hashlib.sha256(data).hexdigest()
        day = datetime.date.fromtimestamp(out.stat().st_mtime).isoformat()
    except Exception as e:
        size, sha, day, status = 0, "", datetime.date.today().isoformat(), f"FAILED: {e}"
    return dict(file=out.relative_to(ROOT).as_posix(), url=res["url"], downloaded=day, size=size, sha256=sha,
                license=lic, source_date=(res.get("last_modified") or res.get("created") or "")[:10], status=status)


def meta(slug):
    r = requests.get(API, params={"id": slug}, timeout=60)
    r.raise_for_status()
    p = r.json()["result"]
    return [(slug, x, p.get("license_title") or p.get("license_id") or "non précisée") for x in p["resources"]]


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(6) as ex:
        jobs = [j for js in ex.map(meta, SLUGS) for j in js]
        rows = list(ex.map(fetch, jobs))
    with open(ROOT / "docs/downloads_ckan.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r["status"], r["size"], r["source_date"], r["file"])
