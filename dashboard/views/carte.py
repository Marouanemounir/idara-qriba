"""Carte: where does distance to the offices weigh the most?"""
import html

import pandas as pd
import streamlit as st

from core import api, maps, mock_engine, ui
from core import reference as ref

state = st.session_state
region, province, demarche = ui.filters()
dem = {d["id"]: d for d in api.demarches()}[demarche]
where = "tout le Maroc" if not (region or province) else "la sélection, comparée au Maroc"
ui.title("Où l'éloignement des guichets pèse-t-il le plus ?", f"Démarche : {dem['nom']} · {where}")

# ---------- data ----------
cur = api.carte(region, province, demarche, "temps")
nat = api.carte(None, None, demarche, "temps") if (region or province) else cur
df = pd.DataFrame(cur["communes"])
pov = ref.communes().set_index("code")
df["pauvrete"] = df.code.map(pov.pauvrete_taux_2024)
q3 = ref.communes().pauvrete_taux_2024.quantile(0.75)
df["prioritaire"] = (df.valeur > 60) & (df.pauvrete >= q3)
lab = ui.engine_label(next((c["etiquette"] for c in cur["communes"] if c["etiquette"] != "indisponible"), None))
ok = df.dropna(subset=["valeur"])


def summary(c, frame):
    k = c["kpis"]
    pop = k.get("population_totale") or int(frame.dropna(subset=["valeur"]).population.sum())
    return {"p60": 100 * k["habitants_plus_60min"] / pop if pop else None, "n60": k["habitants_plus_60min"],
            "med": k.get("temps_median_min"), "cost": k["cout_moyen"]}


a = summary(cur, df)
b = summary(nat, pd.DataFrame(nat["communes"])) if nat is not cur and len(ok) else None
if ok.empty:
    a = {"p60": None, "n60": None, "med": None, "cost": None}
    why = df.motif.dropna().iloc[0] if "motif" in df and df.motif.notna().any() else "guichet compétent non localisé"
    st.markdown(f'<div class="iq-miss"><b>Aucune commune calculée dans ce périmètre pour cette démarche</b> : {html.escape(str(why))}. '
                'Aucun chiffre n\'est estimé à sa place : choisissez une autre démarche ou revenez à la vue nationale.</div>', unsafe_allow_html=True)
d = (lambda x, y, kind: ui.delta(x, y, kind)) if b else (lambda *_: "")
frais = mock_engine.frais(demarche)

k1, k2, k3, k4 = st.columns(4)
with k1:
    ui.kpi("Habitants à plus de 1 h", f"{ui.num(a['p60'])} %" if a["p60"] is not None else "—",
           f"{ui.big(a['n60'])} habitants loin du guichet" if a["n60"] is not None else "aucune commune calculée", lab,
           d(a["p60"], b and b["p60"], "pts"))
with k2:
    ui.kpi("Temps de trajet médian", ui.dur(a["med"]), "aller simple, pour l'habitant médian", lab, d(a["med"], b and b["med"], "min"))
with k3:
    ui.kpi("Coût estimé d'un dossier", f"{ui.num(a['cost'])} DH" if a["cost"] is not None else "—",
           ("frais variables selon le dossier : pas de total" if frais is None else
            f"démarche gratuite{ui.dot('officiel', 'frais officiels')} : tout vient du trajet" if not frais else
            f"dont seulement <b>{ui.num(frais)} DH</b> de frais officiels{ui.dot('officiel', 'frais officiels')}"), lab,
           d(a["cost"], b and b["cost"], "dh"), style="accent",
           tip=f"Estimation : frais officiels + {mock_engine.trips_per_file(demarche)} déplacement(s) × (place en grand taxi ou car + temps perdu). "
               "Attente au guichet et attente du taxi non comptées.")
