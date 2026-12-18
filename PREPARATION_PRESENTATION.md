# Préparation de la présentation — Inclusion numérique et financière (défi 2, Économie numérique)

Tous les chiffres ci-dessous ont été recalculés avec le code du projet (`src/`) sur les données de `data_processed/`,
périmètre par défaut : établissements de dépôt et de crédit (banques, micro-finance, mutuelles), statuts « en
activité » et « non renseigné », tous les agents mobile money.

---

## 1. Le pitch en 60 secondes (à dire tel quel)

> Notre question : au Togo, le mobile money peut-il remplacer les banques et les institutions de micro-finance là
> où elles n'existent pas ? Et où faut-il agir en priorité ?
>
> Nous avons croisé trois sources : les 19 788 agents mobile money géolocalisés du géoportail, les établissements
> financiers géolocalisés, et la population du recensement de 2022.
>
> Premier chiffre : **30 agents mobile money pour un seul établissement financier**. L'agent est le point d'accès
> le plus répandu.
>
> Deuxième chiffre : **22 communes, 759 599 habitants**, ont des agents mais **aucun établissement** recensé. Là,
> le mobile money est le seul accès.
>
> Troisième chiffre : dans ces communes, il y a **12,7 agents pour 10 000 habitants, contre 25,7 ailleurs**. Le
> mobile money complète l'offre formelle plus qu'il ne la remplace.
>
> Le tableau de bord classe les communes et chiffre l'action : **11 communes en priorité 1**, il leur manque
> **943 agents** et au moins **9 points de dépôt et de crédit**.

---

## 2. La question et la réponse du tableau de bord

1. **Question** : où le réseau d'agents mobile money supplée-t-il l'absence d'offre financière formelle, et où agir ?
2. **Réponse courte** : partout il y a des agents (117 communes sur 117), mais 22 communes n'ont aucun établissement.
3. **Nuance** : dans ces 22 communes, le réseau d'agents est deux fois moins dense qu'ailleurs.
4. **Priorités** : un indice de sous-desserte classe les 116 unités communales ; le top 10 est sur la page.
5. **Action** : 52 communes ciblées, dont 11 en priorité 1, avec un écart chiffré (agents à recruter, points à ouvrir).

---

## 3. D'où viennent les données

Les 8 fichiers sont dans `data/` (jamais modifiés). Les lignes sont comptées sur les fichiers bruts.

| Fichier | Ce que c'est | Source | Période | Échelle | Lignes |
|---|---|---|---|---|---|
| `file-agents-mobile-money-19-12-2024-16-55-32.csv` | Agents mobile money géolocalisés (opérateur, commune, canton) | Géoportail national du Togo, campagne de collecte PRISE ; page exacte : à vérifier dans l'énoncé du défi | Collecte PRISE 2021/22 ; extraction du 19/12/2024 | Point GPS | 19 788 |
| `agents-mobile-money.csv` | Schéma de la couche agents (46 champs décrits) | Géoportail national du Togo | Sans objet | Sans objet | 46 |
| `file-finance-etablissements-08-01-2025-17-49-30.csv` | Établissements financiers géolocalisés (banques, IMF, mutuelles, assurances) | Géoportail national du Togo, couche `finance_etablissements_banque` ; page exacte : à vérifier dans l'énoncé du défi | Période de collecte non indiquée ; extraction du 08/01/2025 | Point GPS | 738 |
| `finance-etablissements.csv` | Schéma de la couche établissements (107 champs décrits) | Géoportail national du Togo | Sans objet | Sans objet | 107 |
| `individus-utilisant-internet-de-la-population-.csv` | Individus utilisant Internet (% de la population) | Banque mondiale, World Development Indicators, indicateur IT.NET.USER.ZS (donnée UIT) | 1960–2023, valeurs jusqu'en 2022 | National | 64 |
| `observationdata-cxnvmoc.csv` | Abonnés Internet par technologie et opérateur, taux de pénétration | Export « observationdata » ; producteur non indiqué dans le fichier : à vérifier dans l'énoncé du défi | 2013–2019 | National (parfois par opérateur) | 160 |
| `observationdata-mesqyx.csv` | Marché des télécoms : abonnés, télédensité, chiffre d'affaires, investissement, parts de marché | Export « observationdata » ; producteur non indiqué : à vérifier dans l'énoncé du défi | 2013–2019 | National | 70 |
| `observationdata-kwwolwb.csv` | Population résidente par découpage administratif | INSEED, RGPH-5 (export « observationdata ») ; page exacte : à vérifier dans l'énoncé du défi | 2022 | Pays → canton | 759 |

