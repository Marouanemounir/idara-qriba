"""Simulateur: what would change if a procedure went online, or came closer?"""
import html

import pandas as pd
import streamlit as st

from core import api, maps, ui
from core import reference as ref
from core.mock_engine import DEFAULT_PARAMS, trips_per_file

state = st.session_state
region, province, demarche = ui.filters()
dem = {d["id"]: d for d in api.demarches()}[demarche]
where = "tout le Maroc" if not (region or province) else "la sélection"

SCENARIOS = {"En ligne": "en_ligne", "Guichet mobile": "guichet_mobile", "Relais de proximité": "relais"}
SLIDERS = ["sim_taux", "sim_nbg", "sim_freq", "sim_relais", "sim_dossiers", "sim_dep", "sim_tkm", "sim_tmin", "sim_vh", "sim_att"]


def reset():
    for k in SLIDERS:
        state.pop(k, None)


left, right = st.columns([1, 2.4], gap="medium")
with left, st.container(border=True):
    st.markdown("**Scénario**")
    label = st.segmented_control("Scénario", list(SCENARIOS), default="En ligne", key="sim_scenario", label_visibility="collapsed") or "En ligne"
    scenario = SCENARIOS[label]
    if scenario == "relais":
        st.markdown('<div class="iq-warn">Simulation d\'un service qui n\'existe pas aujourd\'hui : des points relais '
                    'placés dans les communes où le trajet pèse le plus.</div>', unsafe_allow_html=True)
    p = {}
    if scenario == "en_ligne":
        p["taux_usage"] = st.slider("Usagers qui passent en ligne (%)", 0, 100, int(DEFAULT_PARAMS["taux_usage"] * 100), 5, key="sim_taux") / 100
    elif scenario == "guichet_mobile":
        p["nb_guichets"] = st.slider("Communes desservies par un guichet mobile", 5, 100, DEFAULT_PARAMS["nb_guichets"], 5, key="sim_nbg")
        p["frequence_jours"] = st.slider("Un passage tous les … jours", 7, 90, DEFAULT_PARAMS["frequence_jours"], 1, key="sim_freq",
                                         help="Moins de passages = plus d'attente avant de pouvoir déposer.")
    else:
        p["nb_relais"] = st.slider("Nombre de relais", 5, 200, DEFAULT_PARAMS["nb_relais"], 5, key="sim_relais")
    with st.container(border=True):
        p["dossiers_an"] = st.number_input("Dossiers par an", 1000, 2_000_000, DEFAULT_PARAMS["dossiers_an"], 5000, key="sim_dossiers")
        st.markdown('<div class="iq-note">Chiffre non publié : c\'est lui qui fixe les gains annuels. À demander à l\'ADD.</div>',
                    unsafe_allow_html=True)
    with st.expander("Hypothèses avancées"):
        p["nb_deplacements"] = st.slider("Déplacements par dossier", 1, 4, trips_per_file(demarche), key="sim_dep")
        p["tarif_km"] = st.slider("Tarif du transport (DH/km)", 0.1, 5.0, float(DEFAULT_PARAMS["tarif_km"]), 0.1, key="sim_tkm",
                                  help="0,5 DH/km : une place en grand taxi partagé ou en car. 3 DH/km : voiture personnelle ou taxi entier.")
        p["tarif_min"] = st.slider("Prix minimum d'un trajet (DH)", 0.0, 20.0, float(DEFAULT_PARAMS.get("tarif_min", 0)), 1.0, key="sim_tmin",
                                   help=f"Sous {ui.num(DEFAULT_PARAMS.get('a_pied_km', 0), 0)} km, le trajet se fait à pied : 0 DH.")
        p["valeur_heure"] = st.slider("Valeur d'une heure perdue (DH)", 5.0, 60.0, float(DEFAULT_PARAMS["valeur_heure"]), 0.5, key="sim_vh")
        p["attente_min"] = st.slider("Attente au guichet (min)", 0, 180, DEFAULT_PARAMS["attente_min"], 10, key="sim_att")
    st.button("Réinitialiser les hypothèses", on_click=reset, width="stretch")
    st.markdown(f'<div class="iq-note">Toutes ces valeurs sont des hypothèses{ui.dot("hypothese")}. '
                + ("Trajets : valeurs d'exemple, moteur non configuré.</div>" if api.is_example() else
                   f'Trajets : moteur de calcul{ui.dot("calcule")}, par la route jusqu\'au guichet compétent.</div>'), unsafe_allow_html=True)

