# 1. Vue d'ensemble

## 1.1 Ce qu'est le projet

Le projet 9 est un **laboratoire pour comprendre une idée de trading** : le *retour à la moyenne*. Quand le prix d'un fonds indiciel (ETF) s'écarte fortement de sa moyenne récente, on parie qu'il va revenir vers elle. Le projet mesure honnêtement ce pari, sur cinq ETF cotés en dollars (SPY, QQQ, IWM, GLD, TLT) et plus de vingt ans de données Yahoo Finance.

<div class="encadre note" markdown="1">
**Ce que le projet n'est pas.** Ce n'est ni un conseil en investissement ni un outil de trading : aucun ordre n'est passé, aucune performance passée n'est une promesse. C'est un outil d'**apprentissage** dont chaque résultat vient avec ses limites.
</div>

Tout le projet repose sur une règle d'honnêteté : **on sépare ce qui est un fait mesuré, un choix de méthode et une hypothèse**. Les paramètres ne viennent d'aucune source : ce sont des *hypothèses saisies*, listées avec leur justification (annexe B). Un résultat qui ne peut pas être calculé s'affiche « n/d », jamais 0.

## 1.2 La carte des fonctionnalités

La carte mentale ci-dessous regroupe tout ce que contient le projet en dix familles. Les chapitres 3 et 4 reprennent chaque famille, dans le même ordre.

<figure><img class="large" src="build/carte_fonctionnalites.png" alt="Carte mentale des fonctionnalités"><figcaption>Figure 1.1. Les dix familles de fonctionnalités du projet.</figcaption></figure>

## 1.3 Le projet en quelques repères

| Repère | Contenu |
|---|---|
| Univers principal | 5 ETF cotés en USD : SPY, QQQ, IWM, GLD, TLT ; univers élargi de 15 ETF supplémentaires pour un contrôle de robustesse (20 au total) |
| Données | Yahoo Finance, prix ajustés des dividendes et des divisions, barres quotidiennes depuis le 2005-01-01 |
| Interface | 17 pages réparties en 5 sections, application Streamlit |
| Calcul | 20 modules `meanrev/` sans dépendance à l'interface (liste générée en annexe C) |
| Qualité | tests `pytest` (dont des tests par propriétés), `ruff`, `mypy`, intégration continue GitHub Actions |
| Livrables | carnet Jupyter, rapport PDF, diaporama, dossier de présentation, fiche d'une page, repli de démonstration, guide d'utilisation, ce catalogue |

# 2. Comment le projet est construit

## 2.1 L'architecture en un coup d'œil

Le calcul est **séparé de l'affichage** : aucun module de calcul n'importe Streamlit. Cette séparation permet de tester le calcul sans navigateur, et de réutiliser les mêmes fonctions dans le carnet, le rapport et l'application.

<figure><img class="large" src="build/architecture.png" alt="Architecture des modules"><figcaption>Figure 2.1. Les modules et le sens de circulation des données. Orange : sources ; bleu : calcul ; vert : affichage et services.</figcaption></figure>

| Couche | Rôle | Modules |
|---|---|---|
| Sources | Fournir des prix | Yahoo Finance, Stooq (secours) |
| Données | Télécharger, nettoyer, mettre en cache, tracer | `data.py` |
| Moteur | Indicateurs, signal, position, coûts, capital | `engine.py`, `config.py` |
| Mesure | Métriques, Réglage/Test, référence | `metrics.py` |
| Analyses | Hasard, robustesse, diagnostic, régimes, exploration | `statistiques.py`, `robustesse.py`, `diagnostic.py`, `regimes.py`, `analyse.py` |
| Lecture | Phrases construites à partir des chiffres | `lecture.py` |
| Affichage | Figures, habillage, pages, navigation | `viz.py`, `ui.py`, `app.py`, `navigation.py`, `onboarding.py`, `aide.py` |
| Services | Partage, fiche PDF, contrôles, quiz | `partage.py`, `fiche.py`, `controles.py`, `quiz.py` |

## 2.2 Du prix au résultat : le flux de calcul

