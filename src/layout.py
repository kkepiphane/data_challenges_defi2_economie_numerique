"""Mise en page : carte titre, barre de filtres, sept onglets (contrôles propres à chaque onglet + contenu calculé)."""
from __future__ import annotations

from dash import dcc, get_asset_url, html

from . import config as C
from . import theme as T
from .composants import DROPDOWN_LABELS, barre_controles, controle, segmented
from .contexte import tables
from .documentation import details_modal
from .vues import INDICATEURS_INCL, METHODO_SECTIONS, PRIORITES, TEL_SECTIONS, famille_defaut, familles_telecom, \
    fichiers_dictionnaire

TITRE = "Inclusion numérique et financière"
SOUS_TITRE = "Ministère de l'Efficacité du Service Public et de la Transformation Numérique (MESPTN)"

VUES = [("accueil", "Accueil"), ("internet", "Internet"), ("telecoms", "Télécoms"),
        ("services", "Services financiers"), ("inclusion", "Inclusion"), ("recommandations", "Recommandations"),
        ("methodologie", "Méthodologie")]
OPERATEURS_FILTRE = list(C.OPERATEURS) + [C.OP_NR]

# Valeurs par défaut des filtres globaux (liste vide = tous, ou le périmètre par défaut pour les établissements)
DEFAUTS_GLOBAUX = {"f-periode": list(C.PERIODE_DEFAUT), "f-regions": [], "f-prefectures": [], "f-communes": [],
                   "f-operateurs": [], "f-categories": [], "f-statuts": []}
# Valeurs par défaut des filtres propres aux onglets (remis à zéro par « Réinitialiser », comme les filtres globaux)
DEFAUTS_LOCAUX = {"in-seuil": 0.25, "in-tolerance": 0.1, "in-comparer": [], "tel-famille": famille_defaut(),
                  "sf-vue": "Réseau financier", "sf-couches": ["Agents MM", "Établissements"], "sf-niveau": "Préfecture",
                  "sf-recherche": "", "inc-niveau": "Préfecture", "inc-critere": "score",
                  "rec-niveau": "Commune", "rec-prio": list(PRIORITES), "met-ctrl": "Tous"}


def geo_options():
    """Hiérarchie région → préfecture → commune (libellés de la base PRISE)."""
    pc = tables()["pop_commune"]
    geo = pc.assign(commune=pc.communes_bdd.str.split("|")).explode("commune")[["region", "prefecture", "commune"]]
    return geo.drop_duplicates().reset_index(drop=True)


def tri_communes(noms):
    def cle(s):
        base, _, num = s.rpartition(" ")
        return (base, int(num)) if num.isdigit() else (s, 0)
    return sorted(noms, key=cle)


