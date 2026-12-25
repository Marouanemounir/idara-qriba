"""What is known about the offices, region by region: docs/couverture_guichets.md and the list of holes to fill.

Reads the processed tables only. "Présent" means an office is in the open data with a valid position, not that it was checked.
"""
import pandas as pd

from build_processed import NOT_A_DESK
from test_routing import P, ROOT

LOCAL = {"commune": "Bureau communal", "autorite_locale": "Caïdat ou annexe"}
PROV = {"police": "Police (CNIE)", "immatriculation_permis": "NARSA", "conservation_fonciere": "Conservation foncière", "cnss": "CNSS"}

if __name__ == "__main__":
    c = pd.read_parquet(P / "communes.parquet", columns=["code", "niveau", "nom_affiche", "province", "region", "population"])
    c = c[c.niveau.eq("commune")]
    o = pd.read_parquet(P / "guichets.parquet", columns=["nom_fr", "type_guichet", "code", "province", "coord"])
    o = o[o.coord.eq("valide") & ~o.nom_fr.str.contains(NOT_A_DESK, case=False)]
    d = pd.read_parquet(P / "distances.parquet", columns=["code", "type_guichet", "portee"])
    court = set(d[d.type_guichet.eq("tribunal") & d.portee.eq("ressort")].code)
    have = {t: set(o[o.type_guichet.eq(t)].code) for t in LOCAL} | {t: set(o[o.type_guichet.eq(t)].province) for t in PROV}
    seen = set(pd.read_csv(ROOT / "data/corrections/narsa_presence.csv", encoding="utf-8-sig").province)  # premises proven, address unknown
    rows, holes = [], []
    for region, g in c.groupby("region"):
        pop, row = g.population.sum(), {"Région": region, "Habitants": f"{int(g.population.sum()):,}".replace(",", " "), "Communes": len(g), "_pop": g.population.sum()}
        for t, label in (LOCAL | PROV).items():
            ok = g[("code" if t in LOCAL else "province")].isin(have[t])
            row[label] = f"{100 * g.population[ok].sum() / pop:.0f} %"
        row["Tribunal compétent"] = f"{100 * g.population[g.code.isin(court)].sum() / pop:.0f} %"
        rows.append(row)
        for prov, x in g.groupby("province"):
            holes += [dict(region=region, province=prov, type_guichet=t, habitants=int(x.population.sum()), statut="locaux NARSA prouvés, adresse à trouver" if t == "immatriculation_permis" and prov in seen else "absent des données") for t in PROV if prov not in have[t]]
    rows.sort(key=lambda r: -r.pop("_pop"))
    holes = pd.DataFrame(holes).sort_values(["habitants", "type_guichet"], ascending=[False, True])
    holes.to_csv(ROOT / "docs/trous_guichets.csv", index=False, encoding="utf-8-sig")
    head = list(rows[0])
    table = "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(r[h]) for h in head) + " |" for r in rows])
    (ROOT / "docs/couverture_guichets.md").write_text(f"""# Guichets connus, région par région

Fichier fabriqué par `pipeline/coverage_report.py`. Les pourcentages sont la part des habitants pour qui un guichet de ce type est dans les données ouvertes, avec une position valide :
dans leur commune (bureau communal, caïdat), ou dans leur province (police, NARSA, conservation foncière, CNSS).
**« Présent » ne veut pas dire « vérifié »** : seules Drâa-Tafilalet et Fès-Meknès ont été vérifiées à la main. Un trou veut dire « absent des données », pas « n'existe pas ».

{table}

Les {len(holes)} trous par province sont dans `docs/trous_guichets.csv`, les plus peuplés d'abord.
""", encoding="utf-8", newline="\n")
    print(table); print(holes.type_guichet.value_counts().to_dict()); print(holes.head(12).to_string())
