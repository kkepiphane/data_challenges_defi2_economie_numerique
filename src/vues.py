"""Contenu des sept onglets : fonctions pures (filtres → composants Dash + tables exportables).

Chaque fonction renvoie (enfants, exports) ; `exports` associe un nom de bouton « Exporter CSV » à la table
affichée, ce qui permet au callback d'export de recalculer exactement ce que l'utilisateur voit.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import html

from . import charts, config as C, indicators as I, recommandations as R, theme as T
from .composants import (card, entete, export_button, graph, grid, html_table, kpi, kpis, note, source, table,
                         usecase, vide)
from .contexte import contexte, geo, puces_filtres, table_territoriale, tables
from .formatage import compact, entier, km, nombre, pct, pp
from .series_meta import STATUT_QUALITE_LIBELLES

CMP_ABONNEMENTS = "Taux de pénétration par abonnements (2013–2019)"


def _carte_vide(titre, detail, *children):
    return card(titre, vide(detail), *children)


def _groupe(titre):
    return html.Div(titre, className="kpi-group")


# ══ Accueil ═══════════════════════════════════════════════════════════════════════════════

def vue_accueil(f: I.Filtres):
    ctx = contexte(f)
    bm = I.phases_internet(ctx.T["internet_bm"])
    tel = ctx.T["telecom"]
    nat = I.synthese_nationale(ctx.agents_geo, ctx.finance_geo, ctx.pop_total)
    communes = ctx.territoire("commune")
    prefs = ctx.territoire("prefecture")
    regions = ctx.territoire("region")
    mm_seul = communes[communes.statut_couverture == I.STATUT_MM_SEUL]

    lede = (f"Le mobile money est présent dans toutes les communes ; {len(mm_seul)} d'entre elles n'ont aucun "
            "établissement financier recensé." if len(mm_seul) else
            "Chaque commune du périmètre compte au moins un établissement financier recensé.")

    der = bm.dropna(subset=["valeur_pct"]).iloc[-1]
    v2013 = bm.loc[bm.annee == 2013, "valeur_pct"].iloc[0]
    ab = I.serie(tel, "T abonnés Internet Fixe et Mobile (Toutes technologies)")
    pen = I.serie(tel, "Taux de pénétration Internet (Toutes technologies) (%)")
    tele = I.serie(tel, "Télédensité mobile GSM")
    gsm = I.serie(tel, "Le nombre total d'abonnées mobiles GSM")
    hhi = I.hhi_parts(tel).set_index("annee")
    n_unites = len(communes)
    cartes = [
        _groupe("Numérique · séries nationales"),
        kpi("Usage d'Internet", nombre(der.valeur_pct), f"{pp(der.valeur_pct - v2013)} depuis 2013",
            "Banque mondiale", str(int(der.annee)), unite="%"),
        kpi("Abonnements Internet", compact(ab.iloc[-1]), f"Pénétration : {pct(pen.iloc[-1])}",
            "Séries sectorielles", str(ab.index[-1])),
        kpi("Télédensité mobile", nombre(tele.iloc[-1]), f"{compact(gsm.iloc[-1])} abonnés GSM",
            "Séries sectorielles", str(tele.index[-1]), unite="%"),
        kpi("Concentration du marché", entier(hhi.hhi.iloc[-1]),
            f"Togocom {pct(hhi.Togocom.iloc[-1])} · Moov {pct(hhi.Moov.iloc[-1])}", "Indice HHI", str(int(hhi.index[-1]))),
        _groupe("Services financiers · points géolocalisés"),
        kpi("Agents mobile money", entier(nat["agents"]), f"{entier(nat['hab_par_agent'])} hab. par agent",
            "Géoportail PRISE", "2021/22"),
        kpi("Établissements financiers", entier(nat["etablissements"]),
            f"{entier(nat['hab_par_etab'])} hab. par établissement" if nat["etablissements"] else "Aucun dans la sélection",
            "Dépôt et crédit, 01/2025"),
        kpi("Agents par établissement", nombre(nat["agents_par_etab"]),
            f"{pct(nat['part_eloignes_pct'])} à plus de {C.SEUIL_ELOIGNEMENT_KM} km", "Calcul"),
        kpi("Communes sans établissement", f"{len(mm_seul)}", f"{entier(mm_seul.population.sum())} habitants",
            "RGPH-5 2022", ton="alert" if len(mm_seul) else "", unite=f"sur {n_unites}"),
    ]

    # Carte de synthèse
    titre_carte = "Habitants par établissement financier"
    sous_carte = "Par préfecture. En rouge : aucun établissement recensé."
    aide_carte = ("Population RGPH-5 2022 ÷ établissements recensés (géoportail, extraction 01/2025). "
                  "Contours COD-AB OCHA (Défi 1).")
    gj = geo("prefectures")
    if gj is None:
        carte = card(titre_carte, vide("Contours préfectoraux absents."), sub=sous_carte, aide=aide_carte, className="span-2")
    elif prefs.empty:
        carte = card(titre_carte, vide("Aucun territoire ne correspond aux filtres."), sub=sous_carte, aide=aide_carte,
                     className="span-2")
    else:
        avec = prefs[prefs.etablissements > 0]
        sans = prefs[prefs.etablissements == 0]
        fig = charts.carte(hauteur=520)
        if not avec.empty:
            charts.couche_choroplethe(
                fig, gj, avec.rename(columns={"territoire": "prefecture"}), "prefecture", "hab_par_etab",
                "Hab. / établissement", T.RAMPE_CHAUDE[:7],
                [f"<b>{r.territoire}</b> ({r.region})<br>{entier(r.hab_par_etab)} hab. par établissement"
                 f"<br>{entier(r.etablissements)} établissements · {entier(r.agents)} agents MM<br>Population : {entier(r.population)}"
                 for r in avec.itertuples()])
        if not sans.empty:
            fig.add_trace(go.Choroplethmap(
                geojson=gj, locations=sans.territoire, z=[1] * len(sans), featureidkey="properties.prefecture",
                colorscale=[[0, T.CRITIQUE], [1, T.CRITIQUE]], showscale=False,
                marker=dict(opacity=0.85, line=dict(color="#fff", width=1)),
                hovertext=[f"<b>{r.territoire}</b><br>Aucun établissement recensé<br>{entier(r.agents)} agents MM · "
                           f"{entier(r.population)} hab." for r in sans.itertuples()],
                hovertemplate="%{hovertext}<extra></extra>", name="Aucun établissement"))
        charts.contours_regions(fig, geo("regions"))
        if f.geo_actif and not ctx.agents_geo.empty:
            charts.recadrer(fig, ctx.agents_geo.lat, ctx.agents_geo.lon, 520)
        carte = card(titre_carte, graph(fig, "carte-habitants-etablissement"), sub=sous_carte, aide=aide_carte,
                     className="span-2")

    # Constats
    items = []
    pic = bm.loc[bm.variation_pp.idxmax()]
    items.append(_constat(f"Usage d'Internet multiplié par {nombre(der.valeur_pct / v2013)} depuis 2013",
                          f"{nombre(v2013)} % en 2013, {nombre(der.valeur_pct)} % en {int(der.annee)} ; "
                          f"plus forte hausse en {int(pic.annee)}."))
    if nat["agents"] and nat["etablissements"]:
        items.append(_constat(f"{nombre(nat['agents_par_etab'], 0)} agents mobile money pour un établissement",
                              "L'agent est le point d'accès financier le plus répandu."))
    if len(mm_seul):
        top = mm_seul.sort_values("population", ascending=False).head(3).territoire.tolist()
        items.append(_constat(f"{len(mm_seul)} communes sans établissement recensé",
                              f"{entier(mm_seul.population.sum())} habitants, dont {', '.join(top)}.", "alert"))
    if len(regions) > 1 and regions.etablissements.gt(0).all():
        hi, lo = regions.loc[regions.hab_par_etab.idxmax()], regions.loc[regions.hab_par_etab.idxmin()]
        items.append(_constat(f"Écart de 1 à {nombre(hi.hab_par_etab / lo.hab_par_etab)} entre régions",
                              f"{hi.territoire} : {entier(hi.hab_par_etab)} hab. par établissement ; "
                              f"{lo.territoire} : {entier(lo.hab_par_etab)}."))
    constats = card("Constats", html.Div(items, className="insights") if items else
                    vide("Les filtres actuels ne laissent aucun point de service.", titre="Aucun constat calculable"))

    # Tableau régional
    exports = {}
    aide_reg = "Dénominateur : population RGPH-5 2022 de la région. Maritime inclut le Grand Lomé."
    if regions.empty:
        reg_card = card("Par région", vide("Aucune région dans la sélection."), aide=aide_reg)
    else:
        lib_eloignes = f"Agents > {C.SEUIL_ELOIGNEMENT_KM} km (%)"
        tab = regions[["territoire", "population", "agents", "etablissements", "hab_par_agent", "hab_par_etab",
                       "agents_par_etab", "part_eloignes_pct"]].rename(columns={
            "territoire": "Région", "population": "Population", "agents": "Agents MM", "etablissements": "Établissements",
            "hab_par_agent": "Hab. / agent", "hab_par_etab": "Hab. / établissement", "agents_par_etab": "Agents / établ.",
            "part_eloignes_pct": lib_eloignes})
        ordre = {r: i for i, r in enumerate(C.REGIONS)}
        tab = tab.sort_values("Région", key=lambda s: s.map(ordre))
        exports["synthese_regionale"] = tab
        reg_card = card("Par région", table(tab, {"Agents / établ.": 1, lib_eloignes: 1}), aide=aide_reg,
                        tools=export_button("synthese_regionale", tab))

    corps = [
        entete(lede, puces_filtres(f, geo=True, operateur=True, etablissements=True)),
        usecase(cartes, grid(carte, constats, cols="grid-3"), reg_card,
                note(html.B("Limites. "), "Points de service : photographie 2021/22, sans évolution possible. Séries "
                     "télécoms arrêtées en 2019. Une absence dans les données n'est pas une absence réelle. Détails : "
                     "onglet Méthodologie et bouton « Détails »."))]
    return corps, exports


def _constat(titre, texte="", ton=""):
    return html.Div([
        html.Div([html.Span(className=f"insight-dot {'danger' if ton == 'alert' else 'neutre'}"),
                  html.Span(titre, className="insight-title")], className="insight-top"),
        html.P(texte, className="insight-text") if texte else None,
    ], className=f"insight {ton}".strip())


# ══ Usage d'Internet ══════════════════════════════════════════════════════════════════════

def vue_internet(f: I.Filtres, seuil: float = 0.25, tol: float = 0.1, comparer: bool = False):
    ctx = contexte(f)
    a0, a1 = f.periode
    seuil = 0.25 if seuil is None else float(seuil)
    tol = 0.1 if tol is None else float(tol)
    _s = I.phases_internet(ctx.T["internet_bm"]).set_index("annee").valeur_pct
    _avant, _apres = (_s[2017] - _s[2013]) / 4, (_s[2022] - _s[2017]) / 5
    tete = entete(f"{nombre(_s[2022])} % de la population en 2022, contre {nombre(_s[2013])} % en 2013. "
                  f"Le rythme de hausse a été multiplié par {nombre(_apres / _avant)} après 2017.",
                  puces_filtres(f, periode=True))

    bm_all = I.phases_internet(ctx.T["internet_bm"], seuil, tol)
    d = bm_all[(bm_all.annee >= a0) & (bm_all.annee <= a1)].copy()
    brut = ctx.T["internet_bm"]
    manquantes = brut[brut.valeur_pct.isna() & brut.annee.between(a0, a1)].annee.tolist()
    if len(d) < 2:
        return [tete, card(None, vide(f"Moins de deux années renseignées entre {a0} et {a1}. Élargissez la période.",
                                      titre="Données insuffisantes"))], {}

    debut, fin = d.iloc[0], d.iloc[-1]
    n = int(fin.annee - debut.annee)
    pic = d.loc[d.variation_pp.idxmax()] if d.variation_pp.notna().any() else None
    tc = I.tcam(debut.valeur_pct, fin.valeur_pct, n)
    cartes = [
        kpi("Dernière valeur", nombre(fin.valeur_pct), "de la population", "Banque mondiale", str(int(fin.annee)), unite="%"),
        kpi(f"Évolution {int(debut.annee)}–{int(fin.annee)}", pp(fin.valeur_pct - debut.valeur_pct),
            f"de {nombre(debut.valeur_pct)} % à {nombre(fin.valeur_pct)} %", "Calcul"),
        kpi("Croissance annuelle", pct(tc) if pd.notna(tc) else "—",
            "moyenne (TCAM)" if pd.notna(tc) else "Non calculable (valeur initiale nulle)", "Calcul"),
        kpi("Plus forte hausse", pp(pic.variation_pp) if pic is not None else "—",
            f"en {int(pic.annee)}" if pic is not None else "", "Calcul"),
    ]

    comp = None
    if comparer:
        tel = ctx.T["telecom"]
        comp = tel[(tel.famille == "Internet — pénétration") & tel.annee.between(a0, a1)][["libelle", "annee", "valeur"]]
    fig = charts.courbe_internet(d, comp if comp is not None and not comp.empty else None, hauteur=420)
    if comparer:
        if comp is None or comp.empty:
            src = source(f"Séries par abonnements disponibles de 2013 à 2019 uniquement : aucune année dans la période {a0}–{a1}.")
        else:
            src = source(f"Usage (Banque mondiale) : {int(d.annee.min())}–{int(d.annee.max())}. Abonnements (séries "
                         f"sectorielles) : {int(comp.annee.min())}–{int(comp.annee.max())} seulement, aucune valeur estimée "
                         "hors de ces années. Un taux par abonnements compte des abonnements, pas des personnes : les "
                         "mesures ne sont pas substituables.")
    else:
        src = source("Source : Banque mondiale, WDI (donnée UIT).")
    courbe = card("Part de la population utilisant Internet", graph(fig, "usage-internet"), src,
                  aide="Banque mondiale, World Development Indicators (donnée UIT), "
                       "fichier individus-utilisant-internet-de-la-population-.csv.")

    variations = card("Variation annuelle", graph(charts.barres_variation(d, hauteur=330), "variation-internet"),
                      aide=f"Taux de l'année − taux de l'année précédente. Stagnation : ±{nombre(seuil, 2)} pt ; "
                           f"tolérance : {nombre(tol, 2)} pt.")
    ep = I.episodes(d)
    if ep.empty:
        episodes = card("Épisodes", vide("Aucune variation qualifiable sur la période."), aide="Années consécutives de même phase.")
    else:
        ep_aff = ep.assign(periode=lambda x: x.debut.astype(str).where(x.debut == x.fin, x.debut.astype(str) + "–" + x.fin.astype(str)))
        ep_aff = ep_aff[["periode", "phase", "annees", "gain_pp"]].iloc[::-1].rename(columns={
            "periode": "Période", "phase": "Phase", "annees": "Ans", "gain_pp": "Gain (pts)"})
        episodes = card("Épisodes", table(ep_aff, {"Gain (pts)": 2}, page_size=12, hauteur=330),
                        aide="Années consécutives de même phase.")

    tab = d[["annee", "valeur_pct", "variation_pp", "croissance_pct", "phase"]].rename(columns={
        "annee": "Année", "valeur_pct": "Usage d'Internet (%)", "variation_pp": "Variation (pts)",
        "croissance_pct": "Croissance relative (%)", "phase": "Phase"})
    tab["Source"] = "Banque mondiale (WDI/UIT)"
    tab = tab.iloc[::-1]
    nom = f"internet_{a0}_{a1}"
    annuel = card("Données annuelles",
                  table(tab.assign(Année=tab["Année"].astype(int)),
                        {"Usage d'Internet (%)": 2, "Variation (pts)": 2, "Croissance relative (%)": 1}, page_size=8,
                        signes=("Variation (pts)", "Croissance relative (%)")),
                  aide=("Années sans valeur dans la source, non imputées : " + ", ".join(map(str, manquantes))) if manquantes else None,
                  tools=export_button(nom, tab))

    corps = [tete, usecase(cartes, courbe, grid(variations, episodes, cols="grid-3 g-2-1"), annuel,
                           note(html.B("Lecture descriptive. "), "Aucune variable explicative ni ventilation territoriale "
                                "de l'usage n'est disponible : les phases décrivent le rythme observé, sans en établir les "
                                "causes." + (" Aucune valeur n'est publiée pour 2023." if a1 >= 2023 else "")))]
    return corps, {nom: tab}


# ══ Télécommunications ════════════════════════════════════════════════════════════════════

TEL_SECTIONS = ["Concurrence", "Technologies", "Finances", "Explorateur"]
SRC_TEL = "Séries sectorielles"


def familles_telecom() -> list[str]:
    return sorted(tables()["telecom"].famille.unique())


def famille_defaut() -> str:
    fam = familles_telecom()
    return "Internet — abonnés" if "Internet — abonnés" in fam else fam[0]


def indicateurs_famille(f: I.Filtres, famille: str) -> list[str]:
    tel = tables()["telecom"]
    a0, a1 = max(f.periode[0], 2013), min(f.periode[1], 2019)
    dispo = tel[tel.annee.between(a0, a1) & (tel.famille == famille) & tel.groupe.isin(list(f.operateurs) + ["Marché", "Non précisé"])]
    return list(dict.fromkeys(dispo.libelle))


def vue_telecoms(f: I.Filtres, section: str = "Concurrence", famille: str | None = None, choix: list | None = None):
    ctx = contexte(f)
    tel_all = ctx.T["telecom"]
    a0, a1 = max(f.periode[0], 2013), min(f.periode[1], 2019)
    ops = list(f.operateurs)
    hhi_all = I.hhi_parts(tel_all).set_index("annee")
    der_all = hhi_all.iloc[-1]
    tete = entete(f"Duopole équilibré en {int(hhi_all.index[-1])} : Togocom {pct(der_all.Togocom)}, Moov "
                  f"{pct(der_all.Moov)} des abonnés mobiles. Séries disponibles de 2013 à 2019.",
                  puces_filtres(f, periode=True, operateur=True))
    if a0 > a1:
        return [tete, card(None, vide(f"Les séries télécoms couvrent 2013–2019 ; la période choisie ({f.periode[0]}–"
                                      f"{f.periode[1]}) n'en recoupe aucune année.", titre="Aucune donnée sur cette période"))], {}

    tel = tel_all[tel_all.annee.between(a0, a1)]
    S = lambda k: I.serie(tel, k)  # noqa: E731
    gsm, ca, inv = S("Le nombre total d'abonnées mobiles GSM"), S("Chiffres d'Affaires"), S("Investissement")
    hhi = hhi_all.loc[a0:a1]
    cartes = [
        kpi("Abonnés mobiles", compact(gsm.iloc[-1]),
            f"{pct(100 * (gsm.iloc[-1] / gsm.iloc[0] - 1))} depuis {gsm.index[0]}" if len(gsm) > 1 else "", SRC_TEL,
            str(int(gsm.index[-1]))),
        kpi("Chiffre d'affaires", compact(ca.iloc[-1]), "FCFA", SRC_TEL, str(int(ca.index[-1]))),
        kpi("Investissement", compact(inv.iloc[-1]), f"{pct(100 * inv.iloc[-1] / ca.iloc[-1])} du chiffre d'affaires",
            SRC_TEL, str(int(inv.index[-1]))),
        kpi("Concentration (HHI)", entier(hhi.hhi.iloc[-1]), f"Écart entre opérateurs : {nombre(hhi.ecart_pp.iloc[-1])} pts",
            "Calcul", str(int(hhi.index[-1]))),
    ]
    exports = {}
    section = section if section in TEL_SECTIONS else "Concurrence"

    if section == "Concurrence":
        pm = tel[(tel.famille == "Marché — parts") & tel.groupe.isin(ops)]
        parts = card("Parts de marché",
                     vide("Aucun opérateur sélectionné.") if pm.empty else
                     graph(charts.lignes(pm, "annee", "valeur", "groupe", T.OPERATEURS, unite="%", hauteur=330,
                                         format_y=".2f", source=SRC_TEL), "parts-de-marche"),
                     aide="Parts en abonnés mobiles (%), fichier observationdata-mesqyx. Somme = 100 chaque année.")
        h = hhi.reset_index().assign(serie="HHI")
        fig_h = charts.lignes(h, "annee", "hhi", "serie", {"HHI": T.PRIMAIRE}, hauteur=330, format_y=",.0f", fmt_fin=entier)
        fig_h.update_yaxes(range=[4990, max(5100, h.hhi.max() + 15)])
        fig_h.update_xaxes(tickvals=list(h.annee[::2]) if len(h) > 4 else list(h.annee))
        hhi_c = card("Indice HHI", graph(fig_h, "indice-hhi"),
                     aide=f"{I.FORMULES['hhi']}. Avec deux opérateurs, le minimum théorique est 5 000.")
        im = tel[(tel.famille == "Internet mobile — opérateur") & tel.groupe.isin(ops)]
        im_c = card("Abonnés à l'Internet mobile",
                    vide("Aucun opérateur sélectionné.") if im.empty else
                    graph(charts.lignes(im, "annee", "valeur", "groupe", T.OPERATEURS, hauteur=320, source=SRC_TEL),
                          "internet-mobile-operateurs"),
                    aide="Totaux par opérateur (2G + 3G + 4G), fichier observationdata-cxnvmoc.")
        rangees = [grid(parts, hhi_c, cols="grid-3 g-2-1"), im_c]

    elif section == "Technologies":
        tm = tel[(tel.famille == "Internet mobile — technologie") & tel.groupe.isin(ops)]
        if tm.empty:
            techno = card("Internet mobile par technologie", vide("Aucun opérateur sélectionné."),
                          aide="Abonnés 2G (GPRS/EDGE), 3G et 4G par opérateur.")
        else:
            manq = []
            if "Moov" in ops:
                ans = set(tm[(tm.groupe == "Moov") & (tm.technologie == "4G")].annee)
                manq = [a for a in range(a0, a1 + 1) if a not in ans]
            hd = tm.assign(hd=tm.technologie.isin(["3G", "4G"])).groupby(["groupe", "annee", "hd"]).valeur.sum().unstack()
            notes = []
            if True in hd and False in hd:
                part_hd = (100 * hd[True] / hd.sum(axis=1)).unstack(0)
                notes.append("Part du haut débit, dernière année : " + ", ".join(
                    f"{o} {pct(part_hd[o].dropna().iloc[-1])}" for o in part_hd.columns) + ".")
            if manq:
                notes.append(f"4G Moov absente de la source pour {', '.join(map(str, manq))}, non estimée.")
            techno = card("Internet mobile par technologie",
                          graph(charts.empile_technologies(tm, [o for o in C.OPERATEURS if o in ops], hauteur=360),
                                "internet-mobile-technologies"),
                          source(" ".join(notes)) if notes else None,
                          aide="Abonnés 2G (GPRS/EDGE), 3G et 4G par opérateur.")
        fx = tel[tel.famille == "Internet fixe — technologie"]
        ordre = [l for l in ["Fibre optique (FTTH)", "ADSL", "WiMAX", "EV-DO", "Offre « CAFE »", "Offre « GVA »",
                             "Offre « TEOLIS »", "Liaisons spécialisées Internet"] if l in set(fx.libelle)]
        fixe = card("Internet fixe", vide("Aucune donnée d'Internet fixe sur la période.") if fx.empty else
                    graph(charts.multiples(fx, ordre, ncol=4, hauteur=380), "internet-fixe"),
                    aide="Échelle propre à chaque panneau. Opérateur non précisé dans la source.")
        ft = S("FTTH")
        nz = ft[ft > 0]
        if nz.empty:
            fibre = card("Fibre optique", vide("Aucun abonné FTTH sur la période."))
        else:
            total = S("T abonnés Internet Fixe et Mobile (Toutes technologies)").loc[nz.index[-1]]
            fibre = card("Fibre optique",
                         kpis([kpi("Abonnés FTTH", entier(nz.iloc[-1]), f"{entier(nz.iloc[0])} en {nz.index[0]}", SRC_TEL,
                                   str(int(nz.index[-1])))]),
                         source(f"{pct(100 * nz.iloc[-1] / total, 2)} des abonnements Internet. Couverture territoriale : "
                                f"{C.NON_DISPONIBLE.lower()}."))
        rangees = [techno, grid(fixe, fibre, cols="grid-3 g-2-1")]

    elif section == "Finances":
        ca_c = card("Chiffre d'affaires (FCFA)",
                    graph(charts.colonnes(ca.index, ca.values, hauteur=300, nom="Chiffre d'affaires", unite_hover="FCFA",
                                          source=SRC_TEL), "chiffre-affaires"),
                    aide="Périmètre (opérateurs, segments) non précisé dans la source.")
        inv_c = card("Investissement (FCFA)",
                     graph(charts.colonnes(inv.index, inv.values, hauteur=300, nom="Investissement", unite_hover="FCFA",
                                           source=SRC_TEL), "investissement"),
                     aide="Non ventilé par opérateur.")
        ti = pd.DataFrame({"annee": ca.index, "valeur": 100 * inv.values / ca.values, "serie": "Taux d'investissement"}).dropna()
        ti_c = card("Taux d'investissement",
                    graph(charts.lignes(ti, "annee", "valeur", "serie", {"Taux d'investissement": T.PRIMAIRE}, unite="%",
                                        hauteur=280, format_y=".1f"), "taux-investissement"),
                    aide="Investissement ÷ chiffre d'affaires.")
        ab = S("Le nombre total d'abonnés fixe et mobile")
        cpa = ca / ab
        cpa_c = card("Chiffre d'affaires par abonnement (FCFA / an)",
                     graph(charts.colonnes(cpa.index, cpa.values, hauteur=280, format_valeur=lambda v: entier(v),
                                           nom="CA par abonnement", unite_hover="FCFA"), "ca-par-abonnement"),
                     aide="CA ÷ abonnés fixe et mobile.")
        rangees = [grid(ca_c, inv_c), grid(ti_c, cpa_c),
                   note("L'ARPU publié (≈ 3 × 10¹³ FCFA, supérieur au chiffre d'affaires total) a une unité incohérente : "
                        "il n'est pas représenté.")]

    else:  # Explorateur
        familles = sorted(tel.famille.unique())
        fam = famille if famille in familles else ("Internet — abonnés" if "Internet — abonnés" in familles else familles[0])
        dispo = tel[(tel.famille == fam) & (tel.groupe.isin(ops + ["Marché", "Non précisé"]))]
        libs = list(dict.fromkeys(dispo.libelle))
        choix = libs[:3] if choix is None else [c for c in choix if c in libs][:4]
        sel = dispo[dispo.libelle.isin(choix)]
        if sel.empty:
            corps_g = vide("Choisissez au moins un indicateur.", titre="Aucun indicateur sélectionné")
        elif sel.unite.nunique() > 1:
            corps_g = vide("Choisissez des indicateurs de même unité.", titre="Unités incompatibles")
        else:
            exclus = sel[sel.statut_qualite == "unite_incoherente"]
            sel_g = sel[sel.statut_qualite != "unite_incoherente"]
            parts_g = []
            if not exclus.empty:
                parts_g.append(source("Non représenté (unité incohérente) : " + ", ".join(exclus.libelle.unique()) + "."))
            if not sel_g.empty:
                pal = {l: T.CATEGORIELLE[i % 3] if len(set(sel_g.libelle)) > 1 else T.PRIMAIRE
                       for i, l in enumerate(dict.fromkeys(sel_g.libelle))}
                u = sel_g.unite.iloc[0]
                parts_g.append(graph(charts.lignes(sel_g, "annee", "valeur", "libelle", pal, unite=u if u == "%" else "",
                                                   hauteur=340, format_y=",.2f" if u == "%" else ",.0f"), "explorateur-telecoms"))
            corps_g = html.Div(parts_g)
        tab = sel.assign(qualite=sel.statut_qualite.map(STATUT_QUALITE_LIBELLES))[
            ["libelle", "indicateur_source", "groupe", "operateur_source", "technologie", "annee", "valeur", "unite",
             "fichier", "qualite"]]
        tab.columns = ["Indicateur", "Libellé source", "Opérateur", "Raison sociale", "Technologie", "Année", "Valeur",
                       "Unité", "Fichier", "Qualité"]
        nom = f"telecoms_{a0}_{a1}"
        exports[nom] = tab
        rangees = [card(f"Explorateur · {fam}", corps_g, sub="Quatre indicateurs au plus, de même unité."),
                   card("Valeurs sources", table(tab, {"Valeur": 2}, page_size=10, larges=("Libellé source",)),
                        tools=export_button(nom, tab))]

    rangees.append(note(html.B("Opérateurs. "), "Togo Cellulaire et Togo Telecom correspondent à Togocom ; Atlantique "
                        "Telecom à Moov. Producteur des séries non indiqué dans les fichiers."))
    return [tete, usecase(cartes, *rangees)], exports


# ══ Services financiers ═══════════════════════════════════════════════════════════════════

FOND_PLAN = "Fond de plan (internet)"
NIVEAUX_REP = {"Région": "region", "Préfecture": "prefecture", "Commune": "commune", "Canton": "canton"}


def vue_services(f: I.Filtres, vue: str = "Réseau financier", couches=("Agents MM", "Établissements"),
                 niv: str = "Préfecture", liste: str = "Établissements", recherche: str = ""):
    ctx = contexte(f)
    ag, fi = ctx.agents_geo, ctx.finance_geo
    vue = vue or "Réseau financier"
    couches = list(couches or [])
    niv = niv if niv in NIVEAUX_REP else "Préfecture"
    tete = entete(f"{entier(len(ag))} agents mobile money et {entier(len(fi))} établissements financiers, positionnés par GPS.",
                  puces_filtres(f, geo=True, operateur=True, etablissements=True))

    communes_ag = ag.commune.nunique()
    communes_fi = fi.commune.nunique()
    _pc = ctx.T["pop_commune"].assign(commune=lambda d: d.communes_bdd.str.split("|")).explode("commune")
    n_communes = len(I.filtrer_geo(_pc, f))
    jr = fi[fi.jours_renseignes]
    cartes = [
        kpi("Agents mobile money", entier(len(ag)),
            f"{pct(100 * (ag.classe_operateur == 'Moov + Togocom').mean())} servent les deux opérateurs" if len(ag)
            else "Aucun dans la sélection", "Géoportail PRISE", "2021/22"),
        kpi("Établissements financiers", entier(len(fi)),
            ", ".join(f"{entier(v)} {k.lower()}" for k, v in fi.categorie.value_counts().items()) or "Aucun dans la sélection",
            "Géoportail, extraction 01/2025"),
        kpi("Communes avec établissement", f"{communes_fi}", f"{communes_ag} avec au moins un agent", "Calcul",
            unite=f"sur {n_communes}"),
        kpi("Ouverts le samedi", pct(100 * jr.ouvert_samedi.mean()) if len(jr) else "—",
            "des établissements" if len(jr) else "Jours non renseignés", "Champ etab_jour"),
    ]

    # Carte multicouche
    gj = geo("prefectures")
    fond_plan = FOND_PLAN in couches
    fig = charts.carte(hauteur=640, lat=pd.concat([ag.lat, fi.lat]) if f.geo_actif else None,
                       lon=pd.concat([ag.lon, fi.lon]) if f.geo_actif else None, fond_plan=fond_plan)
    rien = True
    notes = []
    if "Population" not in couches and not fond_plan:
        charts.fond_territoire(fig, gj)
    if "Population" in couches:
        if gj is None:
            notes.append("Contours préfectoraux absents : couche population indisponible.")
        else:
            pp_ = ctx.pop["prefecture"]
            per = I.perimetre(f, ctx.pop)["prefecture"]
            pp_ = pp_ if per is None else pp_[pp_.prefecture.isin(per)]
            charts.couche_choroplethe(fig, gj, pp_, "prefecture", "population", "Population 2022", T.RAMPE_SABLE,
                                      [f"<b>{r.prefecture}</b> ({r.region})<br>Population 2022 : {entier(r.population)}"
                                       for r in pp_.itertuples()], opacite=0.6 if fond_plan else 0.95)
            rien = False
    charts.contours_regions(fig, geo("regions"))
    if "Agents MM" in couches and not ag.empty:
        rien = False
        hov = ("<b>Agent MM</b> · " + ag.classe_operateur + "<br>" + ag.commune + " — " + ag.canton
               + "<br>Établissement le plus proche : "
               + ag.dist_min_km.map(lambda v: f"{nombre(v, 1)} km" if pd.notna(v) else "—")).tolist()
        if vue == "Densité":
            charts.couche_densite(fig, ag, rayon=7)
        elif vue == "Opérateurs":
            for cl in C.OP_CLASSES:
                sub = ag[ag.classe_operateur == cl]
                if not sub.empty:
                    charts.couche_points(fig, sub, f"{cl} ({entier(len(sub))})", T.OPERATEURS[cl], 5, 0.75,
                                         [h for h, m in zip(hov, ag.classe_operateur == cl) if m])
        else:
            charts.couche_points(fig, ag, f"Agents MM ({entier(len(ag))})", "#7A8783", 4, 0.35, hov)
    if "Établissements" in couches and not fi.empty and vue == "Densité":
        rien = False
        charts.couche_points(fig, fi, f"Établissements ({entier(len(fi))})", T.INK, 6, 0.85,
                             ("<b>" + fi.nom + "</b><br>" + fi.categorie + " · " + fi.commune).tolist())
    elif "Établissements" in couches and not fi.empty and vue != "Opérateurs":
        rien = False
        carte_cat = fi.categorie.replace({"Micro-finance": "Micro-finance et mutuelles", "Mutuelle": "Micro-finance et mutuelles"})
        for cat, coul in T.CATEGORIES_CARTE.items():
            sub = fi[carte_cat == cat]
            if sub.empty:
                continue
            hov = ("<b>" + sub.nom + "</b><br>" + sub.categorie + " · statut : " + sub.statut_source + "<br>" + sub.localite
                   + ", " + sub.commune + "<br>Ouverture : " + sub.jours_ouverture).tolist()
            charts.couche_points(fig, sub, f"{cat} ({entier(len(sub))})", coul, 9, 0.95, hov)
    notes.append("Agents : géoportail PRISE 2021/22. Établissements : géoportail, extraction 01/2025."
                 + (" En vue « Opérateurs », les établissements sont masqués." if vue == "Opérateurs" else "")
                 + (" Zones indigo : concentration des agents MM ; points noirs : établissements." if vue == "Densité" else ""))
    couches = [c for c in couches if c != FOND_PLAN]
    carte = card("Points de service", vide("Activez une couche ou élargissez les filtres.", titre="Carte vide") if rien
                 else graph(fig, "carte-points-de-service"), source(" ".join(notes)),
                 sub=f"Affichage : {vue.lower()} · couches : {', '.join(couches) or 'aucune'}.")

    # Répartitions
    if fi.empty:
        cat = card("Par catégorie", vide("Aucun établissement dans la sélection."),
                   aide="Établissements, selon la catégorie déclarée dans la source.")
    else:
        vc = fi.categorie.value_counts().reindex([c for c in C.FIN_CATEGORIES if c in f.categories]).fillna(0)
        cat = card("Par catégorie", graph(charts.barres_h(vc.index, vc.values, texte=[entier(v) for v in vc.values], hauteur=240,
                                                          hover=[f"<b>{k}</b><br>{entier(v)} établissements" for k, v in vc.items()]),
                                          "etablissements-categorie"),
                   aide="Établissements, selon la catégorie déclarée dans la source.")
    if ag.empty:
        opc = card("Par opérateur", vide("Aucun agent dans la sélection."),
                   aide="Agents mobile money selon l'opérateur servi ; un agent peut servir les deux.")
    else:
        vc = ag.classe_operateur.value_counts().reindex(C.OP_CLASSES).dropna()
        opc = card("Par opérateur", graph(charts.barres_h(vc.index, vc.values, texte=[entier(v) for v in vc.values], hauteur=240,
                                                          hover=[f"<b>{k}</b><br>{entier(v)} agents" for k, v in vc.items()]),
                                          "agents-operateur"),
                   aide="Agents mobile money selon l'opérateur servi ; un agent peut servir les deux.")
    aide_j = "Part des établissements dont les jours d'ouverture sont renseignés. Horaires : non disponibles."
    if jr.empty:
        jours = card("Ouverture le samedi", vide("Jours d'ouverture non renseignés."), aide=aide_j)
    else:
        dj = (jr.assign(samedi=np.where(jr.ouvert_samedi, "Ouvert", "Fermé"))
                .groupby(["categorie", "samedi"]).size().rename("n").reset_index())
        jours = card("Ouverture le samedi",
                     graph(charts.barres_100(dj, "categorie", "samedi", "n", {"Ouvert": T.PRIMAIRE, "Fermé": T.AXIS},
                                             ["Ouvert", "Fermé"], hauteur=240), "ouverture-samedi"), aide=aide_j)

    exports = {}
    col = NIVEAUX_REP[niv]
    niveaux = ["region", "prefecture", "commune", "canton"]
    cles = niveaux[: niveaux.index(col) + 1]
    rep = ag.groupby(cles).size().rename("Agents MM").to_frame()
    if not fi.empty:
        rep = rep.join(fi.pivot_table(index=cles, columns="categorie", values="etab_id", aggfunc="size", fill_value=0),
                       how="outer")
    rep = rep.fillna(0).astype(int).reset_index()
    aide_r = "Comptages bruts. Les ratios par habitant figurent dans l'onglet « Inclusion »."
    if rep.empty:
        repart = card("Répartition territoriale", vide("Aucun point de service dans la sélection."), aide=aide_r,
                      sub=f"Niveau : {niv.lower()}.")
    else:
        cats = [c for c in C.FIN_CATEGORIES if c in rep.columns]
        rep["Établissements"] = rep[cats].sum(axis=1) if cats else 0
        rep = rep.rename(columns={"region": "Région", "prefecture": "Préfecture", "commune": "Commune", "canton": "Canton"})
        rep = rep.sort_values("Agents MM", ascending=False)
        nom = f"repartition_{col}"
        exports[nom] = rep
        repart = card("Répartition territoriale", table(rep, page_size=12),
                      source("Seuls les cantons contenant au moins un point apparaissent.") if niv == "Canton" else None,
                      aide=aide_r, sub=f"Niveau : {niv.lower()}.", tools=export_button(nom, rep))

    # Listes
    if liste == "Agents mobile money":
        ta = ag[["agent_id", "classe_operateur", "operateur_source", "region", "prefecture", "commune", "canton",
                 "dist_min_km", "lat", "lon"]].rename(columns={
            "agent_id": "Identifiant (FID)", "classe_operateur": "Opérateurs servis", "operateur_source": "Opérateur (source)",
            "region": "Région", "prefecture": "Préfecture", "commune": "Commune", "canton": "Canton",
            "dist_min_km": "Établissement le plus proche (km)", "lat": "Latitude", "lon": "Longitude"})
        exports["agents_mobile_money_filtres"] = ta
        lst = card("Agents mobile money", source(f"{entier(len(ta))} agents : aperçu des 500 premiers, export complet."),
                   table(ta.head(500), {"Établissement le plus proche (km)": 2, "Latitude": 5, "Longitude": 5}, page_size=10),
                   tools=export_button("agents_mobile_money_filtres", ta))
    else:
        tf = fi[["nom", "categorie", "statut_source", "statut_groupe", "region", "prefecture", "commune", "canton",
                 "localite", "jours_ouverture", "lat", "lon"]].rename(columns={
            "nom": "Nom", "categorie": "Catégorie", "statut_source": "Statut (source)", "statut_groupe": "Statut (regroupé)",
            "region": "Région", "prefecture": "Préfecture", "commune": "Commune", "canton": "Canton", "localite": "Localité",
            "jours_ouverture": "Jours d'ouverture", "lat": "Latitude", "lon": "Longitude"})
        if recherche:
            m = tf[["Nom", "Localité", "Commune"]].apply(lambda s: s.str.contains(recherche, case=False, na=False, regex=False)).any(axis=1)
            tf = tf[m]
        exports["etablissements_financiers_filtres"] = tf
        lst = card("Établissements financiers",
                   vide("Aucun établissement ne correspond.", titre="Aucun résultat") if tf.empty else
                   table(tf, {"Latitude": 5, "Longitude": 5}, page_size=10, larges=("Nom",)),
                   sub=f"Recherche : « {recherche} »." if recherche else None,
                   tools=export_button("etablissements_financiers_filtres", tf))

    corps = [tete, usecase(cartes, carte, grid(cat, opc, jours, cols="grid-3"), repart, lst,
                           note(html.B("Rattachements. "), "Région, préfecture et commune sont celles déclarées dans la "
                                "source (concordantes avec la position GPS pour 98,4 % des agents et 99,2 % des "
                                "établissements)."))]
    return corps, exports


# ══ Inclusion territoriale ════════════════════════════════════════════════════════════════

INDICATEURS_INCL = {
    "score": "Rang moyen de sous-desserte",
    "hab_par_etab": "Habitants par établissement",
    "hab_par_agent": "Habitants par agent MM",
    "dist_mediane_km": "Distance médiane au premier établissement",
    "part_eloignes_pct": f"Agents à plus de {C.SEUIL_ELOIGNEMENT_KM} km d'un établissement",
    "agents_par_etab": "Agents MM par établissement",
}
FORMAT_INCL = {"score": lambda v: nombre(v, 2), "hab_par_etab": entier, "hab_par_agent": entier, "dist_mediane_km": km,
               "part_eloignes_pct": lambda v: pct(v, 0), "agents_par_etab": lambda v: nombre(v, 1)}
NIVEAUX_INCL = {"Région": "region", "Préfecture": "prefecture", "Commune": "commune"}


def nb_territoires(f: I.Filtres, niveau_lib: str) -> int:
    return len(table_territoriale(NIVEAUX_INCL.get(niveau_lib, "prefecture"), f))


def vue_inclusion(f: I.Filtres, niveau_lib: str = "Préfecture", critere: str = "score", top_n: int | None = None):
    ctx = contexte(f)
    niveau_lib = niveau_lib if niveau_lib in NIVEAUX_INCL else "Préfecture"
    critere = critere if critere in INDICATEURS_INCL else "score"
    niveau = NIVEAUX_INCL[niveau_lib]
    com_all = ctx.territoire("commune")
    mm_seul = com_all[com_all.statut_couverture == I.STATUT_MM_SEUL]
    tete = entete(f"{len(mm_seul)} communes ({entier(mm_seul.population.sum())} habitants) n'ont que des agents mobile "
                  "money, sans établissement financier recensé." if len(mm_seul) else
                  "Toutes les communes du périmètre comptent un établissement recensé.",
                  puces_filtres(f, geo=True, operateur=True, etablissements=True))
    t = ctx.territoire(niveau)
    if t.empty:
        return [tete, card(None, vide("Aucun territoire ne correspond aux filtres.", titre="Aucun territoire"))], {}
    top_n = len(t) if len(t) <= 3 else max(3, min(int(top_n or min(15, len(t))), min(40, len(t))))

    nat = I.synthese_nationale(ctx.agents_geo, ctx.finance_geo, ctx.pop_total)
    sans = t[(t.etablissements == 0) & (t.agents > 0)]
    cartes = [
        kpi("Habitants par agent MM", entier(nat["hab_par_agent"]), f"{entier(nat['agents'])} agents", "RGPH-5 ÷ PRISE", "2022"),
        kpi("Habitants par établissement", entier(nat["hab_par_etab"]), f"{entier(nat['etablissements'])} établissements",
            "RGPH-5 ÷ géoportail", "2022"),
        kpi(f"Agents à plus de {C.SEUIL_ELOIGNEMENT_KM} km", pct(nat["part_eloignes_pct"]),
            f"Distance médiane : {nombre(nat['dist_mediane_km'], 2)} km", "Vol d'oiseau"),
        kpi(f"{niveau_lib}s sans établissement", f"{len(sans)}", f"{entier(sans.population.sum())} habitants", "Calcul",
            ton="alert" if len(sans) else "", unite=f"sur {len(t)}"),
    ]

    ratio = critere in ("hab_par_etab", "agents_par_etab")
    t_rank = t.assign(_v=t[critere].where(~(ratio & (t.etablissements == 0)), np.inf))
    t_rank = t_rank.sort_values("_v", ascending=False, na_position="last")

    # Carte
    aide_c = (f"{I.FORMULES.get(critere, '')}. Sources : RGPH-5 2022, PRISE 2021/22, géoportail 01/2025, contours OCHA (Défi 1)."
              + (" Contours communaux absents : points réels des agents." if niveau == "commune" else ""))
    sous_c = ("Plus foncé : moins bien desservi. Rouge : aucun établissement." if niveau != "commune" else
              "Agents MM ; en rouge, ceux des communes sans établissement.")
    gj = geo("prefectures" if niveau == "prefecture" else "regions")
    if niveau == "commune":
        ag = ctx.agents_geo.merge(t[["territoire", "statut_couverture"]], left_on="unite_commune", right_on="territoire",
                                  how="inner")
        fig = charts.carte(hauteur=560, lat=ag.lat if f.geo_actif else None, lon=ag.lon if f.geo_actif else None)
        charts.fond_territoire(fig, geo("prefectures"))
        charts.contours_regions(fig, geo("regions"))
        for stt, coul, lib, taille, op in [(I.STATUT_MM_ET_ETAB, "#A7B3AE", "Commune avec établissement", 4, 0.35),
                                           (I.STATUT_MM_SEUL, T.CRITIQUE, "Commune sans établissement", 5, 0.9)]:
            sub = ag[ag.statut_couverture == stt]
            if not sub.empty:
                charts.couche_points(fig, sub, f"{lib} ({entier(len(sub))} agents)", coul, taille, op,
                                     ("<b>" + sub.unite_commune + "</b><br>" + stt + "<br>Établissement le plus proche : "
                                      + sub.dist_min_km.map(km)).tolist())
        fe = ctx.finance_geo
        if not fe.empty:
            charts.couche_points(fig, fe, f"Établissements ({entier(len(fe))})", T.PRIMAIRE, 6, 0.9,
                                 ("<b>" + fe.nom + "</b><br>" + fe.categorie + " · " + fe.commune).tolist())
        carte = card(INDICATEURS_INCL[critere], graph(fig, "carte-communes"), sub=sous_c, aide=aide_c)
    elif gj is None:
        carte = card(INDICATEURS_INCL[critere], vide("Contours absents : carte indisponible."), sub=sous_c, aide=aide_c)
    else:
        cle = "prefecture" if niveau == "prefecture" else "region"
        avec = t[~(ratio & (t.etablissements == 0)) & t[critere].notna()]
        fig = charts.carte(hauteur=560)
        if not avec.empty:
            charts.couche_choroplethe(
                fig, gj, avec.drop(columns=[cle], errors="ignore").rename(columns={"territoire": cle}), cle, critere,
                INDICATEURS_INCL[critere][:28], T.RAMPE_CHAUDE[:7],
                [f"<b>{r.territoire}</b><br>{INDICATEURS_INCL[critere]} : <b>{FORMAT_INCL[critere](getattr(r, critere))}</b>"
                 f"<br>Population : {entier(r.population)} · agents : {entier(r.agents)} · établissements : {entier(r.etablissements)}"
                 for r in avec.itertuples()], fmt_barre=",.2f" if critere == "score" else ",.0f")
        vides = t[t.etablissements == 0]
        if not vides.empty:
            fig.add_trace(go.Choroplethmap(
                geojson=gj, locations=vides.territoire, z=[1] * len(vides), featureidkey=f"properties.{cle}",
                colorscale=[[0, T.CRITIQUE], [1, T.CRITIQUE]], showscale=False,
                marker=dict(opacity=0.85, line=dict(color="#fff", width=1)),
                hovertext=[f"<b>{r.territoire}</b><br>Aucun établissement recensé<br>{entier(r.agents)} agents MM · "
                           f"{entier(r.population)} hab." for r in vides.itertuples()],
                hovertemplate="%{hovertext}<extra></extra>"))
        if niveau == "prefecture":
            charts.contours_regions(fig, geo("regions"))
        if f.geo_actif and not ctx.agents_geo.empty:
            charts.recadrer(fig, ctx.agents_geo.lat, ctx.agents_geo.lon, 560)
        carte = card(INDICATEURS_INCL[critere], graph(fig, "carte-inclusion"), sub=sous_c, aide=aide_c)

    # Classement
    sans_crit = t_rank[np.isinf(t_rank._v)]
    enfants = []
    if ratio and not sans_crit.empty:
        enfants.append(html.Div([html.B(f"Sans établissement ({len(sans_crit)})"), ", placés en tête : "
                                 + ", ".join(r.territoire for r in sans_crit.head(10).itertuples())
                                 + (" …" if len(sans_crit) > 10 else "") + "."], className="callout alert"))
    tr = t_rank[np.isfinite(t_rank._v) & t_rank._v.notna()].head(max(0, top_n - (len(sans_crit) if ratio else 0)))
    if tr.empty:
        enfants.append(vide("Indicateur non calculable pour les territoires restants."))
    else:
        labels = [f"{r.territoire}" + (f" · {r.prefecture}" if niveau == "commune" else "") for r in tr.itertuples()]
        enfants.append(graph(charts.barres_h(
            labels, tr[critere], texte=[FORMAT_INCL[critere](v) for v in tr[critere]],
            hover=[f"<b>{r.territoire}</b> ({r.region})<br>{INDICATEURS_INCL[critere]} : {FORMAT_INCL[critere](getattr(r, critere))}"
                   f"<br>Hab./agent : {entier(r.hab_par_agent)} · Hab./établissement : "
                   f"{entier(r.hab_par_etab) if r.etablissements else 'aucun'}"
                   f"<br>Distance médiane : {km(r.dist_mediane_km)} · Agents > {C.SEUIL_ELOIGNEMENT_KM} km : {pct(r.part_eloignes_pct, 0)}"
                   for r in tr.itertuples()], max_px=18), "classement-territoires"))
    classement = card(f"Les {min(top_n, len(t_rank))} moins bien desservis", *enfants,
                      aide=I.FORMULES["score"] + ". Synthèse descriptive, sans pondération." if critere == "score"
                      else I.FORMULES.get(critere, ""))

    # Matrice
    aide_m = (f"Couleur : rang centile parmi les {len(t)} {niveau_lib.lower()}s (1 = moins bien desservi). "
              "Texte : valeur observée. Sans établissement : rang le plus défavorable.")
    cols = [c for c in I.INDICATEURS_SOUS_DESSERTE if f"rang_{c}" in t]
    if len(t) < 3 or not cols:
        matrice = card("Matrice des inégalités", vide("Au moins trois territoires sont nécessaires.", titre="Données insuffisantes"),
                       aide=aide_m)
    else:
        m = t.sort_values("score", ascending=False).head(top_n)
        noms = [f"{r.territoire}" + (f" ({r.prefecture})" if niveau == "commune" else "") for r in m.itertuples()]
        lib_col = {"hab_par_agent": "Hab. / agent MM", "hab_par_etab": "Hab. / établissement", "dist_mediane_km": "Distance médiane",
                   "part_eloignes_pct": f"Agents > {C.SEUIL_ELOIGNEMENT_KM} km", "score": "Rang moyen"}
        rangs = pd.DataFrame({lib_col[c]: m[f"rang_{c}"].values for c in cols}, index=noms)
        rangs[lib_col["score"]] = m.score.values
        txt = pd.DataFrame({lib_col[c]: [("aucun" if (c == "hab_par_etab" and e == 0) else FORMAT_INCL[c](v))
                                         for v, e in zip(m[c], m.etablissements)] for c in cols}, index=noms)
        txt[lib_col["score"]] = [nombre(v, 2) for v in m.score]
        hov = pd.DataFrame({k: [f"<b>{n}</b><br>{k} : {x}<br>Rang centile : {nombre(r, 2)}" for n, x, r in
                                zip(noms, txt[k], rangs[k])] for k in rangs.columns}, index=noms)
        matrice = card("Matrice des inégalités", graph(charts.matrice(rangs, txt, hov), "matrice-inegalites"),
                       sub=f"Les {min(top_n, len(t))} {niveau_lib.lower()}s au rang moyen le plus défavorable.", aide=aide_m)

    # Distance et cantons
    exports = {}
    aide_d = ("Distance à vol d'oiseau de chaque agent à l'établissement sélectionné le plus proche. "
              "Ni réseau routier, ni établissements hors frontière.")
    b = I.bandes_distance(ctx.agents_geo)
    distance = card("Distance au premier établissement", vide("Distance non calculable avec la sélection.") if b.empty else
                    graph(charts.barres_ordinales(b.bande, b.agents, [f"{pct(p, 1)}" for p in b.part_pct], hauteur=280,
                                                  couleurs=T.RAMPE_CHAUDE[2:7],
                                                  hover=[f"<b>{r.bande}</b><br>{entier(r.agents)} agents ({pct(r.part_pct)})"
                                                         for r in b.itertuples()]), "distance-etablissement"),
                    aide=aide_d)
    aide_ca = ("Comptages sans population : les cantons ne s'apparient pas de façon fiable au recensement. "
               "Seuls les cantons contenant au moins un point sont observables.")
    pc = I.presence_canton(ctx.agents, ctx.finance, f)
    if pc.empty:
        cantons = card("Cantons", vide("Aucun canton avec point de service."), aide=aide_ca)
    else:
        vc = pc.statut_couverture.value_counts().reindex([I.STATUT_MM_ET_ETAB, I.STATUT_MM_SEUL, I.STATUT_ETAB_SEUL]).fillna(0).astype(int)
        coul = {I.STATUT_MM_ET_ETAB: T.PRIMAIRE, I.STATUT_MM_SEUL: T.CRITIQUE, I.STATUT_ETAB_SEUL: T.PRIMAIRE_CLAIR}
        pc_exp = pc.rename(columns={"region": "Région", "prefecture": "Préfecture", "commune": "Commune", "canton": "Canton",
                                    "agents": "Agents MM", "etablissements": "Établissements",
                                    "statut_couverture": "Situation observée"})
        exports["presence_cantons"] = pc_exp
        cantons = card("Cantons", graph(charts.barres_h(
            ["Agents et établissement", "Agents seulement", "Établissement seulement"], vc.values,
            [coul[k] for k in vc.index], hauteur=190, texte=[f"{entier(v)} · {pct(100 * v / vc.sum(), 0)}" for v in vc.values],
            hover=[f"<b>{k}</b><br>{entier(v)} cantons" for k, v in vc.items()]), "cantons"),
            aide=aide_ca, tools=export_button("presence_cantons", pc_exp))

    cols_t = ["territoire"] + (["region"] if niveau != "region" else []) + (["prefecture"] if niveau == "commune" else []) + [
        "population", "agents", "etablissements", "hab_par_agent", "hab_par_etab", "agents_10k", "etab_100k",
        "agents_par_etab", "dist_mediane_km", "part_eloignes_pct", "score", "statut_couverture"]
    tab = t_rank[cols_t].rename(columns={"territoire": niveau_lib, "region": "Région", "prefecture": "Préfecture",
                                         **{k: I.LIBELLES.get(k, k) for k in cols_t if k not in ("territoire", "region", "prefecture")},
                                         "statut_couverture": "Situation observée"})
    L = I.LIBELLES
    nom = f"inclusion_{niveau}"
    exports[nom] = tab
    tous = card(f"Tous les indicateurs par {niveau_lib.lower()}",
                table(tab, {L["agents_10k"]: 1, L["etab_100k"]: 1, L["agents_par_etab"]: 1, L["dist_mediane_km"]: 2,
                            L["part_eloignes_pct"]: 1, L["score"]: 2}, page_size=12, larges=("Situation observée",)),
                tools=export_button(nom, tab))

    corps = [tete, usecase(cartes, grid(carte, classement, cols="grid-2"), matrice,
                           grid(distance, cantons, cols="grid-3 g-2-1"), tous,
                           note(html.B("Absence dans les données ≠ absence réelle. "), "« Sans établissement » signifie "
                                "qu'aucun établissement n'est recensé dans le fichier fourni. Le canton n'est pas utilisé "
                                "comme dénominateur (appariement non fiable)."))]
    return corps, exports


# ══ Recommandations ═══════════════════════════════════════════════════════════════════════

PRIORITES = list(R.PRIORITES.values())


def vue_recommandations(f: I.Filtres, niveau_lib: str = "Commune", prio_sel=tuple(PRIORITES)):
    ctx = contexte(f)
    niveau_lib = niveau_lib if niveau_lib in ("Commune", "Préfecture") else "Commune"
    niveau = {"Commune": "commune", "Préfecture": "prefecture"}[niveau_lib]
    nat = I.synthese_nationale(ctx.agents, ctx.finance, int(ctx.T["pop_commune"].population.sum()))
    reco = R.generer(ctx.territoire(niveau), niveau, nat["hab_par_agent"], nat["hab_par_etab"])
    n1 = int((reco.priorite == "Priorité 1").sum()) if not reco.empty else 0
    tete = entete(f"{len(reco)} {niveau_lib.lower()}s ciblées, dont {n1} en priorité 1. Chaque action découle d'un constat "
                  "mesuré et se chiffre par l'écart à la référence nationale." if len(reco) else
                  "Aucun territoire ne remplit les critères.",
                  puces_filtres(f, geo=True, operateur=True, etablissements=True))
    criteres = card("Critères", html_table([(k, R.CRITERES[k], R.REGLES[k]) for k in R.CRITERES], ["Critère", "Libellé", "Règle"]),
                    source(f"Référence nationale : {entier(nat['hab_par_agent'])} habitants par agent, "
                           f"{entier(nat['hab_par_etab'])} par établissement. Priorité = nombre de critères remplis "
                           "(3 → priorité 1). Agents à recruter = arrondi supérieur de (population ÷ référence) − agents "
                           "recensés : un écart mesuré, pas une prévision."))
    if reco.empty:
        return [tete, card(None, vide("Aucun territoire du périmètre ne remplit au moins un critère.",
                                      titre="Aucune recommandation")), criteres], {}

    r = reco[reco.priorite.isin(list(prio_sel or []))]
    cartes = [
        kpi("Priorité 1", entier((reco.priorite == "Priorité 1").sum()), "3 critères remplis", ton="alert"),
        kpi("Priorité 2", entier((reco.priorite == "Priorité 2").sum()), "2 critères remplis"),
        kpi("Agents à recruter", entier(reco.agents_manquants.sum()),
            f"{pct(100 * reco.agents_manquants.sum() / max(len(ctx.agents), 1))} du réseau · "
            f"{entier(reco.criteres.str.contains('A').sum())} points formels à ouvrir", "Écart à la référence"),
        kpi("Population concernée", entier(reco.population.sum()),
            f"{pct(100 * reco.population.sum() / max(ctx.pop_total, 1))} du périmètre", "RGPH-5", "2022"),
    ]
    rangees = []
    exports = {}
    if r.empty:
        rangees.append(card(None, vide("Aucune recommandation pour les priorités choisies.", titre="Sélection vide")))
    else:
        fiches = []
        for _, x in r.head(6).iterrows():
            p = {"Priorité 1": "p1", "Priorité 2": "p2", "Priorité 3": "p3"}[x.priorite]
            loc = f"{x.prefecture}, {x.region}" if niveau == "commune" else x.region
            fiches.append(html.Div([
                html.Div([html.Div([html.Div(x.territoire, className="reco-terr"), html.Div(loc, className="reco-loc")]),
                          html.Span(x.priorite, className=f"prio {p}")], className="reco-head"),
                html.Div([html.Span([html.B(entier(x.population)), " hab."]), html.Span([html.B(entier(x.agents)), " agents"]),
                          html.Span([html.B(entier(x.etablissements)), " établ."]),
                          html.Span([html.B(km(x.dist_mediane_km)), " méd."])], className="reco-stats"),
                html.Div([html.Span("Constats", className="k"), html.Ul([html.Li(c) for c in x.constats_courts.split(" | ")])],
                         className="reco-row"),
                html.Div([html.Span("Actions", className="k"), html.Ul([html.Li(a) for a in x.action_chiffree.split(" | ")])],
                         className="reco-row"),
                html.Div([html.Span("Cible", className="k"), x.cible.replace(" | ", " ; ")], className="reco-row"),
            ], className="reco"))
        rangees.append(card("Territoires prioritaires", html.Div(fiches, className="reco-list"),
                            sub=f"Les {len(fiches)} premiers, par nombre de critères puis population."))
        if niveau == "commune":
            agg = r.groupby(["prefecture", "priorite"]).size().unstack(fill_value=0)
            agg = agg.reindex(columns=[p for p in PRIORITES if p in agg.columns])
            agg = agg.assign(_t=agg.sum(axis=1)).sort_values("_t", ascending=False).drop(columns="_t").head(15)
            fig = go.Figure()
            coul = {"Priorité 1": T.CRITIQUE, "Priorité 2": T.PRIMAIRE, "Priorité 3": T.PRIMAIRE_CLAIR}
            for p in agg.columns:
                fig.add_trace(go.Bar(y=agg.index, x=agg[p], name=p, orientation="h", marker_color=coul[p],
                                     marker_line=dict(color="#fff", width=2),
                                     hovertemplate="<b>%{y}</b> · " + p + " : %{x} commune(s)<extra></extra>"))
            charts._base(fig, max(220, 26 * len(agg) + 70), marges=(8, 8, 40, 8))
            fig.update_layout(barmode="stack", bargap=charts._bargap(len(agg), 26 * len(agg), 18), barcornerradius=0)
            fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=T.INK_2, size=12))
            fig.update_xaxes(showgrid=True, gridcolor=T.GRID, dtick=1)
            rangees.append(grid(card("Communes ciblées par préfecture", graph(fig, "communes-ciblees-prefecture")), criteres,
                                cols="grid-2"))
        else:
            rangees.append(criteres)
        tab = r[["priorite", "territoire", "prefecture", "region", "population", "criteres_libelles", "probleme",
                 "indicateurs", "agents_manquants", "action", "impact", "sources"]].rename(columns={
            "agents_manquants": "Agents à recruter", "priorite": "Priorité", "territoire": niveau_lib,
            "prefecture": "Préfecture", "region": "Région", "population": "Population",
            "criteres_libelles": "Critères remplis", "probleme": "Problème observé", "indicateurs": "Indicateurs",
            "action": "Action proposée", "impact": "Impact attendu", "sources": "Sources"})
        if niveau == "prefecture":
            tab = tab.drop(columns=["Préfecture"])
        nom = f"recommandations_{niveau}"
        exports[nom] = tab
        rangees.append(card("Liste complète", table(tab.drop(columns=["Indicateurs", "Sources"]), page_size=8,
                                                    larges=("Problème observé", "Action proposée", "Critères remplis",
                                                            "Impact attendu"), large_px=320),
                            source("Indicateurs détaillés et sources de chaque ligne : dans l'export CSV."),
                            aide="Sources : RGPH-5 2022, géoportail PRISE 2021/22, géoportail (extraction 01/2025).",
                            tools=export_button(nom, tab)))
    if r.empty:
        rangees.append(criteres)
    rangees.append(note(html.B("Portée. "), "Les priorités reposent sur les points de service recensés. Ni la demande, ni "
                        "l'usage réel du mobile money, ni la rentabilité ne sont mesurés : une vérification de terrain "
                        "précède toute décision."))
    return [tete, usecase(cartes, *rangees)], exports


# ══ Méthodologie ══════════════════════════════════════════════════════════════════════════

METHODO_SECTIONS = ["Sources", "Formules", "Jointures", "Contrôles", "Qualité", "Dictionnaire", "Champs absents", "Limites"]

DEFINITIONS = [
    ("Établissement financier", "enregistrement du fichier établissements (un point de service physique). Catégories : "
     "banque, micro-finance, mutuelle, assurance (déclarées). Par défaut, le tableau de bord retient les établissements de "
     "dépôt et de crédit (banques, micro-finance, mutuelles) ; les assurances sont activables. Le nombre de guichets par "
     "établissement n'est pas disponible."),
    ("Statut", "« En activité » = Utilisé ; « Déclaré non opérationnel » = Fermé, En construction, Inachevé, Abandonné, "
     "En réfection, Sans local ; les autres valeurs (Néant, Nsp, N/a, Autre, Location) sont « non renseigné ou ambigu ». "
     "Par défaut : en activité + non renseigné."),
    ("Agent mobile money", "point de service du fichier agents. « Moov, Togocom » = agent servant les deux opérateurs ; "
     "« Nsp » = opérateur non renseigné."),
    ("Distance", "grand cercle (haversine) entre un agent et l'établissement sélectionné le plus proche ; pas de temps de trajet."),
    ("Rang moyen de sous-desserte", "moyenne simple de rangs centiles ; synthèse descriptive, sans pondération ni "
     "prétention causale."),
    ("Phases de l'usage d'Internet", "seuils modifiables dans l'onglet ; recul (< −seuil), stagnation (|Δ| ≤ seuil), "
     "accélération (Δ > Δ précédente + tolérance), rythme constant, progression ralentie."),
    ("Recommandations", "critères A–D ci-dessous ; priorité = nombre de critères remplis."),
]

JOINTURES = pd.DataFrame([
    {"Jointure": "Agents / établissements ↔ population (région, préfecture)", "Clé": "Noms normalisés (sans accents) + alias « TOTOAL AVE » → Avé",
     "Statut": "Réalisée", "Couverture": "5/5 régions · 39/39 préfectures", "Justification": "Hiérarchie RGPH-5 reconstruite par sommes exactes ; Grand Lomé (DAGL) rattaché à Maritime comme dans PRISE"},
    {"Jointure": "Agents / établissements ↔ population (commune)", "Clé": "Rang de la commune dans sa préfecture, contrôlé par le numéro du libellé",
     "Statut": "Réalisée", "Couverture": "117 communes → 116 unités", "Justification": "Danyi 1 + Danyi 2 fusionnées dans la source ; 2 libellés corrigés (Amou 3, Est-Mono 3) ; « BINAH2 » normalisé"},
    {"Jointure": "Agents / établissements ↔ population (canton)", "Clé": "Nom de canton",
     "Statut": "Non réalisée", "Couverture": "Appariement partiel, non fiable", "Justification": "Orthographes divergentes (Komah / Sokodè (Komah)…), cantons RGPH absents de PRISE, quartiers du Grand Lomé ≠ cantons PRISE"},
    {"Jointure": "Agents ↔ établissements (distance)", "Clé": "Coordonnées GPS", "Statut": "Réalisée",
     "Couverture": "19 788 agents × 738 établissements", "Justification": "Plus proche voisin (BallTree haversine) par catégorie × statut"},
    {"Jointure": "Points ↔ contours préfectoraux", "Clé": "Point dans polygone", "Statut": "Contrôle uniquement",
     "Couverture": "98,4 % (agents) · 99,2 % (établissements) concordants", "Justification": "Écarts en limite de préfecture ; l'attribut déclaré fait foi"},
    {"Jointure": "Séries télécoms ↔ agents mobile money", "Clé": "Opérateur", "Statut": "Correspondance nominative seulement",
     "Couverture": "Togo Cellulaire / Togo Telecom → Togocom ; Atlantique Telecom → Moov", "Justification": "Périodes disjointes (2013–2019 / 2021–22) : aucun ratio croisé calculé"},
    {"Jointure": "Usage d'Internet ↔ territoires", "Clé": "—", "Statut": "Impossible",
     "Couverture": "—", "Justification": "Séries nationales uniquement"},
])

LIMITES = pd.DataFrame([
    ("Évolution du nombre d'agents ou d'établissements", "Aucune date de collecte individuelle ; une seule extraction par couche"),
    ("Nombre de guichets, de GAB, de clients par établissement", "Champs guichet_nbr, gab_nbr, client_parti… absents du fichier fourni"),
    ("Volumes et types de transactions mobile money, services offerts", "Champs service, transfert_nbr, transfert_international absents"),
    ("Profil des agents (genre, ancienneté)", "Champs agent_genre, agent_annee absents"),
    ("Taux de détention d'un compte (bancaire ou mobile money)", "Aucune enquête ménages ni donnée de comptes dans les sources"),
    ("Usage d'Internet par région, sexe ou âge", "Série Banque mondiale nationale uniquement"),
    ("Couverture réseau 2G/3G/4G/fibre par territoire", "Aucune donnée de couverture ou d'antennes dans les sources"),
    ("Chiffre d'affaires, investissement par opérateur ; ARPU", "Séries nationales seulement ; ARPU d'unité incohérente"),
    ("Séries télécoms après 2019 ; 4G Moov 2018–2019", "Absentes des fichiers fournis"),
    ("Ratios par habitant au niveau canton", "Population cantonale non appariable de façon fiable aux cantons PRISE"),
    ("Cartes choroplèthes communales", "Aucun contour communal dans les sources (ni dans les données du Défi 1)"),
    ("Temps d'accès réel (route) aux services", "Aucun réseau routier ; seules des distances à vol d'oiseau sont calculables"),
    ("Effets causaux (du mobile money sur l'inclusion, du prix sur l'usage…)", "Aucune variable explicative ni dispositif d'identification"),
], columns=["Analyse", "Raison"]).assign(Statut=C.NON_DISPONIBLE)


def fichiers_dictionnaire() -> list[str]:
    return list(tables()["dictionnaire"].fichier.unique())


def vue_methodologie(section: str = "Sources", ctrl_vue: str = "Tous", dico_fichier: str | None = None):
    T_ = tables()
    ctrl = T_["controles"]
    tete = entete(f"Sources, formules et contrôles. {len(ctrl)} contrôles automatiques : {(ctrl.resultat == 'OK').sum()} "
                  f"conformes, {(ctrl.resultat != 'OK').sum()} écarts documentés.")
    section = section if section in METHODO_SECTIONS else "Sources"
    exports = {}
    if section == "Sources":
        src = pd.DataFrame([{"Fichier": k, "Contenu": v["titre"], "Producteur": v["producteur"], "Période": v["periode"],
                             "Granularité": v["granularite"]} for k, v in C.SOURCES.items()])
        contenu = card("Sources", table(src, page_size=10, larges=("Fichier", "Producteur", "Période")),
                       source("Données du Défi 1 : contours préfectoraux COD-AB OCHA (seule géométrie disponible) et période "
                              "de collecte des agents (PRISE 2021/22), dont les 19 788 enregistrements sont identiques à "
                              "ceux fournis ici."))
    elif section == "Formules":
        defs = pd.DataFrame([{"Indicateur": I.LIBELLES.get(k, k), "Formule / définition": v} for k, v in I.FORMULES.items()])
        contenu = html.Div([
            card("Formules", table(defs, page_size=20, larges=("Formule / définition",))),
            card("Définitions", html.Ul([html.Li([html.B(f"{k} : "), v]) for k, v in DEFINITIONS], className="defs")),
            card("Critères des recommandations", html_table([(k, R.CRITERES[k], R.REGLES[k]) for k in R.CRITERES],
                                                            ["Critère", "Libellé", "Règle"])),
        ], className="stack")
    elif section == "Jointures":
        contenu = card("Jointures", table(JOINTURES, page_size=10, larges=("Jointure", "Clé", "Justification")))
    elif section == "Contrôles":
        c = ctrl if ctrl_vue != "Écarts seulement" else ctrl[ctrl.resultat != "OK"]
        exports["controles_qualite"] = ctrl
        contenu = card("Contrôles de qualité",
                       table(c.rename(columns={"domaine": "Domaine", "controle": "Contrôle", "resultat": "Résultat",
                                               "detail": "Détail"}), page_size=15, larges=("Contrôle", "Détail")),
                       sub=f"Affichage : {ctrl_vue.lower()}.", tools=export_button("controles_qualite", ctrl))
    elif section == "Qualité":
        j = T_["journal"].rename(columns={"fichier": "Fichier", "lignes": "Lignes", "doublons": "Doublons",
                                          "couverture_temporelle": "Couverture temporelle",
                                          "couverture_geographique": "Couverture géographique",
                                          "valeurs_non_informatives": "Valeurs non informatives", "limites": "Limites"})
        exports["journal_qualite"] = j
        contenu = card("Journal de qualité", table(j, page_size=10, larges=("Fichier", "Limites")),
                       tools=export_button("journal_qualite", j))
    elif section == "Dictionnaire":
        d = T_["dictionnaire"]
        fichier = dico_fichier if dico_fichier in set(d.fichier) else d.fichier.unique()[0]
        exports["dictionnaire_donnees"] = d
        contenu = card(f"Dictionnaire · {fichier}", table(d[d.fichier == fichier].drop(columns=["fichier"]),
                                                          {"taux_manquant_pct": 2, "taux_non_informatif_pct": 2},
                                                          page_size=15, larges=("exemples",)),
                       tools=export_button("dictionnaire_donnees", d))
    elif section == "Champs absents":
        s = T_["schema"]
        blocs = []
        for fic, g in s.groupby("fichier_donnees"):
            pres = int(g.present_dans_les_donnees.sum())
            blocs.append(card(fic, table(g[~g.present_dans_les_donnees.astype(bool)][["no", "champ", "question", "type"]]
                                         .rename(columns={"no": "N°", "champ": "Champ absent", "question": "Question",
                                                          "type": "Type"}), page_size=10, larges=("Question",)),
                              sub=f"{pres} champs présents sur {len(g)} décrits dans le schéma."))
        contenu = html.Div(blocs, className="stack")
    else:
        contenu = card("Limites et analyses impossibles", table(LIMITES, page_size=15, larges=("Analyse", "Raison")))
    return [tete, html.Div(contenu, className="view")], exports


VUES = {"accueil": vue_accueil, "internet": vue_internet, "telecoms": vue_telecoms, "services": vue_services,
        "inclusion": vue_inclusion, "recommandations": vue_recommandations, "methodologie": vue_methodologie}
