"""Note « Détails » : documentation affichée dans le tableau de bord, sur le modèle des fiches du géoportail
(contexte, indicateurs, sources, constats, recommandations, choix techniques, limites).

Les chiffres sont recalculés au démarrage avec les mêmes fonctions que methodologie_et_limites.md (src/docs.py) :
aucun n'est saisi à la main.
"""
from __future__ import annotations

from dash import html

from . import config as C
from . import indicators as I
from . import recommandations as R
from .contexte import contexte
from .formatage import entier, nombre, pct

NOTEBOOKS = [
    ("01_inventaire_et_qualite", "sources, fichiers, variables, complétude, contrôles de qualité et anomalies"),
    ("02_nettoyage_et_preparation", "chaque transformation du pipeline, tableaux avant/après et justification"),
    ("03_indicateurs", "définition et formule de chaque indicateur, calcul pas à pas, vérifications croisées"),
    ("04_analyses_et_resultats", "usage d'Internet, télécommunications, points de service, inégalités territoriales"),
    ("05_priorisation_et_recommandations", "indice de sous-desserte, sensibilité des seuils, recommandations chiffrées"),
]

INDICATEURS_CLES = ["hab_par_agent", "hab_par_etab", "agents_par_etab", "dist_mediane_km", "part_eloignes_pct", "score",
                    "hhi", "variation_pp", "tcam"]


def _section(titre, *enfants):
    return html.Section([html.H3(titre), *enfants], className="doc-section")


def _items(paires):
    return html.Ul([html.Li([html.B(f"{k} : "), v]) for k, v in paires])


def chiffres() -> dict:
    """Résultats clés du périmètre par défaut (mêmes calculs que src/docs.py)."""
    ctx = contexte(I.Filtres())
    T = ctx.T
    nat = I.synthese_nationale(ctx.agents, ctx.finance, int(T["pop_commune"].population.sum()))
    com = ctx.territoire("commune")
    reg = ctx.territoire("region")
    pref = ctx.territoire("prefecture")
    mm = com[com.statut_couverture == I.STATUT_MM_SEUL]
    bm = I.phases_internet(T["internet_bm"]).set_index("annee")
    b = I.bandes_distance(ctx.agents).set_index("bande")
    rc = R.generer(com, "commune", nat["hab_par_agent"], nat["hab_par_etab"])
    rp = R.generer(pref, "prefecture", nat["hab_par_agent"], nat["hab_par_etab"])
    comp = I.complementarite(com)
    hhi = I.hhi_parts(T["telecom"]).set_index("annee")
    ctrl = T["controles"]
    return dict(n_agents_total=len(T["agents"]), nat=nat, mm=mm, total=int(T["pop_commune"].population.sum()), bm=bm, b=b, reg=reg, rc=rc, rp=rp,
                comp=comp, hhi=hhi, ctrl=ctrl, p1=rc[rc.priorite == "Priorité 1"])


