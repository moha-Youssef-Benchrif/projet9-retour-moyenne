# Rapport court — Trading par retour à la moyenne

*Projet éducatif. Les chiffres décrivent le passé et ne garantissent rien pour l'avenir.*

## 1. Méthode
Cinq ETF américains cotés en USD (SPY, QQQ, IWM, GLD, TLT), barres quotidiennes Yahoo Finance via `yfinance 1.8.0`, série `Adj Close` (dividendes et splits inclus), 5 516 barres par actif du 2005-01-03 au 2026-12-04. Signal : z-score sur 20 jours (jour inclus), entrée en long quand z franchit −2, sortie quand z ≥ −0,5, stop à |z| ≥ 4 ou perte de 10 %, durée maximale de 20 jours. Position effective une barre après le signal. Coûts : 5 bps de frais + 2 bps de slippage par unité échangée. Paramètres fixés **avant** de regarder le Test et non réajustés ensuite ; ce sont des hypothèses saisies.

Séparation chronologique 70/30 (SPY et les quatre autres actifs, mêmes dates) : Réglage 2005-01-03 → 2020-05-05, Test 2020-05-06 → 2026-12-04. Le Test est initialisé avec les données antérieures pour les fenêtres, sans compter leurs rendements.

## 2. Résultats observés (exécutés le 2026-12-05 sur des données allant jusqu'au 2026-12-04, paramètres par défaut, long-only)

| Actif | Période | Transactions | Rendement net | Rendement brut | Sharpe | Max DD | Taux de gain |
|---|---|---|---|---|---|---|---|
| SPY | Réglage | 75 | 72,5 % | 91,5 % | 0,20 | −23,7 % | 77 % |
| SPY | Test | 36 | 84,1 % | 93,7 % | 0,86 | −10,5 % | 89 % |
| QQQ | Réglage / Test | 79 / 31 | 109,1 % / 73,2 % | — | 0,30 / 0,57 | −25,5 % / −11,2 % | 77 % / 77 % |
| IWM | Réglage / Test | 76 / 32 | 29,4 % / 40,2 % | — | 0,04 / 0,36 | −44,1 % / −13,2 % | 71 % / 72 % |
| GLD | Réglage / Test | 67 / 33 | 13,0 % / 18,1 % | — | −0,10 / 0,11 | −20,9 % / −10,0 % | 64 % / 73 % |
| TLT | Réglage / Test | 63 / 40 | 4,1 % / −7,3 % | — | −0,33 / −0,38 | −13,2 % / −24,7 % | 70 % / 58 % |

