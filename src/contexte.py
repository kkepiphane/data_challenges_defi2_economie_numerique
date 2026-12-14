"""Données chargées une fois (cache mémoire) et vues filtrées partagées par les onglets du tableau de bord."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import pandas as pd

from . import data as D
from . import indicators as I


@lru_cache(maxsize=1)
def tables() -> dict[str, pd.DataFrame]:
    return D.charger_tout()


@lru_cache(maxsize=4)
def geo(cle: str) -> dict | None:
    return D.lire_geo(cle)


@lru_cache(maxsize=64)
def agents_filtres(operateurs: tuple, inclure_nr: bool, categories: tuple, statuts: tuple) -> pd.DataFrame:
    f = I.Filtres(operateurs=operateurs, inclure_op_nr=inclure_nr, categories=categories, statuts=statuts)
    return I.filtrer_agents(tables()["agents"], f)


@lru_cache(maxsize=64)
def finance_filtree(categories: tuple, statuts: tuple) -> pd.DataFrame:
    f = I.Filtres(categories=categories, statuts=statuts)
    return I.filtrer_finance(tables()["finance"], f)


@lru_cache(maxsize=128)
def table_territoriale(niveau: str, f: I.Filtres) -> pd.DataFrame:
    ag = agents_filtres(f.operateurs, f.inclure_op_nr, f.categories, f.statuts)
    fi = finance_filtree(f.categories, f.statuts)
    return I.table_territoriale(niveau, ag, fi, D.populations(tables()), f)


@dataclass
class Contexte:
    f: I.Filtres
    T: dict[str, pd.DataFrame]
    agents: pd.DataFrame          # filtres service appliqués, tout le territoire
    finance: pd.DataFrame
    agents_geo: pd.DataFrame      # + filtre géographique
    finance_geo: pd.DataFrame
    pop_total: int                # population du périmètre géographique sélectionné

    @property
    def pop(self) -> dict[str, pd.DataFrame]:
        return D.populations(self.T)

    def territoire(self, niveau: str) -> pd.DataFrame:
        return table_territoriale(niveau, self.f)


@lru_cache(maxsize=64)
def contexte(f: I.Filtres) -> Contexte:
    T = tables()
    ag = agents_filtres(f.operateurs, f.inclure_op_nr, f.categories, f.statuts)
    fi = finance_filtree(f.categories, f.statuts)
    per = I.perimetre(f, D.populations(T))["commune"]
    pc = T["pop_commune"]
    pop_total = int(pc.population.sum() if per is None else pc[pc.unite_commune.isin(per)].population.sum())
    return Contexte(f=f, T=T, agents=ag, finance=fi, agents_geo=I.filtrer_geo(ag, f), finance_geo=I.filtrer_geo(fi, f),
                    pop_total=pop_total)


def puces_filtres(f: I.Filtres, periode: bool = False, geo: bool = False, operateur: bool = False,
                  etablissements: bool = False) -> list[tuple[str, str]]:
    """Filtres à rappeler en tête d'onglet : uniquement ceux qui s'y appliquent et diffèrent des valeurs par défaut."""
    d = I.Filtres()
    p = []
    if periode and tuple(f.periode) != tuple(d.periode):
        p.append(("Période", f"{f.periode[0]}–{f.periode[1]}"))
    if geo and f.geo_actif:
        p.append(("Territoire", f.libelle_geo()))
    if operateur and (tuple(f.operateurs) != tuple(d.operateurs) or f.inclure_op_nr != d.inclure_op_nr):
        p.append(("Opérateurs", ", ".join([*f.operateurs, *(["non renseigné"] if f.inclure_op_nr else [])]) or "aucun"))
    if etablissements and tuple(f.categories) != tuple(d.categories):
        p.append(("Établissements", ", ".join(c.lower() for c in f.categories) or "aucun"))
    if etablissements and tuple(f.statuts) != tuple(d.statuts):
        p.append(("Statuts", ", ".join(s.lower() for s in f.statuts) or "aucun"))
    return p
