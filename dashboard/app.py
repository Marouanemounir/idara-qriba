"""Idara Qriba — dashboard for ministries and communes. Run with: streamlit run app.py"""
import html
from pathlib import Path

import streamlit as st

from core import api, ui
from core import reference as ref

ASSETS = Path(__file__).resolve().parent / "assets"
st.set_page_config(page_title="Idara Qriba — coût d'accès aux démarches", page_icon=str(ASSETS / "icone.png"), layout="wide",
                   initial_sidebar_state="collapsed")
ui.inject_css()

ALL = "__all__"
DEFAULT_DEMARCHE = "cnss"  # the procedure the engine computes for almost every commune
state = st.session_state
qp = st.query_params

demarches = api.demarches()
dem_by_id = {d["id"]: d for d in demarches}
regions = {r["code"]: r["nom"] for r in api.regions()}
default_dem = DEFAULT_DEMARCHE if DEFAULT_DEMARCHE in dem_by_id else demarches[0]["id"]

# Filters come from the address on the first visit, so that a copied link opens the same screen.
if "_from_url" not in state:
    state["_from_url"] = True
    state["region"] = qp.get("region", ALL)
    state["province"] = qp.get("province", ALL)
    state["demarche"] = qp.get("demarche", default_dem)
    state["commune"] = qp.get("commune")
state.setdefault("region", ALL)
state.setdefault("province", ALL)
state.setdefault("commune", None)
if state.get("demarche") not in dem_by_id:
    state["demarche"] = default_dem
if state.region != ALL and state.region not in regions:
    state.region = ALL


def reset_all():
    """Back to the national view: filters, selected commune, map colour and simulator assumptions."""
    for k in [k for k in state.keys() if k.startswith(("w_", "sim_", "carte_", "rank_"))]:
        del state[k]
    state.region, state.province, state.demarche, state.commune = ALL, ALL, default_dem, None


@st.dialog("Données et fiabilité", width="large")
def sources_dialog():
    st.markdown("Chaque chiffre porte une pastille de couleur. Survolez-la pour lire son statut.")
    rows = "".join(f"<tr><td style='white-space:nowrap'>{ui.dot(k)} <b>{ui.LABELS[k]}</b></td><td>{t}</td></tr>" for k, t in [
        ("officiel", "Publié tel quel par une administration : HCP, data.gov.ma, Idarati, Bulletin officiel."),
        ("calcule", "Calculé à partir de sources officielles : trajet routier jusqu'au guichet compétent, coût d'accès, part de douars dispersés."),
        ("hypothese", "Valeur supposée, modifiable dans le simulateur : tarif au km, valeur de l'heure, volume de dossiers."),
        ("indisponible", "Aucune donnée : la commune est en gris et n'entre dans aucun chiffre.")])
    st.markdown(f'<table style="width:100%">{rows}</table>', unsafe_allow_html=True)
    st.markdown("**Sources**")
    st.dataframe([{"Source": s["nom"], "Date": s["date"], "Niveau": s["niveau"], "Statut": ui.LABELS[ui.engine_label(s["etiquette"])],
                   "Origine": ui.origin(s["nom"])} for s in api.sources()], hide_index=True, width="stretch")
    st.markdown("**Méthode**")
    st.markdown(
        "- **Trajet** : temps et distance par la route (OSRM sur OpenStreetMap), du centre de la commune au guichet compétent, aller simple.\n"
        "- **Coût estimé d'un dossier** = frais officiels + déplacements × (transport aller-retour + temps perdu aller-retour).\n"
        "- **Transport aller-retour** = 2 × max(km aller × 0,5 DH ; 6 DH) : une place en grand taxi partagé ou en car "
        "(médiane de 16 trajets connus), 6 DH au minimum par trajet ; 0 DH sous 1 km (à pied).\n"
        "- **Temps perdu aller-retour** = 2 × durée aller × 17,92 DH/h (SMIG horaire 2026).\n"
        "- **Comparaison** : en voiture personnelle ou en taxi entier, 3 DH/km sans minimum.\n"
        "- Frais et nombre de déplacements (1 ou 2) : fiche de chaque démarche. Frais variables selon le dossier : pas de total. "
        "Attente au guichet et attente du taxi non comptées. Toutes ces valeurs sont des hypothèses, modifiables dans le simulateur.\n"
        "- **Moyennes** pondérées par la population 2024, sur les seules communes calculées.\n"
        "- **Commune prioritaire** : à plus de 1 h du guichet et parmi les 25 % de communes les plus pauvres (HCP 2024).")
    st.markdown('<div class="iq-warn"><b>Limites</b> : départ du centre de la commune, pas du douar · les démarches ne couvrent pas toutes '
                'les mêmes communes : comparer avec prudence · contours des communes et routes viennent d\'OpenStreetMap, faute de source '
                'équivalente sur data.gov.ma et au HCP · le nombre de demandes par démarche n\'est pas publié : les gains annuels restent des hypothèses.</div>',
                unsafe_allow_html=True)


# ---------- header ----------
m = api.mode()
h1, h2, h3, h4 = st.columns([4.2, 2.6, 1.5, 1.4] if m != "moteur" else [6.4, 0.1, 1.5, 1.4], vertical_alignment="center")  # the banner only needs room when shown
h1.markdown(f'<div class="iq-head">{ui.logo_img(46)}'
            '<span class="iq-tag">Coût d\'accès aux démarches administratives</span></div>', unsafe_allow_html=True)
if m == "exemple":
    h2.markdown('<div class="iq-banner">Moteur non configuré : temps et coûts d\'exemple</div>', unsafe_allow_html=True)
elif m == "sauvegarde":
    h2.markdown(f'<div class="iq-banner">Moteur injoignable : résultats sauvegardés le {html.escape(api.saved_on() or "?")}</div>',
                unsafe_allow_html=True)
if api.SITE_URL:
    h4.link_button("Ouvrir l'assistant", api.SITE_URL, width="stretch", help="Le site pour les habitants : guichet, trajet, coût et pièces")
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
    f1, f2, f3, f4, f5 = st.columns([1.15, 1.15, 1.7, 1.9, 0.75], vertical_alignment="bottom")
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
    f4.markdown(f'<span class="iq-scope"><b>{html.escape(where)}</b> · {ui.num(len(com))} communes · {ui.big(int(com.population.sum()))} hab.</span>',
                unsafe_allow_html=True)
    f5.button("Réinitialiser", on_click=reset_all, width="stretch", help="Revenir à la vue nationale et aux hypothèses par défaut")
    st.markdown(f'<div class="iq-keys">{"".join(f"<span>{ui.dot(k)}{ui.LABELS[k]}</span>" for k in ui.key_labels())}</div>',
                unsafe_allow_html=True)

# Keep the address in step with the filters (shareable link, back to the same screen after a reload).
want = {"region": state.region, "province": state.province, "demarche": state.demarche, "commune": state.commune}
want = {k: v for k, v in want.items() if v and v != ALL}
if dict(qp) != want:
    qp.clear()
    qp.update(want)

page.run()