payload = {"demarche_id": demarche, "scenario": scenario, "region": region, "province": province, "params": p}
res = api.simuler(payload)
lab = ui.engine_label((res.get("etiquettes") or {}).get("gain"))
av, ap, gain = res["avant"], res["apres"], res["gain"]
g_min = av["temps_min"] - ap["temps_min"]
money = av["cout_dh"] is not None and ap["cout_dh"] is not None
g_dh = av["cout_dh"] - ap["cout_dh"] if money else None
pct = 100 * g_min / av["temps_min"] if av["temps_min"] else 0
pct_dh = 100 * g_dh / av["cout_dh"] if money and av["cout_dh"] else 0
lab_av = ui.engine_label((res.get("etiquettes") or {}).get("avant"))

with right:
    question = {"en_ligne": "Que gagne-t-on si cette démarche passe en ligne ?",
                "guichet_mobile": "Que gagne-t-on avec un guichet mobile ?",
                "relais": "Que gagneraient des relais de proximité ?"}[scenario]
    whom = "par dossier" if scenario == "en_ligne" else "par dossier, dans les communes desservies"
    ui.title(question, f"{dem['nom']} · {where}")
    st.markdown(f'<div class="iq-section">Par dossier<small>avant → après la mesure · trajets{ui.dot(lab_av)} et scénario{ui.dot("hypothese")}</small></div>',
                unsafe_allow_html=True)
    h1, h2, h3 = st.columns([1.25, 1, 1])
    with h1:
        if money:
            ui.kpi(f"Économie {whom}", f"− {ui.num(g_dh)} DH",
                   f"soit <b>− {ui.num(pct_dh)} %</b> du coût · <b>− {ui.dur(g_min)}</b> de temps (− {ui.num(pct)} %)", lab, style="main")
        else:
            ui.kpi(f"Temps gagné {whom}", f"− {ui.dur(g_min)}",
                   f"soit <b>− {ui.num(pct)} %</b> · frais variables selon le dossier : pas de coût total", lab, style="main")
    with h2:
        ui.kpi("Temps par dossier", f'<span class="iq-ab"><span class="o">{ui.dur(av["temps_min"])}</span><span class="n">{ui.dur(ap["temps_min"])}</span></span>',
               "avant → après · trajets aller-retour" + (" et attente" if p.get("attente_min", DEFAULT_PARAMS["attente_min"]) else ""), lab)
    with h3:
        if scenario == "guichet_mobile":
            freq = p["frequence_jours"]
            ui.kpi("Délai avant de pouvoir déposer", f"jusqu'à {freq} j", f"{ui.num(res['delai_attente_jours'])} jours en moyenne : "
                   "le gain de trajet se paie en délai", "hypothese", style="accent")
        else:
            if money:
                ui.kpi("Coût estimé par dossier", f'<span class="iq-ab"><span class="o">{ui.num(av["cout_dh"])} DH</span><span class="n">{ui.num(ap["cout_dh"])} DH</span></span>',
                       "avant → après · frais, transport et temps perdu", lab)
            else:
                ui.kpi("Coût estimé par dossier", "—", "frais variables selon le dossier : pas de total", "indisponible")
    st.markdown(f'<div class="iq-section">Par an<small>hypothèse de {ui.num(res.get("dossiers_an", p["dossiers_an"]))} dossiers par an{ui.dot("hypothese")} : '
                'le volume réel n\'est pas publié</small></div>', unsafe_allow_html=True)
    y1, y2, y3 = st.columns(3)
    with y1:
        ui.kpi("Heures gagnées par an", ui.big(gain["heures"]), "si le volume supposé est atteint", "hypothese")
    with y2:
        ui.kpi("Dirhams économisés par an", f"{ui.big(gain['dh'])} DH" if gain["dh"] is not None else "—",
               "transport et temps perdu évités" if gain["dh"] is not None else "frais variables : pas de total", "hypothese")
    with y3:
        ui.kpi("Habitants concernés", ui.big(gain["population_concernee"]),
               "communes calculées de la sélection" if scenario == "en_ligne" else "dans les communes desservies", "officiel")
    st.write("")

    before = {d["code"]: d["valeur"] for d in res["carte_avant"]}
    after = {d["code"]: d["valeur"] for d in res["carte_apres"]}
    com = ref.communes().set_index("code")
    gains = pd.DataFrame({"code": list(before)})
    gains["gain"] = gains.code.map(lambda c: before[c] - after.get(c, before[c]))
    gains["nom"] = gains.code.map(com.nom_fr)
    gains["province"] = gains.code.map(com.province)
    served = set(res.get("communes_desservies") or gains.code[gains.gain > 0.5])

    m1, m2 = st.columns([1.7, 1], gap="medium")
    with m1, st.container(border=True):
        st.markdown(f"**Gain de temps par dossier, par commune**{ui.dot(lab)}", unsafe_allow_html=True)

        # Classes from the gains on screen (quartiles of the communes that gain something), so the map always shows contrast.
        pos = gains.gain[gains.gain > 0.5]
        cuts = sorted(set(round(v) for v in pos.quantile([0.25, 0.5, 0.75]))) if len(pos) >= 4 else [15, 30, 60]

        def colour(v):
            if v <= 0.5:
                return "#EEF0EC"
            return ui.GAIN[min(sum(v >= c for c in cuts), 3)]

        fill = {c: colour(v) for c, v in zip(gains.code, gains.gain)}
        tips = {r.code: f"<b>{html.escape(str(r.nom))}</b><br>{html.escape(str(r.province))}<br>Gain : {ui.dur(r.gain)} par dossier"
                for r in gains.itertuples()}
        ring = served if scenario != "en_ligne" else set()
        deck = maps.commune_map(fill, tips, ring, None, height=380, width=620, line_width=0.2 if len(fill) > 400 else 0.5,
                                ring_width=1.2)
        if deck is not None:
            st.pydeck_chart(deck, height=380, key="map_sim")
        names = [f"moins de {ui.dur(cuts[0])}"] + [f"{ui.dur(a)} à {ui.dur(b)}" for a, b in zip(cuts, cuts[1:])] + [f"plus de {ui.dur(cuts[-1])}"]
        ui.legend(ui.GAIN[:len(names)], names,
                  '<span><i class="ring"></i>commune desservie</span>' if ring else "")
    with m2, st.container(border=True):
        st.markdown("**Les communes qui gagnent le plus**")
        top = gains.sort_values("gain", ascending=False).head(10)
        st.dataframe(pd.DataFrame({"Commune": top.nom + " (" + top.province + ")", "Gain": top.gain.map(lambda v: f"− {ui.dur(v)}")}),
                     hide_index=True, width="stretch", height=36 + 35 * len(top),
                     column_config={"Commune": st.column_config.TextColumn(width=200), "Gain": st.column_config.TextColumn(width=80)})
        if scenario == "guichet_mobile":
            q3 = ref.communes().pauvrete_taux_2024.quantile(0.75)
            st.markdown(f'<div class="iq-note">Communes choisies parmi les prioritaires : à plus de 1 h du guichet et parmi les 25 % '
                        f'les plus pauvres (pauvreté ≥ {ui.num(q3, 1)} %{ui.dot("officiel")}).</div>', unsafe_allow_html=True)
