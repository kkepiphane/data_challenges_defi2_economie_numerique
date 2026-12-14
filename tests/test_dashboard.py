"""Tests du tableau de bord Dash : valeurs de référence, chaque callback, combinaisons de filtres, réinitialisation.

    python -m pytest -q            (ou)            python tests/test_dashboard.py
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dash import no_update  # noqa: E402
from dash._callback_context import context_value  # noqa: E402
from dash._utils import AttributeDict  # noqa: E402

from app import create_app  # noqa: E402
from src import config as C  # noqa: E402
from src.callbacks import GLOBAUX, LOCAUX, filtres, nb_modifies, table_export  # noqa: E402
from src.layout import DEFAUTS_GLOBAUX, DEFAUTS_LOCAUX  # noqa: E402
from src.vues import INDICATEURS_INCL, METHODO_SECTIONS, TEL_SECTIONS, familles_telecom  # noqa: E402

APP = create_app()
DEF = [list(C.PERIODE_DEFAUT), [], [], [], [], [], []]

# Combinaisons extrêmes reprises des tests de la version Streamlit (sélections vides, territoires sans établissement…)
SCENARIOS = {
    "defaut": {},
    "region_savanes": {"f-regions": ["Savanes"]},
    "prefecture_sans_etablissement": {"f-regions": ["Savanes"], "f-prefectures": ["Kpendjal"]},
    "commune_fusionnee": {"f-communes": ["Danyi 1"]},
    "operateur_non_renseigne_seul": {"f-operateurs": [C.OP_NR]},
    "assurances_seules": {"f-categories": ["Assurance"]},
    "non_operationnels": {"f-statuts": ["Déclaré non opérationnel"]},
    "periode_ancienne": {"f-periode": [1990, 1995]},
    "periode_un_an": {"f-periode": [2019, 2019]},
    "periode_hors_telecom": {"f-periode": [2020, 2023]},
    "moov_seul_commune": {"f-operateurs": ["Moov"], "f-prefectures": ["Golfe"], "f-communes": ["Golfe 1"]},
    "tout_coche": {"f-operateurs": ["Togocom", "Moov", C.OP_NR], "f-categories": list(C.FIN_CATEGORIES),
                   "f-statuts": list(C.STATUT_GROUPES)},
}


def g(sc: dict) -> list:
    return [sc.get(k, DEFAUTS_GLOBAUX[k]) for k in GLOBAUX]


def cb(output: str):
    """Fonction Python d'un callback, retrouvée par sa sortie (« id.prop »)."""
    for k, v in APP.callback_map.items():
        if output in k.lstrip(".").split("..") or k.lstrip(".").startswith(output):
            return v["callback"].__wrapped__
    raise KeyError(output)


def trigger(prop_id: str, value=None):
    context_value.set(AttributeDict(triggered_inputs=[{"prop_id": prop_id, "value": value}], inputs_list=[],
                                    states_list=[], outputs_list=[], args_grouping=[], using_args_grouping=False,
                                    using_outputs_grouping=False))


def textes(comp) -> list[str]:
    """Tous les textes d'un arbre de composants Dash."""
    out = []
    if comp is None or comp is no_update:
        return out
    if isinstance(comp, (str, int, float)):
        return [str(comp)]
    if isinstance(comp, (list, tuple)):
        for c in comp:
            out += textes(c)
        return out
    out += textes(getattr(comp, "children", None))
    return out


def classes(comp, nom: str) -> list:
    out = []
    if isinstance(comp, (list, tuple)):
        for c in comp:
            out += classes(c, nom)
        return out
    if comp is None or isinstance(comp, (str, int, float)):
        return out
    if nom in (getattr(comp, "className", "") or "").split():
        out.append(comp)
    out += classes(getattr(comp, "children", None), nom)
    return out


def kpis(corps) -> dict[str, str]:
    """Libellé → valeur affichée (valeur + unité) de chaque carte indicateur."""
    res = {}
    for k in classes(corps, "kpi"):
        lab = textes(classes(k, "kpi-label"))[0]
        res[lab] = " ".join(textes(classes(k, "kpi-value"))).replace(" ", " ").strip()
    return res


# ── Valeurs de référence : identiques à la version Streamlit (relevées le 14/12/2026) ──────────────

def test_valeurs_streamlit_accueil():
    k = kpis(cb("body-accueil.children")("accueil", *DEF))
    attendu = {"Usage d'Internet": "37,6 %", "Abonnements Internet": "3,4 M", "Télédensité mobile": "81,9 %",
               "Concentration du marché": "5 004", "Agents mobile money": "19 788", "Établissements financiers": "656",
               "Agents par établissement": "30,2", "Communes sans établissement": "22 sur 116"}
    assert k == attendu