**Sources externes**

- **Contours des préfectures** : OCHA COD-AB Togo (plateforme HDX), repris du défi 1 où les noms sont déjà
  rapprochés de ceux de la base PRISE. Licence CC BY-IGO. C'est la seule donnée extérieure à `data/` : les
  fichiers fournis n'ont aucune géométrie de zone.
- **Banque mondiale (WDI)** : le fichier Internet vient des World Development Indicators, licence CC BY 4.0.
- **Fond de carte CARTO** (optionnel, case « Fond de plan ») : © OpenStreetMap, © CARTO. Par défaut, la carte est
  sur fond blanc, sans internet.

---

## 4. Le traitement en 5 étapes (= les 5 notebooks)

**01 · Inventaire et qualité.** On liste les 8 fichiers, leurs variables et leur complétude. On compare les champs
décrits par le géoportail aux champs réellement fournis : beaucoup manquent (guichets, transactions, genre des
agents). Le pipeline exécute **47 contrôles automatiques : 45 conformes, 2 écarts documentés**.
- À citer : les 2 écarts sont l'ARPU (2,56 × 10¹³ FCFA en 2019, plus que le chiffre d'affaires total : unité
  incohérente, série exclue) et les taux de pénétration déclarés en « Nombre » alors que ce sont des %.

**02 · Nettoyage et préparation.** Chaque transformation de `src/pipeline.py`, avec tableau avant/après. Aucune valeur
n'est imputée.
- Le fichier de population ne dit pas le niveau de chaque ligne : la hiérarchie (pays → région → préfecture →
  commune → canton) est reconstruite par **sommes exactes** (un parent = la somme de ses enfants).
- 117 communes PRISE → **116 unités de population** (Danyi 1 et Danyi 2 sont fusionnées dans le recensement).
  2 libellés corrigés et vérifiés par les sommes : Amou 3, Est-Mono 3. Le Grand Lomé est rattaché à Maritime.
- Coquille corrigée « Micro-Finace » → micro-finance. 14 valeurs de statut regroupées en 3 classes.
- Le notebook rejoue tout le pipeline et vérifie que les tables sont **identiques** à celles du tableau de bord.

**03 · Indicateurs.** Chaque formule, calculée par `src/indicators.py`, puis recalculée à la main. Vérifications
croisées : la somme des régions donne le total national (19 788 agents, 656 établissements, 8 095 498 habitants).

**04 · Analyses et résultats.** Usage d'Internet, marché des télécoms, réseau des points de service, cartes,
inégalités entre territoires, complémentarité mobile money / offre formelle.

**05 · Priorisation et recommandations.** Indice de sous-desserte, sensibilité aux pondérations et aux seuils,
recommandations par commune et par préfecture, chiffrées.

---

## 5. Les calculs

### Les 4 indicateurs de la page

| Indicateur | Formule | Exemple (national) |
|---|---|---|
| Agents mobile money | nombre d'agents de la sélection | **19 788** ; 8 095 498 hab. ÷ 19 788 = **409 habitants par agent** |
| Établissements financiers | établissements de dépôt et de crédit, statut « en activité » ou « non renseigné » | **656** (sur 738 dans le fichier) ; 8 095 498 ÷ 656 = **12 341 hab. par établissement** |
| Communes sans établissement | communes avec agents mais 0 établissement / nombre de communes | **22 sur 116**, soit **759 599 habitants** (9,4 % de la population) |
| Usage d'Internet | valeur Banque mondiale de la dernière année | **37,6 %** en 2022 (4,5 % en 2013) |

Pourquoi 656 et pas 738 : le fichier compte aussi 69 assurances (pas de dépôt ni de crédit) et des établissements
« déclarés non opérationnels » (fermés, en construction…).