def filterbar():
    """Filtres globaux en haut du contenu, comme les sélecteurs Région / Préfecture du géoportail."""
    g = geo_options()
    marks = {y: {"label": str(y)} for y in (C.ANNEE_MIN, 2000, 2013, C.ANNEE_MAX)}
    multi = dict(multi=True, labels=DROPDOWN_LABELS, clearable=True)
    return html.Section([
        html.Div([
            html.Div([html.Label("Période", htmlFor="f-periode"), html.Span(id="f-periode-label", className="filter-value")],
                     className="filter-head"),
            dcc.RangeSlider(id="f-periode", min=C.ANNEE_MIN, max=C.ANNEE_MAX, step=1, value=list(C.PERIODE_DEFAUT),
                            marks=marks, allowCross=False, allow_direct_input=False,
                            tooltip={"placement": "bottom", "always_visible": False}, className="year-slider"),
        ], className="filter filter-years", title="Séries Internet (1990–2022) et télécoms (2013–2019). Sans effet sur "
                                                  "les points de service, non datés."),
        html.Div([html.Label("Région", htmlFor="f-regions"),
                  dcc.Dropdown(id="f-regions", options=C.REGIONS, value=[], placeholder="Toutes", searchable=False, **multi)],
                 className="filter"),
        html.Div([html.Label("Préfecture", htmlFor="f-prefectures"),
                  dcc.Dropdown(id="f-prefectures", options=sorted(g.prefecture.unique()), value=[], placeholder="Toutes",
                               **multi)], className="filter"),
        html.Div([html.Label("Commune", htmlFor="f-communes"),
                  dcc.Dropdown(id="f-communes", options=tri_communes(g.commune.unique()), value=[], placeholder="Toutes",
                               **multi)], className="filter"),
        html.Div([html.Label("Opérateur", htmlFor="f-operateurs"),
                  dcc.Dropdown(id="f-operateurs", options=OPERATEURS_FILTRE, value=[], placeholder="Tous",
                               searchable=False, **multi)], className="filter",
                 title="Opérateur mobile money. Un agent est retenu s'il sert au moins un opérateur sélectionné. « Non renseigné » : 1 348 agents "
                       "(6,8 %) portant la mention « Nsp » dans la source."),
        html.Div([html.Label("Établissements", htmlFor="f-categories"),
                  dcc.Dropdown(id="f-categories", options=C.FIN_CATEGORIES, value=[], placeholder="Dépôt et crédit",
                               searchable=False, **multi)], className="filter",
                 title="Vide : établissements de dépôt et de crédit (banques, micro-finance, mutuelles). "
                       "Ajoutez « Assurance » pour l'inclure."),
        html.Div([html.Label("Statut", htmlFor="f-statuts"),
                  dcc.Dropdown(id="f-statuts", options=C.STATUT_GROUPES, value=[], placeholder="Par défaut",
                               searchable=False, **multi)], className="filter",
                 title="Vide : en activité + non renseigné. « Déclaré non opérationnel » : fermé, en construction, "
                       "inachevé, abandonné, en réfection, sans local."),
        html.Div([
            html.Button([html.I(className="fa-solid fa-rotate-left"), html.Span("Réinitialiser", id="btn-reset-label")],
                        id="btn-reset", className="btn btn-outline", n_clicks=0, disabled=True,
                        title="Remet tous les filtres, y compris ceux des onglets, à leur état initial (périmètre national)."),
        ], className="filter filter-actions"),
    ], className="filterbar")


# ── Contrôles propres aux onglets ─────────────────────────────────────────────────────────

def controles_internet():
    return barre_controles(
        controle("Seuil de stagnation (points)",
                 dcc.Slider(id="in-seuil", min=0, max=2, step=0.05, value=0.25, marks={0: "0", 1: "1", 2: "2"},
                            tooltip={"placement": "bottom"}, allow_direct_input=False), "ctl-slider"),
        controle("Tolérance « rythme constant » (points)",
                 dcc.Slider(id="in-tolerance", min=0, max=1, step=0.05, value=0.1, marks={0: "0", 0.5: "0,5", 1: "1"},
                            tooltip={"placement": "bottom"}, allow_direct_input=False), "ctl-slider"),
        controle("Comparer avec",
                 dcc.Checklist(id="in-comparer", options=["Taux de pénétration par abonnements (2013–2019)"], value=[],
                               className="checks")),
    )


def controles_telecoms():
    return barre_controles(
        controle("Thème", segmented("tel-section", TEL_SECTIONS, "Concurrence", "seg-wrap")),
        html.Div([
            controle("Famille", dcc.Dropdown(id="tel-famille", options=familles_telecom(), value=famille_defaut(),
                                             clearable=False, searchable=False)),
            controle("Indicateurs (4 au plus)", dcc.Dropdown(id="tel-indicateurs", options=[], value=None, multi=True,
                                                             placeholder="Choisir", labels=DROPDOWN_LABELS), "ctl-wide"),
        ], id="tel-explorateur", className="ctl-group", hidden=True),
    )


