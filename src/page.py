"""Contenu de la page unique (gabarit des cas d'usage du géoportail) : fonctions pures, filtres → composants.

Gauche : 4 indicateurs et le top 10 des communes prioritaires ; centre : 2 graphiques ; droite : la carte.
Le reste de l'analyse (télécoms, répartitions, méthode, recommandations détaillées) est dans les notebooks et
dans la note « Détails ».
"""
from __future__ import annotations

import plotly.graph_objects as go
from dash import dash_table, html

from . import charts, config as C, indicators as I, theme as T
from .composants import card, graph, info, kpi, vide
from .contexte import contexte, geo, tables
from .formatage import entier, nombre, pct

OPERATEURS_FILTRE = list(C.OPERATEURS) + [C.OP_NR]
HAUTEUR_CARTE = 610
HAUTEUR_GRAPHE = 270
# Indice (rang moyen de sous-desserte, 0 → 1) : dégradé continu vert → jaune → rouge (niveaux du portail)
# entre 0,5 (médiane) et 1 (commune la moins bien desservie) ; en dessous de 0,5 : vert
RAMPE_INDICE = [(0.5, (0x28, 0xA7, 0x45)), (0.75, (0xFF, 0xC1, 0x07)), (1.0, (0xD1, 0x11, 0x35))]


def filtres(region: str | None = None, prefecture: str | None = None, operateur: str | None = None) -> I.Filtres:
    """Listes déroulantes de la page → filtres. Vide = tous ; établissements : dépôt et crédit, statuts par défaut."""
    if operateur in C.OPERATEURS:
        return I.Filtres(regions=(region,) if region else (), prefectures=(prefecture,) if prefecture else (),
                         operateurs=(operateur,), inclure_op_nr=False)
    if operateur == C.OP_NR:
        return I.Filtres(regions=(region,) if region else (), prefectures=(prefecture,) if prefecture else (),
                         operateurs=(), inclure_op_nr=True)
    return I.Filtres(regions=(region,) if region else (), prefectures=(prefecture,) if prefecture else ())


# ── Colonne gauche ──────────────────────────────────────────────────────────────────────

def indicateurs(f: I.Filtres):
    ctx = contexte(f)
    nat = I.synthese_nationale(ctx.agents_geo, ctx.finance_geo, ctx.pop_total)
    communes = ctx.territoire("commune")
    sans = communes[communes.statut_couverture == I.STATUT_MM_SEUL]
    bm = tables()["internet_bm"].dropna(subset=["valeur_pct"]).sort_values("annee")
    der = bm.iloc[-1]
    return [
        kpi("Agents mobile money", entier(nat["agents"]), f"{entier(nat['hab_par_agent'])} hab. par agent",
            "Géoportail PRISE", "2021/22"),
        kpi("Établissements financiers", entier(nat["etablissements"]),
            f"{entier(nat['hab_par_etab'])} hab. par établissement" if nat["etablissements"] else "Aucun dans la sélection",
            "Dépôt et crédit, géoportail 01/2025"),
        kpi("Communes sans établissement", f"{len(sans)}", f"{entier(sans.population.sum())} habitants",
            "RGPH-5 2022", ton="alert" if len(sans) else "", unite=f"sur {len(communes)}"),
        kpi("Usage d'Internet", nombre(der.valeur_pct), "de la population (national)", "Banque mondiale",
            str(int(der.annee)), unite="%"),
    ]


def top_communes(f: I.Filtres, n: int = 10):
    """Communes au rang moyen de sous-desserte le plus élevé (indice 0 → 1, rangs calculés sur tout le pays)."""
    t = contexte(f).territoire("commune").sort_values("score", ascending=False).head(n)
    return t.assign(
        Commune=t.territoire, Préfecture=t.prefecture,
        **{"Hab. / agent": t.hab_par_agent.map(entier),
           "Hab. / établ.": [entier(v) if e else "aucun" for v, e in zip(t.hab_par_etab, t.etablissements)],
           "Indice": t.score.map(lambda v: nombre(v, 2)), "_v": t.score})[
        ["Commune", "Hab. / agent", "Hab. / établ.", "Indice", "_v"]]  # le nom de commune contient sa préfecture


