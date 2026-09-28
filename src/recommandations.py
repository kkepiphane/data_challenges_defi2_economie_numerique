"""Recommandations territoriales générées par règles explicites à partir des indicateurs observés.

Les actions sont chiffrées par l'écart à la référence nationale (même périmètre, mêmes filtres) :
agents à recruter pour revenir au nombre national d'habitants par agent, établissements qu'impliquerait
la moyenne nationale d'habitants par établissement. Ce sont des écarts mesurés, pas des prévisions :
aucun montant, coût ou effet économique n'est estimé.
"""
from __future__ import annotations

import math

import pandas as pd

from . import config as C
from .formatage import entier, km, nombre, pct

SOURCES_RECO = "RGPH-5 2022 (population) · Géoportail PRISE 2021/22 (agents MM) · Géoportail, extraction 01/2025 (établissements)"
SEUIL_DISTANCE_KM = 10
SEUIL_PART_ELOIGNES = 50
MULTIPLE_REFERENCE = 2

CRITERES = {
    "A": "Aucun établissement de dépôt/crédit observé",
    "B": f"Plus de {MULTIPLE_REFERENCE}× la référence nationale d'habitants par agent MM",
    "C": f"Distance médiane agent → établissement > {SEUIL_DISTANCE_KM} km",
    "D": f"Établissement(s) présent(s) mais ≥ {SEUIL_PART_ELOIGNES} % des agents à > {C.SEUIL_ELOIGNEMENT_KM} km",
}
REGLES = {
    "A": "établissements (catégories et statuts sélectionnés) = 0 et agents MM > 0",
    "B": f"habitants par agent > {MULTIPLE_REFERENCE} × (population nationale ÷ agents nationaux, mêmes filtres)",
    "C": f"médiane des distances à vol d'oiseau des agents au plus proche établissement > {SEUIL_DISTANCE_KM} km",
    "D": f"établissements > 0 et part des agents à plus de {C.SEUIL_ELOIGNEMENT_KM} km ≥ {SEUIL_PART_ELOIGNES} %",
}
PRIORITES = {3: "Priorité 1", 2: "Priorité 2", 1: "Priorité 3"}
CONSTATS_COURTS = {"A": "Aucun établissement recensé", "B": "Peu d'agents MM (plus de 2× la référence)",
                   "C": f"Premier établissement à plus de {SEUIL_DISTANCE_KM} km", "D": "Agents dispersés loin des établissements"}
ACTIONS_COURTES = {"A": "Ouvrir ou conventionner un point de dépôt et de crédit",
                   "B": "Densifier le réseau d'agents mobile money",
                   "C": "Proposer des services financiers numériques via les agents",
                   "D": "Déployer des points de service itinérants"}
SUIVI = {"A": "établissements recensés", "B": "habitants par agent", "C": "distance médiane",
         "D": f"part d'agents > {C.SEUIL_ELOIGNEMENT_KM} km"}


def _criteres(r: pd.Series, ref_hab_agent: float, multiple: float = MULTIPLE_REFERENCE,
              distance_km: float = SEUIL_DISTANCE_KM) -> list[str]:
    c = []
    if r.agents > 0 and r.etablissements == 0:
        c.append("A")
    if r.agents > 0 and r.hab_par_agent > multiple * ref_hab_agent:
        c.append("B")
    if pd.notna(r.dist_mediane_km) and r.dist_mediane_km > distance_km:
        c.append("C")
    if r.etablissements > 0 and pd.notna(r.part_eloignes_pct) and r.part_eloignes_pct >= SEUIL_PART_ELOIGNES:
        c.append("D")
    return c


def _plafond(population: float, ref: float | None) -> int | None:
    return math.ceil(population / ref) if ref and ref > 0 and population > 0 else None