def controles_services():
    return barre_controles(
        controle("Carte : affichage", segmented("sf-vue", ["Réseau financier", "Opérateurs", "Densité"], "Réseau financier")),
        controle("Couches", dcc.Checklist(id="sf-couches", options=["Agents MM", "Établissements", "Population",
                                                                   "Fond de plan (internet)"],
                                          value=["Agents MM", "Établissements"], inline=True, className="checks")),
        controle("Répartition : niveau", segmented("sf-niveau", ["Région", "Préfecture", "Commune", "Canton"], "Préfecture")),
        controle("Liste", segmented("sf-liste", ["Établissements", "Agents mobile money"], "Établissements")),
        controle("Rechercher un établissement", dcc.Input(id="sf-recherche", type="search", value="", debounce=True,
                                                          placeholder="Nom, localité ou commune", className="input")),
    )


def controles_inclusion():
    return barre_controles(
        controle("Niveau", segmented("inc-niveau", ["Région", "Préfecture", "Commune"], "Préfecture")),
        controle("Classer selon", dcc.Dropdown(id="inc-critere", options=[{"label": v, "value": k} for k, v in INDICATEURS_INCL.items()],
                                               value="score", clearable=False, searchable=False), "ctl-wide"),
        controle(["Territoires affichés : ", html.B(id="inc-topn-val")],
                 dcc.Slider(id="inc-topn", min=3, max=39, step=1, value=15, marks=None,
                            tooltip={"placement": "bottom"}, allow_direct_input=False), "ctl-slider"),
    )


def controles_recommandations():
    return barre_controles(
        controle("Niveau", segmented("rec-niveau", ["Commune", "Préfecture"], "Commune")),
        controle("Priorités", dcc.Checklist(id="rec-prio", options=PRIORITES, value=list(PRIORITES), inline=True,
                                            className="checks")),
    )


def controles_methodologie():
    fichiers = fichiers_dictionnaire()
    return barre_controles(
        controle("Rubrique", segmented("met-section", METHODO_SECTIONS, "Sources", "seg-wrap")),
        html.Div(controle("Afficher", segmented("met-ctrl", ["Tous", "Écarts seulement"], "Tous")), id="met-ctrl-box",
                 className="ctl-group", hidden=True),
        html.Div(controle("Fichier", dcc.Dropdown(id="met-fichier", options=fichiers, value=fichiers[0], clearable=False,
                                                  searchable=False)), id="met-fichier-box", className="ctl-group ctl-wide",
                 hidden=True),
    )


CONTROLES = {"internet": controles_internet, "telecoms": controles_telecoms, "services": controles_services,
             "inclusion": controles_inclusion, "recommandations": controles_recommandations,
             "methodologie": controles_methodologie}


def onglet(vue, libelle):
    enfants = [CONTROLES[vue]()] if vue in CONTROLES else []
    enfants.append(dcc.Loading(html.Div(id=f"body-{vue}", className="body"), type="dot", color=T.PORTAIL, delay_show=300,
                               overlay_style={"visibility": "visible", "opacity": 0.45}))
    return dcc.Tab(label=libelle, value=vue, className="tab", selected_className="tab-on",
                   children=html.Div(enfants, className="tab-body"))


def build_layout():
    return html.Div([
        html.Main([
            html.Header([
                html.Img(src=get_asset_url("armoiries.png"), alt="Armoiries de la République togolaise", className="hero-logo"),
                html.Div([html.H1(TITRE), html.P(SOUS_TITRE, className="hero-sub")], className="hero-text"),
                html.Button([html.I(className="fa-solid fa-circle-info"), "Détails"], id="details-open",
                            className="btn btn-details", n_clicks=0, title="Contexte, indicateurs, sources et méthode"),
            ], className="hero"),
            filterbar(),
            dcc.Tabs(id="tabs", value="accueil", className="tabs", parent_className="tabs-wrap", mobile_breakpoint=0,
                     persistence=True, persistence_type="session", children=[onglet(v, l) for v, l in VUES]),
            html.Footer("Sources : géoportail national du Togo (PRISE 2021/22, établissements 01/2025), RGPH-5 2022 "
                        "(INSEED), Banque mondiale (WDI/UIT), séries télécoms 2013–2019, contours COD-AB OCHA.",
                        className="footer"),
        ], className="main"),
        dcc.Location(id="url", refresh=False),
        dcc.Download(id="download"),
        details_modal(),
    ], className="shell")
