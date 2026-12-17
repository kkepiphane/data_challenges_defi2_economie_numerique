"""Mise en page : page unique au gabarit des cas d'usage du géoportail (ex. « Implantation de forages »).

Carte titre (titre, ministère, « Détails », plein écran) · trois filtres · grille 3 colonnes :
indicateurs et top 10 | deux graphiques | carte.
"""
from __future__ import annotations

from dash import dcc, get_asset_url, html

from . import config as C
from . import theme as T
from .composants import card
from .contexte import tables
from .documentation import details_modal
from .page import OPERATEURS_FILTRE, graphe_internet, titre_carte

TITRE = "Inclusion numérique et financière"
SOUS_TITRE = "Ministère de l'Efficacité du Service Public et de la Transformation Numérique (MESPTN)"


def geo_options():
    """Hiérarchie région → préfecture (libellés de la base PRISE)."""
    pc = tables()["pop_commune"]
    return pc[["region", "prefecture"]].drop_duplicates().reset_index(drop=True)


def filtres():
    g = geo_options()
    commun = dict(clearable=True, searchable=False)
    return html.Section([
        html.Div([html.Label("Région", htmlFor="f-region"),
                  dcc.Dropdown(id="f-region", options=C.REGIONS, value=None, placeholder="Toutes", **commun)],
                 className="filter"),
        html.Div([html.Label("Préfecture", htmlFor="f-prefecture"),
                  dcc.Dropdown(id="f-prefecture", options=sorted(g.prefecture.unique()), value=None, placeholder="Toutes",
                               clearable=True, searchable=True)], className="filter"),
        html.Div([html.Label("Opérateur mobile money", htmlFor="f-operateur"),
                  dcc.Dropdown(id="f-operateur", options=OPERATEURS_FILTRE, value=None, placeholder="Tous", **commun)],
                 className="filter",
                 title="Un agent est retenu s'il sert l'opérateur choisi (les agents servant les deux opérateurs comptent "
                       "pour chacun)."),
    ], className="filterbar")


def charger(id_, className=""):
    return dcc.Loading(html.Div(id=id_, className=className), type="dot", color=T.PORTAIL, delay_show=300,
                       overlay_style={"visibility": "visible", "opacity": 0.45}, parent_className=f"load {className}")


def build_layout():
    return html.Div([
        html.Main([
            html.Header([
                html.Img(src=get_asset_url("armoiries.png"), alt="Armoiries de la République togolaise", className="hero-logo"),
                html.Div([html.H1(TITRE), html.P(SOUS_TITRE, className="hero-sub")], className="hero-text"),
                html.Div([
                    html.Button([html.I(className="fa-solid fa-circle-info"), "Détails"], id="details-open",
                                className="btn btn-details", n_clicks=0, title="Contexte, indicateurs, sources, méthode et notebooks"),
                    html.Button(html.I(className="fa-solid fa-expand"), id="btn-plein-ecran", className="btn btn-square",
                                n_clicks=0, title="Plein écran", **{"aria-label": "Plein écran"}),
                ], className="hero-actions"),
            ], className="hero"),
            filtres(),
            html.Div([
                html.Div([charger("kpis", "kpis"), charger("top", "top-wrap")], className="col col-gauche"),
                html.Div([graphe_internet(), charger("distance", "chart-wrap")], className="col col-centre"),
                html.Div([card(None, html.Div([
                    titre_carte(),
                    dcc.Checklist(id="fond-plan", options=[{"label": "Fond de plan", "value": "fond"}], value=[],
                                  className="checks", inline=True),
                ], className="card-head map-head"), charger("carte", "map-wrap"), className="map-card")],
                    className="col col-droite"),
            ], className="page-grid"),
            html.Footer("Sources : géoportail national du Togo (PRISE 2021/22, établissements 01/2025), RGPH-5 2022 "
                        "(INSEED), Banque mondiale (WDI/UIT), contours COD-AB OCHA. Analyses complètes : notebooks/ "
                        "et bouton « Détails ».", className="footer"),
        ], className="main"),
        dcc.Location(id="url", refresh=False),
        details_modal(),
    ], className="shell")
