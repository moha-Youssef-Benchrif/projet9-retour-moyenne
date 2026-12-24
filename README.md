# Projet 9 — Trading par retour à la moyenne

Projet **éducatif** d'analyse historique. Ce n'est pas un conseil en investissement.

## Installation et lancement

```
pip install -r requirements.txt      # exécution ; requirements.lock = versions exactes testées
pip install -r requirements-dev.txt  # + tests, qualité de code, génération des documents
python -m pytest -q                  # tests (réseau simulé, aucun accès Yahoo requis)
python -m streamlit run app.py       # interface ; cliquer sur « Mettre à jour les données »
```

Avec Docker (non testé ici, voir « Ingénierie et livraison ») : `docker build -t projet9-retour-moyenne .` puis `docker run --rm -p 8501:8501 -v projet9-donnees:/app/data projet9-retour-moyenne`.

Carnet : `Projet9_RetourMoyenne.ipynb` (exécutable de haut en bas). Sources : [Sources.md](Sources.md). Rapport : [RAPPORT.md](RAPPORT.md). Démonstration : [DEMO.md](DEMO.md).

## Architecture

| Module | Rôle |
|---|---|
| `meanrev/config.py` | Univers, paramètres (`Params`), tableau des hypothèses |
| `meanrev/data.py` | Collecte Yahoo, nettoyage, cache, traçabilité (`data/trace.csv`), prix d'ouverture ajustés |
| `meanrev/engine.py` | Indicateurs, machine à états, décalage, coûts, transactions, drawdown |
| `meanrev/metrics.py` | Métriques, séparation Réglage/Test, référence, optimisation sur le Réglage |
| `meanrev/viz.py` | Figures Plotly |
| `meanrev/regimes.py` | Régimes de marché (volatilité × tendance), causaux |
| `meanrev/controles.py` | Contrôles de cohérence à la demande et lancement de pytest |
| `meanrev/navigation.py` | Navigation à deux niveaux : groupes, pages, liens directs, précédent et suivant |
| `meanrev/aide.py` | Texte de la page Aide (guide, glossaire, limites) |
| `meanrev/ui.py` | Habillage : CSS, cartes KPI, tableaux (formats français, pastilles, barres), notes de lecture |
| `meanrev/statistiques.py` | Significativité : entrées au hasard (Monte Carlo), bootstrap par blocs, walk-forward, exposition égale |
| `meanrev/regles.py` | Règles de signal alternatives (z-score, « acheter la baisse », z robuste) comparées avec le même moteur |
| `meanrev/portefeuille.py` | Portefeuille équipondéré de la stratégie sur plusieurs actifs, corrélations, comparaison à l'achat-conservation |
| `meanrev/couts.py` | Coût d'exécution qui dépend de la volatilité (scénarios) |
| `meanrev/robustesse.py` | Robustesse : carte de sensibilité, coût d'équilibre, exécution à l'ouverture, sous-périodes, univers élargi, coût d'emprunt |
| `meanrev/diagnostic.py` | Diagnostic : exposant de Hurst, test ADF, demi-vie, rendement après signal, taille de position par cible de volatilité, paires et cointégration |
| `meanrev/analyse.py` | Analyse des résultats : rendements mensuels, Sharpe glissant, pires pertes avec dates et durées, fenêtre de zoom d'une transaction, comparaison de deux jeux d'hypothèses (A/B) |
| `meanrev/partage.py` | Lien d'un scénario (hypothèses dans l'URL), CSV (« ; », virgule décimale, BOM), tableau de métriques |
| `meanrev/fiche.py` | Fiche d'une page en PDF (A4, matplotlib) : question, hypothèses, résultats, courbe, limites |
| `meanrev/quiz.py` | Quiz de révision : lit les questions et réponses de `REVISION.md` (§6 et §8), ordre reproductible, décompte |
| `pyproject.toml` | Version, configuration de `ruff`, `mypy`, `pytest` et de la couverture |
| `Dockerfile`, `.github/workflows/ci.yml`, `.pre-commit-config.yaml` | Image d'exécution, intégration continue, contrôles avant chaque commit |
| `meanrev/lecture.py` | Phrases de lecture calculées à partir des chiffres (sans Streamlit) |
| `.streamlit/config.toml` | Thème (blanc cassé, noir d'encre, gris), barre d'outils minimale |
| `app.py` | Interface Streamlit |
| `soutenance/` | Soutenance : captures de repli, génération de la fiche d'une page et du PDF de repli, répétition avec les questions du jury |
| `identite.json` | Champs d'identité (auteur, établissement…) lus par les générateurs de documents |
| `concepts/` | PDF des concepts clés et de leur interprétation (extrait du guide, du glossaire et de la présentation) |
| `interface/` | Guide de référence de l'interface (PDF) : inventaire relevé dans l'application, puis mise en page |
| `fonctionnalites/` | Catalogue illustré des fonctionnalités (PDF) : cartes mentales, schémas, visualisations, feuilles de route |
| `guide/` | Guide d'utilisation du site (PDF) : texte, cartes mentales, captures réelles, génération |
| `tests/` | 420 tests pytest (dont 6 tests par propriétés `hypothesis`) |

## Ingénierie et livraison (phase 5)

- **Intégration continue** (`.github/workflows/ci.yml`) : à chaque envoi, `ruff check .`, `mypy` et `pytest --cov` (seuil 90 %). Exécutée avec succès sur GitHub (Ubuntu, Python 3.11) le 2026-12-09 après correction d'une erreur de syntaxe du premier envoi ; la CI et la suite locale (Windows) donnent le même résultat. Couverture mesurée en local le 2026-12-11 : **94,5 %** (92 % le 2026-12-09) des lignes et branches de `meanrev/` (l'interface `app.py` est exercée par `AppTest` mais n'est pas dans la mesure).
- **Qualité de code** : `ruff` (E, W, F, I, B, UP, BLE ; la règle E501 sur la longueur des lignes est désactivée : les phrases françaises des lectures dépassent 160 caractères), `pre-commit`, annotations de types sur **tous** les modules de `meanrev/` (23 fichiers), vérifiées par `mypy` avec `disallow_untyped_defs`. Dans les modules d'affichage (`ui`, `viz`, `fiche`, `lecture`), les paramètres d'objets pandas ou Plotly très variés sont annotés `Any` : la vérification y garantit que chaque fonction a une signature, pas que chaque indexation pandas est prouvée (quelques `cast(Any, …)` contournent des faux positifs de `pandas-stubs`).
- **Dépendances** : `requirements.lock` donne les versions exactes ; la suite complète (290 tests à ce moment-là) a été passée dans un environnement propre installé depuis ce fichier.
- **Tests par propriétés** (`tests/test_causalite.py`) : `hypothesis` cherche des séries de prix et des hypothèses où changer le futur modifierait le passé (backtest, indicateurs, régimes, Sharpe glissant), où le décalage serait appliqué deux fois ou où les frais amélioreraient le résultat. Contrôle de sensibilité : une fuite injectée volontairement (z décalé d'une barre vers le futur, décalage oublié) est bien détectée.
- **Source de secours** : si Yahoo échoue **et** qu'aucun cache Yahoo n'existe, l'application tente Stooq. Les prix de Stooq ne sont **pas ajustés des dividendes** : statut `secours` tracé, bandeau d'avertissement, jamais mélangés à une série Yahoo. **Limite constatée le 2026-12-09** : Stooq répond par une vérification de navigateur JavaScript aux clients automatiques ; elle n'est pas contournée, donc en conditions réelles ce secours est indisponible (l'échec est tracé avec les deux erreurs). Le repli est testé sur des réponses simulées.
- **Docker** : `Dockerfile` d'exécution (application seule, utilisateur sans privilèges, volume `/app/data`, contrôle de santé). **Non construit** sur la machine de développement (Docker absent) ; vérifié seulement en lançant l'application depuis un dossier contenant exactement les fichiers copiés, avec un environnement propre aux versions du verrou (santé 200, polices servies). Dans l'image, la page *Contrôles* explique que la suite de tests n'y est pas installée.
- **Version** : `1.1.0` (`meanrev.__version__`, `pyproject.toml`, première entrée de `CHANGELOG.md`, balise git `v1.1.0` ; la `v1.0.0` reste en place).

## Règles de signal (phase 7)

Onglet **Règles de signal** de la page *Robustesse* : le z-score est comparé à « acheter la baisse » (rendement sur 5 jours rapporté à la volatilité) et à un z robuste fondé sur la médiane, avec les **mêmes** seuils, stops, durée maximale, décalage et coûts. Seule la mesure de l'écart change (`engine.backtest(score=...)`, `meanrev/regles.py`). La comparaison ne désigne aucune règle gagnante : les seuils ont été pensés pour le z-score, ce qui peut désavantager les autres règles.

## Portefeuille multi-actifs (phase 8)

Onglet **Portefeuille** de la page *Comparaison actifs* : la stratégie tourne sur chaque ETF du cache séparément (mêmes hypothèses), puis les rendements nets sont combinés à parts égales avec rééquilibrage quotidien, sur la période Test commune à tous les actifs, et comparés au même mélange en achat-conservation (`meanrev/portefeuille.py`). Corrélation des rendements de la stratégie entre actifs, nombre moyen d'actifs en position. Limites : aucun coût de rééquilibrage du portefeuille n'est modélisé, et ces cinq ETF ne couvrent pas tous les marchés.

## Filtre de tendance (phase 14)

Onglet **Filtre de tendance** de la page *Robustesse* : un achat n'est permis que si le prix de clôture est au-dessus de sa moyenne mobile (50, 100 ou 200 jours, fixées d'avance et non optimisées) ; en mode long/short, un short seulement en dessous. Le filtre ne porte que sur les entrées ; sorties, stops, durée maximale, décalage et coûts sont inchangés (`meanrev/filtre.py`, option `tendance` du moteur, causale). Sur le cache SPY (Test, réglages par défaut), le filtre retire des transactions : 36 en base contre 25 (200 jours), 17 (100 jours) et 5 (50 jours), avec un rendement net de 84,1 % en base contre 44,5 %, 34,7 % et 10,4 %. Ces chiffres décrivent le passé de cet actif ; ils ne disent pas qu'un filtre est « meilleur ». La valeur p est ≈ 0,002 sauf pour 50 jours (0,008, 5 transactions seulement).

