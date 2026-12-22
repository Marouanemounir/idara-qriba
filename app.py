"""Idara Qriba — dashboard for ministries and communes. Run with: streamlit run app.py"""
import html

import streamlit as st

from core import api, ui
from core import reference as ref

st.set_page_config(page_title="Idara Qriba — coût d'accès aux démarches", layout="wide", initial_sidebar_state="collapsed")
ui.inject_css()

ALL = "__all__"
state = st.session_state
state.setdefault("region", ALL)
state.setdefault("province", ALL)
state.setdefault("commune", None)

demarches = api.demarches()
dem_by_id = {d["id"]: d for d in demarches}
if state.get("demarche") not in dem_by_id:
    state["demarche"] = demarches[0]["id"]
regions = {r["code"]: r["nom"] for r in api.regions()}


@st.dialog("Données et fiabilité", width="large")
def sources_dialog():
    st.markdown("Chaque chiffre porte une pastille. Survolez-la pour lire son étiquette.")
    rows = "".join(f"<tr><td>{ui.dot(k)} <b>{ui.LABELS[k]}</b></td><td>{t}</td></tr>" for k, t in [
        ("officiel", "Publié tel quel par une administration (HCP, data.gov.ma)."),
        ("calcule", "Dérivé par l'équipe d'une source officielle (ex. part de douars dispersés)."),
        ("hypothese", "Valeur supposée, modifiable dans le simulateur, ou correspondance à valider."),
        ("indisponible", "Aucune donnée : la valeur n'est pas affichée."),
        ("exemple", "Valeur de démonstration, tant que le moteur de calcul n'est pas branché.")])
    st.markdown(f'<table style="width:100%">{rows}</table>', unsafe_allow_html=True)
    src = api.sources()
    st.dataframe([{"Source": s["nom"], "Date": s["date"], "Niveau": s["niveau"], "Étiquette": ui.LABELS[ui.engine_label(s["etiquette"]) if s["etiquette"] == "hypothese" else s["etiquette"]]} for s in src],
                 hide_index=True, width="stretch")
    com = ref.communes()
    missing, pending = int(com.lat.isna().sum()), int(com.geo_a_valider.sum())
    pending_txt = (f"{missing} communes sans coordonnées, " if missing else "") + (f"{pending} correspondances de noms à valider, " if pending else "")
    st.markdown(f'<div class="iq-warn">Limites connues : {pending_txt}'
                'types de guichets provisoires, aucun tribunal recensé au sud d\'Es-Semara dans le Géoportail 2022 (trajets du Sud surestimés), '
                'nombre de demandes par démarche non publié.</div>', unsafe_allow_html=True)


# ---------- header ----------
h1, h2, h3 = st.columns([5, 3, 1.4], vertical_alignment="center")
h1.markdown('<span style="font-family:Space Grotesk;font-weight:700;font-size:1.35rem;color:#0F5C4D">Idara Qriba</span>'
            '<span style="color:#46554F;margin-left:10px">Coût d\'accès aux démarches administratives</span>', unsafe_allow_html=True)
if api.is_example():
    msg = "API indisponible : données d'exemple" if api.BASE_URL else "Temps et coûts : données d'exemple"
    h2.markdown(f'<div class="iq-banner">{msg}</div>', unsafe_allow_html=True)
if h3.button("Données et fiabilité", width="stretch"):
    sources_dialog()

pages = [st.Page("views/carte.py", title="Carte", default=True),
         st.Page("views/classement.py", title="Classement"),
         st.Page("views/simulateur.py", title="Simulateur"),
         st.Page("views/fiche.py", title="Fiche commune")]
page = st.navigation(pages, position="top")


# ---------- filters (shared by every view, kept when a view hides them) ----------
def _pick(label, name, options, fmt, col, after=None):
    if state[name] not in options:
        state[name] = options[0]

    def sync():
        state[name] = state[f"w_{name}"]
        if after:
            after()

    state[f"w_{name}"] = state[name]
    col.selectbox(label, options, key=f"w_{name}", format_func=fmt, on_change=sync)


def _reset_below_region():
    state.province = ALL
    state.commune = None


if page.title != "Fiche commune":
    f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.6, 2.2], vertical_alignment="bottom")
    _pick("Région", "region", [ALL, *sorted(regions, key=regions.get)], lambda c: "Toutes les régions" if c == ALL else regions[c], f1,
          after=_reset_below_region)
    prov_names = dict(ref.provinces(None if state.region == ALL else state.region))
    _pick("Province ou préfecture", "province", [ALL, *prov_names], lambda c: "Toutes" if c == ALL else prov_names[c], f2)
    _pick("Démarche", "demarche", list(dem_by_id), lambda i: dem_by_id[i]["nom"], f3)
    com = ref.communes()
    if state.region != ALL:
        com = com[com.region_code == state.region]
    if state.province != ALL:
        com = com[com.province_code == state.province]
    where = prov_names[state.province] if state.province != ALL else regions[state.region] if state.region != ALL else "Maroc"
    f4.markdown(f'<div style="display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap">'
                f'<span class="iq-scope"><b>{html.escape(where)}</b> · {ui.num(len(com))} communes · {ui.big(int(com.population.sum()))} habitants</span>'
                f'<span class="iq-keys">{"".join(f"<span>{ui.dot(k)}{ui.LABELS[k]}</span>" for k in ("officiel", "calcule", "hypothese", "exemple"))}</span></div>',
                unsafe_allow_html=True)

page.run()
