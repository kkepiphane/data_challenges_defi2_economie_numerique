"""Interactions : filtres en cascade, réinitialisation, liens directs, rendu des onglets, exports CSV.

Chaque onglet n'est calculé que lorsqu'il est affiché (les autres renvoient no_update) ; changer d'onglet le
recalcule avec les filtres courants. Aucun filtre ne casse l'interface : les sélections vides affichent un message.
"""
from __future__ import annotations

from urllib.parse import parse_qs

from dash import ALL, Input, Output, State, ctx, dcc, no_update

from . import config as C
from . import indicators as I
from .layout import DEFAUTS_GLOBAUX, DEFAUTS_LOCAUX, VUES, geo_options, tri_communes
from .vues import (famille_defaut, indicateurs_famille, nb_territoires, vue_accueil, vue_inclusion, vue_internet,
                   vue_methodologie, vue_recommandations, vue_services, vue_telecoms)

GLOBAUX = ["f-periode", "f-regions", "f-prefectures", "f-communes", "f-operateurs", "f-categories", "f-statuts"]
LOCAUX = list(DEFAUTS_LOCAUX)
G_INPUTS = [Input(k, "value") for k in GLOBAUX]
G_STATES = [State(k, "value") for k in GLOBAUX]


def _ordre(vals, reference):
    vals = set(vals or [])
    return tuple(v for v in reference if v in vals)


def filtres(periode, regions, prefectures, communes, operateurs, categories, statuts) -> I.Filtres:
    """Valeurs des listes déroulantes → filtres. Liste vide = tous (ou le périmètre par défaut des établissements)."""
    p = tuple(int(x) for x in (periode or C.PERIODE_DEFAUT))
    ops = list(operateurs or [])
    g = geo_options()
    return I.Filtres(
        periode=(min(p), max(p)),
        regions=_ordre(regions, C.REGIONS),
        prefectures=_ordre(prefectures, sorted(g.prefecture.unique())),
        communes=_ordre(communes, tri_communes(g.commune.unique())),
        operateurs=tuple(C.OPERATEURS) if not ops else _ordre(ops, C.OPERATEURS),
        inclure_op_nr=not ops or C.OP_NR in ops,
        categories=tuple(C.FIN_CATEGORIES_DEFAULT) if not categories else _ordre(categories, C.FIN_CATEGORIES),
        statuts=tuple(C.STATUT_DEFAULT) if not statuts else _ordre(statuts, C.STATUT_GROUPES),
    )


def _norm(v):
    if isinstance(v, (list, tuple)):
        return tuple(sorted(map(str, v)))
    return v


def nb_modifies(valeurs: dict) -> int:
    """Nombre de filtres (globaux et d'onglet) qui diffèrent de leur valeur par défaut."""
    defauts = {**DEFAUTS_GLOBAUX, **DEFAUTS_LOCAUX}
    n = 0
    for k, v in valeurs.items():
        d = defauts[k]
        if k == "f-periode":
            n += tuple(v or d) != tuple(d)
        elif isinstance(d, float):
            n += v is not None and abs(float(v) - d) > 1e-9
        else:
            n += _norm(v if v is not None else d) != _norm(d)
    return n


