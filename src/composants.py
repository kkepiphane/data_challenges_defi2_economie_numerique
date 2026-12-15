"""Briques d'interface Dash (gabarit des cas d'usage du géoportail) réutilisées par tous les onglets."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from dash import dash_table, dcc, html
from dash.dash_table.Format import Format, Group, Scheme, Sign

from . import config as C
from . import theme as T

GRAPH_CONFIG = {
    "displaylogo": False,
    "locale": "fr",
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines", "zoomIn2d", "zoomOut2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "inclusion-numerique-togo"},
    "responsive": True,
}
DROPDOWN_LABELS = {"select_all": "Tout sélectionner", "deselect_all": "Tout désélectionner",
                   "selected_count": "{num_selected} sélectionné(s)", "search": "Rechercher",
                   "clear_search": "Effacer", "clear_selection": "Effacer la sélection",
                   "no_options_found": "Aucun résultat"}

TABLE_STYLE = dict(
    style_as_list_view=True,
    style_table={"overflowX": "auto"},
    style_header={"backgroundColor": "#FFFFFF", "color": T.INK, "fontWeight": "700", "fontSize": "12px",
                  "borderBottom": "2px solid #DEE2E6", "fontFamily": T.FONT, "padding": "8px 10px",
                  "whiteSpace": "normal", "height": "auto"},
    style_cell={"fontFamily": T.FONT, "fontSize": "12.5px", "color": T.INK_2, "padding": "7px 10px",
                "borderBottom": f"1px solid {T.LINE}", "textAlign": "left", "whiteSpace": "normal", "height": "auto",
                "maxWidth": "380px", "minWidth": "70px"},
    style_data_conditional=[{"if": {"state": "active"}, "backgroundColor": T.SOFT, "border": f"1px solid {T.LINE}"},
                            {"if": {"row_index": "odd"}, "backgroundColor": "#F8F9FA"}],
    css=[{"selector": ".dash-spreadsheet-menu", "rule": "display:none"},
         {"selector": ".previous-next-container", "rule": f"font-family:{T.FONT};font-size:12px"}],
)

# Icône Font Awesome et pastel du portail pour chaque indicateur, selon son sens :
# bleu = usage et abonnements, sarcelle = couverture, vert = progression, jaune = montants et attention,
# rose = déficit ou alerte, gris = calcul neutre, pêche = horaires de service.
KPI_STYLE = {
    "Usage d'Internet": ("fa-globe", "blue"),
    "Abonnements Internet": ("fa-wifi", "blue"),
    "Télédensité mobile": ("fa-mobile-screen", "teal"),
    "Concentration du marché": ("fa-chart-pie", "grey"),
    "Agents mobile money": ("fa-money-bill-transfer", "blue"),
    "Établissements financiers": ("fa-building-columns", "teal"),
    "Agents par établissement": ("fa-scale-balanced", "grey"),
    "Communes sans établissement": ("fa-triangle-exclamation", "pink"),
    "Dernière valeur": ("fa-globe", "blue"),
    "Croissance annuelle": ("fa-chart-line", "green"),
    "Plus forte hausse": ("fa-angles-up", "yellow"),
    "Abonnés mobiles": ("fa-sim-card", "blue"),
    "Chiffre d'affaires": ("fa-coins", "yellow"),
    "Investissement": ("fa-hand-holding-dollar", "green"),
    "Concentration (HHI)": ("fa-chart-pie", "grey"),
    "Abonnés FTTH": ("fa-network-wired", "teal"),
    "Communes avec établissement": ("fa-map-location-dot", "teal"),
    "Ouverts le samedi": ("fa-calendar-check", "peach"),
    "Habitants par agent MM": ("fa-users", "blue"),
    "Habitants par établissement": ("fa-people-roof", "teal"),
    "Priorité 1": ("fa-circle-exclamation", "pink"),
    "Priorité 2": ("fa-flag", "yellow"),
    "Agents à recruter": ("fa-user-plus", "green"),
    "Population concernée": ("fa-people-group", "blue"),
}


def esc_na(x) -> bool:
    return x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


# ── Cartes et textes ────────────────────────────────────────────────────────────────────

def card(title, *children, sub=None, aide=None, tools=None, foot=None, className=""):
    """Carte blanche du portail. `aide` : précision méthodologique dans une infobulle « i »."""
    head = html.Div([
        html.Div([
            html.Div([html.H2(title), info(aide)], className="card-title"),
            html.P(sub, className="card-sub") if sub else None,
        ], className="card-head-text"),
        html.Div(tools, className="card-tools") if tools is not None else None,
    ], className="card-head") if title else None
    return html.Section([head, *children, html.P(foot, className="card-foot") if foot else None],
                        className=f"card {className}".strip())


def info(texte):
    if not texte:
        return None
    return html.Span("i", className="info", title=texte, tabIndex=0, **{"aria-label": texte})


def source(texte):
    return html.P(texte, className="src")


def note(*children):
    return html.P(list(children), className="note-bas")


def vide(detail: str = "", titre: str = C.NON_DISPONIBLE):
    return html.Div([html.Div(titre, className="empty-t"), html.Div(detail, className="empty-d") if detail else None],
                     className="empty-msg")


def entete(lede, puces=()):
    """Constat principal de l'onglet et rappel des filtres qui s'y appliquent."""
    return html.Div([
        html.P(lede, className="lede"),
        html.Div([html.Span([f"{l} ", html.B(v)], className="chip on") for l, v in puces], className="chips")
        if puces else None,
    ], className="view-head")


def graph(fig, nom: str, className: str = ""):
    cfg = dict(GRAPH_CONFIG)
    cfg["toImageButtonOptions"] = {**GRAPH_CONFIG["toImageButtonOptions"], "filename": nom}
    return dcc.Graph(figure=fig, config=cfg, className=className)


def export_button(nom: str, df: pd.DataFrame | None = None, libelle: str = "Exporter CSV"):
    vide_ = df is not None and df.empty
    return html.Button([html.I(className="fa-solid fa-download"), libelle], id={"type": "export", "name": nom},
                       className="btn btn-ghost btn-sm", n_clicks=0, disabled=vide_,
                       title="Télécharger les données affichées (CSV, séparateur « ; »)")


# ── Indicateurs ─────────────────────────────────────────────────────────────────────────

def kpi(label: str, valeur: str, sous="", source: str = "", annee: str = "", unite: str = "", ton: str = ""):
    """Carte indicateur pastel avec icône, comme celles du géoportail. ton="alert" : pastel rose."""
    icone, teinte = KPI_STYLE.get(label, ("fa-chart-simple", "grey"))
    if label.endswith("sans établissement"):
        icone, teinte = "fa-triangle-exclamation", "pink"
    elif label.startswith("Évolution"):
        icone, teinte = "fa-arrow-trend-up", "green"
    elif label.startswith("Agents à plus de"):
        icone, teinte = "fa-route", "yellow"
    if ton == "alert":
        teinte = "pink"
    pied = " · ".join(x for x in [annee if annee and annee not in ("—", "n.d.") else "", source] if x)
    return html.Div([
        html.Div([
            html.Div([valeur, html.Span(unite, className="kpi-unit") if unite else None], className="kpi-value"),
            html.Div(label, className="kpi-label"),
            html.Div(sous, className="kpi-sub") if sous else None,
        ], className="kpi-text"),
        html.I(className=f"fa-solid {icone} kpi-icon", **{"aria-hidden": "true"}),
    ], className=f"kpi kpi-{teinte}", title=pied or None)  # année et source au survol, comme une infobulle


def kpis(cartes):
    return html.Div(cartes, className="kpis")


def usecase(cartes, *rangees):
    """Gabarit des cas d'usage du géoportail : indicateurs empilés à gauche, analyses à droite."""
    return html.Div([kpis(cartes), html.Div(list(rangees), className="view-main")], className="view uc")


