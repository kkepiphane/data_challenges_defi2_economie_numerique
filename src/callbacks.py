"""Interactions de la page unique : filtres en cascade, liens directs, contenu, note « Détails », plein écran."""
from __future__ import annotations

from urllib.parse import parse_qs

from dash import Input, Output, ctx, no_update

from . import config as C
from .layout import geo_options
from .page import OPERATEURS_FILTRE, carte, contenu, filtres


def register(app):
    geo = geo_options()
    prefs_toutes = sorted(geo.prefecture.unique())
    region_de = dict(zip(geo.prefecture, geo.region))

    # Liens directs : ?region=Savanes&prefecture=Kpendjal&operateur=Moov (et ?header=false pour l'intégration)
    @app.callback(Output("f-region", "value", allow_duplicate=True), Output("f-prefecture", "value", allow_duplicate=True),
                  Output("f-operateur", "value"), Input("url", "search"), prevent_initial_call="initial_duplicate")
    def depuis_url(search):
        q = parse_qs((search or "").lstrip("?"))
        reg = q.get("region", [None])[0]
        pre = q.get("prefecture", [None])[0]
        op = q.get("operateur", [None])[0]
        pre = pre if pre in prefs_toutes else None
        reg = reg if reg in C.REGIONS else (region_de.get(pre) if pre else None)
        return reg or no_update, pre or no_update, op if op in OPERATEURS_FILTRE else no_update

    # Cascade : la région limite les préfectures ; choisir une préfecture fixe sa région
    @app.callback(Output("f-region", "value"), Output("f-prefecture", "value"), Output("f-prefecture", "options"),
                  Input("f-region", "value"), Input("f-prefecture", "value"), prevent_initial_call=True)
    def cascade(region, prefecture):
        if ctx.triggered_id == "f-prefecture" and prefecture:
            region = region_de.get(prefecture, region)
        opts = sorted(geo[geo.region == region].prefecture.unique()) if region else prefs_toutes
        if prefecture not in opts:
            prefecture = None
        return region, prefecture, opts

    @app.callback(Output("kpis", "children"), Output("top", "children"), Output("distance", "children"),
                  Input("f-region", "value"), Input("f-prefecture", "value"), Input("f-operateur", "value"))
    def page(region, prefecture, operateur):
        c = contenu(region, prefecture, operateur)
        return c["kpis"], c["top"], c["distance"]

    @app.callback(Output("carte", "children"), Input("f-region", "value"), Input("f-prefecture", "value"),
                  Input("f-operateur", "value"), Input("fond-plan", "value"))
    def carte_page(region, prefecture, operateur, fond):
        return carte(filtres(region, prefecture, operateur), "fond" in (fond or []))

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

    # Plein écran (bascule), comme le bouton carré des cas d'usage du portail
    app.clientside_callback(
        """function(n) {
            if (!n) return window.dash_clientside.no_update;
            const d = document;
            if (d.fullscreenElement) { d.exitFullscreen && d.exitFullscreen(); }
            else if (d.documentElement.requestFullscreen) { d.documentElement.requestFullscreen(); }
            return window.dash_clientside.no_update;
        }""",
        Output("btn-plein-ecran", "title"), Input("btn-plein-ecran", "n_clicks"), prevent_initial_call=True)