def action_chiffree(crit: list[str], r: pd.Series, agents_manquants: int, etab_ref: int | None) -> list[str]:
    """Une action par profil de déficit, chiffrée par l'écart à la référence nationale."""
    a = []
    if "A" in crit:
        cible = f" (la moyenne nationale en donnerait {entier(etab_ref)})" if etab_ref and etab_ref > 1 else ""
        a.append(f"Ouvrir ou conventionner au moins 1 point de dépôt/crédit{cible}")
        if "B" not in crit:
            a.append(f"Adosser les {entier(r.agents)} agents existants à une IMF (dépôt, épargne)")
    if "B" in crit:
        a.append(f"Recruter {entier(agents_manquants)} agents MM ({entier(r.agents)} → {entier(r.agents + agents_manquants)})")
    if "C" in crit and "A" not in crit:
        a.append("Ouverture de compte, épargne et crédit mobiles via les agents (partenariat IMF–opérateurs)")
    if "D" in crit:
        loin = round(r.agents * r.part_eloignes_pct / 100)
        a.append(f"Point itinérant ou agence partenaire pour les {entier(loin)} agents à plus de {C.SEUIL_ELOIGNEMENT_KM} km")
    return a


def generer(table: pd.DataFrame, niveau: str, ref_hab_agent: float, ref_hab_etab: float | None = None,
            multiple: float = MULTIPLE_REFERENCE, distance_km: float = SEUIL_DISTANCE_KM) -> pd.DataFrame:
    lignes = []
    for _, r in table.iterrows():
        crit = _criteres(r, ref_hab_agent, multiple, distance_km)
        if not crit:
            continue
        agents_cible = _plafond(r.population, ref_hab_agent) or 0
        agents_manquants = max(agents_cible - int(r.agents), 0)
        etab_ref = _plafond(r.population, ref_hab_etab)
        cibles = []
        if "A" in crit:
            cibles.append(f"1er point formel pour {entier(r.population)} hab.")
        if "B" in crit:
            cibles.append(f"{entier(r.hab_par_agent)} → {entier(ref_hab_agent)} hab./agent")
        if "C" in crit:
            cibles.append(f"distance médiane {km(r.dist_mediane_km)} à réduire")
        if "D" in crit:
            cibles.append(f"{pct(r.part_eloignes_pct, 0)} d'agents éloignés à réduire")
        probleme, action, impact = [], [], []
        if "A" in crit:
            probleme.append(f"{entier(r.agents)} agent(s) MM mais aucun établissement de dépôt/crédit recensé pour {entier(r.population)} habitants.")
            action.append("Implanter ou conventionner un point de service de dépôt/crédit (antenne d'IMF ou de mutuelle) ; "
                          "à défaut, adosser des agents MM existants à un établissement pour offrir dépôt, retrait et épargne.")
            impact.append(f"Premier point de service formel recensé pour {entier(r.population)} habitants (à suivre : nombre d'établissements recensés).")
        if "B" in crit:
            probleme.append(f"{entier(r.hab_par_agent)} habitants par agent MM, contre {entier(ref_hab_agent)} au niveau national.")
            action.append(f"Densifier le réseau d'agents MM par un recrutement ciblé des opérateurs : {entier(agents_manquants)} agents "
                          f"de plus pour atteindre la référence nationale.")
            impact.append(f"Passage de {entier(r.hab_par_agent)} à {entier(ref_hab_agent)} habitants par agent (référence nationale).")
        if "C" in crit:
            probleme.append(f"Distance médiane de {km(r.dist_mediane_km)} entre les agents et l'établissement le plus proche.")
            action.append("Déployer des services financiers numériques via les agents MM (ouverture de compte, épargne et crédit mobiles "
                          "en partenariat IMF–opérateurs).")
            impact.append(f"Réduction de l'éloignement au service formel (distance médiane actuelle {km(r.dist_mediane_km)}).")
        if "D" in crit:
            probleme.append(f"{pct(r.part_eloignes_pct, 0)} des agents sont à plus de {C.SEUIL_ELOIGNEMENT_KM} km d'un établissement, "
                            f"alors que {entier(r.etablissements)} établissement(s) existe(nt) sur le territoire.")
            action.append("Rapprocher le service formel des zones dispersées : points de service itinérants ou partenariats "
                          "d'agence avec les agents les plus éloignés.")
            impact.append(f"Baisse de la part d'agents éloignés (actuellement {pct(r.part_eloignes_pct, 0)}).")
        indicateurs = (f"Population {entier(r.population)} · Agents MM {entier(r.agents)} · Établissements {entier(r.etablissements)} · "
                       f"Hab./agent {entier(r.hab_par_agent)} · Hab./établissement "
                       f"{entier(r.hab_par_etab) if r.etablissements else 'aucun établissement'} · "
                       f"Distance médiane {km(r.dist_mediane_km)} · Agents > {C.SEUIL_ELOIGNEMENT_KM} km {pct(r.part_eloignes_pct, 0)}")
        lignes.append({
            "priorite": PRIORITES[min(len(crit), 3)], "n_criteres": len(crit), "niveau": niveau,
            "territoire": r.territoire, "prefecture": r.get("prefecture", ""), "region": r.region,
            "population": int(r.population), "agents": int(r.agents), "etablissements": int(r.etablissements),
            "hab_par_agent": r.hab_par_agent, "dist_mediane_km": r.dist_mediane_km, "part_eloignes_pct": r.part_eloignes_pct,
            "criteres": " · ".join(crit), "criteres_libelles": " · ".join(CRITERES[c] for c in crit),
            "constats_courts": " | ".join(CONSTATS_COURTS[c] for c in crit),
            "actions_courtes": " | ".join(dict.fromkeys(ACTIONS_COURTES[c] for c in crit)),
            "suivi": ", ".join(SUIVI[c] for c in crit),
            "agents_cible": agents_cible, "agents_manquants": agents_manquants, "etab_reference": etab_ref,
            "action_chiffree": " | ".join(action_chiffree(crit, r, agents_manquants, etab_ref)),
            "cible": " | ".join(cibles),
            "probleme": " ".join(probleme), "indicateurs": indicateurs,
            "action": " ".join(dict.fromkeys(action)), "impact": " ".join(impact), "sources": SOURCES_RECO,
        })
    out = pd.DataFrame(lignes)
    if out.empty:
        return out
    return out.sort_values(["n_criteres", "population"], ascending=[False, False]).reset_index(drop=True)