### Distance agent → établissement (haversine)

- Distance du grand cercle sur la sphère terrestre, rayon **6 371 km** :
  d = 2R · arcsin(√(sin²(Δφ/2) + cos φ₁ · cos φ₂ · sin²(Δλ/2))).
- Pour chaque agent, on cherche l'établissement le plus proche (BallTree, scikit-learn). C'est une distance **à vol
  d'oiseau**, pas un temps de trajet.
- Exemple : un agent de **Kpendjal 2** (10,779 N ; 0,629 E) a son établissement le plus proche, la COOPEC SIFA de
  Naki Est (Kpendjal-Ouest 1), à **27,2 km**.
- National : distance médiane **0,73 km** ; **74,0 %** des agents à moins de 2 km ; **15,2 %** à plus de 5 km.

### Indice de sous-desserte (top 10)

1. Pour chaque commune, 4 indicateurs : habitants par agent, habitants par établissement, distance médiane au premier
   établissement, part des agents à plus de 5 km.
2. Chaque indicateur devient un **rang centile** de 0 à 1 (1 = la commune la moins bien desservie). Une commune sans
   établissement prend le rang le plus défavorable pour « habitants par établissement ».
3. Indice = **moyenne simple** des 4 rangs, poids égaux.

Exemple, **Kpendjal 2** (40 462 hab., 5 agents, 0 établissement) :
(1,000 + 0,910 + 0,974 + 0,927) ÷ 4 = **0,95**, la première du classement.

Couleur de l'indice : vert jusqu'à 0,5 (la médiane), jaune à 0,75, rouge à 1.

Sensibilité aux poids : en doublant le poids d'un indicateur, 9 ou 10 communes du top 10 restent les mêmes.

### Recommandations : les 4 critères et la priorité

| Critère | Règle |
|---|---|
| A · Aucun établissement | 0 établissement et au moins 1 agent |
| B · Peu d'agents | habitants par agent > 2 × la référence nationale (2 × 409) |
| C · Éloignement | distance médiane agent → établissement > 10 km |
| D · Dispersion | au moins 1 établissement, mais ≥ 50 % des agents à plus de 5 km |

**Priorité = nombre de critères remplis** : 3 critères → priorité 1 ; 2 → priorité 2 ; 1 → priorité 3.

**Agents à recruter** = arrondi supérieur de (population ÷ 409) − agents présents. C'est un écart, pas une prévision.

Exemple, **Est-Mono 2** (101 866 hab., 99 agents, 1 établissement) : 1 029 habitants par agent (> 818 : critère B),
distance médiane 16,7 km (> 10 : critère C), 57 % des agents à plus de 5 km (critère D) → 3 critères, priorité 1.
Agents cibles : 101 866 ÷ 409,1 → **249** ; il en manque **150**.

Résultat : **52 communes** ciblées (11 en priorité 1, 11 en priorité 2, 30 en priorité 3) et **14 préfectures**.
Priorité 1 : **943 agents** et au moins **9 points** de dépôt/crédit. Ensemble : **3 940 agents** et **22 points**.

### Méthode des seuils (sensibilité)

On refait le calcul avec 3 valeurs pour chaque seuil : éloignement 3/5/7 km, distance médiane 8/10/12 km, multiple
1,5/2/2,5. Soit 27 combinaisons. Dans **les 27**, les **11 communes de priorité 1 restent toutes en priorité 1**.
Avec un multiple de 1,5, la liste passe à 13 à 15 communes. Le classement ne dépend donc pas d'un choix de seuil.

### Usage d'Internet : TCAM et phases

- Variation annuelle = valeur de l'année − valeur de l'année précédente (en points).
- TCAM 2013–2022 = (37,62 ÷ 4,5)^(1/9) − 1 = **26,6 % par an**.
- Plus forte hausse : **2020, +8,3 points**. Le rythme moyen est 2,6 fois plus rapide après 2017.
- Phases : recul si la variation est < −0,25 pt ; stagnation si |variation| ≤ 0,25 pt ; accélération si elle dépasse
  la précédente de plus de 0,1 pt ; rythme constant si l'écart est ≤ 0,1 pt ; sinon progression ralentie.