## Règles de sortie (phase 15)

Onglet **Règles de sortie** de la page *Robustesse* : sept variantes fixées d'avance, qui ne modifient chacune qu'un réglage de sortie (sans durée maximale, 10 ou 40 jours, sans stop de perte, sans stop sur z, aucun garde-fou) ; entrées et coûts sont identiques (`meanrev/sorties.py`). Sur le cache SPY (Test, réglages par défaut, mesuré le 2026-12-10), les garde-fous ne se déclenchent jamais : 100 % des sorties sont des retours à la moyenne et seules la durée de 10 jours (75,5 % net) change le résultat (base : 84,1 %). Sur le Réglage, retirer le stop de perte fait passer le rendement de 72,5 % à 30,8 % et la perte maximale de −23,7 % à −30,9 %. Ces chiffres décrivent ces données ; un garde-fou jamais déclenché n'est pas pour autant inutile.

## Coupure Réglage / Test (phase 16)

Onglet **Coupure Réglage / Test** de la page *Robustesse* : les réglages ne bougent pas, seule la date qui sépare Réglage et Test change (parts de Réglage de 50, 60, 70 et 80 %, fixées d'avance ; `meanrev/coupure.py`). Chaque ligne donne le rendement net du Test, l'achat-conservation de la même période, le Sharpe, la perte maximale, le nombre de transactions et la valeur p. Sur le cache SPY (réglages par défaut, mesuré le 2026-12-10), le rendement net du Test reste positif pour les quatre coupures (de 40,7 % à 92,9 %, 25 à 56 transactions) mais reste inférieur à l'achat-conservation de la même période à chaque fois (de 95,3 % à 322,9 %) : la stratégie est exposée peu de temps. Les Tests se chevauchent et reposent sur les mêmes données : ce n'est pas de la confirmation indépendante.

## Ordre des transactions (phase 17)

Onglet **Ordre des transactions** de la page *Significativité* : les transactions clôturées du Test sont permutées au hasard (graine fixe, 500 à 5 000 tirages, au moins 10 transactions ; `meanrev/sequences.py`). Le rendement total est identique dans tous les ordres ; la perte maximale et la plus longue série de transactions perdantes changent. La courbe n'est construite qu'à la clôture des transactions : ses pertes sont plus faibles que la perte maximale journalière. Sur le cache SPY (Test, réglages par défaut, mesuré le 2026-12-10) : 36 transactions, perte maximale dans l'ordre réel −2,4 % (cas défavorable à 5 % des tirages : −4,1 % ; 17,9 % des ordres aléatoires sont plus sévères), plus longue série perdante 1 (médiane des tirages 1, 95 % des tirages jusqu'à 2, maximum 3). Ces tirages réarrangent des transactions passées ; ils ne bornent pas le risque futur.

