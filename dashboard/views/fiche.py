"""Fiche commune: one page to bring to a meeting with the commune."""
import html

import pandas as pd
import streamlit as st

from core import api, maps, mock_engine, ui
from core import reference as ref

state = st.session_state
com = ref.communes()
labels = {r.code: f"{r.nom_fr} — {r.province}" for r in com.sort_values("nom_fr").itertuples()}

if not state.get("commune"):
    # Nothing picked on the map yet: open the most remote priority commune for the current procedure.
    c = pd.DataFrame(api.carte(None, None, state.get("demarche"), "temps")["communes"]).dropna(subset=["valeur"])
    c["pv"] = c.code.map(com.set_index("code").pauvrete_taux_2024)
    prio = c[(c.valeur > 60) & (c.pv >= com.pauvrete_taux_2024.quantile(0.75))]
    state.commune = (prio if len(prio) else c).sort_values("valeur", ascending=False).code.iloc[0]

sheet, side = st.columns([3, 1], gap="large")
with side:
    state.fiche_pick = state.commune

    def _picked():
        state.commune = state.fiche_pick

    st.selectbox("Choisir une commune", list(labels), format_func=labels.get, key="fiche_pick", on_change=_picked)

f = api.fiche(state.commune, state.get("demarche"))
dem_name = {d["id"]: d["nom"] for d in api.demarches()}.get(state.get("demarche"), "")
c, pv, g, ec = f["commune"], f["pauvrete"], f["guichet_plus_proche"], f["ecart_mediane"]
row = com.set_index("code").loc[c["code"]]
lab = ui.engine_label(g["etiquette"] if g else None)
prov = com[com.province_code == c["province_code"]]
rank = int((prov.pauvrete_taux_2024 > (pv["taux_2024"] or 0)).sum()) + 1
rank_txt = f"la plus pauvre des {len(prov)} communes de la province" if rank == 1 else f"{rank}e sur {len(prov)} communes de la province"


def fact(label, value, sub, etiquette, size="1.6rem"):
    return (f'<div class="iq-card"><div class="iq-note" style="display:flex;align-items:center">{label}{ui.dot(etiquette)}</div>'
            f'<div style="font-family:Alexandria;font-size:{size};font-weight:700;line-height:1.25">{value}</div><div class="iq-note">{sub}</div></div>')


def bars():
    items = [(f"{c['nom']} 2014", pv["taux_2014"], ui.COST[2]), (f"{c['nom']} 2024", pv["taux_2024"], ui.COST[1]),
             (f"Province de {c['province']}", pv["province_2024"], "#7D8A85"), ("Maroc", pv["national_2024"], "#B8C1BC")]
    items = [x for x in items if x[1] is not None]
    top = max(v for _, v, _ in items) or 1
    return "".join(f'<div class="iq-pb"><span>{html.escape(n)}</span><i style="width:{240 * v / top:.0f}px;background:{col}"></i>'
                   f'<b>{ui.num(v, 1)} %</b></div>' for n, v, col in items)


facts = (f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px">'
         + fact("Population 2024", ui.num(f["population"]["valeur"]), f'{ui.num(f["population"]["menages"])} ménages', "officiel")
         + fact("Pauvreté 2024", f'{ui.num(pv["taux_2024"], 1)} %', rank_txt, "officiel")
         + fact("Douars", ui.num(row.nb_douars) if pd.notna(row.nb_douars) else "—",
                f"dont {ui.num(100 * row.part_douars_disperses)} % dispersés" if pd.notna(row.part_douars_disperses) else "non apparié", "calcule")
         + "</div>")
ratio = pv["taux_2024"] / pv["national_2024"] if pv["taux_2024"] and pv["national_2024"] else None
compare = ""
if ratio and ratio >= 1.5:
    trend = ", malgré une baisse depuis 2014" if pv["taux_2014"] and pv["taux_2014"] > pv["taux_2024"] else ""
    compare = (f'<div class="iq-callout">La pauvreté y est <b>{ui.num(ratio)} fois</b> plus élevée que la moyenne nationale '
               f'({ui.num(pv["national_2024"], 1)} %){trend}.</div>')
access = ""
if g:
    access = (f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px">'
              + fact("Guichet compétent le plus proche", html.escape(g["nom"] or g["type"]), " · ".join(x for x in (html.escape(g["type"]), html.escape(g["commune"] or ""), f'{ui.num(g["distance_km"])} km') if x), lab, size="1.05rem")
              + fact("Trajet aller", ui.dur(g["temps_min"]), f'médiane de la région : {ui.dur(ec["mediane_region_min"])}' if ec else "", lab)
              + (fact("Écart à la médiane", f'{"+" if ec["valeur_min"] >= 0 else "−"} {ui.dur(abs(ec["valeur_min"]))}', "par trajet aller, par rapport à la région", lab) if ec else "")
              + "</div>"
              + (f'<div class="iq-warn" style="margin-top:12px"><b>Guichet {html.escape(g["a_confirmer"])}</b></div>' if g.get("a_confirmer") else "")
              + (f'<div class="iq-callout" style="margin-top:12px">Coût estimé d\'un dossier : <b>{ui.num(g["cout_dh"])} DH</b>{ui.dot(lab)} '
                 f'en grand taxi partagé ou en car, contre {ui.num(g["cout_voiture_dh"])} DH{ui.dot("hypothese")} en voiture personnelle ou taxi entier. '
                 'Attente au guichet et attente du taxi non comptées.</div>' if g.get("cout_dh") is not None else
                 '<div class="iq-miss" style="margin-top:12px">Frais variables selon le dossier : pas de coût total.</div>'))
