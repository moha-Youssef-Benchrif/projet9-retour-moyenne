# Rapport court — Trading par retour à la moyenne

*Projet éducatif. Les chiffres décrivent le passé et ne garantissent rien pour l'avenir.*

## 1. Méthode
Cinq ETF américains cotés en USD (SPY, QQQ, IWM, GLD, TLT), barres quotidiennes Yahoo Finance via `yfinance 1.8.0`, série `Adj Close` (dividendes et splits inclus), 5 513 barres par actif du 2005-01-03 au 2026-12-01. Signal : z-score sur 20 jours (jour inclus), entrée en long quand z franchit −2, sortie quand z ≥ −0,5, stop à |z| ≥ 4 ou perte de 10 %, durée maximale de 20 jours. Position effective une barre après le signal. Coûts : 5 bps de frais + 2 bps de slippage par unité échangée. Paramètres fixés **avant** de regarder le Test et non réajustés ensuite ; ce sont des hypothèses saisies.

Séparation chronologique 70/30 (SPY et les quatre autres actifs, mêmes dates) : Réglage 2005-01-03 → 2020-05-01, Test 2020-05-04 → 2026-12-01. Le Test est initialisé avec les données antérieures pour les fenêtres, sans compter leurs rendements.

## 2. Résultats observés (exécutés le 2026-12-01, paramètres par défaut, long-only)

| Actif | Période | Transactions | Rendement net | Rendement brut | Sharpe | Max DD | Taux de gain |
|---|---|---|---|---|---|---|---|
| SPY | Réglage | 75 | 72,5 % | 91,5 % | 0,20 | −23,7 % | 77 % |
| SPY | Test | 36 | 84,1 % | 93,7 % | 0,86 | −10,5 % | 89 % |
| QQQ | Réglage / Test | 79 / 31 | 109,1 % / 73,2 % | — | 0,30 / 0,57 | −25,5 % / −11,2 % | 77 % / 77 % |
| IWM | Réglage / Test | 76 / 32 | 29,4 % / 40,2 % | — | 0,04 / 0,36 | −44,1 % / −13,2 % | 71 % / 72 % |
| GLD | Réglage / Test | 67 / 33 | 13,0 % / 13,9 % | — | −0,10 / 0,04 | −20,9 % / −10,0 % | 64 % / 70 % |
| TLT | Réglage / Test | 63 / 40 | 4,1 % / −7,3 % | — | −0,33 / −0,38 | −13,2 % / −24,7 % | 70 % / 58 % |

Référence achat-conservation sur le Test (un seul coût d'entrée) : SPY +184,7 %, QQQ +221,7 %, IWM +137,0 %, GLD +105,9 %, TLT −41,3 %.

Sensibilité sur SPY, période Test (valeurs descriptives ; aucun paramètre n'a été modifié après les avoir vues) :

| Scénario | Transactions | Rendement net | Sharpe | Max DD |
|---|---|---|---|---|
| Base | 36 | 84,1 % | 0,86 | −10,5 % |
| Frais ×4 | 36 | 58,3 % | 0,60 | −10,9 % |
| Décalage 2 barres | 36 | 73,7 % | 0,76 | −8,8 % |
| Fenêtre 40 jours | 17 | 37,6 % | 0,36 | −10,9 % |
| Seuil d'entrée 2,5 | 15 | 37,7 % | 0,46 | −10,5 % |
| Long/short | 70 | 52,2 % | 0,46 | −10,5 % |

## 3. Lecture critique
- La stratégie est exposée environ 12–23 % du temps (selon l'actif et la période). Elle rapporte moins que l'achat-conservation sur les actifs qui ont fortement monté (SPY, QQQ, IWM, GLD) mais avec des drawdowns plus faibles. Comparer les rendements bruts est donc trompeur ; seule la lecture rendement/risque a un sens, et elle reste limitée.
- Sur TLT (tendance baissière prolongée sur le Test), le retour à la moyenne **échoue** : rendement négatif et drawdown de −24,7 %. Le mécanisme suppose que les écarts se résorbent ; en tendance, acheter la baisse accumule des pertes.
- Les résultats dépendent de façon marquée des hypothèses : passer la fenêtre à 40 jours ou le seuil à 2,5 divise le rendement net SPY du Test par plus de 2 (et réduit le nombre de transactions à 15–17), ce qui montre une forte sensibilité et un risque de surajustement si l'on choisissait ces paramètres a posteriori.
- Le meilleur Sharpe du Test (0,86) sur 36 transactions n'est pas statistiquement concluant. Le Test 2020–2026 est un régime particulier (krach de mars 2020 déjà en Réglage, puis marché haussier, remontée des taux) ; rien ne dit que le comportement se maintiendra.
- Convention d'exécution optimiste : fill supposé à la clôture du signal. Le décalage de 2 barres coûte environ 10 points de rendement net sur SPY.

## 4. Limites
Données Yahoo non officielles, sans garantie de continuité ni d'historique ajusté stable ; barre du jour potentiellement provisoire ; pas d'heure de cotation dans les barres quotidiennes ; pas de coût d'emprunt, de financement du levier, d'impôts ni de rendement du cash ; taux sans risque fixe pour le Sharpe ; cinq ETF américains seulement ; paramètres non optimisés (grille disponible, sur le Réglage uniquement) ; pas de test de significativité statistique (p-value, bootstrap) ; aucune vérification visuelle de l'interface dans un navigateur réel.

## 5. Contrôles réellement exécutés
`python -m pytest -q` : **110 tests passés** le 2026-12-05 (collecte/cache/trace avec réseau simulé : 8 ; moteur et validation Réglage/Test sur données synthétiques : 18 ; régimes : 7 ; contrôles : 11 ; interface via `AppTest` : 7 ; ergonomie, formats et messages d'erreur : 15 ; introduction guidée : 17 ; navigation : 27). Contrôles de cohérence de la page *Contrôles* sur les données réelles en cache de SPY et TLT : 16 OK, 0 échec. Carnet : exécuté de bout en bout, 0 erreur de cellule. Téléchargement Yahoo réel : 5 actifs, statut `a_jour`, devise USD, 0 doublon, 0 valeur invalide, 0 saut > 40 %.