with k4:
    ui.kpi("Communes prioritaires", f"{int(df.prioritaire.sum())} <small>/ {ui.num(len(ok))}</small>",
           f"à plus de 1 h <b>et</b> parmi les 25 % les plus pauvres (pauvreté ≥ {ui.num(q3, 1)} %)", lab,
           tip=f"{ui.LABELS[lab]} : temps de trajet × pauvreté officielle")

cov = 100 * ok.population.sum() / df.population.sum() if len(df) else 0
src = "moteur de calcul (trajet routier jusqu'au guichet compétent)" if not api.is_example() else "valeurs d'exemple"
missing = len(df) - len(ok)
unsure = int(ok.a_confirmer.notna().sum()) if "a_confirmer" in ok else 0
st.markdown(f'<div class="iq-note">Couverture du calcul : <b>{ui.num(len(ok))} communes sur {ui.num(len(df))}</b> '
            f'({ui.num(cov, 1 if 99 < cov < 100 else 0)} % de la population) · {src} · seuil de 1 h sur l\'aller simple'
            + (f' · <span style="color:#6B7570">{ui.num(missing)} commune{"s" if missing > 1 else ""} en gris : trajet non calculé, '
               f'exclue{"s" if missing > 1 else ""} des chiffres</span>' if missing else "")
            + (f' · {ui.num(unsure)} communes avec un guichet à confirmer (données ouvertes de 2022, non vérifiées hors Drâa-Tafilalet et Fès-Meknès)' if unsure else "")
            + '</div>', unsafe_allow_html=True)
st.write("")
left, right = st.columns([2.05, 1.15], gap="medium")