else:
    did = state.get("demarche")
    why = mock_engine.BY_ID.get(did, {}).get("motif") if mock_engine.ENGINE else None
    access = (f'<div class="iq-miss"><b>Trajet non calculé pour cette démarche</b>{ui.dot("indisponible")} : '
              f'{html.escape(why or "guichet compétent non localisé dans les données")}. Aucune valeur n\'est estimée à sa place.</div>')
EN = {"non": "Non", "partiel": "Partiel", "oui": "Oui"}
dem_rows = "".join(f"<tr><td><b>{html.escape(d['nom'])}</b></td><td>{html.escape(d['type_guichet'])}</td><td style='text-align:right;white-space:nowrap'>{ui.dur(d['temps_min'])}</td>"
                   f"<td style='text-align:right;white-space:nowrap'>{ui.num(d['cout_dh'])} DH</td><td style='text-align:right;white-space:nowrap'>{ui.num(mock_engine.frais(d['demarche_id']))} DH</td>"
                   f"<td>{EN[d['en_ligne']]}</td></tr>" for d in f["top3_demarches"])
table = (f'<table style="width:100%;border-collapse:collapse;font-size:.9rem"><thead><tr style="text-align:left;color:#46584F">'
         f'<th>Démarche</th><th>Guichet</th><th style="text-align:right">Trajet</th><th style="text-align:right;white-space:nowrap">Coût estimé</th>'
         f'<th style="text-align:right">Frais</th><th style="white-space:nowrap">En ligne</th></tr></thead><tbody>{dem_rows}</tbody></table>')
pistes = "".join(f"<li>{html.escape(x)}</li>" for x in f["pistes"])
sources = " ; ".join(html.escape(s) for s in f["sources"])
body = (f'<h3 style="font-size:1.1rem;margin:1rem 0 .4rem;display:flex;align-items:center">Pauvreté : la commune comparée{ui.dot("officiel")}</h3>{bars()}{compare}'
        f'<h3 style="font-size:1.1rem;margin:1rem 0 .4rem;display:flex;align-items:center">Accès au guichet : {html.escape(dem_name)}{ui.dot(lab)}</h3>{access}'
        f'<h3 style="font-size:1.1rem;margin:1rem 0 .4rem;display:flex;align-items:center">Les 3 démarches qui coûtent le plus aux habitants{ui.dot(lab)}</h3>{table}'
        f'<h3 style="font-size:1.1rem;margin:1rem 0 .4rem">Pistes</h3><ol>{pistes}</ol>'
        f'<div class="iq-note" style="border-top:1px solid #C9D7CF;padding-top:8px;margin-top:12px">Sources : {sources}. '
        f'{"Trajets et coûts : valeurs d&#39;exemple, moteur de calcul non branché." if api.is_example() else ""}</div>')

with sheet, st.container(border=True):
    h1, h2 = st.columns([1.6, 1])
    h1.markdown(f'<div style="font-size:.75rem;font-weight:700;color:#054A2C;letter-spacing:.04em">FICHE COMMUNE · IDARA QRIBA</div>'
                f'<div style="font-family:Alexandria;font-size:2.2rem;font-weight:700;color:#054A2C;line-height:1.1">{html.escape(c["nom"])}</div>'
                f'<div dir="rtl" style="text-align:left;font-size:1.4rem;color:#46584F">{html.escape(c["nom_ar"] or "")}</div>'
                f'<div class="iq-note">Province {html.escape(c["province"])} · Région {html.escape(c["region"])} · code HCP {c["code"]}</div>',
                unsafe_allow_html=True)
    with h2:
        deck = maps.commune_map({x: "#EEF0EC" if x != c["code"] else ui.COST[2] for x in prov.code}, {}, set(), c["code"],
                                height=170, width=300, line_width=0.8)
        if deck is not None:
            st.pydeck_chart(deck, height=170, key="map_fiche")
    st.markdown('<div style="height:3px;background:#054A2C;margin:.3rem 0 .8rem"></div>' + facts + body, unsafe_allow_html=True)

with side:
    printable = (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Fiche {html.escape(c["nom"])}</title>'
                 f'{ui.CSS}<style>body{{font-family:Alexandria,sans-serif;color:#13261C;max-width:760px;margin:24px auto}}</style></head><body>'
                 f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">'
                 f'<div style="font-size:.75rem;font-weight:700;color:#054A2C">FICHE COMMUNE</div>{ui.logo_img(34)}</div>'
                 f'<h1 style="color:#054A2C;margin:0">{html.escape(c["nom"])}</h1><div dir="rtl" style="text-align:left">{html.escape(c["nom_ar"] or "")}</div>'
                 f'<p class="iq-note">Province {html.escape(c["province"])} · Région {html.escape(c["region"])} · code HCP {c["code"]}</p>'
                 f'{facts}{body}</body></html>')
    st.download_button("Télécharger la fiche (A4, à imprimer)", printable.encode("utf-8"), f"fiche_{c['code']}.html", "text/html",
                       type="primary", width="stretch")
    if api.SITE_URL and g:
        st.link_button("Pièces à apporter et trajet", f"{api.SITE_URL}/?commune={c['code']}&demarche={state.get('demarche')}", width="stretch",
                       help="Ouvrir la réponse de l'assistant pour cette commune et cette démarche")
    if st.button("Voir sur la carte", width="stretch"):
        state.region, state.province = c["region_code"], "__all__"
        st.switch_page("views/carte.py")
    if st.button("Simuler un guichet mobile", width="stretch"):
        state.region, state.province, state.sim_scenario = c["region_code"], "__all__", "Guichet mobile"
        st.switch_page("views/simulateur.py")
    st.markdown('<div class="iq-note">Le fichier s\'ouvre dans le navigateur : utilisez Imprimer, puis « Enregistrer en PDF ».</div>',
                unsafe_allow_html=True)