def bandeau(cartes):
    """Indicateurs en bandeau horizontal (quatre par ligne) au-dessus des analyses."""
    return html.Div(cartes, className="kpis kpi-row")


def grid(*cartes, cols: str = "grid-2"):
    return html.Div(list(cartes), className=f"grid {cols}")


# ── Tableaux ────────────────────────────────────────────────────────────────────────────

def _colonnes(df: pd.DataFrame, decimales: dict | None = None):
    cols = []
    for c in df.columns:
        spec = {"name": str(c), "id": str(c)}
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            d = (decimales or {}).get(c, 0)
            spec.update(type="numeric", format=Format(precision=d, scheme=Scheme.fixed, group=Group.yes, groups=3,
                                                      group_delimiter=" ", decimal_delimiter=","))
        cols.append(spec)
    return cols


TEXTE = ("Année", "N°", "Identifiant (FID)")  # identifiants : pas de séparateur de milliers


def table(df: pd.DataFrame, decimales: dict | None = None, page_size: int = 10, larges=(), hauteur: int | None = None,
          signes: tuple = (), large_px: int = 220):
    """Tableau du portail : en-têtes gras, lignes alternées, tri natif, nombres à la française."""
    d = df.copy()
    d.columns = [str(c) for c in d.columns]
    for c in d.columns:
        if c in TEXTE:
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else str(int(v)) if isinstance(v, (int, float, np.integer, np.floating)) else str(v))
        elif pd.api.types.is_bool_dtype(d[c]):
            d[c] = d[c].map({True: "Oui", False: "Non"})
        elif pd.api.types.is_numeric_dtype(d[c]):
            d[c] = d[c].replace([np.inf, -np.inf], np.nan)
    cols = _colonnes(d, decimales)
    for col in cols:
        if col["id"] in signes:
            col["format"] = col["format"].sign(Sign.positive)
    style = dict(TABLE_STYLE)
    style["style_cell_conditional"] = [{"if": {"column_id": str(c)}, "minWidth": f"{large_px}px"} for c in larges]
    if hauteur:
        style["style_table"] = {"overflowX": "auto", "overflowY": "auto", "maxHeight": f"{hauteur}px"}
    return dash_table.DataTable(data=d.to_dict("records"), columns=cols, page_size=page_size, sort_action="native",
                                page_action="native" if len(d) > page_size else "none", **style)


def html_table(lignes, entetes):
    return html.Table([html.Thead(html.Tr([html.Th(h) for h in entetes])),
                       html.Tbody([html.Tr([html.Td(v, className="strong" if i == 0 else None) for i, v in enumerate(l)])
                                   for l in lignes])], className="tbl")


# ── Contrôles ───────────────────────────────────────────────────────────────────────────

def segmented(id_, options, value, className=""):
    opts = [{"label": l, "value": v} for v, l in options] if options and isinstance(options[0], tuple) else \
        [{"label": o, "value": o} for o in options]
    return dcc.RadioItems(id=id_, options=opts, value=value, className=f"seg {className}".strip(), inline=True)


def controle(label, composant, className=""):
    return html.Div([html.Label(label, className="ctl-label"), composant], className=f"ctl {className}".strip())


def barre_controles(*controles):
    return html.Div(list(controles), className="controls")