def documentation():
    k = chiffres()
    nat, mm, bm, reg, rc, p1, comp, hhi, ctrl = (k["nat"], k["mm"], k["bm"], k["reg"], k["rc"], k["p1"], k["comp"],
                                                  k["hhi"], k["ctrl"])
    return [
        _section("Contexte et objectifs", html.P(
            "Au Togo, l'usage d'Internet progresse rapidement et le mobile money s'appuie sur un réseau dense d'agents, "
            "alors que les établissements financiers formels restent concentrés. Ce tableau de bord réunit, dans un outil "
            "unique, l'adoption du numérique (usage d'Internet, marché des télécommunications) et l'accès aux services "
            "financiers (agents mobile money, banques, micro-finance, mutuelles), afin de :"),
            html.Ul([
                html.Li("suivre l'adoption d'Internet et la structure du marché mobile ;"),
                html.Li("mesurer, par habitant, la desserte en agents et en établissements, de la région à la commune ;"),
                html.Li("repérer les territoires où le mobile money est le seul point d'accès et prioriser l'action, avec "
                        "des recommandations chiffrées et traçables."),
            ])),
        _section("Les 4 indicateurs de la page", html.Table([
            html.Thead(html.Tr([html.Th("Indicateur"), html.Th("Ce que montre la carte"), html.Th("Portée")])),
            html.Tbody([html.Tr([html.Td(a, className="strong"), html.Td(b), html.Td(c)]) for a, b, c in [
                ("Agents mobile money", f"Nombre d'agents géolocalisés (PRISE 2021/22) ; au niveau national, "
                 f"{entier(nat['hab_par_agent'])} habitants par agent.", "Suit les trois filtres"),
                ("Établissements financiers", f"Établissements de dépôt et de crédit recensés (banques, micro-finance, "
                 f"mutuelles ; géoportail 01/2025) ; au niveau national, {entier(nat['hab_par_etab'])} habitants par "
                 "établissement.", "Suit les filtres région et préfecture"),
                ("Communes sans établissement", f"Communes qui ont des agents mobile money mais aucun établissement recensé, "
                 f"sur le nombre de communes de la sélection ; au niveau national, {len(mm)} communes et "
                 f"{entier(mm.population.sum())} habitants (RGPH-5 2022).", "Suit les trois filtres"),
                ("Usage d'Internet", f"Part de la population utilisant Internet en {int(bm.valeur_pct.dropna().index[-1])} "
                 "(Banque mondiale, donnée UIT).", "Nationale : ne suit pas les filtres"),
            ]]),
        ], className="tbl"), html.P("Le détail de chaque carte s'affiche aussi au survol.", className="muted")),
        _section("Indicateurs clés retenus", html.Table([
            html.Thead(html.Tr([html.Th("Indicateur"), html.Th("Calcul")])),
            html.Tbody([html.Tr([html.Td(I.LIBELLES.get(c, {"hhi": "Indice HHI", "variation_pp": "Variation annuelle",
                                                             "tcam": "Croissance annuelle moyenne (TCAM)"}.get(c, c)),
                                         className="strong"), html.Td(I.FORMULES[c])]) for c in INDICATEURS_CLES]),
        ], className="tbl")),
        _section("Sources de données", _items([
            ("Géoportail national du Togo", f"{entier(k['n_agents_total'])} agents mobile money géolocalisés "
             "(collecte PRISE 2021/22, extraction 12/2024) et établissements financiers géolocalisés (extraction 01/2025)."),
            ("RGPH-5 (INSEED, 2022)", f"population résidente, du pays au canton ({entier(k['total'])} habitants)."),
            ("Banque mondiale", "individus utilisant Internet, % de la population (WDI, donnée UIT), 1990–2022."),
            ("Séries sectorielles 2013–2019", "abonnés, technologies, parts de marché, chiffre d'affaires et "
             "investissement des télécommunications (producteur non indiqué dans les fichiers)."),
            ("OCHA COD-AB (via le Défi 1)", "contours des préfectures, seule géométrie surfacique disponible."),
        ])),
        _section("Principaux constats", _items([
            ("Internet", f"{nombre(bm.valeur_pct[2013])} % de la population en 2013, {nombre(bm.valeur_pct[2022])} % en "
                         f"2022 ; plus forte hausse en {int(bm.variation_pp.idxmax())} ({nombre(bm.variation_pp.max())} pts)."),
            ("Marché mobile", f"duopole équilibré en {int(hhi.index[-1])} : Togocom {pct(hhi.Togocom.iloc[-1])}, Moov "
                              f"{pct(hhi.Moov.iloc[-1])} (HHI {entier(hhi.hhi.iloc[-1])})."),
            ("Points de service", f"{entier(nat['agents'])} agents mobile money ({entier(nat['hab_par_agent'])} habitants "
                                  f"par agent) et {entier(nat['etablissements'])} établissements de dépôt et de crédit "
                                  f"({entier(nat['hab_par_etab'])} habitants par établissement)."),
            ("Zones sans établissement", f"{len(mm)} communes, {entier(mm.population.sum())} habitants "
                                         f"({pct(100 * mm.population.sum() / k['total'])}), n'ont que des agents mobile money."),
            ("Inégalités", f"{reg.loc[reg.hab_par_etab.idxmax(), 'territoire']} : {entier(reg.hab_par_etab.max())} habitants "
                           f"par établissement, contre {entier(reg.hab_par_etab.min())} en "
                           f"{reg.loc[reg.hab_par_etab.idxmin(), 'territoire']} ; {pct(nat['part_eloignes_pct'])} des agents "
                           f"sont à plus de {C.SEUIL_ELOIGNEMENT_KM} km d'un établissement."),
            ("Complémentarité", f"{nombre(comp['dens_sans'])} agents pour 10 000 habitants dans les communes sans "
                                f"établissement contre {nombre(comp['dens_avec'])} ailleurs : le mobile money complète l'offre "
                                "formelle plus qu'il ne la remplace (lecture descriptive)."),
        ]), html.P("Les valeurs de la page sont recalculées selon les filtres ; le détail figure dans le notebook 04.", className="muted")),
        _section("Recommandations et perspectives", html.Ul([
            html.Li(f"{len(rc)} communes ciblées par règles explicites, dont {len(p1)} en priorité 1 ; écart à la référence "
                    f"nationale : {entier(rc.agents_manquants.sum())} agents mobile money à recruter et "
                    f"{rc.criteres.str.contains('A').sum()} points de dépôt/crédit à ouvrir."),
            html.Li("Ouvrir ou conventionner un point de dépôt et de crédit dans les communes qui n'en ont aucun ; à défaut, "
                    "adosser les agents existants à une institution de micro-finance."),
            html.Li("Densifier le réseau d'agents là où il y a plus de deux fois la référence nationale d'habitants par agent."),
            html.Li("Proposer ouverture de compte, épargne et crédit mobiles via les agents (partenariats IMF–opérateurs) là "
                    "où l'établissement le plus proche est loin."),
            html.Li("Publier les champs absents (guichets, transactions, dates de collecte) et des séries télécoms après 2019."),
        ]), html.P("Liste complète par commune et par préfecture, avec actions chiffrées : notebook 05.", className="muted")),
        _section("Choix techniques", _items([
            ("Technologie", "Python 3 — Dash et Plotly pour l'interface et les graphiques, pandas pour le traitement, "
                            "GeoPandas et scikit-learn pour la préparation ; aucune solution propriétaire."),
            ("Reproductibilité", f"les fichiers sources ne sont jamais modifiés ; python -m src.pipeline régénère "
                                 f"data_processed/ et {len(ctrl)} contrôles automatiques ({(ctrl.resultat == 'OK').sum()} "
                                 "conformes, écarts documentés dans le notebook 01)."),
            ("Interactivité", "page unique au gabarit du géoportail : filtres région, préfecture et opérateur, carte avec "
                              "fond de plan au choix, plein écran, liens directs (?region=, ?prefecture=, ?operateur=)."),
            ("Charte", "gabarit et habillage du géoportail (cartes indicateurs pastel, bouton Détails #005566, police "
                       "Century Gothic) ; thématique Économie numérique : l'indigo porte les données (série principale, "
                       "cartes), le rouge du portail signale les territoires sans établissement."),
        ])),
        _section("Limites", html.Ul([
            html.Li("Points de service : une seule extraction, sans date de collecte individuelle ; aucune évolution mesurable."),
            html.Li("Absence dans les données ≠ absence réelle du service : seuls les établissements recensés sont comptés."),
            html.Li("Distances à vol d'oiseau, sans réseau routier ; pas de contours communaux (cartes communales en points)."),
            html.Li("Usage d'Internet national uniquement ; séries télécoms arrêtées en 2019 ; ARPU d'unité incohérente exclu."),
            html.Li("Aucune donnée de transactions, de détention de comptes ni de couverture réseau par territoire."),
        ])),
        _section("Notebooks", html.P(
            "L'analyse complète est reproduite pas à pas dans des notebooks Jupyter exécutés (dossier notebooks/, copie "
            "HTML dans notebooks/html/). Ils appellent les mêmes fonctions que le tableau de bord et vérifient que leurs "
            "chiffres sont identiques :"), html.Ul([html.Li([html.B(f"{n} : "), d]) for n, d in NOTEBOOKS])),
    ]


def details_modal():
    return html.Div([
        html.Div(id="details-backdrop", className="modal-backdrop", n_clicks=0),
        html.Div([
            html.Div([
                html.H2("Détails et note méthodologique", id="details-title"),
                html.Button("×", id="details-close", className="modal-x", n_clicks=0, title="Fermer",
                            **{"aria-label": "Fermer"}),
            ], className="modal-head"),
            html.Div(documentation(), className="modal-body"),
            html.Div(html.Button("Fermer", id="details-close-2", className="btn btn-primary", n_clicks=0),
                     className="modal-foot"),
        ], className="modal-box", role="dialog", **{"aria-modal": "true", "aria-labelledby": "details-title"}),
    ], id="details-modal", className="modal", hidden=True)