### Concentration du marché (HHI)

HHI = somme des carrés des parts de marché (en %). 2019 : Togocom 51,44 %, Moov 48,56 %.
51,44² + 48,56² = **5 004**. Avec deux opérateurs, le minimum possible est 5 000 (50/50) : c'est un **duopole
équilibré**. 10 000 serait un monopole.

### Complémentarité ou substitution

Les 94 communes équipées sont réparties en 3 groupes (terciles) selon leur nombre d'établissements pour 100 000 hab.
Densité d'agents pour 10 000 hab. : **12,7** (aucun établissement) · 13,5 (faible) · 26,6 (moyenne) · **35,6**
(forte). Corrélation de rang (Spearman) entre les deux densités : **0,51** sur 116 communes, **0,45** hors Grand Lomé.
Lecture : plus il y a d'établissements, plus il y a d'agents. Le mobile money suit l'offre formelle.

---

## 6. Les choix techniques, et pourquoi

- **Python** : autorisé par le programme (JavaScript, Python ou R ; pas Power BI). Tout est en code, donc
  reproductible et vérifiable.
- **De Streamlit à Dash** : Streamlit réexécute tout le script à chaque clic et impose sa mise en page. Dash permet de
  reproduire exactement le gabarit des cas d'usage du géoportail (carte titre, filtres, colonnes, bouton « Détails »),
  ne recalcule que ce qui change (callbacks), et se sert comme une application web standard (WSGI, gunicorn).
  C'est aussi la technologie du défi 1 : les projets sont cohérents.
- **Plotly** : graphiques et cartes interactifs (survol, zoom), intégrés à Dash ; même bibliothèque pour la page et
  les notebooks.
- **pandas** pour tous les calculs ; **GeoPandas** et **scikit-learn** (BallTree, distances) seulement pour la
  préparation ; la page n'en a pas besoin.
- **Notebooks** : 5 notebooks exécutés, avec leurs résultats. Les cartes sont des **images fixes**, lisibles partout,
  y compris sur GitHub. Les graphiques Plotly sont **interactifs** : ils s'affichent dans les copies HTML
  (`notebooks/html/`), pas dans l'aperçu de GitHub.
- **Tests** (pytest) : valeurs de référence, toutes les combinaisons de filtres, liens directs, carte, top 10.
  Chaque notebook se termine par une vérification : ses chiffres = ceux du tableau de bord.
- **Docker, gunicorn, Dokploy** : une image `python:3.12-slim`, servie par gunicorn sur le port 8050. Dokploy
  construit l'image depuis le dépôt GitHub. Les données sont chargées une fois au démarrage (`--preload`).
- **Charte du géoportail** : fond #F4F6F9, cartes blanches, bouton « Détails » et icônes #005566, Century Gothic,
  cartes indicateurs pastel, pied de page « © République Togolaise ». La couleur du thème (**indigo**) est réservée
  aux données : le portail ne fixe pas de couleur pour le numérique, et l'indigo ne se confond ni avec le bleu de
  l'Eau, ni avec le rouge des Routes, ni avec le vert du portail. Le rouge du portail marque l'absence d'établissement.

---

## 7. Les limites, et la réponse à donner

| Limite | Réponse |
|---|---|
| Une seule extraction des points de service, sans date individuelle | On montre une photographie (2021/22), pas une évolution. C'est dit sur la page et dans « Détails ». |
| « Aucun établissement » ≠ aucun service | On ne compte que les établissements recensés dans le fichier. Une vérification de terrain précède toute décision. |
| Distances à vol d'oiseau | Il n'y a pas de réseau routier dans les données. La distance réelle est plus longue : nos chiffres sont un minimum. |
| Pas de transactions ni de comptes | On mesure l'accès (où sont les points), pas l'usage réel du mobile money. |
| Internet seulement au niveau national | Aucune donnée par région : l'indicateur ne suit pas les filtres, c'est indiqué. |
| Séries télécoms arrêtées en 2019 | Ce sont les seules fournies. On ne prolonge aucune série. |
| Pas de contours communaux | Les cartes sont par préfecture ; les communes sont montrées par leurs points. |
| Corrélation ≠ causalité | La complémentarité est une lecture descriptive ; aucune conclusion causale. |
| Écart dans un document | `methodologie_et_limites.md` indique encore 38,2 agents pour 10 000 hab. dans le groupe le plus équipé ; le code actuel donne 35,6 (versions de pandas). C'est 35,6 qui est sur la page, les notebooks et le rapport. |

