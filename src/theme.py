"""Jetons de design partagés (tableau de bord et rapport).

Habillage repris du géoportail analyse.geoportail.gouv.tg (valeurs relevées sur le portail) : fond #F4F6F9, cartes
blanches, titres #1A202C, texte secondaire #4A5568, bouton « Détails » et icônes #005566, Century Gothic.

Thématique Économie numérique : l'indigo est réservé aux DONNÉES (série principale, cartes, rampes). Le portail
ne fixe aucune couleur pour ce thème ; l'indigo est la seule famille libre (bleu/blanc = Eau, rouge = Routes,
sarcelle = Santé, bleu Plotly = Éducation, vert = éléments actifs et « bon » du portail).
- indigo #4338CA pour la série principale (8,0:1 sur blanc) ;
- ardoise #64748B pour les séries de comparaison ;
- rouge du portail #D11135 réservé aux territoires sans établissement et aux alertes factuelles.
"""
from __future__ import annotations

# Habillage du portail
INK = "#1A202C"
INK_2 = "#4A5568"
MUTED = "#718096"
BG = "#F4F6F9"
SURFACE = "#FFFFFF"
SOFT = "#F1F5F9"
LINE = "#E2E8F0"
GRID = "#EDF2F7"
AXIS = "#CBD5E1"
NEUTRE = "#A3A29C"
PORTAIL = "#005566"     # bouton « Détails », icônes des indicateurs

# Données : indigo (thématique) et neutres
PRIMAIRE = "#4338CA"
PRIMAIRE_FONCE = "#312E81"
PRIMAIRE_MOYEN = "#818CF8"
PRIMAIRE_CLAIR = "#C7D2FE"
COMPARAISON = "#64748B"

# Niveaux du portail
BON = "#28A745"
ALERTE = "#FFC107"
SERIEUX = "#F28C28"
CRITIQUE = "#D11135"

# Noms historiques, conservés pour le rapport (src/rapport.py, src/figures.py)
MENTHE = SOFT
VERT_FONCE = PRIMAIRE_FONCE
GREEN_700 = PRIMAIRE
GREEN_900 = INK
INDIGO = COMPARAISON
GOLD = ALERTE
TERRACOTTA = PRIMAIRE   # barres de classement

CATEGORIELLE = [PRIMAIRE, COMPARAISON, PRIMAIRE_MOYEN]

# Rampes séquentielles (clair → foncé)
RAMPE_INDIGO = ["#EEF2FF", "#E0E7FF", "#C7D2FE", "#A5B4FC", "#818CF8", "#6366F1", "#4F46E5", "#3730A3"]
RAMPE_CHAUDE = RAMPE_INDIGO           # « plus foncé = moins bien desservi »
RAMPE_VERTE = RAMPE_INDIGO            # matrice du rapport
RAMPE_SABLE = ["#F8FAFC", "#F1F5F9", "#E2E8F0", "#CBD5E1", "#94A3B8", "#64748B"]  # population (fond neutre)
ORDINALE_VERTE = ["#A5B4FC", "#6366F1", "#312E81"]  # 2G → 3G → 4G

OPERATEURS = {"Togocom": PRIMAIRE, "Moov": COMPARAISON, "Moov + Togocom": "#A5B4FC", "Togocom seul": PRIMAIRE_FONCE,
              "Moov seul": COMPARAISON, "Non renseigné": "#CBD5E1", "Marché": INK_2, "Non précisé": NEUTRE}
CATEGORIES_FIN = {"Banque": PRIMAIRE, "Micro-finance": PRIMAIRE, "Mutuelle": PRIMAIRE, "Assurance": PRIMAIRE}
CATEGORIES_CARTE = {"Banque": PRIMAIRE_FONCE, "Micro-finance et mutuelles": PRIMAIRE_MOYEN, "Assurance": COMPARAISON}

PHASES = {"Accélération": "#3730A3", "Rythme constant": PRIMAIRE_MOYEN, "Progression ralentie": PRIMAIRE_CLAIR,
          "Stagnation": AXIS, "Recul": CRITIQUE, "—": AXIS}

# Police du géoportail (Century Gothic), avec équivalents libres si elle n'est pas installée
FONT = "'Century Gothic', CenturyGothic, AppleGothic, 'URW Gothic', 'URW Gothic L', Questrial, sans-serif"