# ---------- map ----------
with left, st.container(border=True):
    metric = st.segmented_control("Couleur de la carte", ["Temps de trajet", "Coût par dossier", "Habitants à plus de 1 h", "Pauvreté"],
                                  default="Temps de trajet", key="carte_metric", label_visibility="collapsed") or "Temps de trajet"
    c2, c3, _ = st.columns([1.6, 1, 2.4])
    show_prio = c2.checkbox("Communes prioritaires", value=True)
    has_offices = bool(mock_engine.BY_ID.get(demarche, {}).get("types"))
    show_offices = c3.checkbox("Guichets", value=False, disabled=not has_offices,
                               help=None if has_offices else "Points des guichets non disponibles pour ce type de guichet")

    geo = df.dropna(subset=["valeur"])
    if metric == "Coût par dossier":
        col = df.set_index("code").cout_dh if "cout_dh" in df else pd.DataFrame(api.carte(region, province, demarche, "cout")["communes"]).set_index("code").valeur
        bins, colors, names, fill_label = [100, 200, 400], ui.COST, ui.COST_LEGEND, lab
    elif metric == "Habitants à plus de 1 h":
        col = df.set_index("code").valeur.gt(60).map({True: 3, False: 0}).where(df.set_index("code").valeur.notna())
        bins, colors, names, fill_label = [1, 2, 3], [ui.COST[0], ui.COST[0], ui.COST[0], ui.COST[3]], None, lab
    elif metric == "Pauvreté":
        col = df.set_index("code").pauvrete
        bins, colors, names, fill_label = [5, 10, 20], ui.COST, ["moins de 5 %", "5 à 10 %", "10 à 20 %", "plus de 20 %"], "officiel"
    else:
        col = df.set_index("code").valeur
        bins, colors, names, fill_label = [30, 60, 120], ui.COST, ui.TIME_LEGEND, lab

    def colour(v):
        if pd.isna(v):
            return ui.NO_DATA
        return colors[sum(v >= x for x in bins)]

    fill = {c: colour(v) for c, v in col.items()}
    tips = {}
    for r in df.itertuples():
        cost = getattr(r, "cout_dh", None)
        office = getattr(r, "guichet", None)
        if pd.notna(r.valeur):
            access = (f"Trajet aller : <b>{ui.dur(r.valeur)}</b>" + (f" · coût estimé : <b>{ui.num(cost)} DH</b>" if cost is not None and pd.notna(cost) else
                                                                    " · frais variables : pas de total" if frais is None else "")
                      + (f"<br>Guichet : {html.escape(str(office))}" if isinstance(office, str) and office else "")
                      + ("<br><span style='color:#8E2F12'>Guichet à confirmer</span>" if isinstance(getattr(r, "a_confirmer", None), str) else ""))
        else:
            access = f"<span style='color:#66746F'>Trajet non calculé : {html.escape(str(getattr(r, 'motif', None) or 'guichet non localisé'))}</span>"
        tips[r.code] = (f"<b>{html.escape(r.nom)}</b> <span style='color:#66746F'>{html.escape(r.province)}</span><br>{access}"
                        + f"<br>Population 2024 : {ui.num(r.population)}"
                        + (f" · pauvreté : {ui.num(r.pauvrete, 1)} %" if pd.notna(r.pauvrete) else "")
                        + ("<br><b style='color:#8E2F12'>Commune prioritaire</b>" if r.prioritaire else ""))
    markers = None
    if show_offices and demarche in mock_engine.BY_ID:
        g = ref.guichets()
        g = g[g.type_guichet.isin(mock_engine.BY_ID[demarche]["types"])]
        if region:
            g = g[g.province_code.isin(set(ref.communes().query("region_code == @region").province_code))]
        if province:
            g = g[g.province_code == province]
        markers = g[["lat", "lon"]].to_dict("records")
    deck = maps.commune_map(fill, tips, set(df.code[df.prioritaire]) if show_prio else set(), state.get("commune"),
                            height=480, line_width=0.25 if len(df) > 400 else 0.6,
                            ring_width=0.9 if len(df) > 400 else 1.8, markers=markers)
    if deck is None:
        st.info("Aucune commune de la sélection n'a de contour.")
    else:
        # A new key per selection clears the chart's own highlight (it would fade every other commune).
        ev = st.pydeck_chart(deck, on_select="rerun", selection_mode="single-object", key=f"map_carte_{state.get('commune')}", height=480)
        picked = maps.selected_code(ev)
        if picked and picked != state.get("commune"):
            state.commune = picked
            st.rerun()
    extra = '<span><i class="ring"></i>commune prioritaire</span>' if show_prio else ""
    if metric != "Pauvreté" and df.valeur.isna().any():
        extra += f'<span><i style="background:{ui.NO_DATA}"></i>trajet non calculé</span>'
    if markers is not None:
        extra += f'<span><i style="background:#fff;border:2.5px solid #054A2C;border-radius:50%;width:12px"></i>guichet ({dem["type_guichet"]}, Géoportail 2022)</span>'
    if names:
        ui.legend(colors, names, extra + f'<span>{ui.dot(fill_label)}</span>')
    else:
        ui.legend([ui.COST[3], ui.COST[0]], ["à plus de 1 h", "à moins de 1 h"], extra)
    missing = int(df.lat.isna().sum())
    if missing:
        st.markdown(f'<div class="iq-note">{missing} commune(s) de la sélection sans coordonnées : absentes de la carte, présentes dans les listes.</div>',
                    unsafe_allow_html=True)