Chaque résultat affiché suit la même chaîne. Deux étapes comptent plus que les autres : le **décalage** (qui interdit de « tricher » avec l'avenir) et les **coûts** (qui rappellent que chaque échange a un prix).

<figure><img class="etroit" src="build/flux_calcul.png" alt="Flux de calcul"><figcaption>Figure 2.2. Du prix ajusté au capital net. Orange : la protection contre le biais d'anticipation ; rouge : les coûts.</figcaption></figure>

<div class="encadre" markdown="1">
**La règle d'or : signal en *t*, position en *t*+1.** Le signal est calculé avec la clôture du jour *t* ; la position n'agit qu'à partir du jour *t*+1. Sans ce décalage, la stratégie utiliserait une information qu'elle ne pouvait pas connaître : c'est le *biais d'anticipation*, première cause de backtests flatteurs. Des tests par propriétés vérifient que changer le futur ne modifie jamais le passé.
</div>

## 2.3 La machine à états de la stratégie

À chaque barre, la stratégie est dans l'un de trois états : hors marché, long, ou short (si le mode long/short est choisi). Les règles d'entrée et de sortie sont celles du code `engine.generer_etats` :

<figure><img class="moyen" src="build/etats.png" alt="Machine à états"><figcaption>Figure 2.3. Les transitions de la stratégie. L'entrée se fait par franchissement du seuil ; plusieurs causes provoquent la sortie.</figcaption></figure>

- **Entrée par franchissement** : on entre quand le z-score *traverse* le seuil, pas quand il y reste. Après un stop, la stratégie ne ré-entre donc pas immédiatement tant que l'écart reste extrême.
- **Pas de retournement direct** : une position inverse exige de repasser par « hors marché ».
- **Sorties** : retour vers la moyenne, stop sur le z-score, stop de perte depuis l'entrée, durée maximale, ou donnée indisponible.

## 2.4 Les données de la figure suivante

Les visualisations de ce document (figures 2.4, 3.1 à 3.4) sont **calculées par le code du projet** sur le cache local de données, avec les hypothèses par défaut, sur SPY. Elles ne sont pas dessinées à la main et ne représentent pas une recommandation : elles montrent *comment lire* chaque page. La date de la dernière barre est inscrite dans chaque figure.

<figure><img src="build/v_signal.png" alt="Une transaction réelle"><figcaption>Figure 2.4. Une transaction réelle du Test sur SPY : le prix s'écarte de sa moyenne (①), le z-score franchit le seuil (②), la position s'ouvre une barre plus tard (③). Page « Signal » du site.</figcaption></figure>

# 3. Les fonctionnalités, famille par famille

Chaque fiche indique ce que la fonctionnalité fait, comment elle le fait, **où la voir dans le site** et dans quel module elle vit.

## 3.1 Données : collecter sans rien inventer

**Ce que ça fait.** Télécharge les prix, les nettoie, les garde en cache et garde la trace de chaque téléchargement.

| Fonctionnalité | Comment | Où |
|---|---|---|
| Collecte Yahoo Finance | Prix ajusté (`Adj Close`), barres quotidiennes depuis 2005 | Barre latérale, bouton « Mettre à jour les données » |
| Nettoyage | Dates triées, doublons retirés (on garde le dernier), valeurs manquantes ou négatives supprimées **sans interpolation** : un prix inventé fausserait les rendements | `data.nettoyer` |
| Sauts extrêmes | Variations de plus de 40 % en un jour : **signalées**, jamais supprimées | Rapport de nettoyage |
| Cache local | Un échec de téléchargement ne supprime **jamais** un cache valide | `data/cache/` |
| Traçabilité | Chaque tentative est consignée : source, date, nombre de barres, statut, erreur | Page *Données › Traçabilité* |
| Statuts | `a_jour`, `cache`, `secours`, `aucune` : dits explicitement, jamais devinés | Bandeau d'état des données |
| Secours Stooq | Tenté seulement si Yahoo échoue **et** qu'aucun cache cohérent n'existe ; prix non ajustés, jamais mélangés à la série Yahoo | Bandeau orange |
| Prix d'ouverture | Collectés pour tester l'exécution à l'ouverture (page Robustesse) | `data.collecter_ouvertures` |

<div class="encadre avert" markdown="1">
**Limite connue.** Vérifié le 2026-12-09 : Stooq renvoie une vérification de navigateur aux clients automatiques. Elle n'est pas contournée : en conditions réelles, le secours est donc indisponible (le repli est testé avec des réponses simulées).
</div>

## 3.2 Moteur de stratégie : du z-score au capital

**Le signal.** Le z-score mesure l'écart du prix à sa moyenne glissante, en écarts-types :

z = (prix − moyenne sur N jours) ÷ écart-type sur N jours

Par défaut, N = 20 jours, entrée à |z| ≥ 2, sortie à |z| ≤ 0,5. Ces valeurs sont des **hypothèses saisies**, modifiables dans la barre latérale.

| Fonctionnalité | Détail |
|---|---|
| Bandes de Bollinger | Moyenne ± 2 écarts-types, tracées sur la page *Prix* |
| Stops | Sur le z-score (par défaut |z| ≥ 4) et sur la perte depuis l'entrée (par défaut 10 %) ; chacun peut être désactivé à 0 |
| Durée maximale | Sortie forcée au bout de 20 jours par défaut |
| Mode | Long seulement (par défaut) ou long/short |
| Coûts | Frais (5 points de base) et glissement (2) appliqués à chaque variation d'exposition (*turnover*) |
| Décalage | 1 barre (imposé) ou 2 barres |
| Levier | 1 par défaut ; le coût de financement du levier **n'est pas modélisé** |
| Taille de position | Fixe par défaut ; variante « cible de volatilité » fixée à l'entrée (page Diagnostic) |
| Exécution | Au prix de clôture (optimiste) ou à l'ouverture de la barre suivante (plus réaliste) |
| Transactions | Chaque transaction est extraite avec dates, prix, rendement net, raison de sortie |

**Où le voir** : pages *Signal › Prix*, *Z-score*, *Positions* ; *Résultat › Capital*, *Drawdown*, *Transactions*.

## 3.3 Validation chronologique : ne pas se tromper soi-même

C'est la fonctionnalité centrale. L'historique est coupé **dans le temps** (jamais au hasard) en deux parties : le **Réglage** (70 % le plus ancien) sert à examiner et choisir les paramètres ; le **Test** (30 % le plus récent) sert à évaluer, sans retouche.

<figure><img class="large" src="build/validation.png" alt="Schéma de validation"><figcaption>Figure 3.0. Les couches de validation : tout ce qui sert à régler reste dans le Réglage ; tout ce qui juge s'appuie sur le Test.</figcaption></figure>

- **Référence achat-conservation** : la stratégie est toujours comparée à ce qu'aurait donné « acheter et ne rien faire » sur la même période.
- **Optimisation sur le Réglage seul** : la grille de recherche n'a jamais accès au Test (au moins 10 transactions pour qu'un réglage soit éligible).
- **Cartes de synthèse** : rendement net, perte maximale, Sharpe et nombre de transactions, côte à côte pour le Réglage et le Test.

