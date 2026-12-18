"""Tests de la page unique : valeurs de référence, filtres, cascade, liens directs, top 10, carte, note « Détails ».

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
from src.contexte import tables  # noqa: E402
from src.page import OPERATEURS_FILTRE, contenu, couleur_indice, figure_carte, filtres, top_communes  # noqa: E402

APP = create_app()
REGIONS = [None, *C.REGIONS]
PREFS = [None, "Kpendjal", "Golfe", "Kozah", "Danyi"]


def cb(output: str):
    """Fonction Python d'un callback, retrouvée par sa sortie (« id.prop »)."""
    for k, v in APP.callback_map.items():
        if output in [s.strip(".").split("@")[0] for s in k.split("..")]:
            return v["callback"].__wrapped__
    raise KeyError(output)


def trigger(prop_id: str, value=None):
    context_value.set(AttributeDict(triggered_inputs=[{"prop_id": prop_id, "value": value}], inputs_list=[],
                                    states_list=[], outputs_list=[], args_grouping=[], using_args_grouping=False,
                                    using_outputs_grouping=False))


def textes(comp) -> list[str]:
    out = []
    if comp is None or comp is no_update:
        return out
    if isinstance(comp, (str, int, float)):
        return [str(comp)]
    if isinstance(comp, (list, tuple)):
        for c in comp:
            out += textes(c)
        return out
    return out + textes(getattr(comp, "children", None))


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
    return out + classes(getattr(comp, "children", None), nom)


def kpis(comp) -> dict[str, str]:
    return {textes(classes(k, "kpi-label"))[0]:
            " ".join(textes(classes(k, "kpi-value"))).replace(" ", " ").strip() for k in classes(comp, "kpi")}


# ── Valeurs de référence (identiques à la version Streamlit et aux notebooks) ─────────────────────

def test_valeurs_reference():
    k = kpis(cb("kpis.children")(None, None, None)[0])
    assert k == {"Agents mobile money": "19 788", "Établissements financiers": "656",
                 "Communes sans établissement": "22 sur 116", "Usage d'Internet": "37,6 %"}


def test_top10():
    t = top_communes(filtres())
    assert len(t) == 10 and t.Commune.iloc[0] == "Kpendjal 2" and t.Indice.iloc[0] == "0,95"
    assert set(t["Hab. / établ."]) == {"aucun"}  # les 10 premières n'ont aucun établissement recensé
    assert top_communes(filtres("Maritime")).Commune.isin(
        tables()["pop_commune"].query("region == 'Maritime'").unite_commune).all()


def test_couleurs_indice():
    assert couleur_indice(0.2)[0] == "#28A745" and couleur_indice(1.0)[0] == "#D11135"
    assert couleur_indice(0.75)[0] == "#FFC107" and couleur_indice(0.75)[1] == "#1A202C"


# ── Toutes les combinaisons de filtres ──────────────────────────────────────────────────────────

def test_toutes_combinaisons():
    erreurs = {}
    for reg, pre, op in itertools.product(REGIONS, PREFS, [None, *OPERATEURS_FILTRE]):
        try:
            c = contenu(reg, pre, op)
            assert len(classes(c["kpis"], "kpi")) == 4
        except Exception as e:  # noqa: BLE001
            erreurs[(reg, pre, op)] = repr(e)
    assert not erreurs, erreurs


def test_filtres():
    assert filtres() == filtres(None, None, None)
    f = filtres("Savanes", "Kpendjal", "Moov")
    assert f.regions == ("Savanes",) and f.prefectures == ("Kpendjal",) and f.operateurs == ("Moov",)
    assert not f.inclure_op_nr
    f = filtres(operateur=C.OP_NR)
    assert f.operateurs == () and f.inclure_op_nr
    k = kpis(contenu("Savanes")["kpis"])
    assert k["Agents mobile money"] == "2 679" and k["Établissements financiers"] == "61"
    k = kpis(contenu("Savanes", "Kpendjal")["kpis"])
    assert k["Établissements financiers"] == "0"


def test_carte_et_fond_de_plan():
    assert figure_carte(filtres()).layout.map.style == "white-bg"
    assert figure_carte(filtres(), fond_plan=True).layout.map.style == "carto-positron-nolabels"
    noms = [t.name for t in figure_carte(filtres()).data]
    assert "Aucun établissement" in noms and "Régions" in noms
    assert cb("carte.children")("Kara", None, None, ["fond"]) is not None


# ── Interactions ────────────────────────────────────────────────────────────────────────────────

def test_cascade():
    casc = cb("f-prefecture.options")
    trigger("f-region.value")
    reg, pre, opts = casc("Kara", "Golfe")
    assert reg == "Kara" and pre is None and "Kozah" in opts and "Golfe" not in opts
    trigger("f-prefecture.value")
    reg, pre, opts = casc(None, "Golfe")
    assert reg == "Maritime" and pre == "Golfe"


def test_liens_directs():
    url = cb("f-operateur.value")
    assert url("?region=Savanes&prefecture=Kpendjal&operateur=Moov") == ("Savanes", "Kpendjal", "Moov")
    assert url("?prefecture=Golfe") == ("Maritime", "Golfe", no_update)
    assert url("?region=Atlantide&operateur=X") == (no_update,) * 3
    assert url("") == (no_update,) * 3


def test_mise_en_page():
    html_ = APP.index()
    assert "Inclusion numérique et financière — Togo" in html_
    layout = str(APP.layout)
    for i in ("f-region", "f-prefecture", "f-operateur", "kpis", "top", "distance", "carte", "fond-plan",
              "details-open", "btn-plein-ecran", "details-modal"):
        assert f"'{i}'" in layout, i
    assert "'tabs'" not in layout  # page unique : plus d'onglets
    assert "Notebooks" in " ".join(textes(APP.layout))
    tout = " ".join(textes(APP.layout))
    assert "Ministère" not in tout and "MESPTN" not in tout  # l'entité est ajoutée par le Lab
    assert "© République Togolaise" in tout and "Décembre 2026" in tout and "Les 4 indicateurs de la page" in tout


def test_cartes_indicateurs_sobres():
    """La carte n'affiche que la valeur et le nom ; la précision passe dans l'infobulle."""
    cartes = classes(cb("kpis.children")(None, None, None)[0], "kpi")
    assert all(not classes(k, "kpi-sub") for k in cartes)
    titres = {textes(classes(k, "kpi-label"))[0]: k.title for k in cartes}
    assert "409 hab. par agent" in titres["Agents mobile money"].replace("\u202f", " ")


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