Référence achat-conservation sur le Test (un seul coût d'entrée) : SPY +179,9 %, QQQ +209,9 %, IWM +137,1 %, GLD +118,1 %, TLT −39,6 %.

Mise à jour du 2026-12-05 : par rapport à l'édition du 2026-12-01 (5 513 barres, Test du 2020-05-04 au 2026-12-01), trois barres ont été ajoutées (2026-12-02 à 2026-12-04) et la coupure 70/30 s'est décalée de deux jours (le Test commence le 2020-05-06). Les chiffres de la stratégie ne changent pas pour SPY, QQQ, IWM et TLT ; ils changent pour GLD sur le Test (rendement net 13,9 % → 18,1 %, Sharpe 0,04 → 0,11, taux de gain 70 % → 73 %), pour les références achat-conservation et pour deux scénarios de SPY (fenêtre de 40 jours : 37,6 % → 35,6 % ; décalage de 2 barres : 73,7 % → 73,6 %). Nous n'avons pas isolé la part due à la nouvelle coupure de celle due aux trois barres ajoutées. Aucun paramètre n'a été modifié.

Sensibilité sur SPY, période Test (valeurs descriptives ; aucun paramètre n'a été modifié après les avoir vues) :

| Scénario | Transactions | Rendement net | Sharpe | Max DD |
|---|---|---|---|---|
| Base | 36 | 84,1 % | 0,86 | −10,5 % |
| Frais ×4 (frais et slippage ×4) | 36 | 58,3 % | 0,60 | −10,9 % |
| Décalage 2 barres | 36 | 73,6 % | 0,76 | −8,8 % |
| Fenêtre 40 jours | 17 | 35,6 % | 0,34 | −10,9 % |
| Seuil d'entrée 2,5 | 15 | 37,7 % | 0,46 | −10,5 % |
| Long/short | 70 | 52,2 % | 0,46 | −10,5 % |

## 2 bis. Significativité (exécutée le 2026-12-08, mêmes données et paramètres par défaut)

Source : `python dossier/resultats_reels.py` (clé `significativite` de `dossier/build/resultats.json`). Période Test, 5 000 tirages, graine 0, blocs de 20 jours ; walk-forward : réglage 1 260 jours, test 252 jours, 16 fenêtres, grille de 18 combinaisons.

| Actif | Rendement net réel | Médiane au hasard | Valeur p | Sharpe, intervalle à 90 % | Exposition égale (part du temps) | Walk-forward chaîné : réoptimisé / fixe / achat-conservation |
|---|---|---|---|---|---|---|
| SPY | 84,1 % | 8,3 % | 0,0002 | 0,46 à 1,28 | 14,5 % (12,3 %) | 91,9 % / 148,9 % / 709,2 % |
| QQQ | 73,2 % | 13,8 % | 0,0146 | 0,15 à 0,89 | 21,7 % (15,3 %) | 66,8 % / 201,2 % / 1 434,7 % |
| IWM | 40,2 % | 8,5 % | 0,0912 | −0,09 à 0,77 | 16,4 % (15,1 %) | 60,4 % / 105,1 % / 412,9 % |
| GLD | 18,1 % | 7,1 % | 0,2767 | −0,34 à 0,57 | 14,7 % (15,9 %) | 27,2 % / 9,6 % / 288,0 % |
| TLT | −7,3 % | −16,1 % | 0,2454 | −0,90 à 0,20 | −10,1 % (23,0 %) | 3,1 % / −3,0 % / 54,5 % |

Lecture : le résultat est distinguable d'un timing aléatoire sur SPY et QQQ (avec cinq actifs testés, seul SPY passe le seuil corrigé de 0,01), pas sur GLD ni TLT. Face à l'achat-conservation, le walk-forward reste très en retrait sur les actifs qui ont fortement monté : la stratégie bat l'achat-conservation dans 3 fenêtres sur 16 pour SPY et QQQ, 4 pour IWM, 6 pour GLD, 5 pour TLT. Réoptimiser à chaque fenêtre fait moins bien que garder les réglages fixes pour SPY, QQQ et IWM, et mieux pour GLD (27,2 % contre 9,6 %) et TLT (3,1 % contre −3,0 %) : pas de règle générale. **Limites** : un test par actif, une seule période, pas de correction formelle de tous les essais ; le test ne distingue pas le retour à la moyenne de l'effet « acheter après une baisse dans un marché haussier » ; les valeurs p ne disent rien de l'avenir.

## 2 ter. Robustesse (exécutée le 2026-12-08, mêmes données, paramètres par défaut)

Source : `python dossier/resultats_reels.py` (clé `robustesse` de `dossier/build/resultats.json`). Prix d'ouverture ajustés = `Adj Close` × (Open / Close du même jour), téléchargés le 2026-12-08 : 0 jour manquant et 0 écart intrajournalier > 20 % sur les 5 516 jours de chaque actif. Carte de sensibilité : fenêtre {10, 15, 20, 30, 40, 60} × seuil d'entrée {1,0 à 3,0}, **sur le Réglage seulement**. Coûts et exécutions : période Test.

| Actif | Carte : cellules fiables, Sharpe > 0, min à max, rang du réglage courant | Coût d'équilibre : rendement nul / sous l'achat-conservation | Test net : clôture / ouverture suivante / 2 barres | Années positives, années > achat-conservation (22) |
|---|---|---|---|---|
| SPY | 28 sur 30, 46 %, −0,50 à 0,26, 3ᵉ | 91 bps / jamais | 84,1 % / 76,1 % / 73,6 % | 20, 7 |
| QQQ | 26 sur 30, 77 %, −0,23 à 0,30, 1ᵉʳ | 95 bps / jamais | 73,2 % / 50,3 % / 63,8 % | 20, 6 |
| IWM | 25 sur 30, 40 %, −0,80 à 0,12, 8ᵉ | 60 bps / jamais | 40,2 % / 32,6 % / 33,2 % | 13, 6 |
| GLD | 25 sur 30, 16 %, −0,74 à 0,14, 9ᵉ | 32 bps / jamais | 18,1 % / 32,6 % / 35,1 % | 14, 6 |
| TLT | 23 sur 30, 35 %, −1,02 à 0,20, 11ᵉ | jamais (rendement ≤ 0 même sans coût) / 60 bps | −7,3 % / −9,2 % / −2,4 % | 13, 8 |

« jamais » : même à coût nul, la condition n'est pas atteinte. Coût courant : 7 bps par unité échangée (5 de frais, 2 de slippage). Rotation : 9 à 12 unités d'exposition échangées par an.

Lecture, **faits** : (1) aucune zone de la grille ne montre un avantage net sur le Réglage : le meilleur Sharpe de la grille va de 0,12 (IWM) à 0,30 (QQQ), et la case la meilleure de SPY (fenêtre 40, seuil 2,0) se détache de ses voisines de 0,31 de Sharpe, soit un pic plutôt qu'un plateau. Le réglage par défaut, choisi à l'avance, se classe de la 1ʳᵉ place (QQQ) à la 11ᵉ (TLT) sur 23 à 28 cases fiables. (2) Les coûts ne font pas le résultat de SPY et QQQ (le rendement net s'annule vers 91 et 95 bps, soit 13 à 14 fois l'hypothèse courante) ; GLD est plus fragile (32 bps, environ 4,6 fois). Sur les quatre actifs qui ont fortement monté, la stratégie reste sous l'achat-conservation même sans aucun coût. (3) Exécuter à l'ouverture suivante au lieu de la clôture du signal réduit le rendement net du Test de 8,0 points (SPY), 22,9 (QQQ), 7,6 (IWM) et 1,9 (TLT), mais l'**augmente** de 14,5 points pour GLD : la convention de clôture n'est pas uniformément optimiste, et l'écart est mesuré sur un seul historique par actif. (4) SPY : 20 années positives sur 22, mais seulement 7 années où la stratégie dépasse l'achat-conservation ; en 2008 elle fait +1,3 % contre −36,8 % (exposée 26 % du temps) et en 2022 +15,5 % contre −18,2 %, mais −2,7 % en 2020 contre +18,3 %. Un faible temps exposé suffit à expliquer en partie ces écarts : ce n'est pas la preuve d'une protection, et trois années de crise ne permettent pas de conclure.

**Univers élargi** (20 actifs : les 5 précédents, 9 secteurs américains XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, et EFA, EEM, EWJ, EWZ, LQD, SLV ; séries coupées au 2026-12-04, 5 000 tirages) : le rendement net du Test est positif pour 18 actifs sur 20 (négatif pour TLT et LQD) et dépasse l'achat-conservation pour un seul (TLT, qui perd moins que son −39,6 %). **7** actifs ont une valeur p sous 5 % alors que le hasard seul en donnerait environ 1 : SPY (0,0002), XLI (0,0008), XLF (0,0130), QQQ (0,0146), EWJ (0,0232), XLU (0,0372), XLP (0,0468). Avec la correction de Bonferroni (seuil 0,0025), **2** restent distinguables : SPY et XLI. SLV a un historique plus court (début 2006-04-28), donc un Test plus tardif (dès le 2020-09-25).

**Coût d'emprunt** (SPY, stratégie long/short, Test ; taux de **scénario**, jamais mesurés) : 52,2 % sans coût d'emprunt, 51,0 % à 0,5 % par an, 49,9 % à 1 %, 47,5 % à 2 %, 40,7 % à 5 % (70 transactions dont 34 short). Le long/short est déjà inférieur au long seulement (84,1 %) avant tout coût d'emprunt : ses positions short pèsent sur le résultat.

**Limites** : la carte et les coûts décrivent la fragilité du résultat, ils ne choisissent aucun paramètre ; les 20 actifs sont fortement corrélés (ce ne sont pas 20 expériences indépendantes, et Bonferroni est prudent) ; le test face au hasard neutralise la tendance de l'actif mais pas l'effet « acheter les creux d'un marché haussier », qui peut expliquer que 18 actifs sur 20 soient positifs sur 2020-2026 (nous ne l'avons pas isolé) ; le coût est linéaire et constant (pas d'écart achat-vendre variable ni d'impact de marché) ; les stops restent évalués sur les clôtures dans la variante à l'ouverture ; les données d'ouverture sont celles de Yahoo, non vérifiées par une seconde source.

## 2 quater. Diagnostic (exécuté le 2026-12-08, mêmes données, paramètres par défaut)

Source : `python dossier/resultats_reels.py` (clé `diagnostic` de `dossier/build/resultats.json`). Hurst : variations de log-prix sur 20 horizons de 2 à 100 jours, intervalle à 95 % obtenu en mélangeant 200 fois les rendements de la même série. ADF : avec constante, retards par Akaike, seuil à 5 % de MacKinnon (2010) ; vérifié par simulation (300 marches aléatoires de 1 600 jours : 3,3 % de rejets pour l'ADF, 6,0 % pour Engle-Granger, niveau nominal 5 %). Demi-vie : processus d'Ornstein-Uhlenbeck ajusté sur le log-prix.

| Actif | Hurst Réglage / Test (intervalle marche aléatoire du Test) | ADF du Test (seuil 5 % ≈ −2,86) | Demi-vie du Test | Excès à 10 jours après le signal, Test (t) | Stratégie nette / variation du prix, Test |
|---|---|---|---|---|---|
| SPY | 0,46 / 0,42 (0,41 à 0,57) | −1,00 | 499 jours | +0,54 point (1,1) | 84,1 % / 180,1 % |
| QQQ | 0,48 / 0,45 (0,41 à 0,57) | −1,32 | 449 jours | −0,72 point (−1,0) | 73,2 % / 210,1 % |
| IWM | 0,46 / 0,45 (0,41 à 0,56) | −2,38 | 156 jours | +0,74 point (1,0) | 40,2 % / 137,3 % |
| GLD | 0,46 / 0,48 (0,40 à 0,57) | −0,42 | 1 925 jours | +0,07 point (0,2) | 18,1 % / 118,3 % |
| TLT | 0,48 / 0,48 (0,41 à 0,57) | −1,68 | 317 jours | +0,44 point (1,1) | −7,3 % / −39,6 % |

Lecture, **faits** : (1) sur les 10 séries (5 actifs × Réglage et Test), le test de racine unitaire n'est rejeté pour **aucune** ; l'exposant de Hurst ne sort de l'intervalle d'une marche aléatoire pour aucune ; la demi-vie médiane des 9 séries où elle est définie est de 599 jours, à comparer à la fenêtre de 20 jours et à la durée maximale de détention de 20 jours. (2) Les diagnostics donnent le **même verdict pour SPY et TLT** : aucune différence de mémoire n'est mesurée entre l'actif où la stratégie gagne 84,1 % (variation du prix : 180,1 %) et celui où elle perd 7,3 % (variation du prix : −39,6 %). (3) Rendement moyen après un franchissement du seuil, par rapport à un jour quelconque : SPY +0,53 point à 5 jours (t = 1,3), +0,54 à 10 jours (1,1), +1,19 à 20 jours (1,5) ; après un franchissement par le haut, −0,18 à 10 jours : de bon signe pour un retour à la moyenne, mais indistinguable de zéro. TLT est le seul actif présentant un |t| ≥ 2 : +0,59 point à 5 jours (t = 2,6) après un franchissement par le bas et −0,33 point à 1 jour (t = −2,4) après un franchissement par le haut, parmi 14 comparaisons par actif.

**Taille de position** (cible de volatilité annualisée, taille fixée à l'entrée, Test) : SPY, taille fixe 84,1 %, volatilité 8,9 %, Sharpe 0,86, perte maximale −10,5 % ; cible 20 % : 76,9 %, 8,0 %, 0,88, −8,9 % ; cible 15 % : 66,3 %, 6,9 %, 0,88, −7,5 % ; cible 10 % : 47,2 %, 5,0 %, 0,80, −6,2 % ; cible 5 % : 21,7 %, 2,5 %, 0,41, −3,1 %. TLT, taille fixe −7,3 %, Sharpe −0,38, perte maximale −24,7 % ; cible 10 % : −3,8 %, −0,48, −16,8 % ; cible 5 % : −1,2 %, −0,84, −8,6 %. Le sens de l'écart de Sharpe avec la taille fixe est le même sur le Réglage et sur le Test pour 2 cibles sur 4 (SPY).

**Paires** (QQQ / SPY, β estimé sur le Réglage) : β = 1,39 (réestimé sur le Test : 1,16) ; statistique d'Engle-Granger −1,56 pour un seuil de −3,34 (cointégration non établie) ; ADF de l'écart sur le Test −1,86 pour un seuil de −2,86 ; demi-vie de l'écart 268 jours (Réglage) et 219 jours (Test) ; corrélation des rendements journaliers 0,92. Sur les 10 paires de l'univers, **0** est cointégrée sur le Réglage (≈ 0,5 attendue par hasard à 5 %). Stratégie long/short sur l'écart, Test, coûts multipliés par (1 + |β|) : −11,8 % sans coût d'emprunt, −14,4 % à 1 % par an, −16,8 % à 2 %, −23,7 % à 5 % (63 transactions) ; valeur p face à des entrées au hasard de mêmes durées : 0,17 (5 000 tirages).

**Limites** : trois estimations bruitées sur des séries courtes, qui décrivent le passé sans prédire l'avenir ; un test non rejeté ne prouve pas la marche aléatoire (manque de puissance) ; 14 comparaisons par actif pour l'étude du signal (un |t| ≥ 2 apparaît parfois par hasard) ; valeurs critiques recopiées de MacKinnon (2010), vérifiées par simulation mais non comparées à une bibliothèque tierce ; la taille est fixée à l'entrée avec une volatilité sur 20 jours, sans financement du levier ; la paire est approchée par un pseudo-prix (rendement r_A − β·r_B au second ordre près, capital de référence = jambe longue, ni appel de marge ni dividende de la jambe vendue) ; les taux d'emprunt sont des scénarios.

## 3. Lecture critique
- La stratégie est exposée environ 12–23 % du temps (selon l'actif et la période). Elle rapporte moins que l'achat-conservation sur les actifs qui ont fortement monté (SPY, QQQ, IWM, GLD) mais avec des drawdowns plus faibles. Comparer les rendements bruts est donc trompeur ; seule la lecture rendement/risque a un sens, et elle reste limitée.
- Sur TLT (prix en baisse de 39,6 % sur le Test), la stratégie **perd** : −7,3 % net et drawdown de −24,7 %. L'explication courante (« en tendance, acheter la baisse accumule des pertes ») est plausible mais **n'est pas confirmée** par le diagnostic (section 2 quater) : Hurst, test ADF et demi-vie de TLT donnent le même verdict que ceux de SPY, et l'excès de rendement après un signal n'est pas plus faible pour TLT que pour SPY. Ce qui est observé, c'est une baisse durable du prix pendant laquelle une stratégie « long seulement » reste partiellement investie ; le mécanisme exact n'est pas isolé.
- Les résultats dépendent de façon marquée des hypothèses : passer la fenêtre à 40 jours ou le seuil à 2,5 divise le rendement net SPY du Test par plus de 2 (et réduit le nombre de transactions à 15–17), ce qui montre une forte sensibilité et un risque de surajustement si l'on choisissait ces paramètres a posteriori.
- Le meilleur Sharpe du Test (0,86) sur 36 transactions n'est pas statistiquement concluant. Le Test 2020–2026 est un régime particulier (krach de mars 2020 déjà en Réglage, puis marché haussier, remontée des taux) ; rien ne dit que le comportement se maintiendra.
- Convention d'exécution : fill supposé à la clôture du signal, ce qu'on ne peut pas toujours faire. Le décalage de 2 barres coûte environ 10 points de rendement net sur SPY, et l'exécution à l'ouverture suivante environ 8 points (section 2 ter) ; l'effet n'a pas le même signe pour tous les actifs (GLD y gagne).

## 4. Limites
Données Yahoo non officielles, sans garantie de continuité ni d'historique ajusté stable ; barre du jour potentiellement provisoire ; pas d'heure de cotation dans les barres quotidiennes ; pas de financement du levier, d'impôts ni de rendement du cash, coût d'emprunt des shorts seulement exploré par scénarios (aucun taux mesuré) ; taux sans risque fixe pour le Sharpe ; cinq ETF américains seulement ; paramètres non optimisés (grille disponible, sur le Réglage uniquement) ; significativité mesurée seulement face à un timing aléatoire (valeur p), par bootstrap par blocs et par walk-forward, avec une correction de Bonferroni seulement sur les cinq puis les vingt actifs de la page Robustesse (pas sur les essais de paramètres) ; diagnostics de mémoire (Hurst, ADF, demi-vie) et cointégration estimés sur des séries courtes, descriptifs et non prédictifs ; interface vérifiée visuellement dans un navigateur réel (Edge, captures) mais sans test visuel automatisé ni test avec un lecteur d'écran ; audit d'accessibilité partiel (contrastes, clavier, textes alternatifs) ; la source de secours Stooq (prix non ajustés des dividendes) est indisponible en pratique le 2026-12-09 (vérification de navigateur, non contournée) ; le Dockerfile n'a pas été construit faute de Docker ; `mypy` ne couvre que seize modules (ni l'affichage, ni les lectures, ni les graphiques) ; le quiz de révision reprend les chiffres de `REVISION.md`, qui ne suivent pas un changement d'hypothèses.

## 5. Contrôles réellement exécutés
`python -m pytest -q` : **322 tests passés** le 2026-12-09 (collecte/cache/trace avec réseau simulé : 8 ; moteur et validation Réglage/Test sur données synthétiques : 18 ; régimes : 7 ; contrôles : 11 ; interface via `AppTest` : 7 ; ergonomie, formats et messages d'erreur : 15 ; introduction guidée : 17 ; navigation : 27 ; lectures de tableaux et cartes KPI : 9 ; significativité : 38 ; robustesse, exécution à l'ouverture et prix d'ouverture : 29 ; diagnostic, taille de position et paires : 29 ; analyse des résultats (rendements mensuels, Sharpe glissant, pires pertes, zoom, scénarios A/B) : 11 ; partage, CSV et fiche PDF : 6 ; quiz : 5 ; interface de la phase 4 (onglets, zoom, scénarios, quiz, lien restauré, cache) : 18 ; accessibilité (contrastes, focus, textes alternatifs, caractères de contrôle) : 18 ; source de secours Stooq et suite absente : 13 ; propriétés de causalité `hypothesis` : 6 ; cohérence de la livraison : 10 ; soutenance, répétition, fiche, repli et identité : 20). Couverture de `meanrev/` : 92 % (lignes et branches, 2026-12-09) ; `ruff` et `mypy` (seize modules) sans erreur. Contrôles de cohérence de la page *Contrôles* sur les données réelles en cache des cinq actifs (collecte du 2026-12-05) : 16 OK, 0 échec pour chacun. Carnet : ré-exécuté de bout en bout le 2026-12-05, 0 erreur de cellule. Téléchargement Yahoo réel du 2026-12-05 : 5 actifs, statut `a_jour`, devise USD, 5 516 barres chacun, 0 doublon, 0 valeur invalide, 0 saut > 40 %.