def register(app):
    geo = geo_options()
    prefs_toutes = sorted(geo.prefecture.unique())
    communes_toutes = tri_communes(geo.commune.unique())
    vues = dict(VUES)

    # Liens directs : ?vue=inclusion&region=Savanes&prefecture=Kpendjal&commune=Kpendjal 1
    @app.callback(Output("tabs", "value"), Output("f-regions", "value", allow_duplicate=True),
                  Output("f-prefectures", "value", allow_duplicate=True), Output("f-communes", "value", allow_duplicate=True),
                  Input("url", "search"), prevent_initial_call="initial_duplicate")
    def depuis_url(search):
        q = parse_qs((search or "").lstrip("?"))
        vue = q.get("vue", [None])[0]
        reg = [r for r in q.get("region", []) if r in C.REGIONS]
        pre = [p for p in q.get("prefecture", []) if p in prefs_toutes]
        com = [c for c in q.get("commune", []) if c in communes_toutes]
        return (vue if vue in vues else no_update, reg or no_update, pre or no_update, com or no_update)

    # Note « Détails » : ouverture par le bouton, fermeture par la croix, le bouton Fermer ou le fond
    app.clientside_callback(
        """function() {
            const id = (dash_clientside.callback_context.triggered[0] || {}).prop_id || "";
            return !id.startsWith("details-open");
        }""",
        Output("details-modal", "hidden"),
        Input("details-open", "n_clicks"), Input("details-close", "n_clicks"),
        Input("details-close-2", "n_clicks"), Input("details-backdrop", "n_clicks"),
        prevent_initial_call=True)

    # Filtres globaux : cascade région → préfecture → commune et réinitialisation
    @app.callback(
        Output("f-regions", "value"), Output("f-prefectures", "value"), Output("f-prefectures", "options"),
        Output("f-communes", "value"), Output("f-communes", "options"), Output("f-periode", "value"),
        Output("f-operateurs", "value"), Output("f-categories", "value"), Output("f-statuts", "value"),
        Input("f-regions", "value"), Input("f-prefectures", "value"), Input("f-communes", "value"),
        Input("btn-reset", "n_clicks"))
    def cascade(regions, prefectures, communes, _reset):
        if ctx.triggered_id == "btn-reset":
            d = DEFAUTS_GLOBAUX
            return ([], [], prefs_toutes, [], communes_toutes, list(d["f-periode"]), [], [], [])
        regions, prefectures, communes = list(regions or []), list(prefectures or []), list(communes or [])
        g = geo[geo.region.isin(regions)] if regions else geo
        opts_p = sorted(g.prefecture.unique())
        prefectures = [p for p in prefectures if p in opts_p]
        gc = g[g.prefecture.isin(prefectures)] if prefectures else g
        opts_c = tri_communes(gc.commune.unique())
        communes = [c for c in communes if c in opts_c]
        return regions, prefectures, opts_p, communes, opts_c, no_update, no_update, no_update, no_update

    # Filtres des onglets : remis à leur valeur initiale par le même bouton
    @app.callback([Output(k, "value", allow_duplicate=True) for k in LOCAUX], Input("btn-reset", "n_clicks"),
                  prevent_initial_call=True)
    def reinitialiser_onglets(n):
        if not n:
            return [no_update] * len(LOCAUX)
        return [DEFAUTS_LOCAUX[k] for k in LOCAUX]

    # Bouton « Réinitialiser (n) » : actif seulement si un filtre diffère de son défaut
    @app.callback(Output("btn-reset-label", "children"), Output("btn-reset", "disabled"), Output("f-periode-label", "children"),
                  G_INPUTS + [Input(k, "value") for k in LOCAUX])
    def etat_reset(*vals):
        n = nb_modifies(dict(zip(GLOBAUX + LOCAUX, vals)))
        p = vals[0] or DEFAUTS_GLOBAUX["f-periode"]
        return f"Réinitialiser ({n})" if n else "Réinitialiser", n == 0, f"{min(p)}–{max(p)}"

    def actif(tab, vue):
        return tab == vue

    # ── Onglets ────────────────────────────────────────────────────────────────────────
    @app.callback(Output("body-accueil", "children"), Input("tabs", "value"), *G_INPUTS)
    def accueil(tab, *g):
        return vue_accueil(filtres(*g))[0] if actif(tab, "accueil") else no_update

    @app.callback(Output("body-internet", "children"), Input("tabs", "value"), *G_INPUTS,
                  Input("in-seuil", "value"), Input("in-tolerance", "value"), Input("in-comparer", "value"))
    def internet(tab, *a):
        if not actif(tab, "internet"):
            return no_update
        g, (seuil, tol, cmp) = a[:7], a[7:]
        return vue_internet(filtres(*g), seuil, tol, bool(cmp))[0]

    @app.callback(Output("tel-explorateur", "hidden"), Input("tel-section", "value"))
    def tel_explorateur(section):
        return section != "Explorateur"

    @app.callback(Output("tel-indicateurs", "options"), Output("tel-indicateurs", "value"),
                  Input("tel-famille", "value"), *G_INPUTS, State("tel-indicateurs", "value"))
    def tel_options(famille, *a):
        g, courant = a[:7], a[7]
        libs = indicateurs_famille(filtres(*g), famille or famille_defaut())
        if ctx.triggered_id == "tel-famille" or courant is None:
            return libs, libs[:3]
        garde = [c for c in courant if c in libs]
        return libs, garde if garde != list(courant) else no_update

    @app.callback(Output("tel-indicateurs", "value", allow_duplicate=True), Input("tel-indicateurs", "value"),
                  prevent_initial_call=True)
    def tel_max4(choix):
        return choix[:4] if choix and len(choix) > 4 else no_update

    @app.callback(Output("body-telecoms", "children"), Input("tabs", "value"), *G_INPUTS,
                  Input("tel-section", "value"), Input("tel-famille", "value"), Input("tel-indicateurs", "value"))
    def telecoms(tab, *a):
        if not actif(tab, "telecoms"):
            return no_update
        g, (section, famille, choix) = a[:7], a[7:]
        return vue_telecoms(filtres(*g), section, famille, choix)[0]

    @app.callback(Output("body-services", "children"), Input("tabs", "value"), *G_INPUTS,
                  Input("sf-vue", "value"), Input("sf-couches", "value"), Input("sf-niveau", "value"),
                  Input("sf-liste", "value"), Input("sf-recherche", "value"))
    def services(tab, *a):
        if not actif(tab, "services"):
            return no_update
        g, (vue, couches, niv, liste, recherche) = a[:7], a[7:]
        return vue_services(filtres(*g), vue, couches, niv, liste, (recherche or "").strip())[0]

    @app.callback(Output("inc-topn", "max"), Output("inc-topn", "value"), Output("inc-topn", "disabled"),
                  Input("inc-niveau", "value"), *G_INPUTS)
    def inclusion_topn(niveau, *g):
        n = nb_territoires(filtres(*g), niveau or "Préfecture")
        return max(4, min(40, n)), min(15, n) if n > 3 else n, n <= 3

    @app.callback(Output("inc-topn-val", "children"), Input("inc-topn", "value"))
    def inclusion_topn_val(v):
        return str(v)

    @app.callback(Output("body-inclusion", "children"), Input("tabs", "value"), *G_INPUTS,
                  Input("inc-niveau", "value"), Input("inc-critere", "value"), Input("inc-topn", "value"))
    def inclusion(tab, *a):
        if not actif(tab, "inclusion"):
            return no_update
        g, (niveau, critere, top_n) = a[:7], a[7:]
        return vue_inclusion(filtres(*g), niveau, critere, top_n)[0]

    @app.callback(Output("body-recommandations", "children"), Input("tabs", "value"), *G_INPUTS,
                  Input("rec-niveau", "value"), Input("rec-prio", "value"))
    def recommandations(tab, *a):
        if not actif(tab, "recommandations"):
            return no_update
        g, (niveau, prio) = a[:7], a[7:]
        return vue_recommandations(filtres(*g), niveau, prio)[0]

    @app.callback(Output("met-ctrl-box", "hidden"), Output("met-fichier-box", "hidden"), Input("met-section", "value"))
    def met_controles(section):
        return section != "Contrôles", section != "Dictionnaire"

    @app.callback(Output("body-methodologie", "children"), Input("tabs", "value"), Input("met-section", "value"),
                  Input("met-ctrl", "value"), Input("met-fichier", "value"))
    def methodologie(tab, section, ctrl_vue, fichier):
        if not actif(tab, "methodologie"):
            return no_update
        return vue_methodologie(section, ctrl_vue or "Tous", fichier)[0]

    # ── Exports CSV : la table est recalculée avec les filtres courants, exactement comme affichée ──
    @app.callback(Output("download", "data"), Input({"type": "export", "name": ALL}, "n_clicks"),
                  State("tabs", "value"), *G_STATES,
                  State("in-seuil", "value"), State("in-tolerance", "value"), State("in-comparer", "value"),
                  State("tel-section", "value"), State("tel-famille", "value"), State("tel-indicateurs", "value"),
                  State("sf-vue", "value"), State("sf-couches", "value"), State("sf-niveau", "value"),
                  State("sf-liste", "value"), State("sf-recherche", "value"),
                  State("inc-niveau", "value"), State("inc-critere", "value"), State("inc-topn", "value"),
                  State("rec-niveau", "value"), State("rec-prio", "value"),
                  State("met-section", "value"), State("met-ctrl", "value"), State("met-fichier", "value"),
                  prevent_initial_call=True)
    def exporter(clics, tab, *s):
        trig = ctx.triggered_id
        if not trig or not any(c for c in (clics or []) if c):
            return no_update
        if not (ctx.triggered and ctx.triggered[0].get("value")):
            return no_update
        nom = trig["name"]
        return dcc.send_data_frame(table_export(tab, nom, s).to_csv, f"{nom}.csv", index=False, sep=";", decimal=",",
                                   encoding="utf-8-sig")


def table_export(tab, nom, s):
    """Recalcule l'onglet `tab` avec les états `s` (ordre des State du callback d'export) et renvoie la table `nom`."""
    g = s[:7]
    (seuil, tol, cmp, tel_section, tel_famille, tel_ind, sf_vue, sf_couches, sf_niveau, sf_liste, sf_recherche,
     inc_niveau, inc_critere, inc_topn, rec_niveau, rec_prio, met_section, met_ctrl, met_fichier) = s[7:]
    f = filtres(*g)
    appel = {
        "accueil": lambda: vue_accueil(f),
        "internet": lambda: vue_internet(f, seuil, tol, bool(cmp)),
        "telecoms": lambda: vue_telecoms(f, tel_section, tel_famille, tel_ind),
        "services": lambda: vue_services(f, sf_vue, sf_couches, sf_niveau, sf_liste, (sf_recherche or "").strip()),
        "inclusion": lambda: vue_inclusion(f, inc_niveau, inc_critere, inc_topn),
        "recommandations": lambda: vue_recommandations(f, rec_niveau, rec_prio),
        "methodologie": lambda: vue_methodologie(met_section, met_ctrl or "Tous", met_fichier),
    }
    return appel[tab]()[1][nom]