def test_valeurs_streamlit_onglets():
    assert kpis(cb("body-internet.children")("internet", *DEF, 0.25, 0.1, [])) == {
        "Dernière valeur": "37,6 %", "Évolution 2000–2022": "+36,8 pts", "Croissance annuelle": "19,1 %",
        "Plus forte hausse": "+8,3 pts"}
    assert kpis(cb("body-telecoms.children")("telecoms", *DEF, "Concurrence", None, None)) == {
        "Abonnés mobiles": "6,2 M", "Chiffre d'affaires": "184,9 Md", "Investissement": "47,2 Md",
        "Concentration (HHI)": "5 004"}
    assert kpis(cb("body-services.children")("services", *DEF, "Réseau financier", ["Agents MM", "Établissements"],
                                             "Préfecture", "Établissements", "")) == {
        "Agents mobile money": "19 788", "Établissements financiers": "656", "Communes avec établissement": "95 sur 117",
        "Ouverts le samedi": "67,9 %"}
    assert kpis(cb("body-inclusion.children")("inclusion", *DEF, "Préfecture", "score", 15)) == {
        "Habitants par agent MM": "409", "Habitants par établissement": "12 341", "Agents à plus de 5 km": "15,2 %",
        "Préfectures sans établissement": "1 sur 39"}
    assert kpis(cb("body-recommandations.children")("recommandations", *DEF, "Commune", ["Priorité 1", "Priorité 2",
                                                                                         "Priorité 3"])) == {
        "Priorité 1": "11", "Priorité 2": "11", "Agents à recruter": "3 940", "Population concernée": "2 670 465"}
    lede = textes(cb("body-methodologie.children")("methodologie", "Sources", "Tous", None))[0]
    assert "47 contrôles automatiques : 45 conformes, 2 écarts documentés" in lede


# ── Chaque onglet, pour chaque combinaison de filtres ──────────────────────────────────────────────

def test_onglets_toutes_combinaisons():
    erreurs = {}
    for nom, sc in SCENARIOS.items():
        a = g(sc)
        appels = {
            "accueil": lambda: cb("body-accueil.children")("accueil", *a),
            "internet": lambda: cb("body-internet.children")("internet", *a, 1.0, 0.3, ["x"]),
            "services": lambda: [cb("body-services.children")("services", *a, v, c, n, l, r) for v, c, n, l, r in [
                ("Réseau financier", ["Agents MM", "Établissements", "Population"], "Canton", "Agents mobile money", ""),
                ("Opérateurs", ["Agents MM"], "Région", "Établissements", "lomé"),
                ("Densité", ["Agents MM", "Établissements"], "Commune", "Établissements", "zzz-aucun"),
                ("Réseau financier", [], "Préfecture", "Établissements", ""),
                ("Réseau financier", ["Agents MM", "Fond de plan (internet)"], "Préfecture", "Établissements", "")]],
            "inclusion": lambda: [cb("body-inclusion.children")("inclusion", *a, n, c, 40)
                                  for n in ("Région", "Préfecture", "Commune") for c in INDICATEURS_INCL],
            "recommandations": lambda: [cb("body-recommandations.children")("recommandations", *a, n, p)
                                        for n in ("Commune", "Préfecture") for p in (["Priorité 1"], [])],
            "telecoms": lambda: [cb("body-telecoms.children")("telecoms", *a, s, f, None)
                                 for s in TEL_SECTIONS for f in familles_telecom()[:3]],
        }
        for vue, appel in appels.items():
            try:
                appel()
            except Exception as e:  # noqa: BLE001
                erreurs[f"{nom} · {vue}"] = repr(e)
    for s in METHODO_SECTIONS:
        for v in ("Tous", "Écarts seulement"):
            cb("body-methodologie.children")("methodologie", s, v, None)
    assert not erreurs, erreurs


def test_onglet_inactif_non_calcule():
    assert cb("body-internet.children")("accueil", *DEF, 0.25, 0.1, []) is no_update
    assert cb("body-accueil.children")("inclusion", *DEF) is no_update


def test_filtre_territorial_applique():
    k = kpis(cb("body-services.children")("services", *g(SCENARIOS["region_savanes"]), "Réseau financier",
                                          ["Agents MM"], "Préfecture", "Établissements", ""))
    assert k["Agents mobile money"] == "2 679" and k["Établissements financiers"] == "61"
    k = kpis(cb("body-inclusion.children")("inclusion", *g(SCENARIOS["prefecture_sans_etablissement"]), "Préfecture",
                                           "score", 15))
    assert k["Préfectures sans établissement"] == "1 sur 1"


def test_listes_vides_egal_tous():
    assert filtres(*DEF) == filtres(*g(SCENARIOS["tout_coche"])).__class__(
        periode=C.PERIODE_DEFAUT, categories=tuple(C.FIN_CATEGORIES_DEFAULT), statuts=tuple(C.STATUT_DEFAULT))
    f = filtres(*g(SCENARIOS["operateur_non_renseigne_seul"]))
    assert f.operateurs == () and f.inclure_op_nr
    assert filtres([2023, 2000], [], [], [], [], [], []).periode == (2000, 2023)


# ── Filtres : cascade, réinitialisation, liens directs ─────────────────────────────────────────────