VARIANTES = {"eloignement_km": (3, 5, 7), "distance_km": (8, 10, 12), "multiple": (1.5, 2, 2.5)}


def sensibilite(tables_par_seuil: dict[float, pd.DataFrame], niveau: str, ref_hab_agent: float,
                ref_hab_etab: float | None = None) -> pd.DataFrame:
    """Stabilité de la priorité 1 quand les trois seuils varient (27 combinaisons).

    tables_par_seuil : table territoriale recalculée pour chaque seuil d'éloignement individuel (km),
    clé = valeur de VARIANTES["eloignement_km"]. Référence = seuils retenus (5 km, 10 km, 2×)."""
    def p1(t, m, d):
        rc = generer(t, niveau, ref_hab_agent, ref_hab_etab, m, d)
        return set(rc.loc[rc.priorite == "Priorité 1", "territoire"]) if len(rc) else set()

    base = p1(tables_par_seuil[C.SEUIL_ELOIGNEMENT_KM], MULTIPLE_REFERENCE, SEUIL_DISTANCE_KM)
    lignes = []
    for e in VARIANTES["eloignement_km"]:
        for d in VARIANTES["distance_km"]:
            for m in VARIANTES["multiple"]:
                s = p1(tables_par_seuil[e], m, d)
                lignes.append({"eloignement_km": e, "distance_km": d, "multiple": m, "priorite_1": len(s),
                               "conservees": len(s & base), "reference": len(base)})
    return pd.DataFrame(lignes)
