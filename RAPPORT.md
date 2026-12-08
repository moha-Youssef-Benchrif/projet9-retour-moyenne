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

## 3. Lecture critique
- La stratégie est exposée environ 12–23 % du temps (selon l'actif et la période). Elle rapporte moins que l'achat-conservation sur les actifs qui ont fortement monté (SPY, QQQ, IWM, GLD) mais avec des drawdowns plus faibles. Comparer les rendements bruts est donc trompeur ; seule la lecture rendement/risque a un sens, et elle reste limitée.
- Sur TLT (tendance baissière prolongée sur le Test), le retour à la moyenne **échoue** : rendement négatif et drawdown de −24,7 %. Le mécanisme suppose que les écarts se résorbent ; en tendance, acheter la baisse accumule des pertes.
- Les résultats dépendent de façon marquée des hypothèses : passer la fenêtre à 40 jours ou le seuil à 2,5 divise le rendement net SPY du Test par plus de 2 (et réduit le nombre de transactions à 15–17), ce qui montre une forte sensibilité et un risque de surajustement si l'on choisissait ces paramètres a posteriori.
- Le meilleur Sharpe du Test (0,86) sur 36 transactions n'est pas statistiquement concluant. Le Test 2020–2026 est un régime particulier (krach de mars 2020 déjà en Réglage, puis marché haussier, remontée des taux) ; rien ne dit que le comportement se maintiendra.
- Convention d'exécution optimiste : fill supposé à la clôture du signal. Le décalage de 2 barres coûte environ 10 points de rendement net sur SPY.

## 4. Limites
Données Yahoo non officielles, sans garantie de continuité ni d'historique ajusté stable ; barre du jour potentiellement provisoire ; pas d'heure de cotation dans les barres quotidiennes ; pas de coût d'emprunt, de financement du levier, d'impôts ni de rendement du cash ; taux sans risque fixe pour le Sharpe ; cinq ETF américains seulement ; paramètres non optimisés (grille disponible, sur le Réglage uniquement) ; significativité mesurée seulement face à un timing aléatoire (valeur p), par bootstrap par blocs et par walk-forward, sans correction des essais multiples ; aucune vérification visuelle de l'interface dans un navigateur réel.

## 5. Contrôles réellement exécutés
`python -m pytest -q` : **157 tests passés** le 2026-12-08 (collecte/cache/trace avec réseau simulé : 8 ; moteur et validation Réglage/Test sur données synthétiques : 18 ; régimes : 7 ; contrôles : 11 ; interface via `AppTest` : 7 ; ergonomie, formats et messages d'erreur : 15 ; introduction guidée : 17 ; navigation : 27 ; lectures de tableaux et cartes KPI : 9 ; significativité : 38). Contrôles de cohérence de la page *Contrôles* sur les données réelles en cache des cinq actifs (collecte du 2026-12-05) : 16 OK, 0 échec pour chacun. Carnet : ré-exécuté de bout en bout le 2026-12-05, 0 erreur de cellule. Téléchargement Yahoo réel du 2026-12-05 : 5 actifs, statut `a_jour`, devise USD, 5 516 barres chacun, 0 doublon, 0 valeur invalide, 0 saut > 40 %.