def couleur_indice(v: float) -> tuple[str, str]:
    """Couleur de fond (interpolée) et couleur de texte lisible pour une valeur d'indice."""
    v = min(max(float(v), RAMPE_INDICE[0][0]), RAMPE_INDICE[-1][0])
    for (v0, c0), (v1, c1) in zip(RAMPE_INDICE, RAMPE_INDICE[1:]):
        if v <= v1:
            t = (v - v0) / (v1 - v0)
            rgb = [round(a + (b - a) * t) for a, b in zip(c0, c1)]
            break
    lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255
    return "#{:02X}{:02X}{:02X}".format(*rgb), ("#1A202C" if lum > 0.5 else "#FFFFFF")


def tableau_top(f: I.Filtres):
    t = top_communes(f)
    titre = "Top 10 des communes prioritaires"
    aide = (I.FORMULES["score"] + ". Rangs calculés parmi les 116 communes du pays ; couleur : vert ≤ 0,5 (médiane), "
            "jaune 0,75, rouge 1 (commune la moins bien desservie).")
    if t.empty:
        return card(titre, vide("Aucune commune dans la sélection."), aide=aide, className="top-card")
    styles = [{"if": {"row_index": i, "column_id": "Indice"}, "backgroundColor": fond, "color": texte, "fontWeight": "700",
               "textAlign": "center"} for i, v in enumerate(t._v) for fond, texte in [couleur_indice(v)]]
    t = t.drop(columns="_v")
    return card(titre, dash_table.DataTable(
        id="top-table", data=t.to_dict("records"), columns=[{"name": c, "id": c} for c in t.columns],
        style_as_list_view=True, fixed_rows={"headers": True},
        style_table={"overflowY": "auto", "overflowX": "auto", "maxHeight": "100%", "height": "100%"},
        style_header={"backgroundColor": "#E7F1FB", "color": T.INK, "fontWeight": "700", "fontSize": "11.5px",
                      "fontFamily": T.FONT, "padding": "7px 8px", "border": "0", "whiteSpace": "normal", "height": "auto"},
        style_cell={"fontFamily": T.FONT, "fontSize": "12px", "color": T.INK_2, "padding": "6px 8px", "textAlign": "left",
                    "border": "0", "borderBottom": f"1px solid {T.LINE}", "whiteSpace": "normal", "height": "auto",
                    "minWidth": "48px"},
        style_cell_conditional=[{"if": {"column_id": "Commune"}, "fontWeight": "600", "color": T.INK},
                                {"if": {"column_id": "Indice"}, "width": "56px"}]
        + [{"if": {"column_id": c}, "textAlign": "right"} for c in ("Hab. / agent", "Hab. / établ.")],
        style_data_conditional=styles,
        css=[{"selector": ".dash-spreadsheet-menu", "rule": "display:none"}],
    ), aide=aide, className="top-card")


# ── Colonne centrale ────────────────────────────────────────────────────────────────────

def graphe_internet():
    bm = I.phases_internet(tables()["internet_bm"])
    d = bm[bm.annee >= 2000]
    fig = charts.courbe_internet(d, hauteur=HAUTEUR_GRAPHE)
    fig.update_layout(margin=dict(l=8, r=64, t=12, b=8), height=None, autosize=True)
    fig.update_xaxes(dtick=4, range=[1999.5, 2022.5])
    return card("Usage d'Internet (% de la population)", graph(fig, "usage-internet", "fill"),
                aide="Banque mondiale, World Development Indicators (donnée UIT), série nationale 2000–2022.",
                className="chart-card")