## Pires jours du marché (phase 18)

Section **Les pires jours du marché** de la page *Drawdown* : les 10 jours où l'actif a le plus baissé sur la période choisie (Test ou Réglage), avec l'exposition détenue ce jour-là (position effective, après décalage) et le rendement net de la stratégie (`meanrev/stress.py`). Sur le cache SPY (réglages par défaut, mesuré le 2026-12-11) : sur le Test, le pire jour de l'actif est à −5,9 % ; la stratégie était exposée à 3 de ces 10 jours ; effet cumulé des 10 jours −36,8 % pour l'actif et −12,9 % pour la stratégie nette. Sur le Réglage (pire jour −10,9 %, le 2020-03-16, où la stratégie était exposée) : exposée 3 fois sur 10, effet cumulé −57,6 % pour l'actif contre −23,2 % pour la stratégie. Ce sont des jours passés ; ils ne disent rien de la réaction à un krach futur.

## Coût dépendant de la volatilité (phase 9)

Sous-section de l'onglet **Coûts** (page *Robustesse*) : le coût par unité échangée devient frais + slippage de base + **facteur × volatilité quotidienne connue la veille** (`meanrev/couts.py`). Cinq facteurs en scénario (0 à 0,20) ; les positions ne changent pas ; le facteur 0 redonne exactement le résultat de base (vérifié par un test). Le facteur est un **scénario**, jamais mesuré : le projet n'a aucune donnée d'écart acheteur-vendeur.

## Guide d'utilisation (PDF)

`Projet9_Guide_utilisation.pdf` (46 pages) : comment interagir avec chacune des 17 pages, comment lire et interpréter les résultats, deux cartes mentales (usage du site, concepts), une méthode de jugement en sept questions, sept expériences guidées, un récapitulatif des concepts, un dépannage, et en annexes les hypothèses par défaut, les adresses directes, le glossaire et les limites. Source : `guide/guide.md` ; génération : `python guide/build_guide.py` (Edge requis ; les cartes sont rendues par `mmdc` et leurs PNG sont versionnés dans `guide/build/`). Captures : `node guide/capture_guide.js` (application lancée, `APP_URL`). Les chiffres du texte viennent de la collecte du 2026-12-05 (`REVISION.md` §5) ; les captures ont été reprises le 2026-12-11 avec le même cache (SPY jusqu'au 2026-12-09, les autres actifs jusqu'au 2026-12-04), d'où de petits écarts signalés dans le guide. Vérifications : `tests/test_guide.py` (12 tests).

