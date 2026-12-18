"""Briques d'interface Dash (gabarit des cas d'usage du géoportail) : cartes, indicateurs, graphiques."""
from __future__ import annotations

from dash import dcc, html

from . import config as C
from . import theme as T

GRAPH_CONFIG = {
    "displaylogo": False,
    "locale": "fr",
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines", "zoomIn2d", "zoomOut2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "inclusion-numerique-togo"},
    "responsive": True,
}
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


def vide(detail: str = "", titre: str = C.NON_DISPONIBLE):
    return html.Div([html.Div(titre, className="empty-t"), html.Div(detail, className="empty-d") if detail else None],
                     className="empty-msg")


def graph(fig, nom: str, className: str = ""):
    cfg = dict(GRAPH_CONFIG)
    cfg["toImageButtonOptions"] = {**GRAPH_CONFIG["toImageButtonOptions"], "filename": nom}
    return dcc.Graph(figure=fig, config=cfg, className=className,
                     style={"height": "100%"} if "fill" in className.split() else None)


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
        ], className="kpi-text"),
        html.I(className=f"fa-solid {icone} kpi-icon", **{"aria-hidden": "true"}),
    ], className=f"kpi kpi-{teinte}", title=" · ".join(x for x in [sous, pied] if x) or None)
    # La carte n'affiche que la valeur et le nom ; précision, année et source sont dans l'infobulle et la note « Détails »