def graphe_distance(f: I.Filtres):
    ctx = contexte(f)
    b = I.bandes_distance(ctx.agents_geo)
    titre = "Distance des agents au premier établissement"
    aide = ("Distance à vol d'oiseau de chaque agent mobile money à l'établissement de dépôt/crédit le plus proche "
            "(PRISE 2021/22, géoportail 01/2025).")
    if b.empty:
        return card(titre, vide("Distance non calculable avec la sélection."), aide=aide, className="chart-card")
    fig = charts.barres_ordinales(b.bande, b.agents, [pct(p, 1) for p in b.part_pct], hauteur=HAUTEUR_GRAPHE,
                                  couleurs=T.RAMPE_CHAUDE[2:7],
                                  hover=[f"<b>{r.bande}</b><br>{entier(r.agents)} agents ({pct(r.part_pct)})"
                                         for r in b.itertuples()])
    fig.update_layout(height=None, autosize=True)
    return card(titre, graph(fig, "distance-etablissement", "fill"), aide=aide, className="chart-card")


# ── Colonne droite ──────────────────────────────────────────────────────────────────────

def figure_carte(f: I.Filtres, fond_plan: bool = False) -> go.Figure | None:
    ctx = contexte(f)
    prefs = ctx.territoire("prefecture")
    gj = geo("prefectures")
    if gj is None or prefs.empty:
        return None
    fig = charts.carte(hauteur=HAUTEUR_CARTE, fond_plan=fond_plan)
    fig.update_layout(height=None, autosize=True)
    avec = prefs[prefs.etablissements > 0]
    sans = prefs[prefs.etablissements == 0]
    if not avec.empty:
        charts.couche_choroplethe(
            fig, gj, avec.rename(columns={"territoire": "prefecture"}), "prefecture", "hab_par_etab",
            "Habitants par établissement", T.RAMPE_CHAUDE[:7],
            [f"<b>{r.territoire}</b> ({r.region})<br>{entier(r.hab_par_etab)} hab. par établissement"
             f"<br>{entier(r.etablissements)} établissements · {entier(r.agents)} agents MM<br>Population : {entier(r.population)}"
             for r in avec.itertuples()], opacite=0.7 if fond_plan else 0.95)
    if not sans.empty:
        fig.add_trace(go.Choroplethmap(
            geojson=gj, locations=sans.territoire, z=[1] * len(sans), featureidkey="properties.prefecture",
            colorscale=[[0, T.CRITIQUE], [1, T.CRITIQUE]], showscale=False,
            marker=dict(opacity=0.85, line=dict(color="#fff", width=1)),
            hovertext=[f"<b>{r.territoire}</b><br>Aucun établissement recensé<br>{entier(r.agents)} agents MM · "
                       f"{entier(r.population)} hab." for r in sans.itertuples()],
            hovertemplate="%{hovertext}<extra></extra>", name="Aucun établissement", showlegend=True))
    charts.contours_regions(fig, geo("regions"))
    fig.update_layout(legend=dict(orientation="v", yanchor="top", y=0.99, xanchor="left", x=0.01))
    if f.geo_actif and not ctx.agents_geo.empty:
        charts.recadrer(fig, ctx.agents_geo.lat, ctx.agents_geo.lon, HAUTEUR_CARTE)
    return fig


def carte(f: I.Filtres, fond_plan: bool = False):
    fig = figure_carte(f, fond_plan)
    return (vide("Contours préfectoraux absents ou aucun territoire dans la sélection.") if fig is None
            else graph(fig, "carte-habitants-etablissement", className="fill map-graph"))


def contenu(region=None, prefecture=None, operateur=None, fond_plan: bool = False) -> dict:
    """Tous les blocs dynamiques de la page pour une sélection (utilisé par le callback et les tests)."""
    f = filtres(region, prefecture, operateur)
    return {"kpis": indicateurs(f), "top": tableau_top(f), "distance": graphe_distance(f), "carte": carte(f, fond_plan)}


def titre_carte():
    return html.Div([html.H2("Habitants par établissement financier"),
                     info("Population RGPH-5 2022 ÷ établissements de dépôt et de crédit recensés, par préfecture. "
                          "En rouge : aucun établissement recensé. Contours COD-AB OCHA.")], className="card-title")