## Concepts clés et interprétation (PDF)

`Projet9_Concepts_cles.pdf` (32 pages) : les concepts du site par famille (définition, page où les voir), l'interprétation de chacune des 17 pages avec ses pièges, la méthode de jugement en sept questions, le texte et les notes de l'orateur des 25 diapositives de la présentation, puis en annexes le glossaire complet (50 termes, formules) et les limites. Tout est **extrait** de `guide/guide.md`, de `meanrev/aide.py` et de `Projet9_Presentation.pptx` (rien n'est recopié à la main). Les chiffres de la présentation datent du 5 décembre 2026 (version 1.0.0) : le document le signale. Génération : `python concepts/build_concepts.py` (Edge requis). Vérifications : `tests/test_concepts.py`.

## Guide de référence de l'interface (PDF)

`Projet9_Guide_interface.pdf` (38 pages) : chaque zone de l'écran, chaque contrôle (type, valeurs possibles, défaut, bulle d'aide, clé dans l'adresse) et chacune des 17 pages avec ses onglets, ses indicateurs et ses tableaux. Les libellés, valeurs et défauts sont **relevés dans l'application réelle** (`python interface/inventaire.py`, banc d'essai `AppTest`) puis mis en page par `python interface/build_interface.py` (Edge requis). Vérifications : `tests/test_interface.py`.

## Catalogue des fonctionnalités (PDF)

`Projet9_Catalogue_fonctionnalites.pdf` (31 pages) : toutes les fonctionnalités famille par famille, avec carte mentale, schéma d'architecture, flux de calcul, machine à états, schéma de validation, visualisations calculées avec le code du projet (SPY, hypothèses par défaut, cache local), galerie d'écrans réels, feuilles de route (réalisée, décisions en attente, limites, pistes non décidées) et annexes générées depuis le code. Génération : `python fonctionnalites/build_fonctionnalites.py` (Edge et `mmdc` requis).

## Soutenance (phase 6)

- **Démonstration de 5 minutes** minutée en 8 étapes : [DEMO.md](DEMO.md), avec les adresses directes des pages et la conduite à tenir en cas de panne.
- **Repli** : `Projet9_Repli_demo.pdf` (8 pages, une par étape) reprend des **captures réelles** de l'application (cache de données du 2026-12-05) ; à ouvrir si le réseau ou l'application tombe. Captures : `node soutenance/capture_repli.js` (application lancée, adresse par `APP_URL`).
- **Fiche d'une page** : `Projet9_Fiche_1page.pdf` (question, méthode, résultat, limites). Ses chiffres sont ceux de `REVISION.md` §5, et un test vérifie qu'ils y figurent. Génération du repli et de la fiche : `python soutenance/build_soutenance.py`.
- **Répétition** : `python soutenance/repetition.py` pose 10 questions du jury au hasard (sur 46), minute la réponse à voix haute, puis affiche la réponse modèle (`--section H`, `--nombre 20`, `--liste`, `--graine`).
- **Identité** : `identite.json`. Les champs vides restent « [à renseigner] ».
- Limite : la répétition et la démonstration n'ont pas été jouées devant un public ; le minutage est une cible à vérifier à voix haute.

## Rapport de fin d'année (PDF)

`Projet9_Rapport_fin_annee.pdf` : structure académique (page de garde, remerciements, résumé et abstract, table des matières, listes des figures et des tableaux, six chapitres, conclusion, bibliographie, annexes). Source : `rapport/rapport.md` ; génération : `python rapport/build_rapport.py` (Edge ou Chrome et `dossier/tools` requis). Les champs d'identité (établissement, filière, auteur, encadrant, année) se renseignent dans `identite.json` ; tant qu'un champ est vide, les documents affichent « [à renseigner] » (rien n'est inventé).

## Dossier de présentation

`dossier/Projet9_Dossier_Presentation.pdf` (26 pages) : dossier destiné à l'enseignant, qui décrit la conception de l'outil et de son interface (menu, méthodes, formules, visualisations, glossaire). Rédigé le 2026-12-05 et mis à jour le 2026-12-11 : le chapitre 7 résume les analyses ajoutées (phases 7 à 18, version 1.1.0) avec leurs limites ; les chapitres 1 à 6 décrivent l'application à la date initiale (figures sur données fictives). Pour le détail page par page, voir le guide et le catalogue. Génération : `python dossier/build_dossier.py` (le champ auteur reste « [à renseigner] » tant que `identite.json` n'est pas rempli).

## Diaporama

`Projet9_Presentation.pptx` (17 diapositives et 8 d'annexes de révision, notes de l'orateur). Pour préparer l'oral : `REVISION.md` (concepts, formules, exemple chiffré, 46 questions du jury avec réponses modèles, auto-test). Régénération : `cd presentation && npm install`, `node capture_app.js` (application lancée sur le port 8501), puis `PPTX_SKILL_DIR=<dossier du skill pptx> NODE_PATH=$(pwd)/node_modules node build_pptx.js` (sans `PPTX_SKILL_DIR`, le diaporama est généré mais ses couleurs de thème restent celles d'Office). Les graphiques de résultats sont natifs ; les figures « prix » et « z-score » viennent de données fictives et sont signalées comme telles.

## Interface : habillage

Thème « SaaS minimaliste » : fond blanc cassé (`#F9F9F6`), texte noir d'encre (`#111111`), bordures `#E5E5E5`, rayon 8 px, titres en Instrument Serif (italique pour le mot mis en valeur), texte en Inter, deux polices **auto-hébergées** dans `static/fonts/` sous licence SIL OFL (aucune requête externe ; voir `static/fonts/LICENCES.txt`), libellés plus foncés et plus gras. Le thème est dans `.streamlit/config.toml` ; le reste (pied de page et menu masqués, cartes à contour fin, onglets, champs, pastilles) est un bloc CSS unique dans `meanrev/ui.py`, qui vise des attributs `data-testid` et des clés posées par le code, jamais les classes générées de Streamlit. En-tête : pastilles de méthode calculées à partir des hypothèses courantes et résumé de méthode repliable. Cartes de synthèse du Test (rendement net, perte maximale, Sharpe, transactions) avec l'écart face à l'achat-conservation. Graphiques Plotly au thème du projet (`viz.TEMPLATE` : fond transparent, grille pointillée, info-bulle blanche sur noir). Tableaux : formats français, gains en vert et pertes en rouge, pastilles de statut, barres de progression, et sous chacun une section « Ce que montrent les chiffres » dont les phrases sont calculées (jamais de conclusion « rentable » ; la fragilité statistique est signalée). Rendu **vérifié par captures dans Edge** (largeurs 1 500 et 700 px) ; il n'existe pas de test visuel automatisé. Le sélecteur de thème clair/sombre est volontairement retiré (thème verrouillé en clair).

## Interface : explorer les résultats (phase 4)

- **Explorateur de transactions** : dans *Transactions › Données détaillées et zoom*, cliquer la case d'une ligne zoome le graphique sur cette transaction (prix, bandes, z-score, zones exposées, entrée et sortie). Sans clic, la plus récente est affichée et le texte le dit.
- **Analyses** : *Capital* (courbe, rendements mensuels en carte thermique, Sharpe glissant sur 252 jours), *Drawdown* (les cinq pires épisodes : plus haut, creux, reprise, profondeur, durées ; une perte non regagnée n'a pas de date de reprise), *Transactions › Distribution* (histogramme des résultats par transaction).
- **Scénarios A/B** : A est la barre latérale, B se règle sur la page ; mêmes données, mêmes dates de séparation ; écarts B − A en points sur le Réglage **et** le Test, avec un rappel que choisir B d'après le Test le contamine.
- **Partage et export** (barre latérale, « Partager et exporter ») : les hypothèses, l'actif et la page sont dans l'URL (seules les valeurs modifiées, pour un lien court) ; CSV des transactions, des métriques et des hypothèses (séparateur « ; », virgule décimale, rendements en fractions, UTF-8 avec BOM pour Excel) ; fiche PDF d'une page générée au clic. Un lien restaure l'état à condition que les données de l'actif soient en cache local.
- **Quiz de révision** (*Aide et sources › Quiz de révision*) : questions lues dans `REVISION.md` (46 du jury, 10 éclair), thème au choix, ordre mélangé reproductible, « Je savais » / « À revoir » / « Passer ». Le suivi reste dans la session. Les réponses reprennent les chiffres de `REVISION.md` (collecte du 2026-12-05, hypothèses par défaut) : ils ne changent pas si l'on modifie les hypothèses.
- **Vitesse** : les trois backtests (Réglage, Test, période complète) et les références sont mis en cache (`st.cache_data`, clé = actif, période, hypothèses, dernière barre, horodatage de collecte). Mesure `AppTest` sur les données réelles, deux passages : un changement de page passe d'une médiane de 0,38 s à 0,23–0,25 s (environ −37 %) ; le premier chargement (~2,6 s) ne change pas. Cette mesure est celle d'une machine et d'un jour donnés.
- **Accessibilité** (audit partiel, sans lecteur d'écran) : navigation au clavier vérifiée (Entrée et Espace sur la navigation) ; anneaux de focus conservés ; langue de la page déclarée en français ; contrastes mesurés (texte ≥ 4,5:1, graphiques et contours de champs ≥ 3:1) et corrigés là où ils échouaient (pastille « ouverte » 3,9 → 5,65:1 ; courbe de référence 2,15 → 3,46:1 ; contour des champs 1,2 → 3,5:1) ; chaque graphique et tableau a un texte alternatif. Non fait : test avec un lecteur d'écran, contrôle du mode contraste élevé, audit complet WCAG. Les garde-fous automatiques sont dans `tests/test_accessibilite.py`.

## Interface : navigation

Barre latérale (actif, mise à jour, hypothèses, période) puis une navigation à deux niveaux : cinq groupes (*Signal*, *Résultat*, *Analyse*, *Données*, *Contrôle et aide*) et dix-sept pages : *Prix, Z-score, Positions, Capital, Drawdown, Transactions, Régimes, Réglage vs Test, Scénarios, Significativité, Robustesse, Diagnostic, Comparaison actifs, Traçabilité, Hypothèses, Contrôles, Aide et sources*. La page s'inscrit dans l'URL (`?nav_groupe=Analyse&nav_page=Régimes`) : un lien l'ouvre directement et le bouton précédent du navigateur fonctionne. Seule la page ouverte s'exécute : environ 0,76 s par interaction avec les 13 onglets de l'ancienne navigation rendus, environ 0,28 s depuis que seule la page ouverte s'exécute (mesure `AppTest` sur les données réelles). Des boutons « précédent » et « suivant » parcourent les pages dans l'ordre de lecture. Les contrôles et la suite pytest ne s'exécutent qu'au clic. Le glossaire et les limites de la page Aide sont dupliqués dans le dossier de présentation (`dossier/contenu.md`) : à garder synchronisés.

Ergonomie (audit de Nielsen, note moyenne 3,3 / 5) : les hypothèses sont regroupées en trois volets avec info-bulles ; un bouton rétablit les valeurs par défaut ; une erreur de téléchargement s'affiche en phrase claire avec un bouton « Réessayer » (le détail technique reste à part) ; les nombres sont au format français (« 5 516 », « 72,5 % »). Les curseurs suivent la langue du navigateur et gardent le point décimal.

Introduction guidée (première session) : un bandeau en quatre étapes (actif, données, premier résultat, essai d'un réglage) mène l'utilisateur à lire un résultat hors échantillon et à comprendre pourquoi s'en méfier. Elle ne collecte aucune donnée personnelle, se passe à tout moment et se rejoue depuis la page « Aide et sources ». Les chiffres affichés sont calculés sur les données chargées ; sans données, aucun résultat n'est montré.

## Étape 1 — Cadrage

**Univers** (choix méthodologique) : SPY, QQQ, IWM, GLD, TLT, soit cinq ETF liquides cotés en **USD**, sans conversion de devise. Fréquence : quotidienne. Début demandé : 2005-01-01 (le premier point réellement disponible est donné par les données). Accessibilité Yahoo : **vérifiée** le 2026-12-05 (5 516 barres par actif, dernière barre 2026-12-04).

**Série de prix** : `Adj Close`, téléchargée avec `auto_adjust=False`. Elle sert aux signaux **et** aux rendements : elle intègre dividendes et splits, donc le rendement est un rendement total. Les colonnes non ajustées ne sont jamais mélangées avec elle.

**Pourquoi cet univers** : des indices larges et liquides, avec un historique long et plusieurs classes d'actifs (actions, petites capitalisations, or, obligations), ce qui permet d'observer des comportements contrastés. **Limite** : cinq ETF américains ne permettent pas de généraliser à d'autres marchés, à des actions individuelles ni à d'autres périodes.

**Paramètres** : voir le tableau de `config.tableau_parametres` (aussi dans la page « Hypothèses » de l'application). Tous sont des *hypothèses saisies*, sauf le décalage d'une barre (*valeur fournie* par le cahier des charges).

**Interface : décision prise avant l'implémentation**

| Critère | Streamlit (Python unique) | Python + Power BI |
|---|---|---|
| Simplicité | Un seul langage, un seul dépôt | Deux outils, export de fichiers à maintenir |
| Déploiement | `streamlit run` ; hébergement possible | Fichier .pbix + service/passerelle pour partager |
| Actualisation | Bouton dans l'application, état visible | Dépend d'une actualisation planifiée de fichiers |
| Maintenance | Code testable (AppTest) | Mesures DAX hors de la suite de tests |

**Choix : Streamlit.** Aucune contrainte Power BI n'est indiquée. Le bouton de mise à jour et le bandeau d'état s'intègrent directement, et l'interface est testable automatiquement. Aucun fichier Power BI n'est fourni ; rien n'est donc prétendu à ce sujet.

## Conventions de calcul (étape 3)

- `z_t = (P_t − moyenne_t) / σ_t`, fenêtre de N barres **incluant** la barre du jour, `ddof=1`. Fenêtre incomplète ou σ = 0 → `NaN` (pas de signal).
- Entrée par **franchissement** du seuil ; sortie par retour vers la moyenne, stop sur z, stop de perte, durée maximale ou donnée absente. Pas de retournement direct : il faut passer par l'état flat.
- **Décalage unique** : `exposition_t = état_{t-1}`, dans `appliquer_decalage`. Avec 1 barre, le rendement gagné entre `t` et `t+1` utilise le signal calculé à la clôture de `t`. **Hypothèse optimiste** : cela suppose une exécution au prix de clôture même du signal. L'option « 2 barres » mesure la sensibilité.
- Coûts : `|Δ exposition| × (frais + slippage)` ; entrée = 1 unité, sortie = 1 unité. Coûts débités sur la barre où la nouvelle exposition est effective (simplification d'une barre).
- **Exécution à l'ouverture** (variante, `Params.execution = "ouverture"`, page Robustesse) : le signal de la clôture `t` est exécuté à l'ouverture de `t+1`. Rendement de la barre `k` = `(1 + e_{k-1}·(O_k/C_{k-1} − 1)) × (1 + e_k·(C_k/O_k − 1)) − 1` : la nuit est subie par la position tenue la veille, le jour par la position effective. Les ouvertures ajustées valent `Adj Close × Open/Close` du même jour (le cache des prix n'est pas modifié ; fichiers `data/cache/<actif>_open.csv`). Les stops restent évalués sur les clôtures.
- **Coût d'emprunt** (`Params.cout_emprunt_pct`, 0 par défaut) : débité chaque barre sur la part short de l'exposition, au taux annuel / 252. Aucun taux réel n'est mesuré : la page Robustesse montre des taux de scénario.
- Non modélisés : financement du levier, intérêts sur le cash, impôts, dividendes séparés (inclus dans `Adj Close`).

## Robustesse (page *Robustesse*, module `meanrev/robustesse.py`)

Question : le résultat tient-il quand on change un peu les réglages, les coûts, le moment d'exécution, la période ou l'actif ? Cinq onglets, aucun ne choisit un paramètre :

1. **Sensibilité** : Sharpe de 30 combinaisons fenêtre (10 à 60 jours) × seuil d'entrée (1,0 à 3,0), calculé **sur le Réglage seulement** (les données sont coupées à la fin du Réglage avant tout calcul). Cases à moins de 10 transactions exclues du classement. Lecture : plateau ou pic isolé (écart de Sharpe entre la meilleure case et la moyenne de ses voisines, seuil de lecture 0,25, choix arbitraire).
2. **Coûts** : rendement net du Test selon le coût total par unité échangée (0 à 100 bps), coût d'équilibre (rendement nul, ou égal à l'achat-conservation) par bissection, rotation annuelle ; scénarios de coût d'emprunt du short (0 à 5 % par an, valeurs de scénario).
3. **Exécution** : clôture du signal (base), ouverture suivante, clôture suivante (2 barres), sur Réglage et Test. Les prix d'ouverture se collectent depuis la page (bouton) et s'ajoutent au cache sans toucher aux prix.
4. **Sous-périodes** : rendement par année civile face à l'achat-conservation, avec 2008, 2020 et 2022 ombrées.
5. **Univers élargi** : les mêmes hypothèses sur `config.UNIVERS` (5 ETF) et `config.UNIVERS_ETENDU` (15 ETF : 9 secteurs américains, EFA, EEM, EWJ, EWZ, LQD, SLV), valeurs p face au hasard et correction de Bonferroni. Les données de ces 15 ETF ne sont pas versionnées (`data/cache/` est ignoré, données Yahoo non redistribuables) : le bouton de la page les télécharge.

Résultats réels (collecte du 2026-12-05, ouvertures du 2026-12-08) : `RAPPORT.md`, section 2 ter, et `REVISION.md`, section 2.21 et questions 39 à 42. Limites : un seul historique par actif ; les 20 actifs sont corrélés ; coût linéaire et constant ; les ouvertures viennent de la seule source Yahoo.

## Diagnostic (page *Diagnostic*, module `meanrev/diagnostic.py`)

Question : la série de prix revient-elle vraiment vers sa moyenne, et la stratégie en tire-t-elle parti ? Trois onglets, aucun ne choisit un paramètre :

1. **Retour à la moyenne** : exposant de Hurst (dispersion des variations de log-prix à 20 horizons de 2 à 100 jours, avec l'intervalle à 95 % obtenu en mélangeant 200 fois les rendements), test de Dickey-Fuller augmenté (retards choisis par le critère d'Akaike ; valeurs critiques de MacKinnon 2010 recopiées dans le code, `statsmodels` n'étant pas une dépendance, et vérifiées par simulation), demi-vie d'Ornstein-Uhlenbeck, par actif et par période (Réglage, Test, toute la période). Étude d'événements : rendement moyen *h* jours après un franchissement du seuil, moins celui d'un jour quelconque, événements espacés d'au moins *h* jours, statistique *t*.
2. **Taille de position** : même signal, taille fixe ou cible de volatilité (5, 10, 15, 20 % annualisés) : taille = min(levier, cible ÷ volatilité sur 20 jours à l'entrée), **figée jusqu'à la sortie** (pas de rééquilibrage quotidien). Paramètre `cible_vol_pct` : 0 par défaut (taille fixe, comportement historique inchangé, vérifié par test), absent de la barre latérale.
3. **Paires** : écart log A − β·log B, β estimé par régression sur le Réglage seulement ; Engle-Granger sur le Réglage, ADF de l'écart sur le Test avec le même β ; balayage des 10 paires de l'univers ; stratégie de retour à la moyenne en long/short sur l'écart (pseudo-prix A / B^β dans le même moteur causal), coûts × (1 + |β|), scénarios de coût d'emprunt de la jambe vendue. Extension : elle complète la stratégie sur un actif, elle ne la remplace pas.

Résultats réels (collecte du 2026-12-05) : `RAPPORT.md`, section 2 quater, et `REVISION.md`, section 2.22 et questions 43 à 46. Limites : trois estimations bruitées sur des séries courtes (≈ 1 650 jours sur le Test), qui décrivent le passé ; la taille n'est pas une hypothèse de la barre latérale ; les taux d'emprunt sont des scénarios ; ni appel de marge ni dividende de la jambe vendue.

## Étape 2 — Traçabilité des téléchargements

`data/trace.csv` : actif, début/fin demandés, fréquence, nombre de lignes, dernière barre, devise, tentative (UTC), récupération (UTC), statut (`a_jour`, `cache`, `aucune`), erreur. L'application affiche séparément la dernière barre, l'horodatage de récupération et l'heure de dernière cotation (ou « heure de cotation non disponible »).

## Tableau de traçabilité exigences → réalisation → contrôle

| Exigence | Réalisation | Contrôle (test exécuté) |
|---|---|---|
| 1.1 actifs, période, devise, série | `config.py`, section Étape 1 | Téléchargement réel des 5 actifs, devise USD vérifiée dans le code |
| 1.2 tableau des paramètres | `config.tableau_parametres` | Affiché dans la page « Hypothèses » |
| 1.3 matrice d'interface | README, section Étape 1 | — (décision documentée) |
| 2.1 mise à jour + erreurs + cache | `data.mettre_a_jour`, bouton de l'app | `test_echec_conserve_le_cache_et_le_signale`, `test_reponse_vide_ne_remplace_pas_le_cache`, `test_echec_sans_cache` |
| 2.2 nettoyage, série ajustée | `data.nettoyer` | `test_nettoyage_tri_doublons_invalides`, `test_devise_inattendue_refusee` |
| 2.3 horodatages séparés | bandeau de `app.py` | `test_heure_de_cotation_non_inventee` |
| 2.4 trace par téléchargement | `data/trace.csv` | `test_mise_a_jour_ok_ecrit_cache_et_trace` |
| 2.* cache jamais présenté comme frais | bandeau d'état | `test_app_depuis_le_cache_ne_pretend_pas_etre_a_jour` |
| 3.1 indicateurs sans fuite | `engine.indicateurs` | `test_indicateurs_causaux_futur_sans_effet`, `test_valeur_du_jour_incluse_dans_la_fenetre` |
| 3.2 règles d'entrée/sortie/stop | `engine.generer_etats` | `test_long_only_sans_short_et_pas_de_retournement_direct` |
| 3.3 décalage t → t+1 | `engine.appliquer_decalage` | `test_signal_en_t_pas_applique_au_rendement_de_t`, `test_decalage_deux_est_un_cran_plus_tard`, `test_alignement_positions_rendements_calcul_manuel` |
| 3.4 coûts, net, capital, transactions, drawdown | `engine.backtest` | `test_les_frais_ne_peuvent_pas_ameliorer_le_net`, `test_cout_manuel_entree_et_sortie`, `test_transactions_coherentes_avec_capital`, `test_drawdown_calcule_sur_capital_net` |
| 3.5 cas particuliers | `engine`, `metrics` | `test_aucune_transaction_ne_plante_pas`, `test_ecart_type_nul_donne_z_nan_sans_division_par_zero`, `test_serie_trop_courte`, `test_echauffement_pas_de_signal_avant_fenetre_complete` |
| 4.1 séparation chronologique | `metrics.dates_separation` | `test_separation_chronologique_et_dates` |
| 4.2 échauffement du Test | `backtest(debut=…)` | `test_test_utilise_le_passe_pour_les_fenetres_sans_compter_ses_rendements` |
| 4.3 référence simple | `metrics.reference_achat_conserve` | `test_reference_achat_conserve` |
| 4.* Test non utilisé pour choisir | `metrics.optimiser_sur_reglage` | `test_reglage_independant_du_test` |
| 5 interface et graphiques | `app.py`, `viz.py` | `tests/test_app.py` (démarrage sans erreur) ; `tests/test_lecture.py` (lectures, formats signés, cartes KPI) ; rendu visuel vérifié à la main par captures (voir « Interface : habillage ») |
| Régimes de marché | `regimes.py`, page *Régimes* | `tests/test_regimes.py` (causalité, alignement sur la veille, séries courtes) |
| Contrôles de cohérence | `controles.py`, page *Contrôles* | `tests/test_controles.py` (chaque contrôle détecte une erreur injectée) |
| Aide, glossaire, sources | `aide.py`, page *Aide et sources* | `tests/test_app.py` (glossaire, filtre) |
| Navigation à deux niveaux | `navigation.py`, `app.py` | `tests/test_navigation.py` (27 tests : liens directs, URL invalides, précédent/suivant, page masquée non exécutée) |
| 6 sources | `Sources.md` | Statuts « à vérifier » explicites |

## Licence et reproduction

Code et documents sous licence MIT (fichier `LICENSE`). Le dépôt ne contient **pas** les données Yahoo Finance (`data/` est ignoré) : après `pip install -r requirements.txt` et `python -m streamlit run app.py`, cliquez sur « Mettre à jour les données » pour reconstituer le cache. Les chiffres cités dans les documents (5 516 barres, résultats du 2026-12-05 sur des données allant jusqu'au 2026-12-04) datent de cette collecte : une collecte plus récente ajoute des barres, décale légèrement la coupure Réglage/Test et peut changer les résultats ; le script `dossier/resultats_reels.py` les recalcule. Projet éducatif : aucun conseil en investissement.