<figure><img src="build/v_capital.png" alt="Capital et drawdown"><figcaption>Figure 3.1. Courbe de capital net et drawdown sur SPY, avec la séparation Réglage / Test. Page « Résultat ». Calculée avec les hypothèses par défaut.</figcaption></figure>

**Comment lire** : un écart important entre Réglage et Test signale un surajustement ou un changement de régime. Le nombre de transactions compte autant que le rendement : sur peu de transactions, un chiffre ne prouve rien.

## 3.4 Significativité : le résultat est-il dû au hasard ?

Quatre outils, tous sur la page *Analyse › Significativité*.

| Outil | Question posée | Méthode |
|---|---|---|
| Face au hasard | Des entrées placées au hasard, avec les mêmes durées et les mêmes coûts, feraient-elles aussi bien ? | Monte Carlo : 1 000 tirages par défaut ; le rendement propre de l'actif est neutralisé |
| Incertitude | Quelle marge d'erreur autour du résultat ? | Bootstrap par blocs (blocs de 20 jours, 2 000 tirages) pour conserver l'autocorrélation |
| Ordre des transactions | Mêmes transactions permutées au hasard : perte maximale et série perdante selon l'ordre ; le rendement total ne change pas ; ne borne pas le risque futur |
| Walk-forward | Un réglage choisi dans le passé tient-il dans l'avenir ? | On règle sur 1 260 barres, on évalue sur les 252 suivantes, puis on avance |
| Exposition égale | La stratégie fait-elle mieux qu'un achat-conservation *aussi peu exposé* ? | Référence ramenée à la même exposition |

