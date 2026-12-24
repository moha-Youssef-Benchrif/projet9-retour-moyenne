# Journal des modifications

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; versionnage [SemVer](https://semver.org/lang/fr/).
Projet éducatif d'analyse historique : rien ici n'est un conseil en investissement.

## [Non publié] — Concepts clés et interprétation (PDF)

Documentation seulement (demandée : « un PDF avec tous les concepts clés et l'interprétation de chaque fonction, depuis le ppt aussi »).

### Ajouté
- `Projet9_Concepts_cles.pdf` (32 pages) et sa source `concepts/` : concepts par famille, interprétation des 17 pages, méthode de jugement, contenu des 25 diapositives (texte et notes de l'orateur), glossaire complet et limites. Extraction automatique ; avertissement sur les dates (présentation du 5 décembre, version 1.0.0). Tests : `tests/test_concepts.py`.

## [Non publié] — Guide de référence de l'interface

Documentation seulement (demandée : « un pdf guide détaillé de toute l'interface »).

### Ajouté
- `Projet9_Guide_interface.pdf` (38 pages) et sa source `interface/` : `inventaire.py` relève les contrôles réels (23 dans la barre latérale, ceux de chaque page et onglet) dans `inventaire.json` ; `build_interface.py` les met en page avec `interface.md` et les captures du guide. Tests : `tests/test_interface.py`.

### Corrigé
- `guide/guide.md` : la page Robustesse a **neuf** onglets (le texte disait cinq depuis les phases 14 à 16) ; guide d'utilisation regénéré.

## [Non publié] — Dossier de présentation mis à jour (après la 1.1.0)

Documentation seulement (demandée : « mets à jour le dossier avec les phases 7 à 18 »).

### Modifié
- `dossier/contenu.md` : nouveau chapitre 7 « Analyses ajoutées après le 5 décembre (phases 7 à 18) » (tableau question / constat sur SPY / limite, ingénierie associée) ; neuf termes ajoutés au glossaire (50 termes) ; limites des analyses ajoutées au chapitre 8 ; couverture, résumé et chiffres de tests mis à jour (420 tests, version 1.1.0) ; ancien chapitre 7 à 9 renumérotés 8 à 10.
- `dossier/build_dossier.py` : numérotation des sources (9.x), liste des signets (11) et largeur minimale de la colonne des noms. Le PDF passe de 23 à 26 pages. Les chapitres 1 à 6 (menu, figures sur données fictives) décrivent toujours l'application à la date initiale.

## [1.1.0] — 2026-12-11

Version mineure : de nouvelles analyses et de la documentation, **sans changer le calcul de base** (les options ajoutées au moteur, `score` et `tendance`, sont sans effet quand elles reproduisent la règle de base : des tests d'équivalence le vérifient). Détail de chaque phase dans les sections « Détail » ci-dessous.

### Ajouté
- **Analyses** (phases 7 à 9, 14 à 18) : règles de signal alternatives, portefeuille multi-actifs, coût dépendant de la volatilité, filtre de tendance sur les entrées, règles de sortie, sensibilité à la coupure Réglage / Test, ordre des transactions, pires jours du marché. Page Robustesse : 9 onglets ; page Significativité : 5 onglets ; page Drawdown : une section de plus.
- **Documents** : guide d'utilisation (PDF, 46 pages) et catalogue des fonctionnalités (PDF, 31 pages), captures remises à jour en phase 19.
- **Ingénierie** (phases 10 à 13) : aide cohérente avec les analyses, `mypy` sur tous les modules de calcul et d'affichage (28 fichiers), garde-fou d'honnêteté sur les textes affichés, seuil de couverture de 90 % en CI.

### Mesures à la date de la version
- 420 tests passent ; couverture mesurée le 2026-12-11 : 94,5 % (lignes et branches de `meanrev/`, 28 modules) ; `ruff` et `mypy` sans erreur ; CI GitHub verte sur chaque envoi.

### Limites connues (inchangées)
- Image Docker jamais construite ; secours Stooq inutilisable (protection anti-robot, non contournée) ; démonstration jamais jouée devant un public ; identité de l'auteur non renseignée (« [à renseigner] »). Projet éducatif : aucun conseil en investissement.

## Détail (inclus dans 1.1.0) — Phase 19 : captures du guide remises à jour

Aucune modification du calcul ni de l'interface ; documentation seulement (demandée : « phase 19 », contenu choisi par l'assistant).

### Modifié
- Les 21 captures du guide (19 pages, accueil, barre latérale) sont reprises avec l'application actuelle (`node guide/capture_guide.js` avec `SANS_BARRE=1`) : la page Robustesse affiche maintenant ses 9 onglets, la page Significativité ses 5.
- La capture de la page Drawdown est plus haute (1 650 px, paramètre facultatif de hauteur dans `capture_guide.js`) pour montrer la section « Les pires jours du marché » ajoutée en phase 18 ; légende de la figure 4.6 mise à jour.
- Le guide et le catalogue (qui réutilise ces captures) sont régénérés ; le nombre de pages est vérifié.

## Détail (inclus dans 1.1.0) — Phase 18 : pires jours du marché

Demandée par l'utilisateur (« continue ») ; contenu choisi par l'assistant. Aucun changement du calcul de base.

### Ajouté
- `meanrev/stress.py` : `pires_jours` (les n jours de plus forte baisse de l'actif ; exposition effective et rendement net le même jour) et `synthese`.
- Section « Les pires jours du marché » (page Drawdown), `viz.fig_pires_jours`, `lecture.lecture_pires_jours`, terme de glossaire et limite associés.
- `tests/test_stress.py` (7 tests) et 2 tests d'interface/aide : 420 tests ; `mypy` sur 28 modules.

### Constat sur données réelles (SPY, réglages par défaut, mesuré le 2026-12-11)
- Test : pire jour −5,9 % ; exposée 3 jours sur 10 ; effet cumulé −36,8 % (actif) contre −12,9 % (stratégie nette). Réglage : pire jour −10,9 % (2020-03-16, exposée) ; exposée 3 jours sur 10 ; −57,6 % contre −23,2 %.

## Détail (inclus dans 1.1.0) — Phase 17 : ordre des transactions

Demandée par l'utilisateur ; contenu choisi par l'assistant. Aucun changement du calcul de base.

### Ajouté
- `meanrev/sequences.py` : `melanger_transactions` (permutations de l'ordre des transactions clôturées, graine fixe ; perte maximale à la clôture des transactions et plus longue série perdante ; `None` sous 10 transactions).
- Onglet « Ordre des transactions » (page Significativité, 5 onglets), `viz.fig_ordre`, `lecture.lecture_ordre`, terme de glossaire et limite associés.
- `tests/test_sequences.py` (8 tests) et 3 tests d'interface/aide : 411 tests ; `mypy` sur 27 modules.

### Constat sur données réelles (SPY, Test, réglages par défaut, mesuré le 2026-12-10)
- 36 transactions : perte maximale −2,4 % dans l'ordre réel, −4,1 % pour le cas défavorable (5 %), 17,9 % des ordres aléatoires plus sévères ; plus longue série perdante 1 (médiane 1, 95 % jusqu'à 2, maximum 3). La perte maximale journalière du Test est de −10,5 % (la courbe à la clôture des transactions ignore les mouvements pendant la détention).

## Détail (inclus dans 1.1.0) — Phase 16 : sensibilité à la coupure Réglage / Test

Demandée par l'utilisateur ; contenu choisi par l'assistant. Aucun changement du calcul de base (la ligne à 70 % reproduit le Test actuel, testé).

### Ajouté
- `meanrev/coupure.py` : `comparer_coupures` (parts de Réglage 50, 60, 70, 80 % fixées d'avance, indépendantes de la barre latérale ; Test, achat-conservation de la même période, valeur p).
- Onglet « Coupure Réglage / Test » (page Robustesse, 9 onglets), `viz.fig_coupures`, `lecture.lecture_coupures`, terme de glossaire et limite associés.
- `tests/test_coupure.py` (5 tests) et 2 tests d'interface : 401 tests ; `mypy` sur 26 modules.

### Constat sur données réelles (SPY, réglages par défaut, mesuré le 2026-12-10)
- Rendement net du Test : 92,9 % (50 %), 68,6 % (60 %), 84,1 % (70 %), 40,7 % (80 %) ; achat-conservation de la même période : 322,9 %, 204,4 %, 170,8 %, 95,3 %. Valeurs p de 0,002 à 0,004.

## Détail (inclus dans 1.1.0) — Phase 15 : règles de sortie

Demandée par l'utilisateur ; contenu choisi par l'assistant. Le calcul de base est inchangé (la première variante reproduit le backtest actuel, testé).

### Ajouté
- `meanrev/sorties.py` : `comparer_sorties` (7 variantes fixées d'avance : sans durée maximale, 10 et 40 jours, sans stop de perte, sans stop sur z, aucun garde-fou) ; Réglage et Test, part des sorties par retour à la moyenne, valeur p sur le Test.
- Onglet « Règles de sortie » (page Robustesse, 8 onglets), `viz.fig_sorties`, `lecture.lecture_sorties` (signale les garde-fous jamais déclenchés sans conclure), terme de glossaire et limite associés.
- `tests/test_sorties.py` (5 tests) et 2 tests d'interface : 394 tests ; `mypy` sur 25 modules.

### Constat sur données réelles (SPY, réglages par défaut, mesuré le 2026-12-10)
- Test : tous les garde-fous retirés donnent le même résultat que la base (84,1 %, 36 transactions, 100 % de sorties par retour) ; seule la durée de 10 jours change (75,5 %).
- Réglage : sans stop de perte, 30,8 % net contre 72,5 %, perte maximale −30,9 % contre −23,7 %. Le stop de perte a donc joué un rôle sur le Réglage, pas sur le Test.

## Détail (inclus dans 1.1.0) — Phase 14 : filtre de tendance sur les entrées

Demandée par l'utilisateur après la clôture de la phase 13 ; le contenu a été choisi par l'assistant (aucune définition fournie). Le calcul de base est inchangé : sans filtre, le moteur est identique (testé).

### Ajouté
- `meanrev/filtre.py` : `tendance(prix, fen)` (+1/−1/0, causale) et `comparer_filtres` (sans filtre, 50, 100, 200 jours ; Réglage et Test ; valeur p par entrées au hasard sur le Test).
- `engine.backtest(..., tendance=...)` et `generer_etats(..., tendance=...)` : un long n'est ouvert qu'en tendance haussière, un short qu'en tendance baissière ; les sorties ne sont pas touchées.
- Onglet « Filtre de tendance » (page Robustesse, 7 onglets), `viz.fig_filtres`, `lecture.lecture_filtres`, terme de glossaire et limite associés.
- `tests/test_filtre.py` (10 tests : causalité, neutralité d'un filtre toujours haussier, sous-ensemble des transactions de base, modes long/short) et 2 tests d'interface. 387 tests ; `mypy` sur 24 modules.

### Constat sur données réelles (SPY, Test, réglages par défaut, mesuré le 2026-12-10)
- Base : 84,1 % net, 36 transactions. Tendance 200 j : 44,5 % (25) ; 100 j : 34,7 % (17) ; 50 j : 10,4 % (5). Sur cet actif, les écarts extrêmes surviennent surtout sous la moyenne mobile : le filtre retire surtout des entrées. Ce n'est pas une recommandation.

## Détail (inclus dans 1.1.0) — Phase 13 : couverture des figures et des lectures

Aucune modification du calcul ni de l'interface.

### Ajouté
- `tests/test_viz.py` (3 tests) : figures du walk-forward, du panorama des actifs et de l'écart d'une paire, construites avec les vraies fonctions de calcul sur des séries synthétiques (jamais atteintes avant avec un seul actif en cache).
- Un test dans `tests/test_lecture.py` : 17 lectures avec des entrées vides ou non calculables renvoient une liste de phrases sans lever d'exception. 375 tests au total.

### Modifié
- Couverture mesurée en local le 2026-12-10 : 94,4 % (lignes et branches de `meanrev/`), contre 92,6 % ; `viz` passe de 85 % à 94 %, `lecture` de 85 % à 89 %. Le seuil reste à 90 %.

## Détail (inclus dans 1.1.0) — Phase 12 : garde-fou d'honnêteté et seuil de couverture

Aucune modification du calcul ni de l'interface.

### Ajouté
- `tests/test_honnetete.py` (11 cas) : lit le code de dix fichiers (interface, lectures, aide, onboarding, analyses) et refuse toute formulation qui promet un gain ou désigne une « meilleure » stratégie ou règle (« rentable », « profitable », « stratégie gagnante », « achetez »…), sauf si elle est niée juste avant (« ne dit ni que la stratégie est rentable »). Le garde-fou est lui-même testé : il détecte une formulation injectée et ignore les docstrings. 371 tests au total.

### Modifié
- Seuil de couverture relevé de 88 % à 90 % (`pyproject.toml`, CI) : couverture mesurée en local le 2026-12-10, 92,6 % (lignes et branches de `meanrev/`).

### Limites connues
- Le garde-fou repose sur une liste de motifs : il n'attrape pas une formulation qui n'y figure pas. Les modules les moins couverts restent `lecture` et `viz` (85 %).

## Détail (inclus dans 1.1.0) — Phase 11 : typage de tout le code de calcul et d'affichage

Aucune modification de comportement (360 tests inchangés, tous passés).

### Modifié
- `mypy` vérifie désormais les 23 modules de `meanrev/`, dont `ui`, `viz`, `fiche` et `lecture`, qui étaient exclus (77 erreurs levées). Les paramètres d'objets pandas ou Plotly très variés y sont annotés `Any` ; quelques `cast(Any, …)` contournent des faux positifs de `pandas-stubs` ; `fiche.add_axes` reçoit un tuple.

### Limites connues
- Dans les modules d'affichage, `Any` limite la preuve de type : `mypy` y garantit des signatures complètes, pas la justesse de chaque expression pandas.

## Détail (inclus dans 1.1.0) — Phase 10 : cohérence de l'aide

Aucune modification du calcul : l'aide intégrée suit désormais les phases 7 à 9.

### Ajouté
- Glossaire : « Règle de signal », « Z robuste (médiane) », « Portefeuille équipondéré », « Coût dépendant de la volatilité » (avec formules). Limites : règles de signal et portefeuille, coût variable.
- 1 test (glossaire et limites des phases 7 à 9) : 360 au total. Le guide (46 pages) et le catalogue reprennent ces entrées dans leurs annexes générées.

## Détail (inclus dans 1.1.0) — Phase 9 : coût dépendant de la volatilité

### Ajouté
- `meanrev/couts.py` : coût d'exécution = frais + slippage de base + facteur × volatilité quotidienne connue la veille ; cinq facteurs en scénario, coût moyen payé, rendement net, Sharpe, perte maximale ; volatilité aux jours d'échange.
- Sous-section « Un coût qui monte avec la volatilité » dans l'onglet Coûts de la page Robustesse (graphique, tableau, lecture prudente).
- 7 tests (`tests/test_couts.py`) : facteur 0 identique au résultat de base, monotonie, causalité de la volatilité, positions inchangées, page. 359 au total ; `mypy` sur dix-neuf modules.

### Limites connues
- Le facteur est un scénario : aucun écart acheteur-vendeur, aucune profondeur de carnet ni donnée intrajournalière n'est disponible.

## Détail (inclus dans 1.1.0) — Phase 8 : portefeuille multi-actifs

### Ajouté
- `meanrev/portefeuille.py` : portefeuille équipondéré (rééquilibrage quotidien) de la stratégie sur les actifs du cache, période Test commune, comparé au même mélange en achat-conservation ; corrélations, expositions.
- Onglet « Portefeuille » dans la page Comparaison actifs (graphique, tableau, matrice de corrélation, lecture prudente).
- 8 tests (`tests/test_portefeuille.py`) : égalité avec un actif seul, moyenne exacte, période commune, causalité, cas limites, page. 352 au total ; `mypy` sur dix-huit modules.

### Limites connues
- Aucun coût de rééquilibrage du portefeuille ; cinq ETF dont quatre américains : la diversification mesurée n'est pas générale.

## Détail (inclus dans 1.1.0) — Phase 7 : règles de signal

### Ajouté
- `meanrev/regles.py` : trois règles de signal causales (z-score, « acheter la baisse » sur 5 jours, z robuste par la médiane) et `comparer_regles` (Réglage et Test, valeur p face au hasard sur le Test).
- Onglet « Règles de signal » dans la page Robustesse (graphique, tableau, lecture prudente qui ne désigne aucune règle gagnante).
- 10 tests (`tests/test_regles.py`, page Robustesse) : causalité (y compris par propriétés), équivalence exacte avec le backtest de base, échauffement. 344 au total.

### Modifié
- `engine.backtest` accepte un `score` optionnel qui remplace le z-score ; sans lui, le comportement est strictement inchangé (vérifié par un test d'égalité des tableaux).
- `mypy` vérifie dix-sept modules (ajout de `regles`).

## Détail (inclus dans 1.1.0) — Guide d'utilisation

### Ajouté
- `Projet9_Catalogue_fonctionnalites.pdf` (31 pages) et sa source `fonctionnalites/` : catalogue illustré des fonctionnalités (cartes mentales, schémas, visualisations calculées, feuilles de route).
- `Projet9_Guide_utilisation.pdf` (46 pages) et sa source `guide/` : guide page par page, deux cartes mentales, méthode de jugement, expériences guidées, récapitulatif des concepts, annexes générées depuis le code (pages, hypothèses, glossaire, limites).
- `tests/test_guide.py` : 12 tests (17 pages couvertes, figures présentes, valeurs par défaut et paramètres d'adresse identiques au code, chiffres des expériences présents dans `REVISION.md`, PDF et signets). Total : 334 tests.

## Détail (inclus dans 1.1.0) — Phase 6 : soutenance

Outils de préparation de l'oral ; aucune modification du calcul ni de l'interface.

### Ajouté
- `DEMO.md` : démonstration de 5 minutes en 8 étapes minutées, adresses directes des pages, conduite à tenir en cas de panne.
- `Projet9_Repli_demo.pdf` : une page par étape avec des captures **réelles** de l'application (cache du 2026-12-05) ; `soutenance/capture_repli.js` les régénère.
- `Projet9_Fiche_1page.pdf` : question, méthode, résultat, limites ; chiffres identiques à `REVISION.md` §5 (vérifié par un test).
- `soutenance/repetition.py` : répétition minutée avec les 46 questions du jury de `REVISION.md` §6.
- `identite.json` : champs d'identité lus par les générateurs (rapport, dossier, diaporama, fiche) ; un champ vide reste « [à renseigner] ».
- 20 tests (`tests/test_soutenance.py`) : 322 au total.

### Modifié
- `mypy` vérifie désormais seize modules au lieu de neuf (ajout de `statistiques`, `regimes`, `robustesse`, `diagnostic`, `controles`, `onboarding`, `aide`) : annotations ajoutées, aucun changement de calcul. Restent hors périmètre : `ui`, `viz`, `fiche`, `lecture`.
- CI : actions `checkout`, `setup-python` et `upload-artifact` passées en version 7 (avertissement de dépréciation de Node.js 20).

### Limites connues
- La démonstration et la répétition n'ont pas été jouées devant un public : le minutage est une cible, pas une mesure.
- Les champs d'identité sont vides tant que leur titulaire ne les renseigne pas.

## [1.0.0] — 2026-12-09

Première version stable : fonctionnalités des phases 1 à 4 et ingénierie de la phase 5.

### Ajouté
- **Source de secours Stooq** quand Yahoo échoue **et** qu'aucun cache Yahoo cohérent n'existe. Statut tracé `secours`, bandeau d'avertissement :
  les prix de Stooq ne sont **pas ajustés des dividendes** (rendements de prix, pas rendements totaux) ; ils ne sont jamais mélangés à la série
  Yahoo et ne remplacent jamais un cache Yahoo. La vérification de navigateur de Stooq n'est pas contournée (voir « Limites connues »).
- **Tests par propriétés** (`hypothesis`) : changer le futur ne change jamais le passé (backtest, indicateurs, régimes, Sharpe glissant),
  le décalage est appliqué une seule fois, les frais n'améliorent jamais le résultat. Des fuites injectées volontairement sont détectées.
- **Intégration continue** (GitHub Actions) : `ruff`, `mypy`, `pytest` avec couverture (seuil 88 %, mesuré 92 %). Exécutée avec succès sur GitHub (Ubuntu, Python 3.11, 302 tests) le 2026-12-09.
- **Docker** : image d'exécution (`Dockerfile`), utilisateur sans privilèges, volume pour les données, contrôle de santé.
- **Qualité de code** : configuration `ruff` et `mypy` dans `pyproject.toml`, hooks `pre-commit`, annotations de types complètes sur les neuf modules de calcul.
- **Dépendances** : `requirements.txt` (exécution), `requirements-dev.txt` (développement), `requirements.lock` (versions exactes testées).
- `meanrev.__version__` et ce journal.

### Modifié
- `requirements.txt` ne contient plus que les dépendances d'exécution (les outils de test et de génération des documents sont dans `requirements-dev.txt`).
- La page *Contrôles* remplace le bouton pytest par une explication quand la suite de tests n'est pas installée (image Docker).
- `config.toml` : couleurs du thème alignées sur la palette corrigée en phase 4 (orange 5,65:1, gris de graphique 3,46:1).
- `lien()` (`meanrev/partage.py`) a une signature explicite (`groupe`, `page`, `defauts`, `ticker_defaut`).

### Corrigé
- Le premier envoi du workflow CI était invalide (un « : » non guillemeté dans le nom d'une étape) et échouait en 0 seconde ; corrigé, avec un test qui analyse les fichiers YAML.
- Erreurs relevées par `ruff` : variable inutilisée dans `fiche.py`, `zip()` sans vérification de longueur (désormais `strict=True` là où les longueurs sont égales par construction).

### Limites connues
- Vérifié le 2026-12-09 : Stooq renvoie une page de vérification JavaScript aux clients automatiques ; **en conditions réelles la source de secours est donc indisponible**
  (le repli est testé avec des réponses simulées, et l'échec est tracé avec les deux erreurs). Aucune autre source sans clé d'accès n'a été retenue.
- Le `Dockerfile` est écrit mais **n'a pas été construit** sur la machine de développement (Docker absent) ; seul son contenu a été simulé (application lancée depuis un dossier
  ne contenant que les fichiers copiés, avec un environnement propre aux versions du verrou).
- `mypy` ne vérifie que les neuf modules de calcul ; les modules d'affichage et d'analyse (`viz`, `ui`, `lecture`, `robustesse`, `statistiques`, `diagnostic`, `regimes`) ne sont pas vérifiés.
- L'audit d'accessibilité reste partiel (pas de test avec un lecteur d'écran).

## [0.4.0] — 2026-12-09 — Phase 4 : explorer les résultats
Zoom sur une transaction, rendements mensuels, Sharpe glissant, cinq pires pertes, histogramme, page *Scénarios* (A/B), lien partageable, CSV et fiche PDF, quiz de révision,
cache des backtests (changement de page : médiane 0,38 s → ~0,24 s), accessibilité (langue, contrastes). Correction de cinq formules LaTeX du glossaire (caractères de contrôle). 273 tests.

## [0.3.0] — 2026-12-08 — Phase 3 : diagnostic
Page *Diagnostic* : exposant de Hurst, test ADF, demi-vie, rendement après signal, taille de position par cible de volatilité, paires et cointégration. 215 tests.

## [0.2.0] — 2026-12-08 — Phase 2 : robustesse et réalisme
Carte de sensibilité sur le Réglage, coût d'équilibre, exécution à l'ouverture suivante, performance par année, univers élargi à 20 ETF (Bonferroni), coût d'emprunt.

## [0.1.0] — 2026-12-08 — Phase 1 : significativité
Entrées au hasard (Monte Carlo), bootstrap par blocs, walk-forward, exposition égale.

## Avant — 2026-12-04 au 2026-12-08
Collecte Yahoo avec cache et traçabilité, moteur causal (signal en *t*, exécution en *t*+1), séparation chronologique Réglage/Test, application Streamlit à navigation à deux niveaux,
introduction guidée, contrôles de cohérence, glossaire, carnet, rapport PDF et diaporama, thème « SaaS minimaliste ».