# ---------- side panel ----------
with right, st.container(border=True):
    sel = state.get("commune")
    row = df[df.code == sel]
    if sel and len(row):
        r = row.iloc[0]
        st.markdown(f"### {html.escape(r.nom)}")
        st.markdown(f'<div class="iq-note">Province {html.escape(r.province)} · {html.escape(r.region)} · code HCP {r.code}</div>',
                    unsafe_allow_html=True)
        c = pov.loc[sel]
        known = pd.notna(r.valeur)
        office = r.get("guichet") if known else None
        facts = [("Guichet compétent", html.escape(str(office)) if isinstance(office, str) and office else "non localisé", lab if known else "indisponible"),
                 ("Trajet aller", ui.dur(r.valeur) if known else "—", lab if known else "indisponible"),
                 ("Coût estimé d'un dossier", f"{ui.num(r.cout_dh)} DH" if known and pd.notna(r.get("cout_dh")) else
                  "frais variables" if known and frais is None else "—", lab if known and frais is not None else "indisponible"),
                 ("En voiture ou taxi entier", f"{ui.num(r.cout_voiture_dh)} DH" if known and pd.notna(r.get("cout_voiture_dh")) else "—",
                  "hypothese" if known and frais is not None else "indisponible"),
                 ("Population 2024", ui.num(r.population), "officiel"),
                 ("Pauvreté 2024", f"{ui.num(c.pauvrete_taux_2024, 1)} %" if pd.notna(c.pauvrete_taux_2024) else "—", "officiel"),
                 ("Douars dispersés", f"{ui.num(100 * c.part_douars_disperses)} %" if pd.notna(c.part_douars_disperses) else "—", "calcule")]
        st.markdown('<dl class="iq-facts">' + "".join(f"<dt>{k}</dt><dd style='text-align:right;max-width:230px'>{v}{ui.dot(e)}</dd>" for k, v, e in facts) + "</dl>",
                    unsafe_allow_html=True)
        if not known:
            st.markdown(f'<div class="iq-miss"><b>Trajet non calculé</b> : {html.escape(str(r.get("motif") or "guichet compétent non localisé"))}. '
                        'La commune est exclue des chiffres-clés et des classements.</div>', unsafe_allow_html=True)
        elif isinstance(r.get("a_confirmer"), str):
            st.markdown(f'<div class="iq-warn"><b>Guichet {html.escape(r.a_confirmer)}</b></div>', unsafe_allow_html=True)
        if known and r.prioritaire:
            st.markdown('<div class="iq-callout">Commune <b>prioritaire</b> : à plus de 1 h du guichet et parmi les 25 % les plus pauvres.</div>',
                        unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        if b1.button("Ouvrir la fiche", type="primary", width="stretch"):
            st.switch_page("views/fiche.py")
        if b2.button("Simuler", width="stretch", help="Simuler un guichet mobile pour la région de cette commune"):
            region_code = str(pov.loc[sel].region_code)
            state.region, state.province = region_code, "__all__"
            state["sim_scenario"] = "Guichet mobile"
            st.switch_page("views/simulateur.py")
        if st.button("Désélectionner", width="stretch"):
            state.commune = None
            st.rerun()
        st.divider()
        n_top = 5
    else:
        n_top = 10
    st.markdown(f"**Les {n_top} communes les plus éloignées**")
    st.markdown('<div class="iq-note">Sélectionnez une ligne pour afficher la commune.</div>', unsafe_allow_html=True)
    top = df.dropna(subset=["valeur"]).sort_values("valeur", ascending=False).head(n_top)
    if top.empty:
        st.markdown('<div class="iq-miss">Aucun trajet calculé dans ce périmètre.</div>', unsafe_allow_html=True)
        st.stop()
    table = pd.DataFrame({"Commune": top.nom + " (" + top.province + ")", "Trajet": top.valeur.map(ui.dur),
                          "Pauvreté": top.pauvrete.map(lambda v: f"{ui.num(v, 1)} %" if pd.notna(v) else "—")})
    ev = st.dataframe(table, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                      key=f"top_far_{n_top}", height=36 + 35 * len(table),
                      column_config={"Commune": st.column_config.TextColumn(width=175), "Trajet": st.column_config.TextColumn(width=64),
                                     "Pauvreté": st.column_config.TextColumn(width=72)})
    if ev.selection.rows:
        code = top.code.iloc[ev.selection.rows[0]]
        if code != sel:
            state.commune = code
            st.rerun()
    st.markdown(f'<div class="iq-note">Trajet{ui.dot(lab)} · Pauvreté{ui.dot("officiel")}</div>', unsafe_allow_html=True)
