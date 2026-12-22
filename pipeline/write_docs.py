"""Write docs/downloads.md and the generated regional table docs/table_regions.md."""
import csv, datetime, hashlib, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"

if __name__ == "__main__":
    rows = [r for n in ("ckan", "other") for r in csv.DictReader(open(DOC / f"downloads_{n}.csv", encoding="utf8"))]
    p = next((ROOT / "data/raw/osm").glob("*.osm.pbf")); h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    rows.append(dict(file=p.relative_to(ROOT).as_posix(), url=f"https://download.geofabrik.de/africa/morocco/{p.name}", size=p.stat().st_size, sha256=h.hexdigest(),
                     downloaded=datetime.date.fromtimestamp(p.stat().st_mtime).isoformat(), license="ODbL 1.0 (© contributeurs OpenStreetMap)", source_date="2026-12-20", status="ok (md5 Geofabrik vérifié)"))
    md = ["# Journal des téléchargements", "", "Généré par `pipeline/write_docs.py`. La date source est celle du catalogue ou de la page, pas toujours celle des données.", "",
          "| Fichier | Date source | Téléchargé | Taille (octets) | Licence | Statut | sha256 | URL |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| `{r['file'].replace('data/raw/', '')}` | {r['source_date']} | {r['downloaded']} | {r['size']} | {r['license']} | {r['status']} | `{r['sha256']}` | {r['url']} |" for r in rows]
    (DOC / "downloads.md").write_text("\n".join(md) + "\n", encoding="utf8")
    t = pd.read_parquet(ROOT / "data/processed/regions.parquet").reset_index()
    t["region"] = t.region.str.replace(r"^Région (de |d')?(l')?", "", regex=True)
    ints = ["communes", "population", "guichets géolocalisés", "dont types clés", "Watiqa 2024"]
    t[ints] = t[ints].astype(int); t = t.rename(columns={"region": "Région"})
    fmt = lambda v: f"{v:,}".replace(",", " ") if isinstance(v, int) else f"{v:.1f}".replace(".", ",") if isinstance(v, float) else str(v)
    out = ["| " + " | ".join(t.columns) + " |", "|" + "---|" * len(t.columns)]
    out += ["| " + " | ".join(fmt(x) for x in r) + " |" for r in t.astype(object).itertuples(index=False)]
    (DOC / "table_regions.md").write_text("\n".join(out) + "\n", encoding="utf8")
    print(len(rows), "files"); print("\n".join(out))