<figure><img src="build/v_hasard.png" alt="Face au hasard"><figcaption>Figure 3.2. Mille tirages d'entrées au hasard (histogramme) et résultat réel (trait orange). Avec 1 000 tirages, la plus petite valeur p possible est environ 0,001 : une valeur p ne dit pas que la stratégie « marche ».</figcaption></figure>

## 3.5 Robustesse : le résultat résiste-t-il aux changements ?

Huit contrôles, tous sur la page *Analyse › Robustesse*.

| Contrôle | Idée |
|---|---|
| Carte de sensibilité | Refaire le calcul pour chaque couple (fenêtre, seuil) **sur le Réglage seul** : on cherche un plateau, pas un pic isolé |
| Coût d'équilibre | À partir de quel coût par échange le rendement net disparaît-il ? |
| Coût variable | Le coût monte avec la volatilité de la veille (cinq scénarios, jamais mesurés) ; le facteur 0 redonne le modèle de base |
| Exécution | Prix de clôture contre ouverture de la barre suivante |
| Sous-périodes | Performance année par année |
| Univers élargi | 20 ETF : si on teste beaucoup d'actifs, certains « réussissent » par chance ; correction de Bonferroni |
| Coût d'emprunt | Effet de plusieurs taux sur les positions short |
| Coupure Réglage / Test | Même stratégie, quatre dates de coupure fixées d'avance ; Test comparé à l'achat-conservation de la même période ; Tests chevauchants signalés |
| Règles de sortie | Sept variantes d'un seul garde-fou de sortie (durée, stops), fixées d'avance ; signale un garde-fou jamais déclenché sans conclure |
| Filtre de tendance | N'autorise un achat que si le prix est au-dessus de sa moyenne mobile (50, 100, 200 jours) ; ne touche que les entrées ; aucun filtre gagnant désigné |
| Règles de signal | Le z-score face à « acheter la baisse » et à un z robuste (médiane), avec les mêmes seuils et coûts ; aucune règle gagnante désignée |

<figure><img src="build/v_sensibilite.png" alt="Carte de sensibilité"><figcaption>Figure 3.3. Carte de sensibilité du Sharpe net sur le Réglage (SPY, hypothèses par défaut hors fenêtre et seuil). Une cellule isolée au milieu de cases médiocres est suspecte ; une zone de cases voisines proches est rassurante.</figcaption></figure>

<figure><img src="build/v_cout.png" alt="Robustesse aux coûts"><figcaption>Figure 3.4. Rendement net du Test selon le coût par unité échangée.</figcaption></figure>

## 3.6 Diagnostic : la série revient-elle vraiment vers sa moyenne ?

Page *Analyse › Diagnostic*. Ces mesures **décrivent le passé** ; elles ne choisissent aucun paramètre.

| Mesure | Ce qu'elle dit |
|---|---|
| Exposant de Hurst | Autour de 0,5 : marche aléatoire ; en dessous : tendance au retour ; au-dessus : persistance. Estimé par la dispersion des variations de log-prix, avec intervalle |
| Test ADF | Rejette-t-on l'hypothèse d'une racine unitaire (série qui ne revient pas) ? Valeurs critiques intégrées |
| Demi-vie | Temps typique pour combler la moitié de l'écart, si le retour existe |
| Rendement après signal | Que fait le prix dans les jours qui suivent un franchissement du seuil ? |
| Cible de volatilité | Taille de position inversement proportionnelle à la volatilité récente (20 jours) |
| Paires et cointégration | Écart entre deux actifs ; test d'Engle-Granger |