def test_cascade():
    casc = cb("f-regions.value")
    trigger("f-regions.value")
    reg, pre, opts_p, com, opts_c, *_ = casc(["Kara"], ["Golfe", "Kozah"], ["Golfe 1", "Kozah 1"], 0)
    assert reg == ["Kara"] and pre == ["Kozah"] and "Golfe" not in opts_p and "Kozah" in opts_p
    assert com == ["Kozah 1"] and all(c in opts_c for c in com) and "Golfe 1" not in opts_c


def test_reinitialisation():
    trigger("btn-reset.n_clicks", 1)
    sortie = cb("f-regions.value")(["Kara"], ["Kozah"], ["Kozah 1"], 1)
    assert sortie[0] == [] and sortie[1] == [] and sortie[3] == [] and sortie[5] == list(C.PERIODE_DEFAUT)
    assert sortie[6:] == ([], [], [])
    locaux = cb("in-seuil.value")(1)
    assert dict(zip(LOCAUX, locaux)) == DEFAUTS_LOCAUX
    # Après réinitialisation, le contenu est identique au contenu national
    for vue, args in [("accueil", ()), ("inclusion", ("Préfecture", "score", 15))]:
        filtre = cb(f"body-{vue}.children")(vue, *g({"f-regions": ["Savanes"]}), *args)
        apres = cb(f"body-{vue}.children")(vue, *sortie[5:6], *sortie[0:2], sortie[3], *sortie[6:], *args)
        ref = cb(f"body-{vue}.children")(vue, *DEF, *args)
        assert textes(apres) == textes(ref) and textes(filtre) != textes(ref)


def test_compteur_reset():
    defauts = {**DEFAUTS_GLOBAUX, **DEFAUTS_LOCAUX}
    assert nb_modifies(defauts) == 0
    assert nb_modifies({**defauts, "f-regions": ["Kara"], "in-seuil": 1.0, "sf-couches": ["Population"]}) == 3
    label, desactive, periode = cb("btn-reset-label.children")(*[defauts[k] for k in GLOBAUX + LOCAUX])
    assert label == "Réinitialiser" and desactive and periode == "2000–2023"
    vals = {**defauts, "f-periode": [2010, 2020]}
    label, desactive, periode = cb("btn-reset-label.children")(*[vals[k] for k in GLOBAUX + LOCAUX])
    assert label == "Réinitialiser (1)" and not desactive and periode == "2010–2020"


def test_liens_directs():
    url = cb("tabs.value")
    assert url("?vue=inclusion&region=Savanes&prefecture=Kpendjal") == ("inclusion", ["Savanes"], ["Kpendjal"], no_update)
    assert url("?vue=inconnue&region=Atlantide") == (no_update,) * 4
    assert url("") == (no_update,) * 4


def test_controles_dependants():
    assert cb("tel-explorateur.hidden")("Explorateur") is False
    assert cb("met-ctrl-box.hidden")("Contrôles") == (False, True)
    trigger("tel-famille.value")
    opts, val = cb("tel-indicateurs.options")("Internet — abonnés", *DEF, None)
    assert val == opts[:3]
    assert cb("tel-indicateurs.value")(list("abcdef")) == list("abcd")
    mx, val, dis = cb("inc-topn.max")("Commune", *DEF)
    assert (mx, val, dis) == (40, 15, False)
    mx, val, dis = cb("inc-topn.max")("Région", *g(SCENARIOS["region_savanes"]))
    assert val == 1 and dis


def test_exports():
    etats = [0.25, 0.1, [], "Explorateur", "Internet — abonnés", None, "Réseau financier", ["Agents MM"], "Canton",
             "Agents mobile money", "", "Commune", "hab_par_etab", 15, "Préfecture", ["Priorité 1"], "Contrôles",
             "Écarts seulement", None]
    cas = {"accueil": ["synthese_regionale"], "internet": ["internet_2000_2023"], "telecoms": ["telecoms_2013_2019"],
           "services": ["repartition_canton", "agents_mobile_money_filtres"],
           "inclusion": ["inclusion_commune", "presence_cantons"], "recommandations": ["recommandations_prefecture"],
           "methodologie": ["controles_qualite"]}
    for tab, noms in cas.items():
        for nom in noms:
            df = table_export(tab, nom, DEF + etats)
            assert len(df) > 0, (tab, nom)
    trigger('{"name":"synthese_regionale","type":"export"}.n_clicks', 1)
    envoi = cb("download.data")([1], "accueil", *DEF, *etats)
    assert envoi["filename"] == "synthese_regionale.csv" and "Savanes" in envoi["content"]


def test_mise_en_page():
    html_ = APP.index()
    assert "Inclusion numérique et financière — Togo" in html_
    ids = {"tabs", "f-periode", "f-regions", "btn-reset", "details-open", "details-modal", "download"}
    layout = str(APP.layout)
    assert all(f"'{i}'" in layout for i in ids)
    assert sum(1 for _ in itertools.chain(*[k.split("..") for k in APP.callback_map])) > 20


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
