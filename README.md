# Inclusion numérique et financière par le mobile money au Togo

Tableau de bord Dash (Python) et rapport PowerPoint construits **exclusivement** à partir des données fournies
(`data/`) et, faute de géométrie surfacique, des contours préfectoraux du Défi 1. Aucune valeur n'est
imputée, estimée ou extrapolée : une donnée absente est affichée « Donnée non disponible dans les sources fournies ».

## Constats principaux (périmètre par défaut)

| Constat | Valeur | Source |
|---|---|---|
| Individus utilisant Internet | 4,5 % (2013) → 37,6 % (2022) | Banque mondiale (WDI/UIT) |
| Agents mobile money | 19 788, soit 409 habitants par agent | Géoportail PRISE 2021/22 · RGPH-5 2022 |
| Établissements de dépôt/crédit | 656, soit 12 341 habitants par établissement | Géoportail (extraction 01/2025) |
| Communes avec agents MM mais aucun établissement recensé | 22 communes, 759 599 habitants (9,4 %) | Calcul, mêmes sources |
| Agents à plus de 5 km d'un établissement | 15,2 % | Distance à vol d'oiseau (haversine) |
| Marché mobile 2019 | Togocom 51,4 % · Moov 48,6 % (HHI 5 004) | Séries sectorielles 2013–2019 |

## Installation et lancement

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # ouvre http://127.0.0.1:8050 dans le navigateur
```

Options : `--port 8060` (par défaut 8050, ou le suivant s'il est occupé), `--no-browser`, `--host 0.0.0.0` (accès
depuis le réseau local), `--debug`.

L'application ne lit que `data_processed/` (versionné). Pour tout reconstruire depuis les sources :

```bash
python -m src.pipeline    # data/ → data_processed/ : nettoyage, jointures, distances, 47 contrôles, dictionnaire
python -m src.docs        # methodologie_et_limites.md (chiffres recalculés)
python -m src.rapport     # outputs/rapport_inclusion_numerique_togo.pptx + figures
python -m pytest          # valeurs de référence, 7 onglets × 12 combinaisons de filtres, réinitialisation, liens, exports
```

Le pipeline cherche les contours préfectoraux dans `../defi1/data/processed/prefectures.gpkg`, puis dans
`data_defi1/prefectures.gpkg` (copie incluse dans l'archive). Sans eux, les cartes choroplèthes sont remplacées
par un message explicite ; les cartes de points restent disponibles.

## Onglets du tableau de bord

| Onglet | Contenu |
|---|---|
| Accueil | Indicateurs avec année et source, carte des habitants par établissement, constats calculés, tableau régional |
| Internet | Série 1990–2022, variations annuelles, phases (seuils réglables), épisodes, comparaison avec la pénétration par abonnements |
| Télécoms | Concurrence (parts de marché, HHI), technologies 2G/3G/4G, Internet fixe et fibre, finances, explorateur d'indicateurs |
| Services financiers | Carte multicouche (agents, établissements, population), vues réseau / opérateurs / densité, répartitions, listes et recherche |
| Inclusion | Ratios par habitant (région, préfecture, commune), carte, classement, matrice des inégalités, éloignement, cantons |
| Recommandations | Territoires ciblés par règles explicites (critères A–D), actions chiffrées, fiches, liste complète exportable |
| Méthodologie | Sources, formules, jointures, 47 contrôles, journal de qualité, dictionnaire, champs absents, analyses impossibles |

Le bouton **« Détails »** ouvre la note du cas d'usage : contexte et objectifs, indicateurs clés, sources, principaux
constats, recommandations, choix techniques et limites (chiffres recalculés au démarrage).

**Filtres globaux** (barre en haut, comme les sélecteurs du géoportail) : période, région → préfecture → commune (en
cascade), opérateur, établissements, statut. Une liste vide signifie « tous » (pour les établissements : le périmètre
par défaut, dépôt et crédit, en activité ou non renseignés). Chaque onglet a ses propres réglages (niveau, critère,
vue, seuils…). **« Réinitialiser (n) »** remet les filtres globaux **et** ceux des onglets à leur valeur initiale ; il
n'est actif que si un filtre diffère de son défaut. Chaque onglet rappelle les filtres qui s'y appliquent. Tous les
tableaux sont exportables en CSV (séparateur « ; », virgule décimale).

**Liens directs** : `?vue=` ouvre un onglet (`accueil`, `internet`, `telecoms`, `services`, `inclusion`,
`recommandations`, `methodologie`), éventuellement filtré : `?vue=inclusion&region=Savanes&prefecture=Kpendjal`.

## Charte graphique

Reprise du géoportail [analyse.geoportail.gouv.tg](https://analyse.geoportail.gouv.tg) (valeurs relevées sur ses
tableaux de bord) et consigne du programme Data Challenge (« couleurs alignées avec la thématique ») :

- gabarit des cas d'usage du portail : carte titre (titre 22 px gras `#1A202C`, ministère porteur en sous-titre
  `#4A5568`, bouton **« Détails »** `#005566`), filtres en haut, **indicateurs sur cartes pastel avec icône**
  Font Awesome `#005566` empilés à gauche, analyses dans des cartes blanches arrondies (16 px) ;