## 3.7 Exploration : regarder les résultats sous tous les angles

| Fonctionnalité | Page | Ce que ça apporte |
|---|---|---|
| Régimes de marché | Régimes | Quatre régimes (volatilité haute ou basse × tendance ou non), définis de façon **causale** : la classe d'un jour n'utilise que le passé |
| Rendements mensuels | Capital (onglet) | Tableau de chaleur année × mois |
| Sharpe glissant | Capital | La qualité du rendement change-t-elle avec le temps ? |
| Pires jours du marché | Drawdown | Les 10 jours de plus forte baisse de l'actif, exposition de la stratégie ce jour-là et rendement net ; constat passé, pas un test de krach |
| Cinq pires pertes | Drawdown | Dates, profondeur et durée des plus grosses chutes |
| Zoom sur une transaction | Transactions | Prix, bandes, z-score et position autour d'une transaction choisie |
| Scénarios A et B | Scénarios | Comparer deux jeux d'hypothèses côte à côte ; les écarts sont listés |
| Comparaison d'actifs | Comparaison actifs | Les cinq ETF avec les mêmes hypothèses |
| Portefeuille multi-actifs | Comparaison actifs (onglet) | La stratégie sur chaque actif puis combinée à parts égales, comparée au même mélange en achat-conservation ; corrélations |

## 3.8 Interface : une application qui guide

| Fonctionnalité | Détail |
|---|---|
| Navigation à deux niveaux | 5 sections puis 17 pages ; **seule la page ouverte est calculée** |
| Liens directs | `?nav_groupe=Analyse&nav_page=Régimes` ouvre une page précise |
| Précédent / suivant | Boutons en bas de page, dans l'ordre logique |
| Introduction guidée | Quatre étapes à la première visite (environ 3 minutes) : choisir un actif, charger les données, lire le premier résultat **hors échantillon**, essayer un réglage ; elle peut être passée et rejouée |
| Barre latérale | Toutes les hypothèses, avec plages, valeurs par défaut et rubriques repliables |
| Cartes de synthèse | Rendement, perte maximale, Sharpe, transactions, avec la référence à côté |
| Lectures automatiques | Phrases calculées à partir des chiffres affichés ; elles signalent la fragilité quand l'échantillon est petit et ne concluent jamais que « ça marche » |
| Bandeaux d'état | Vert : données à jour ; orange : données du cache ou de secours ; bleu : aucune donnée locale |
| Formats français | Espace fine pour les milliers, virgule décimale, « n/d » si inconnu |
| Accessibilité | Langue déclarée, contrastes mesurés ; l'audit reste partiel (pas de test avec lecteur d'écran) |

<figure><img class="large" src="build/navigation.png" alt="Carte de navigation"><figcaption>Figure 3.5. Les 5 sections et les 17 pages (liste complète et générée en annexe A).</figcaption></figure>

## 3.9 Partage et export

| Fonctionnalité | Détail |
|---|---|
| Lien d'un scénario | Les hypothèses sont écrites dans l'adresse (14 paramètres, seulement ceux qui diffèrent des valeurs par défaut) ; ouvrir le lien les restaure |
| Export CSV | Séparateur « ; », virgule décimale, encodage lisible par Excel : transactions, métriques, hypothèses |
| Fiche PDF d'une page | Question, hypothèses, résultats, courbe et limites sur une page A4, générée à la demande |

## 3.10 Aide, contrôle et apprentissage

