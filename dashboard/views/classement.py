"""Classement: which procedures should go online first?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import api, mock_engine, ui
from core import reference as ref

state = st.session_state
region, province, demarche = ui.filters()
where = "tout le Maroc" if not (region or province) else "la sélection"
ui.title("Quelles démarches mettre en ligne en premier ?",
         f"{where[0].upper() + where[1:]} · moyennes pondérées par la population, sur les seules communes calculées · triées par priorité")

rows = api.classement(region, province)
lab = ui.engine_label((rows[0].get("etiquettes") or {}).get("cout_moyen") if rows else None)
df = pd.DataFrame(rows).sort_values("rang").reset_index(drop=True)
df["frais"] = pd.to_numeric(df.demarche_id.map(mock_engine.frais), errors="coerce")
df["cout_moyen"] = pd.to_numeric(df.cout_moyen, errors="coerce")
df["score"] = pd.to_numeric(df.score, errors="coerce")
df["cache"] = (df.cout_moyen - df.frais).clip(lower=0)
EN_LIGNE = {"non": "Non", "partiel": "Partiel", "oui": "Oui"}
df["alerte"] = (df.en_ligne == "non") & (df.score >= 50)
if "communes_calculees" in df and len(df) > 1 and df.communes_calculees.min() < 0.8 * df.communes_calculees.max():
    st.markdown(f'<div class="iq-warn"><b>Comparer avec prudence</b> : les démarches ne sont pas calculées sur les mêmes communes '
                f'(de {ui.num(df.communes_calculees.min())} à {ui.num(df.communes_calculees.max())}). Une démarche calculée surtout en ville '
                f'paraît moins coûteuse d\'accès qu\'elle ne l\'est pour les communes rurales. Voir la colonne « Communes calculées ».</div>',
                unsafe_allow_html=True)
    st.write("")

# ---------- chart: official fee vs hidden cost ----------
with st.container(border=True):
    st.markdown(f"**Coût estimé d'un dossier : frais officiels et coût caché**{ui.dot(lab)}", unsafe_allow_html=True)
    names = df.nom[::-1]
    fig = go.Figure()
    fig.add_bar(y=names, x=df.frais[::-1], orientation="h", name="Frais officiels", marker_color=ui.MAIN,
                hovertemplate="%{y}<br>Frais officiels : %{x:.0f} DH<extra></extra>")
    fig.add_bar(y=names, x=df.cache[::-1], orientation="h", name="Coût caché : transport et temps perdu", marker_color=ui.COST[2],
                text=[f"{ui.num(v)} DH" if v == v else "frais variables" for v in df.cout_moyen[::-1]], textposition="outside", cliponaxis=False,
                hovertemplate="%{y}<br>Coût caché : %{x:.0f} DH<extra></extra>")
    fig.update_layout(barmode="stack", height=60 + 44 * len(df), margin=dict(l=0, r=60, t=10, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Alexandria, sans-serif", size=13, color=ui.INK),
                      legend=dict(orientation="h", y=1.12, x=0), xaxis=dict(title="DH par dossier", gridcolor="#E4E8E2", zeroline=False),
                      yaxis=dict(automargin=True), bargap=0.35)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# ---------- sortable, searchable table ----------
st.write("")
query = st.text_input("Rechercher", placeholder="Rechercher une démarche ou un guichet…", key="rank_q", label_visibility="collapsed")
if query.strip():
    q = query.strip().lower()
    df = df[df.nom.str.lower().str.contains(q, regex=False) | df.type_guichet.str.lower().str.contains(q, regex=False)].reset_index(drop=True)
if df.empty:
    st.info("Aucune démarche ne correspond à la recherche.")
    st.stop()
table = pd.DataFrame({
    "Rang": df.rang, "Démarche": df.nom, "Guichet": df.type_guichet,
    "Coût estimé (DH)": df.cout_moyen.round(), "dont frais (DH)": df.frais.round(),
    "Trajet moyen": df.temps_moyen_min.map(ui.dur), "En ligne": df.en_ligne.map(EN_LIGNE),
    "Habitants à plus de 1 h": df.population_concernee, "Priorité": df.score,
})
if "communes_calculees" in df:
    table.insert(3, "Communes calculées", df.communes_calculees.astype(int))
alert_rows = set(df.alerte.to_numpy().nonzero()[0])
styled = table.style.apply(lambda r: ["background-color:#FBE3D9" if r.name in alert_rows else "" for _ in r], axis=1) \
    .format({"Communes calculées": "{:,.0f}", "Coût estimé (DH)": "{:,.0f}", "dont frais (DH)": "{:,.0f}", "Habitants à plus de 1 h": "{:,.0f}",
             "Priorité": "{:,.0f}"}, thousands="\u202f", na_rep="—")

with st.container(border=True):
    t1, t2 = st.columns([4, 1], vertical_alignment="center")
    t1.markdown("**Sélectionnez une démarche pour la simuler.** Cliquez sur un en-tête de colonne pour trier.")
    t2.download_button("Exporter CSV", table.to_csv(index=False, sep=";").encode("utf-8-sig"), "classement_demarches.csv",
                       "text/csv", width="stretch")
    ev = st.dataframe(styled, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                      key="ranking", height=40 + 36 * len(table),
                      column_config={"Rang": st.column_config.NumberColumn(width="small"),
                                     "Priorité": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
                                     "Démarche": st.column_config.TextColumn(width=210),
                                     "Guichet": st.column_config.TextColumn(width=170)})
    picked = df.demarche_id.iloc[ev.selection.rows[0]] if ev.selection.rows else demarche
    if picked not in set(df.demarche_id):
        picked = df.demarche_id.iloc[0]
    name = df.set_index("demarche_id").nom[picked]
    if st.button(f"Simuler : {name}", type="primary"):
        state.demarche = picked
        st.switch_page("views/simulateur.py")
    st.markdown('<div class="iq-legend"><span><i style="background:#FBE3D9;border:1px solid #E9B9A6"></i>'
                '<b>coûteuse et pas en ligne</b> : priorité d\'au moins 50 et aucune démarche en ligne</span></div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="iq-note">Priorité = coût estimé × habitants à plus de 1 h, réduite si la démarche est déjà partiellement en ligne. '
        f'Frais variables selon le dossier : pas de total ni de priorité (« — »). '
        f'Coûts, trajets, statut en ligne et priorité{ui.dot(lab)} · frais{ui.dot("officiel")} : {"fiches du moteur de calcul (Idarati, portails officiels)" if not api.is_example() else "liste officielle 2016, à vérifier sur Idarati 2025"}. '
        f'Habitants à plus de 1 h du guichet de la démarche : le nombre réel de demandes n\'est pas publié.</div>',
        unsafe_allow_html=True)