- fond `#F4F6F9`, police **Century Gothic** (Questrial ou URW Gothic si elle n'est pas installée), onglet actif vert
  pâle `#DCFCE7` / `#14532D`, tableaux à en-têtes gras et lignes alternées `#F8F9FA`, espacement de 14 px ;
- pastels des indicateurs selon leur sens : bleu `#DBEAFE` (usage, abonnements), sarcelle `#D4F0EE` (couverture),
  vert `#D1E7DD` (progression), jaune `#FFF3CD` (montants, attention), rose `#F8D7DA` (déficit), gris `#E9ECEF`
  (calcul neutre), pêche `#FFE5CF` (horaires) ;
- **données** : le portail ne fixe pas de couleur pour l'économie numérique ; l'**indigo** (`#4338CA`, rampe
  `#EEF2FF` → `#3730A3`) est la seule famille libre (bleu = Eau, rouge = Routes, sarcelle = Santé, vert = états du
  portail). Il est réservé aux données — série principale, cartes, classements —, jamais à l'habillage. Comparaisons
  en ardoise `#64748B` ; rouge du portail `#D11135` réservé aux territoires sans établissement.

## Déploiement (Dokploy)

Technologie : Python (Dash / Plotly), servi par **gunicorn** via [wsgi.py](wsgi.py).

- **Dokploy** : type de build **Dockerfile** (à la racine), port du conteneur **8050**. Aucune variable n'est requise.
- **Docker** : `docker build -t inclusion-numerique-togo .` puis `docker run -p 8050:8050 inclusion-numerique-togo`.
- **Sans Docker** : `pip install -r requirements.txt` puis
  `gunicorn wsgi:server --bind 0.0.0.0:8050 --workers 2 --timeout 120 --preload`.
- **Sous-chemin** (ex. `https://…/inclusion-numerique/`) : définir `DASH_URL_BASE_PATHNAME=/inclusion-numerique/`
  (ou `DASH_REQUESTS_PATHNAME_PREFIX` si le proxy retire le préfixe).
- **Intégration dans le portail (iframe)** : même convention que le géoportail — `?header=false` masque la carte
  titre (le portail affiche la sienne) ; les filtres restent visibles (ex. `…/?header=false&vue=inclusion`).
- L'image ne contient que l'application et `data_processed/`. Comme dans le défi 1, les cartes s'affichent sur fond
  blanc avec les contours régionaux (sans internet) ; le fond CARTO sans libellés est une option de l'onglet
  Services financiers (« Fond de plan (internet) »).

## Structure

```
app.py                  point d'entrée local (python app.py)
wsgi.py, Dockerfile     mise en ligne (gunicorn)
src/
  config.py             chemins, sources, nomenclatures
  pipeline.py           préparation reproductible (data/ → data_processed/)
  audit.py              dictionnaire de données et journal de qualité
  indicators.py         filtres, tables territoriales, rangs, phases (fonctions pures)
  recommandations.py    règles A–D
  contexte.py           données en cache et vues filtrées
  layout.py             carte titre, barre de filtres, onglets et leurs réglages
  callbacks.py          cascade des filtres, réinitialisation, liens directs, rendu des onglets, exports
  vues.py               contenu des sept onglets (filtres → composants)
  composants.py         cartes, indicateurs, tableaux
  documentation.py      note « Détails »
  charts.py · theme.py  graphiques Plotly et jetons de couleur
  figures.py · rapport.py   cartes matplotlib et deck python-pptx
  docs.py               methodologie_et_limites.md
assets/                 feuille de style (charte du portail), intégration (?header=false), armoiries, favicon
data/                   sources (lecture seule)
data_processed/         tables nettoyées, géométries, contrôles
data_defi1/             contours préfectoraux du Défi 1 (archive uniquement)
tests/                  tests du tableau de bord (pytest)
```

## Documents

- `data_dictionary.md` : dictionnaire automatique (fichiers, colonnes, types, manquants, périodes, granularité, champs absents).
- `methodologie_et_limites.md` : méthode, jointures, formules, contrôles, limites et analyses impossibles.
