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
python -m pytest          # valeurs de référence, toutes les combinaisons de filtres, cascade, liens, carte, top 10
```

Le pipeline cherche les contours préfectoraux dans `../defi1/data/processed/prefectures.gpkg`, puis dans
`data_defi1/prefectures.gpkg` (copie incluse dans l'archive). Sans eux, les cartes choroplèthes sont remplacées
par un message explicite ; les cartes de points restent disponibles.

## Page du tableau de bord

Une **page unique**, au gabarit des cas d'usage du géoportail (ex. « Implantation de forages »), tenant dans un écran :

| Zone | Contenu |
|---|---|
| Carte titre | Titre (l'entité porteuse est ajoutée par le Lab), bouton **« Détails »** et bouton **plein écran** |
| Filtres | Région, préfecture (en cascade) et opérateur mobile money ; « Toutes / Tous » par défaut |
| Gauche | 4 indicateurs, valeur et nom seulement, précision au survol (agents mobile money, établissements financiers, communes sans établissement, usage d'Internet) et le **Top 10 des communes prioritaires**, indice coloré vert → rouge |
| Centre | Usage d'Internet 2000–2022 ; distance des agents au premier établissement |
| Droite | Carte des habitants par établissement financier (en rouge : aucun établissement), légende en encart, fond de plan au choix |
| Pied de page | « © République Togolaise » et date de mise à jour, comme le portail ; masqué avec `?header=false` |

Le bouton **« Détails »** ouvre la note du cas d'usage : contexte et objectifs, les 4 indicateurs de la page, indicateurs clés, sources, principaux
constats, recommandations, choix techniques, limites et liste des notebooks (chiffres recalculés au démarrage).
Le reste de l'analyse (télécommunications, répartitions, matrice des inégalités, recommandations détaillées,
méthode et contrôles) est dans les **notebooks**.

**Liens directs** : `?region=Savanes&prefecture=Kpendjal&operateur=Moov` ouvre la page déjà filtrée.

## Notebooks

Le dossier `notebooks/` reproduit l'analyse pas à pas, en français, avec ses sorties ; une copie HTML de chacun est
dans `notebooks/html/` (graphiques interactifs : plotly.js chargé depuis son CDN). Ils appellent les fonctions de
`src/` (pipeline, indicateurs, recommandations, graphiques) et se terminent par une cellule qui vérifie que leurs
chiffres sont identiques à ceux du tableau de bord.

| Notebook | Contenu |
|---|---|
| `01_inventaire_et_qualite` | Sources, fichiers, variables, complétude, champs absents, 47 contrôles, anomalies |
| `02_nettoyage_et_preparation` | Chaque transformation du pipeline (avant/après, justification) ; reconstruction complète vérifiée à l'identique |
| `03_indicateurs` | Définitions et formules, calculs pas à pas, vérifications croisées |
| `04_analyses_et_resultats` | Internet, télécommunications, points de service, cartes, inégalités, complémentarité |
| `05_priorisation_et_recommandations` | Indice de sous-desserte, sensibilité aux pondérations et aux seuils, recommandations chiffrées |

```bash
pip install -r requirements.txt -r requirements-notebooks.txt
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 0*.ipynb
jupyter nbconvert --to html --output-dir html 0*.ipynb
```

Les dépendances Jupyter ne sont pas dans `requirements.txt` ni dans l'image Docker (`notebooks/` est exclu par
`.dockerignore`).

## Charte graphique

Reprise du géoportail [analyse.geoportail.gouv.tg](https://analyse.geoportail.gouv.tg) (valeurs relevées sur ses
tableaux de bord) et consigne du programme Data Challenge (« couleurs alignées avec la thématique ») :

- gabarit des cas d'usage du portail : carte titre (titre 22 px gras `#1A202C`, sans sous-titre d'entité,
  bouton **« Détails »** `#005566`), pied de page du portail (fond blanc, filet `#DEE2E6`, texte `#869099`), filtres en haut, **indicateurs sur cartes pastel avec icône**
  Font Awesome `#005566` empilés à gauche, analyses dans des cartes blanches arrondies (16 px) ;
- fond `#F4F6F9`, police **Century Gothic** (Questrial ou URW Gothic si elle n'est pas installée),
  bouton plein écran carré, top 10 à en-têtes gras sur fond bleu très pâle `#E7F1FB`, tableaux à en-têtes gras et lignes alternées `#F8F9FA`, espacement de 14 px ;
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
  titre (le portail affiche la sienne) ; les filtres restent visibles (ex. `…/?header=false&region=Kara`).
- L'image ne contient que l'application et `data_processed/`. Comme dans le défi 1, les cartes s'affichent sur fond
  blanc avec les contours régionaux (sans internet) ; le fond CARTO sans libellés est une option de la carte
  (« Fond de plan », internet requis).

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
  layout.py             page unique : carte titre, filtres, grille 3 colonnes
  callbacks.py          cascade des filtres, liens directs, contenu, plein écran, note « Détails »
  page.py               contenu de la page (filtres → indicateurs, top 10, graphiques, carte)
  composants.py         cartes, indicateurs, graphiques
  documentation.py      note « Détails »
  charts.py · theme.py  graphiques Plotly et jetons de couleur
  figures.py · rapport.py   cartes matplotlib et deck python-pptx
  docs.py               methodologie_et_limites.md
assets/                 feuille de style (charte du portail), intégration (?header=false), armoiries, favicon
data/                   sources (lecture seule)
data_processed/         tables nettoyées, géométries, contrôles
data_defi1/             contours préfectoraux du Défi 1 (archive uniquement)
tests/                  tests du tableau de bord (pytest)
notebooks/              5 notebooks exécutés (+ html/) ; dépendances : requirements-notebooks.txt
```

## Documents

- `data_dictionary.md` : dictionnaire automatique (fichiers, colonnes, types, manquants, périodes, granularité, champs absents).
- `methodologie_et_limites.md` : méthode, jointures, formules, contrôles, limites et analyses impossibles.