| Fonctionnalité | Détail |
|---|---|
| Glossaire | 45 termes ; définitions et formules rendues en LaTeX ; source unique (`aide.py`) |
| Limites | Liste des limites à connaître, affichée dans l'application |
| 16 contrôles de cohérence | À la demande : dates triées, prix finis, décalage appliqué une seule fois, indicateurs causaux, alignement positions/rendements, frais jamais favorables, formule du net… Chaque contrôle dit OK, ÉCHEC ou non applicable, jamais « OK » par défaut |
| Suite pytest | Lançable depuis la page *Contrôles* (absente de l'image Docker, ce que la page explique) |
| Quiz de révision | Tire des questions de `REVISION.md` (jury et auto-test), sans copie : toujours à jour. L'utilisateur dit lui-même s'il savait |

## 3.11 Livrables et documents

| Livrable | Contenu | Source |
|---|---|---|
| Carnet Jupyter | Le projet exécutable de haut en bas | `Projet9_RetourMoyenne.ipynb` |
| Rapport de fin d'année | Page de garde, résumé, chapitres, bibliographie, annexes | `rapport/`, `Projet9_Rapport_fin_annee.pdf` |
| Diaporama | 17 diapositives et annexes de révision, notes de l'orateur | `presentation/`, `Projet9_Presentation.pptx` |
| Dossier de présentation | Synthèse du projet | `dossier/` |
| Fiche d'une page et repli de démonstration | Question, méthode, résultat, limites ; captures réelles si le réseau tombe | `soutenance/` |
| Démonstration de 5 minutes | 8 étapes minutées, répétition avec 46 questions du jury | `DEMO.md`, `soutenance/repetition.py` |
| Fiche de révision | Concepts, formules, exemple chiffré, auto-test | `REVISION.md` |
| Guide d'utilisation | Comment interagir et interpréter, page par page | `guide/` |
| Ce catalogue | Les fonctionnalités, schémas et feuilles de route | `fonctionnalites/` |

Les champs d'identité (auteur, établissement, encadrant…) se renseignent dans `identite.json` ; tant qu'ils sont vides, les documents affichent « [à renseigner] » : rien n'est inventé.

## 3.12 Ingénierie : pourquoi on peut se fier au code

<figure><img class="haute" src="build/ingenierie.png" alt="Chaîne de qualité"><figcaption>Figure 3.6. La chaîne de contrôle, de la modification du code au rapport de couverture.</figcaption></figure>

| Pratique | Détail |
|---|---|
| Tests | Suite `pytest` sur données synthétiques ou réseau simulé : aucun accès à Yahoo requis (inventaire en annexe D) |
| Garde-fou d'honnêteté | Un test lit le code des textes affichés et refuse « rentable », « stratégie gagnante », « achetez »… sauf négation |
| Tests par propriétés | `hypothesis` cherche des séries où changer le futur modifierait le passé, où le décalage serait appliqué deux fois ou où les frais amélioreraient le résultat ; des fuites injectées volontairement sont bien détectées |
| Intégration continue | GitHub Actions : `ruff`, `mypy`, `pytest` avec couverture (seuil 90 %, 94,4 % mesuré) |
| Types | `mypy` vérifie les 23 modules de `meanrev/` ; dans l'affichage, les objets pandas et Plotly sont annotés `Any` |
| Dépendances | `requirements.txt` (exécution), `requirements-dev.txt`, `requirements.lock` (versions exactes testées) |
| Docker | `Dockerfile` d'exécution écrit, **jamais construit** sur la machine de développement |
| Versionnement | Version 1.1.0, journal des modifications, balises git `v1.0.0` et `v1.1.0` |

# 4. Galerie des écrans

Quelques pages réelles de l'application (captures prises avec le cache de données du 2026-12-09).

<figure><img src="../guide/captures/p_reglage.png" alt="Page Réglage vs Test"><figcaption>Figure 4.1. Page Réglage vs Test : les métriques côte à côte et la référence achat-conservation.</figcaption></figure>

<figure><img src="../guide/captures/p_hasard.png" alt="Page Significativité"><figcaption>Figure 4.2. Page Significativité : la stratégie face à des entrées au hasard.</figcaption></figure>

<figure><img src="../guide/captures/p_diagnostic.png" alt="Page Diagnostic"><figcaption>Figure 4.3. Page Diagnostic : exposant de Hurst par actif et tableau des mesures.</figcaption></figure>

<figure><img src="../guide/captures/p_regimes.png" alt="Page Régimes"><figcaption>Figure 4.4. Page Régimes : la performance selon la volatilité et la tendance.</figcaption></figure>

# 5. Feuilles de route

## 5.1 Ce qui a été construit

Le projet s'est construit par phases. Les dates et nombres de tests viennent du journal des modifications ; le nombre de tests n'est pas relevé pour les phases 1 et 2.

<figure><img class="moyen" src="build/roadmap_realisee.png" alt="Chronologie"><figcaption>Figure 5.1. Chronologie des phases, du socle au guide d'utilisation.</figcaption></figure>

| Phase | Ce qu'elle ajoute | Pages ou documents concernés | Tests |
|---|---|---|---|
| Socle (12-04 à 12-08) | Collecte, moteur causal, séparation Réglage/Test, application, carnet, rapport, diaporama | Signal, Résultat, Données | — |
| 1 · Significativité (0.1.0) | Entrées au hasard, bootstrap, walk-forward, exposition égale | Significativité | — |
| 2 · Robustesse (0.2.0) | Carte de sensibilité, coût d'équilibre, ouverture, sous-périodes, univers élargi, emprunt | Robustesse | — |
| 3 · Diagnostic (0.3.0) | Hurst, ADF, demi-vie, rendement après signal, cible de volatilité, paires | Diagnostic | 215 |
| 4 · Explorer (0.4.0) | Zoom, mensuel, Sharpe glissant, pires pertes, Scénarios, lien, CSV, fiche PDF, quiz, cache | Scénarios, Capital, Drawdown | 273 |
| 5 · Ingénierie (1.0.0) | Secours Stooq, tests par propriétés, CI, Docker, types, verrou de dépendances | — | 302 |
| 6 · Soutenance | Démo de 5 minutes, repli, fiche, répétition, identité | — | 322 |
| Guide d'utilisation | PDF d'utilisation et d'interprétation | — | 334 |
| 7 · Règles de signal | Onglet « Règles de signal » (Robustesse), `regles.py`, option `score` du moteur | Robustesse | 344 |
| 8 · Portefeuille | Onglet « Portefeuille » (Comparaison actifs), `portefeuille.py` | Comparaison actifs | 352 |
| 9 · Coût variable | Sous-section de l'onglet Coûts (Robustesse), `couts.py` | Robustesse | 359 |
| 10 · Cohérence de l'aide | Glossaire (4 termes) et limites des phases 7 à 9 | Aide et sources | 360 |
| 11 · Typage complet | `mypy` sur les 23 modules de `meanrev/` | — | 360 |
| 12 · Garde-fou d'honnêteté | Test qui refuse toute promesse de gain dans les textes ; seuil de couverture à 90 % | — | 371 |
| 13 · Couverture des figures et lectures | Tests des figures walk-forward, panorama, paires ; lectures sur entrées vides | — | 375 |
| 14 · Filtre de tendance | Onglet « Filtre de tendance » (Robustesse), `filtre.py`, option `tendance` du moteur | Robustesse | 387 |
| 15 · Règles de sortie | Onglet « Règles de sortie » (Robustesse), `sorties.py` | Robustesse | 394 |
| 16 · Coupure Réglage / Test | Onglet « Coupure Réglage / Test » (Robustesse), `coupure.py` | Robustesse | 401 |
| 17 · Ordre des transactions | Onglet « Ordre des transactions » (Significativité), `sequences.py` | Significativité | 411 |
| 18 · Pires jours du marché | Section « Les pires jours du marché » (Drawdown), `stress.py` | Drawdown | 420 |

## 5.2 Ce qui reste, honnêtement

Cette feuille de route sépare **trois choses** : ce qui attend une décision de l'auteur, les limites connues, et des pistes que j'ai proposées mais qui **ne sont pas décidées**.

<figure><img class="haute" src="build/roadmap_suite.png" alt="Suite possible"><figcaption>Figure 5.2. Orange : décisions en attente ; rouge : limites connues ; gris pointillé : pistes proposées, sans engagement.</figcaption></figure>

| Élément | Nature | Détail |
|---|---|---|
| Identité (`identite.json`) | Décision de l'auteur | Auteur, établissement, filière, encadrant, année : laissés vides à la demande de l'auteur |
| PDF du dossier | Décision de l'auteur | Versionner ou non `Projet9_Dossier_Presentation.pdf` |
| Image Docker | Limite connue | Écrite, jamais construite (Docker absent de la machine) |
| Secours Stooq | Limite connue | Indisponible en pratique (vérification anti-robot, non contournée) |
| Typage de l'affichage | Limite connue | `Any` sur les objets pandas et Plotly : signatures garanties, pas chaque expression |
| Accessibilité | Limite connue | Pas de test avec un lecteur d'écran |
| Soutenance | Limite connue | Démonstration et répétition jamais jouées devant un public : le minutage est une cible |
| Mesure des coûts réels | Piste proposée | Nécessite des données intrajournalières ou d'écart acheteur-vendeur, absentes du projet |
| Autres marchés | Piste proposée | Actifs hors États-Unis ou autres classes d'actifs |
| Phases 7 à 9 | Réalisées en partie | Règles de signal, portefeuille, coût variable ; reste à décider si d'autres analyses sont voulues |

# 6. Récapitulatif : où trouver chaque fonctionnalité

| Fonctionnalité | Page du site | Module | Tests principaux |
|---|---|---|---|
| Collecte et cache | Données › Traçabilité | `data.py` | `test_data`, `test_secours` |
| Indicateurs et signal | Signal › Prix, Z-score, Positions | `engine.py` | `test_engine`, `test_causalite` |
| Capital, drawdown, transactions | Résultat | `engine.py`, `metrics.py` | `test_engine` |
| Réglage / Test | Analyse › Réglage vs Test | `metrics.py` | `test_engine` |
| Significativité | Analyse › Significativité | `statistiques.py` | `test_statistiques` |
| Robustesse, règles de signal, coût variable | Analyse › Robustesse | `robustesse.py`, `regles.py`, `couts.py` | `test_robustesse`, `test_regles`, `test_couts` |
| Diagnostic | Analyse › Diagnostic | `diagnostic.py` | `test_diagnostic` |
| Régimes | Analyse › Régimes | `regimes.py` | `test_regimes` |
| Portefeuille multi-actifs | Analyse › Comparaison actifs | `portefeuille.py` | `test_portefeuille` |
| Exploration et scénarios | Résultat, Analyse › Scénarios | `analyse.py` | `test_analyse`, `test_phase4_ui` |
| Navigation | toutes | `navigation.py` | `test_navigation` |
| Introduction guidée | première visite | `onboarding.py` | `test_onboarding` |
| Lectures automatiques | toutes | `lecture.py` | `test_lecture` |
| Partage et export | barre latérale, bas de page | `partage.py`, `fiche.py` | `test_partage` |
| Quiz | Contrôle et aide | `quiz.py` | `test_quiz` |
| Contrôles de cohérence | Contrôle et aide › Contrôles | `controles.py` | `test_controles` |
| Accessibilité et ergonomie | toutes | `ui.py` | `test_accessibilite`, `test_ux` |
| Livraison | — | `.github/`, `Dockerfile` | `test_livraison` |
| Soutenance | — | `soutenance/` | `test_soutenance` |
| Guide | — | `guide/` | `test_guide` |

# Annexe A. Les 17 pages

Liste générée à partir du code de navigation.

{{PAGES}}

# Annexe B. Les hypothèses par défaut

Toutes les valeurs sont des **hypothèses saisies**, sauf le décalage d'exécution (valeur imposée par le cahier des charges).

{{PARAMS}}

# Annexe C. Les modules

Inventaire généré à partir des fichiers du dépôt.

{{MODULES}}

# Annexe D. Les tests

Nombre de fonctions de test par fichier, compté dans le code. Les tests paramétrés produisent plusieurs cas : le nombre de tests exécutés par `pytest` est donc plus élevé que ce total.

{{TESTS}}