---

## 8. Les 10 questions pièges probables du jury

1. **« D'où viennent exactement vos données ? »** — Du géoportail national (agents PRISE et établissements), du
   recensement RGPH-5 de l'INSEED, de la Banque mondiale pour Internet. Les contours viennent d'OCHA, via le défi 1.
   Tout est listé dans « Détails » et le notebook 01.
2. **« Pourquoi 656 établissements et pas 738 ? »** — Nous gardons ceux qui font du dépôt et du crédit, actifs ou au
   statut inconnu. On retire 69 assurances et les établissements déclarés fermés ou en construction.
3. **« Avez-vous inventé ou estimé des valeurs ? »** — Non. Aucune imputation. Une donnée absente est affichée
   « non disponible ». Le notebook 02 prouve que le pipeline reproduit les tables à l'identique.
4. **« Pourquoi des poids égaux dans l'indice ? »** — Pour ne pas privilégier un critère sans justification. Nous
   avons testé d'autres poids (notebook 05) : en doublant le poids de n'importe quel indicateur, 9 ou 10 des 10
   communes restent dans le top 10. Seul un classement sur le seul nombre d'établissements change la moitié de la liste.
5. **« Vos seuils (5 km, 10 km, 2 fois la référence) sont arbitraires. »** — Nous les avons testés : sur 27
   combinaisons, les 11 communes de priorité 1 le restent toujours.
6. **« Une distance à vol d'oiseau, ce n'est pas réaliste. »** — C'est vrai, il n'y a pas de routes dans les données.
   C'est un minimum : la vraie distance est plus longue, donc nos priorités sont prudentes.
7. **« Le mobile money remplace-t-il les banques ? »** — Non : il les complète. Là où il n'y a pas d'établissement,
   il y a deux fois moins d'agents par habitant (12,7 contre 25,7 pour 10 000).
8. **« Pourquoi Dash et pas Power BI ? »** — Power BI n'est pas autorisé par le programme. Dash reproduit le gabarit
   du géoportail et tout reste en code, donc vérifiable.
9. **« Comment savoir que la page et les notebooks donnent les mêmes chiffres ? »** — Ils appellent les mêmes
   fonctions, et chaque notebook se termine par une cellule de vérification. Les tests automatiques vérifient aussi
   les valeurs de référence.
10. **« Que feriez-vous avec plus de données ? »** — Les transactions et les comptes pour mesurer l'usage réel, des
    dates de collecte pour suivre l'évolution, le réseau routier pour des temps d'accès, et l'usage d'Internet par
    région.

---

## 9. Les chiffres à connaître par cœur

- **19 788** agents mobile money · **656** établissements de dépôt et de crédit · **30** agents par établissement
- **409** habitants par agent · **12 341** habitants par établissement · **8 095 498** habitants (RGPH-5 2022)
- **22** communes sans établissement sur 116 · **759 599** habitants (9,4 %)
- Kpendjal : seule préfecture sans aucun établissement (88 365 hab.)
- Savanes **18 746** hab. par établissement, Maritime **9 930**
- **74 %** des agents à moins de 2 km d'un établissement · **15,2 %** à plus de 5 km
- Internet : **4,5 %** (2013) → **37,6 %** (2022), × 8,4 · plus forte hausse en 2020 (+8,3 pts)
- Marché mobile 2019 : Togocom **51,4 %**, Moov **48,6 %**, HHI **5 004**
- **12,7** contre **25,7** agents pour 10 000 hab. (sans / avec établissement)
- **52** communes ciblées, **11** en priorité 1, **943** agents et **9** points à ouvrir en priorité 1
- **47** contrôles qualité, **45** conformes
