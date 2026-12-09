# Fiche de révision — Projet 9 : trading par retour à la moyenne

*Projet éducatif : rien ici n'est un conseil en investissement. Tous les chiffres viennent de la collecte Yahoo Finance du 2026-12-05 (5 516 barres par actif, dernière barre le 2026-12-04, hypothèses par défaut, stratégie « long seulement »). Ils sont recalculables avec `python dossier/resultats_reels.py`.*

**Comment utiliser ce document**

| Temps disponible | Lire |
|---|---|
| 10 minutes | §1 (l'essentiel), §5 (les chiffres), §8 (auto-test) |
| 1 heure | + §2 (les concepts), §3 (les formules), §6 (questions du jury) |
| 3 heures | tout, puis refaire à la main l'exemple du §4 et les exercices du §8, puis ouvrir l'application et retrouver chaque chiffre |

---

## 1. L'essentiel en 60 secondes

1. **L'idée.** Quand le prix d'un actif s'écarte fortement de sa moyenne récente, on parie qu'il va revenir vers cette moyenne : c'est le *retour à la moyenne* (« mean reversion »).
2. **Le signal.** On mesure l'écart avec le *z-score* : z = (prix − moyenne sur 20 jours) / écart-type sur 20 jours. On achète quand z franchit −2 vers le bas, on revend quand z remonte à −0,5.
3. **La règle d'or.** Le signal est calculé à la clôture du jour *t* ; la position n'agit qu'à partir de *t+1*. Sans cela, on « triche » avec l'avenir (*biais d'anticipation*).
4. **Les coûts.** 5 points de base de frais + 2 de glissement par unité échangée. Le résultat net est toujours inférieur au brut.
5. **La validation.** On coupe l'historique dans le temps : 70 % pour examiner les paramètres (Réglage), 30 % récent pour évaluer (Test). Le Test ne sert pas à choisir les paramètres.
6. **Le résultat honnête.** Sur le Test, la stratégie rapporte *moins* que l'achat-conservation sur 4 actifs sur 5, avec des pertes maximales plus faibles, mais sur 31 à 40 transactions seulement. Le résultat est instructif, **pas concluant**.

**Pitch oral (environ 2 minutes)**

> « J'ai construit un outil qui teste, sur cinq ETF américains et vingt ans de données Yahoo Finance, une stratégie de retour à la moyenne. Le signal est un z-score sur 20 jours : j'achète quand le prix est à plus de deux écarts-types sous sa moyenne, je sors quand il revient près de celle-ci. Le point central est la rigueur : le signal du jour *t* n'agit qu'en *t+1*, les coûts sont déduits, et je sépare le passé en un Réglage de 70 % et un Test de 30 %. Sur le Test, SPY rend 84 % net contre 180 % pour l'achat-conservation, mais la stratégie n'est en marché que 12 % du temps et sa perte maximale est de −10 % contre −25 %. Sur TLT, en tendance baissière, elle perd : le retour à la moyenne échoue quand une tendance s'installe. Avec 36 transactions, un Sharpe de 0,86 ne prouve rien. Je ne conclus donc pas que la stratégie est efficace ; je conclus que la chaîne de calcul est reproductible, testée, et que les résultats sont fragiles. »

---

## 2. Les concepts, un par un

Pour chaque concept : *en une phrase*, *l'intuition*, *dans le projet*, et *le piège* (ce qu'un jury peut vous reprocher).

### 2.1 ETF et prix ajusté (« Adj Close »)
- **En une phrase.** Un ETF est un fonds indiciel coté en bourse ; le *prix ajusté* corrige l'historique des dividendes et des divisions d'actions (splits).
- **Intuition.** Sans ajustement, un dividende fait « chuter » le prix sans que l'investisseur perde quoi que ce soit : le rendement serait faux.
- **Dans le projet.** Cinq ETF cotés en USD : SPY (S&P 500), QQQ (Nasdaq-100), IWM (petites capitalisations), GLD (or), TLT (obligations du Trésor 20 ans et plus). Série `Adj Close`, téléchargée avec `auto_adjust=False`.
- **Piège.** Yahoo réajuste rétroactivement le passé à chaque dividende : les chiffres peuvent bouger légèrement d'un téléchargement à l'autre (nous l'avons observé : voir §6, question 31).

### 2.2 Rendement simple
- **Formule.** r_t = P_t / P_(t−1) − 1.
- **Exemple.** Un prix qui passe de 100 à 102 donne +2 %.
- **Dans le projet.** Rendements simples (pas logarithmiques), cumulés par produit : C_t = C_0 × Π(1 + r_s).

### 2.3 Moyenne mobile (« rolling mean »)
- **Formule.** μ_t = moyenne des N derniers prix, **celui du jour t inclus** (N = 20 par défaut).
- **Intuition.** Le « niveau habituel » récent du prix.
- **Piège.** Les 19 premiers jours n'ont pas de moyenne (fenêtre incomplète) : aucun signal pendant cette période d'« échauffement ».

### 2.4 Écart-type
- **Formule.** σ_t = √[ Σ (P_k − μ_t)² / (N − 1) ] sur les N derniers prix.
- **Intuition.** La dispersion typique des prix autour de leur moyenne : la « taille normale » d'un écart.
- **Dans le projet.** Écart-type d'échantillon (`ddof=1`, dénominateur N − 1). Si σ = 0, le z-score est indéfini (NaN) : pas de division par zéro.

### 2.5 Z-score
- **Formule.** z_t = (P_t − μ_t) / σ_t.
- **Intuition.** « À combien d'écarts-types de sa moyenne le prix se trouve-t-il ? » z = −2 : prix nettement sous son niveau habituel ; z = 0 : prix égal à sa moyenne.
- **Piège.** Un z-score standardise, il ne *prouve* pas que le prix va revenir. Aucun test de stationnarité (par exemple Dickey-Fuller) n'a été fait dans le projet.

### 2.6 Bandes de Bollinger
- **Définition.** Deux courbes : moyenne ± k × écart-type (k = 2 par défaut, soit le seuil d'entrée). Quand le prix touche la bande basse, z ≈ −2.
- **Dans le projet.** Affichées sur le graphique des prix ; elles sont une *lecture visuelle* du même signal. Référence : Bollinger (2001), citée dans `Sources.md` (texte intégral non lu).

### 2.7 Retour à la moyenne contre tendance
- **Retour à la moyenne.** Les écarts se résorbent : acheter la baisse est gagnant.
- **Tendance (momentum).** Les mouvements se prolongent : acheter la baisse accumule les pertes.
- **Dans le projet.** TLT sur le Test est le cas d'échec : −39,6 % en achat-conservation, −7,3 % net pour la stratégie. Les régimes (§2.17) tentent de repérer ces contextes. Mais les diagnostics de la page *Diagnostic* (§2.22) ne montrent pas de mémoire différente entre TLT et SPY : l'explication « tendance » reste plausible, non démontrée.
- **Piège.** Ne jamais présenter le retour à la moyenne comme une « loi » : c'est une hypothèse qui marche *parfois*, selon l'actif et l'époque.

### 2.8 Signal, entrée, sortie, stops (machine à états)
- **Entrée (achat).** *Franchissement* : z_t ≤ −2 **et** z_(t−1) > −2. On entre au moment où le seuil est traversé, pas tant que z reste bas. Cela évite de rouvrir une position juste après un stop.
- **Sorties (la première qui arrive).** Retour à la moyenne : z ≥ −0,5 · stop sur z : |z| ≥ 4 · stop de perte : −10 % depuis l'entrée · durée maximale : 20 jours · donnée indisponible.
- **Pas de retournement direct.** Une barre de sortie n'est jamais aussi une barre d'entrée.
- **Mode long/short.** Option : symétrique côté vente (z ≥ +2). Non utilisée par défaut : le coût d'emprunt vaut 0 dans le résultat de base (scénarios en 2.21).
- **Piège.** Tous ces seuils (2, 0,5, 4, 10 %, 20 jours) sont des **hypothèses saisies**, non optimisées et non tirées d'une source.

### 2.9 Causalité, biais d'anticipation (« look-ahead bias ») et décalage
- **En une phrase.** Une décision à la date *t* ne peut utiliser que des informations disponibles à *t*.
- **Dans le projet.** `exposition_t = état_(t−1)` : un seul décalage, dans une seule fonction (`appliquer_decalage`). La position tenue pendant le jour *t+1* gagne le rendement P_(t+1)/P_t − 1.
- **Pourquoi c'est vital.** Si l'on utilisait le signal de *t* pour gagner le rendement de *t*, on achèterait « au plus bas » en connaissant le résultat : performance fictive.
- **Preuves dans le projet.** (1) Un test vérifie qu'un signal en *t* ne produit aucun rendement en *t*. (2) Un contrôle retire les 20 % de données les plus récentes : le z-score passé doit rester identique. (3) Le Test est initialisé avec les données antérieures sans compter leurs rendements.
- **Piège (honnêteté).** Le décalage d = 1 suppose une exécution au **prix de clôture du jour du signal** : c'est optimiste (en pratique le prix de clôture n'est connu qu'à la clôture). Avec d = 2, SPY passe de 84,1 % à 73,6 %.

### 2.10 Coûts : frais, glissement (« slippage »), rotation (« turnover »), point de base
- **Point de base (pb).** 1 pb = 0,01 %. Donc 7 pb = 0,07 %.
- **Formule.** turnover_t = |e_t − e_(t−1)| ; coût_t = turnover_t × (5 + 2) / 10 000.
- **Dans le projet.** Entrée = 1 unité échangée, sortie = 1 unité : un aller-retour coûte 14 pb. Le coût est débité sur la barre où la position change.
- **Piège.** Pas de coût d'emprunt, de financement d'un levier, d'impôts ni de rendement du cash.

### 2.11 Capital, brut et net
- **Brut.** Rendement avant coûts. **Net.** Après coûts. Le capital net part de 10 000 $ et se cumule par produit.
- **Piège.** Comparer des bruts n'a pas de sens ; le net est la seule mesure honnête. Le net est plafonné à −100 % (ruine).

### 2.12 Drawdown (perte maximale)
- **Formule.** DD_t = C_t / max(C_s pour s ≤ t) − 1. La *perte maximale* est le minimum de DD_t.
- **Intuition.** « Quelle a été la pire baisse depuis un sommet ? » C'est ce que souffre un investisseur qui aurait acheté au pire moment.
- **Exemple réel.** SPY, Test : sommet le 2025-02-28, creux le 2025-04-08, perte maximale −10,5 %.

### 2.13 Ratio de Sharpe
- **Formule.** Sharpe = [ moyenne(r) − r_f,jour ] / écart-type(r) × √252.
- **Intuition.** Le rendement obtenu *par unité de risque*, au-delà d'un placement sans risque (ici fixé à 2 % par an, hypothèse). Le facteur √252 annualise (252 jours de bourse).
- **Repère.** Plus il est élevé, mieux c'est ; négatif = moins bien qu'un placement sans risque.
- **Piège.** Estimé sur 36 transactions, il est très imprécis (voir question 21). Il traite hausses et baisses de la même façon (l'écart-type pénalise aussi les bonnes surprises) et résume le risque par un seul nombre.

### 2.14 Taux de gain, exposition, nombre de transactions
- **Taux de gain.** Part des transactions à résultat net positif (SPY, Test : 89 %). Un taux de gain élevé ne garantit pas un gain total élevé : quelques grosses pertes peuvent l'annuler.
- **Exposition.** Part du temps passée en position (SPY, Test : 12 %).
- **Piège.** Une stratégie exposée 12 % du temps ne peut pas être comparée brut à brut avec un achat-conservation (exposé 100 %).

### 2.15 Réglage / Test, hors échantillon, surajustement (« overfitting »)
- **Hors échantillon (« out-of-sample »).** Données qu'on n'a pas utilisées pour choisir la méthode. Seules elles disent si ça généralise.
- **Surajustement.** Choisir des paramètres qui épousent le bruit du passé : brillant en test sur le passé, décevant ensuite. Plus on essaie de combinaisons, plus le risque augmente.
- **Dans le projet.** Coupure **chronologique** (jamais aléatoire : mélanger les dates ferait fuiter l'avenir dans le passé) à 70/30 : Réglage 2005-01-03 → 2020-05-05, Test 2020-05-06 → 2026-12-04. L'optimisation éventuelle (grille : fenêtre 10/20/40, seuil d'entrée 1,5/2/2,5, seuil de sortie 0/0,5 ; au moins 10 transactions) ne voit **que** le Réglage ; un contrôle le vérifie en multipliant les données du Test par 3.
- **Piège (honnêteté).** L'interface *affiche* les résultats du Test pendant que l'on règle : « ne pas choisir sur le Test » est une discipline, pas une barrière technique. Et les scénarios de sensibilité ont été calculés sur le Test, à titre descriptif seulement.

### 2.16 Achat-conservation (« buy and hold »)
- **Définition.** Acheter au début du Test et conserver, avec un seul coût d'entrée. C'est la référence simple.
- **Lecture.** La stratégie bat-elle l'achat-conservation ? Ici non, en rendement (SPY : 84,1 % contre 179,9 %), mais elle subit des pertes maximales plus faibles (−10,5 % contre −24,5 %), ce qui est normal puisqu'elle est rarement en marché.

### 2.17 Régimes de marché
- **Deux axes**, calculés sans fuite : volatilité haute ou basse (écart-type des rendements sur 20 jours comparé à sa médiane *passée*) ; tendance ou range (|prix / moyenne 100 jours − 1| > 5 %). Le régime de la **veille** est associé au rendement du jour.
- **Garde-fou.** Un régime avec moins de 30 jours exposés est marqué « non fiable ».
- **Piège.** Les seuils (20 jours, 100 jours, 5 %) sont des hypothèses non justifiées. L'analyse par régime est descriptive et inclut le Réglage : elle ne prouve pas de causalité.

### 2.18 Données : collecte, cache, traçabilité
- **Collecte.** Barres quotidiennes Yahoo Finance via `yfinance 1.8.0`, non officielles, sans garantie de continuité.
- **Cache.** Les séries sont stockées sur disque ; si le téléchargement échoue, l'application garde le cache et le **signale** (bandeau orange).
- **Traçabilité.** Chaque tentative est ajoutée à `data/trace.csv` : actif, période demandée, nombre de lignes, dernière barre, devise, horodatages UTC, statut (`a_jour`, `cache`, `aucune`) et erreur.
- **Nettoyage.** Doublons, valeurs invalides et sauts extrêmes (> 40 %) sont comptés ; sur la collecte du 2026-12-05 : 0, 0 et 0.

### 2.19 Tests et contrôles
- **322 tests pytest** (2026-12-09) : collecte et cache avec réseau simulé (8), moteur et validation (18), régimes (7), contrôles (11), interface (7), ergonomie (15), introduction guidée (17), navigation (27), lectures de tableaux et cartes KPI (9), significativité (38), robustesse (29), diagnostic (29), analyse des résultats (11), partage et export (6), quiz (5), interface de la phase 4 (18), accessibilité (18), source de secours (13), propriétés de causalité avec `hypothesis` (6), cohérence de la livraison (10), soutenance (20).
- **16 contrôles à la demande** dans l'application (données, non-anticipation, alignement, coûts, capital, Réglage/Test) : 16 OK sur chacun des cinq actifs. Chaque contrôle a été éprouvé en lui injectant une erreur.
- **Piège.** Des tests qui passent prouvent que le code fait ce qu'on a *écrit*, pas que la stratégie est bonne.

### 2.20 Significativité : test face au hasard, bootstrap, walk-forward

- **Idée.** Un bon chiffre sur 36 transactions peut venir de la chance. La page *Significativité* mesure si le résultat du **Test** est distinguable du hasard, avec quatre outils (module `meanrev/statistiques.py`, graine fixe, donc reproductible).
- **Face au hasard (Monte Carlo).** On garde le même nombre de transactions, les mêmes durées d'exposition, le même sens et les mêmes coûts, mais on place les entrées à des dates tirées au hasard (5 000 tirages). La **valeur p** est la part des tirages au moins aussi bons que le réel (avec +1 : plancher 1/5 001 ≈ 0,0002). La tendance de l'actif profite autant aux tirages qu'au réel.
- **Bootstrap par blocs.** On reconstitue des historiques plausibles en retirant des blocs de 20 jours consécutifs ; l'intervalle à 90 % dit de combien le rendement ou le Sharpe dépend de la chance de l'échantillon.
- **Exposition égale.** Un achat-conservation réduit à la même part de temps investi (12 % pour SPY) sépare le choix des dates de la quantité de marché détenue.
- **Walk-forward.** On règle sur 5 ans, on évalue sur l'année suivante, on avance d'un an (16 fenêtres sur SPY). Il montre si un résultat hors échantillon est stable.
- **Piège.** Une petite valeur p ne dit ni « rentable » ni « le restera ». Avec cinq actifs testés, un seuil corrigé (Bonferroni) est 0,05 / 5 = 0,01 ; et le test ne distingue pas le retour à la moyenne de l'effet « acheter après une baisse dans un marché haussier ».

### 2.21 Robustesse et réalisme : sensibilité, coûts, exécution, sous-périodes, univers élargi

- **Idée.** Un résultat n'est crédible que s'il survit à de petits changements. La page *Robustesse* (module `meanrev/robustesse.py`) mesure la **fragilité** du résultat ; elle ne choisit aucun paramètre.
- **Carte de sensibilité.** Le Sharpe de 30 combinaisons fenêtre × seuil d'entrée, calculé sur le **Réglage seulement**. Un plateau (cases voisines de même couleur) rassure ; une case isolée est suspecte. Sur SPY, la meilleure case (fenêtre 40, seuil 2,0, Sharpe 0,26) se détache de ses voisines de 0,31 : un pic. Le réglage par défaut est 3ᵉ sur 28.
- **Coût d'équilibre.** Le coût par unité échangée pour lequel le rendement net s'annule ou rejoint l'achat-conservation. SPY : environ 91 bps pour un rendement nul (l'hypothèse est 7 bps) ; « jamais » face à l'achat-conservation (même sans coût, la stratégie reste dessous).
- **Exécution à l'ouverture.** Au lieu d'agir à la clôture qui a produit le signal, on agit à l'ouverture suivante : la position tenue subit l'écart de nuit. Test de SPY : 84,1 % à la clôture, 76,1 % à l'ouverture, 73,6 % à la clôture suivante. L'écart n'a pas le même signe pour tous les actifs (GLD gagne 14,5 points).
- **Sous-périodes.** Année civile par année civile. SPY : 20 années positives sur 22, mais seulement 7 années meilleures que l'achat-conservation. 2008 : +1,3 % contre −36,8 % (exposée 26 % du temps) : faible exposition, pas preuve de protection.
- **Univers élargi.** 20 ETF au lieu de 5. 7 ont une valeur p sous 5 % (le hasard en donnerait environ 1) ; après la correction de Bonferroni (0,05 / 20 = 0,0025), 2 restent : SPY et XLI.
- **Coût d'emprunt.** Paramètre `cout_emprunt_pct`, 0 par défaut ; la page montre des taux de **scénario** (0 à 5 % par an) sur le long/short, jamais des taux mesurés.
- **Piège.** Dix-huit actifs sur vingt sont positifs sur 2020-2026, mais ce sont des actifs corrélés dans un marché haussier : ce ne sont pas vingt preuves indépendantes.

### 2.22 Diagnostic : Hurst, stationnarité, demi-vie, taille de position, paires

- **Idée.** Avant de juger la stratégie, mesurer si les prix « reviennent » réellement. La page *Diagnostic* (module `meanrev/diagnostic.py`) le décrit avec trois outils bruités ; aucun ne choisit un paramètre.
- **Exposant de Hurst.** Mesure la mémoire d'une série : 0,5 = marche aléatoire ; en dessous, les mouvements se compensent ; au-dessus, ils se prolongent. Estimé sur 20 horizons de 2 à 100 jours, avec l'intervalle à 95 % obtenu en mélangeant les rendements (même distribution, mémoire détruite). Résultat : tous les actifs, Réglage et Test, sont dans l'intervalle (SPY 0,42 sur le Test, TLT 0,48).
- **Test ADF (Dickey-Fuller augmenté).** Hypothèse nulle : racine unitaire (pas de retour vers une moyenne). On rejette si la statistique est plus négative que le seuil (≈ −2,86 à 5 %). Résultat : 0 série sur 10 rejetée. Non rejeté ne prouve pas la marche aléatoire : le test manque de puissance. Les seuils sont ceux de MacKinnon (2010), recopiés dans le code ; vérifiés par simulation (≈ 5 % de rejets sous marche aléatoire).
- **Demi-vie (Ornstein-Uhlenbeck).** Jours nécessaires pour que l'écart à la moyenne diminue de moitié : ln 2 / (−ln φ). Médiane de 599 jours sur les séries où elle est définie : sans commune mesure avec une fenêtre de 20 jours.
- **Rendement après signal.** Rendement moyen *h* jours après un franchissement du seuil, moins celui d'un jour quelconque ; événements espacés d'au moins *h* jours, statistique *t*. SPY à 10 jours : +0,54 point (t = 1,1), indistinguable de zéro.
- **Taille de position.** Cible de volatilité : taille = min(levier, cible ÷ volatilité sur 20 jours), fixée à l'entrée. SPY, Test : taille fixe 84,1 %, Sharpe 0,86, perte maximale −10,5 % ; cible 15 % : 66,3 %, 0,88, −7,5 %. Les dates d'entrée sont identiques : la taille déplace le risque, elle ne crée pas d'avantage de signal.
- **Paires et cointégration.** Écart log A − β·log B ; Engle-Granger sur le Réglage, ADF sur le Test avec le même β. QQQ / SPY : EG −1,56 (seuil −3,34), cointégration non établie ; 0 paire sur 10 cointégrée ; stratégie sur l'écart : −11,8 % sans coût d'emprunt.
- **Piège.** Ne pas dire « le retour à la moyenne est démontré sur SPY » : les trois diagnostics ne le mesurent pas. Ce que la stratégie exploite (écarts de 20 jours) n'est pas ce que ces tests mesurent le mieux (stationnarité sur des années).

### 2.23 Explorer les résultats : zoom, scénarios A/B, partage, quiz (phase 4)

- **Idée.** Passer de « un résultat » à « pourquoi ce résultat » sans changer la méthode : mêmes données, même moteur, mêmes dates de séparation. Module `meanrev/analyse.py` (calculs), `meanrev/partage.py` et `meanrev/fiche.py` (export), `meanrev/quiz.py`.
- **Zoom sur une transaction.** Cliquer une ligne du tableau montre prix, bandes, z-score, zones exposées, entrée et sortie, avec 20 barres de marge. Sans clic : la transaction la plus récente, annoncée comme telle.
- **Pires pertes.** Cinq épisodes : plus haut, creux, reprise, profondeur, durée de la baisse et de la reprise. Une perte non regagnée n'a pas de date de reprise (jamais de date inventée).
- **Rendements mensuels et Sharpe glissant.** Rendement composé par mois civil (un mois d'extrémité est partiel) ; Sharpe sur 252 barres, même formule que les métriques, vide tant que la fenêtre n'est pas pleine.
- **Scénarios A/B.** A = barre latérale, B réglé sur la page ; les écarts sont B − A, en points de pourcentage pour les rendements et les pertes, sur le Réglage **et** le Test.
- **Partage.** Les hypothèses modifiées sont dans l'URL ; les CSV gardent les rendements en fractions (virgule décimale, « ; », BOM pour Excel) ; la fiche PDF tient sur une page et porte les limites.
- **Vitesse.** Les backtests sont mis en cache : un changement de page passe d'une médiane de 0,38 s à environ 0,24 s (mesure `AppTest`, deux passages, données réelles) ; le premier chargement ne change pas.
- **Quiz.** Lit ce fichier (§6 et §8) : modifier une question ici modifie le quiz. Les réponses citent les chiffres de la collecte du 2026-12-05 et ne suivent pas un changement d'hypothèses.
- **Piège.** Comparer A et B *sur le Test* puis garder le meilleur revient à régler les hypothèses sur le Test : il cesse d'être hors échantillon. Seul un avantage déjà présent sur le Réglage justifie un choix ; l'application le rappelle.

### 2.24 Ingénierie et livraison : CI, types, propriétés, Docker, secours (phase 5)

- **Idée.** Rendre le projet reproductible et vérifiable ailleurs que sur la machine de l'auteur, sans changer la méthode.
- **Tests par propriétés.** Au lieu d'un exemple, `hypothesis` génère des centaines de séries de prix et d'hypothèses ; la propriété testée : *changer le futur ne change jamais le passé*. Une fuite d'information (biais d'anticipation) la violerait. Sensibilité vérifiée : deux fuites injectées (z décalé vers le futur, décalage oublié) sont détectées.
- **CI.** `ruff` (style, erreurs), `mypy` (types des neuf modules de calcul), `pytest` avec couverture (seuil 88 %, 92 % mesurés sur `meanrev/`). Elle prouve que la suite passe *sur une machine propre*, pas que la stratégie est bonne.
- **Dépendances épinglées.** `requirements.lock` : versions exactes avec lesquelles la suite a été passée dans un environnement propre.
- **Source de secours.** Stooq si Yahoo échoue et qu'aucun cache Yahoo n'existe ; prix **non ajustés des dividendes**, donc d'une autre nature : statut `secours`, avertissement, jamais mélangés. Constat honnête : le 2026-12-09, Stooq sert une vérification de navigateur aux clients automatiques ; elle n'est pas contournée, donc ce secours est en pratique indisponible.
- **Docker.** `Dockerfile` écrit, **non construit** (Docker absent de la machine de développement) ; contenu vérifié indirectement.
- **Piège.** Ne pas dire « testé sous Docker » ni « le secours Stooq fonctionne » : ni l'un ni l'autre n'a été constaté. Dire ce qui a été vérifié : l'application tourne depuis les seuls fichiers copiés avec un environnement propre ; le repli est testé sur des réponses simulées.

---

## 3. Les formules (avec leur place dans le code)

| Notion | Formule | Code |
|---|---|---|
| Rendement | r_t = P_t / P_(t−1) − 1 | `engine.backtest` (`pct_change`) |
| Moyenne mobile | μ_t = (1/N) Σ_(k=0..N−1) P_(t−k) | `engine.indicateurs` |
| Écart-type | σ_t = √[ Σ (P_k − μ_t)² / (N − 1) ] | `engine.indicateurs` (`ddof=1`) |
| Z-score | z_t = (P_t − μ_t) / σ_t (NaN si σ = 0) | `engine.indicateurs` |
| Bandes de Bollinger | μ_t ± k σ_t | `engine.indicateurs` |
| Entrée (long) | z_t ≤ −2 et z_(t−1) > −2 | `engine.generer_etats` |
| Sortie (long) | z_t ≥ −0,5, ou \|z\| ≥ 4, ou perte ≥ 10 %, ou 20 jours | `engine.generer_etats` |
| Position | e_t = état_(t−d) × levier, d = 1 | `engine.appliquer_decalage` |
| Rotation | turnover_t = \|e_t − e_(t−1)\| | `engine.backtest` |
| Coût | coût_t = turnover_t × (frais + slippage) / 10 000 | `engine.backtest` |
| Rendement net | r_t^net = e_t × r_t^actif − coût_t (plancher −100 %) | `engine.backtest` |
| Capital | C_t = C_0 × Π (1 + r_s^net) | `engine.backtest` |
| Drawdown | DD_t = C_t / max_(s≤t) C_s − 1 | `engine.drawdown` |
| Rendement annualisé | (C_T / C_0)^(252/n) − 1 | `metrics.metriques` |
| Volatilité annualisée | écart-type(r^net) × √252 | `metrics.metriques` |
| Sharpe | [moy(r^net) − r_f,j] / écart-type(r^net) × √252, avec r_f,j = 1,02^(1/252) − 1 | `metrics.metriques` |
| Taux de gain | part des transactions avec résultat net > 0 | `metrics.metriques` |
| Exposition | part des jours avec e_t ≠ 0 | `metrics.metriques` |
| Séparation | k = ⌊0,70 × n⌋ ; Réglage = barres 0..k−1 ; Test = barres k..n−1 | `metrics.dates_separation` |
| Achat-conservation | un coût d'entrée de 7 pb sur le 1er jour, puis rendements du prix | `metrics.reference_achat_conserve` |

Lecture des symboles : *t* = jour, *N* = taille de la fenêtre (20), *P* = prix ajusté, *e* = exposition (0 ou 1), *d* = décalage (1), *C* = capital, *n* = nombre de jours de bourse, 252 = jours de bourse par an.

---

## 4. Exemple chiffré complet (chiffres réels)

### 4.1 Un trade de bout en bout : SPY, octobre-novembre 2020

Premier trade de SPY sur le Test (`bt.trades` du moteur, cache du 2026-12-05).

| Date | Événement | Chiffres |
|---|---|---|
| 28 oct. 2020 (clôture) | **Signal d'achat** | P = 301,28 $ ; μ₂₀ = 315,66 $ ; σ₂₀ = 5,68 $ ; z = (301,28 − 315,66) / 5,68 = **−2,53**. La veille, z = −0,84 > −2 : le seuil est franchi. |
| 29 oct. | **Position effective** | Achat au prix de clôture du 28 (hypothèse d'exécution). Rendement du jour de l'actif +1,02 % ; coût d'entrée 0,07 % ; net du jour +0,95 %. |
| 30 oct. → 3 nov. | Position tenue | z = −2,06 puis −1,41 puis −0,66 : toujours sous −0,5, aucun stop atteint. |
| 4 nov. (clôture) | **Signal de sortie** | P = 316,85 $ ; z = **+0,30** ≥ −0,5 : raison « retour à la moyenne ». |
| 5 nov. | **Sortie effective** | Coût de sortie 0,07 % débité. |
| Bilan | 5 jours exposés | Brut = 316,85 / 301,28 − 1 = **+5,17 %** ; net **+5,02 %** (≈ +502 $ sur 10 000 $). L'écart de 0,15 point = 14 pb de coûts plus un effet de composition. |

*Ce trade est un cas favorable : ne pas en tirer de règle générale.*

### 4.2 Les métriques de SPY sur le Test, reconstituées

- Période : 2020-05-06 → 2026-12-04, soit n = **1 655 jours** de bourse.
- Capital : 10 000 $ → **18 414,77 $** : rendement net **+84,1 %**.
- Rendement annualisé : 1,8415^(252/1655) − 1 = **9,74 %** par an.
- Rendement quotidien net moyen : 0,0385 % ; écart-type quotidien : 0,562 % ; volatilité annualisée : 0,562 % × √252 = **8,92 %**.
- Taux sans risque quotidien : 1,02^(1/252) − 1 = 0,00786 %.
- **Sharpe** = (0,03846 % − 0,00786 %) / 0,5620 % × √252 = 0,0544 × 15,87 = **0,86**.
- Perte maximale **−10,5 %** (sommet 2025-02-28, creux 2025-04-08) ; exposition **12,3 %** du temps ; coûts totaux **721 $** ; **36** transactions, **89 %** gagnantes.

---

## 5. Les chiffres à connaître

**Test (2020-05-06 → 2026-12-04), paramètres par défaut, long seulement**

| Actif | Transactions | Net | Brut | Sharpe | Perte max. | Taux de gain | Achat-conservation (rendement / perte max.) |
|---|---|---|---|---|---|---|---|
| SPY | 36 | 84,1 % | 93,7 % | 0,86 | −10,5 % | 89 % | +179,9 % / −24,5 % |
| QQQ | 31 | 73,2 % | 80,9 % | 0,57 | −11,2 % | 77 % | +209,9 % / −35,1 % |
| IWM | 32 | 40,2 % | 46,7 % | 0,36 | −13,2 % | 72 % | +137,1 % / −31,9 % |
| GLD | 33 | 18,1 % | 23,7 % | 0,11 | −10,0 % | 73 % | +118,1 % / −34,9 % |
| TLT | 40 | −7,3 % | −2,0 % | −0,38 | −24,7 % | 58 % | −39,6 % / −48,4 % |

**Réglage (2005-01-03 → 2020-05-05), net :** SPY 72,5 % (75 transactions) · QQQ 109,1 % · IWM 29,4 % · GLD 13,0 % · TLT 4,1 %.

**Sensibilité, SPY, Test (net, un seul paramètre modifié) :** base 84,1 % · frais et glissement ×4 : 58,3 % · décalage de 2 barres : 73,6 % · seuil d'entrée 2,5 : 37,7 % (15 transactions) · fenêtre 40 jours : 35,6 % (17 transactions) · long/short : 52,2 % (70 transactions).

**Robustesse (Test sauf mention contraire)**

| Actif | Carte (Réglage) : Sharpe min à max, rang du réglage courant | Coût qui annule le rendement | Net : clôture / ouverture suivante / 2 barres |
|---|---|---|---|
| SPY | −0,50 à 0,26, 3ᵉ sur 28 | 91 bps | 84,1 % / 76,1 % / 73,6 % |
| QQQ | −0,23 à 0,30, 1ᵉʳ sur 26 | 95 bps | 73,2 % / 50,3 % / 63,8 % |
| IWM | −0,80 à 0,12, 8ᵉ sur 25 | 60 bps | 40,2 % / 32,6 % / 33,2 % |
| GLD | −0,74 à 0,14, 9ᵉ sur 25 | 32 bps | 18,1 % / 32,6 % / 35,1 % |
| TLT | −1,02 à 0,20, 11ᵉ sur 23 | jamais | −7,3 % / −9,2 % / −2,4 % |

**Diagnostic (Test)**

| Actif | Hurst (intervalle marche aléatoire) | ADF (seuil ≈ −2,86) | Demi-vie | Excès à 10 jours après signal (t) |
|---|---|---|---|---|
| SPY | 0,42 (0,41 à 0,57) | −1,00 | 499 jours | +0,54 point (1,1) |
| QQQ | 0,45 (0,41 à 0,57) | −1,32 | 449 jours | −0,72 point (−1,0) |
| IWM | 0,45 (0,41 à 0,56) | −2,38 | 156 jours | +0,74 point (1,0) |
| GLD | 0,48 (0,40 à 0,57) | −0,42 | 1 925 jours | +0,07 point (0,2) |
| TLT | 0,48 (0,41 à 0,57) | −1,68 | 317 jours | +0,44 point (1,1) |

Aucune racine unitaire rejetée (0 sur 10 séries), aucun Hurst hors intervalle. Taille de position SPY (Test) : fixe 84,1 % / Sharpe 0,86 / perte max. −10,5 % ; cible 15 % : 66,3 % / 0,88 / −7,5 %. Paire QQQ / SPY : EG −1,56 (seuil −3,34), 0 paire sur 10 cointégrée, stratégie sur l'écart −11,8 % (Test).

Univers élargi (20 actifs, 5 000 tirages) : 7 valeurs p sous 5 % (1 attendue par hasard), 2 après Bonferroni (SPY, XLI), 18 actifs positifs, 1 seul bat l'achat-conservation. SPY long/short : 52,2 % sans coût d'emprunt, 40,7 % à 5 % par an (scénario).

**À retenir en cinq phrases**
1. Moins de rendement que l'achat-conservation, mais des pertes maximales plus faibles sur les cinq actifs (la stratégie est exposée 12 à 23 % du temps).
2. TLT : la stratégie perd (−7,3 %) pendant que son prix baisse de 39,6 % ; les diagnostics (Hurst, ADF, demi-vie) ne le distinguent pas de SPY : l'explication « tendance » n'est pas confirmée.
3. Le résultat dépend fortement des hypothèses : 40 jours ou un seuil de 2,5 divisent le rendement de SPY par plus de 2 ; la carte de sensibilité montre un pic plutôt qu'un plateau.
4. 31 à 40 transactions : trop peu pour conclure sans précaution ; le test face au hasard aide, mais sur 20 actifs seuls 2 passent la correction de Bonferroni.
5. Données et résultats sont datés : une collecte plus récente peut les modifier (§6, question 31).

---

## 6. Questions du jury et réponses modèles

*Chaque réponse est courte, vraie, et dit ce qu'on sait et ce qu'on ne sait pas. Entraînez-vous à les dire à voix haute, avec vos propres mots.*

### A. Concept et stratégie

**1. Qu'est-ce que le retour à la moyenne ?**
L'idée qu'un prix qui s'écarte fortement de son niveau récent tend à y revenir. C'est une hypothèse, pas une loi : elle peut échouer en tendance durable (TLT sur le Test perd, sans que les diagnostics de mémoire l'expliquent clairement).

**2. Pourquoi un z-score et pas simplement « prix sous la moyenne » ?**
Le z-score mesure l'écart en unités de variabilité récente : un écart de 5 $ n'a pas la même signification quand la volatilité est de 1 $ ou de 10 $. Cela rend le seuil −2 comparable dans le temps et entre actifs.

**3. Pourquoi une fenêtre de 20 jours et un seuil de −2 ?**
Ce sont des hypothèses saisies : 20 jours est environ un mois de bourse, et 2 écarts-types est une convention courante (bandes de Bollinger). Ils n'ont pas été optimisés. Ils comptent beaucoup : à 40 jours, le rendement net de SPY sur le Test passe de 84,1 % à 35,6 %.

**4. Pourquoi entrer par franchissement plutôt que « tant que z ≤ −2 » ?**
Pour ne pas rouvrir immédiatement une position juste après un stop alors que z reste extrême. On n'entre qu'au moment où le seuil est traversé.

**5. À quoi servent les stops ?**
À limiter la perte quand le retour attendu n'arrive pas : écart qui s'aggrave (|z| ≥ 4), perte de 10 % depuis l'entrée, ou durée maximale de 20 jours. Ils sont eux aussi des hypothèses, non optimisées.

**6. Pourquoi « long seulement » par défaut ?**
Vendre à découvert implique un coût d'emprunt que le résultat de base ne modélise pas (0 par défaut) ; la page Robustesse en montre l'effet pour des taux de scénario de 0 à 5 % par an. Le mode long/short donne 52,2 % net sur SPY (70 transactions) sans coût d'emprunt, contre 84,1 % en long seulement ; à 5 % par an il tombe à 40,7 %.

**7. Le retour à la moyenne est-il compatible avec des marchés efficients ?**
Pas facilement : si les prix intégraient toute l'information, un écart passé ne prédirait rien. Le projet ne teste pas l'efficience des marchés ; il teste une règle précise sur un historique précis. Le résultat (instructif, pas concluant) ne tranche pas la question.

### B. Méthode et validation

**8. Qu'est-ce qu'un biais d'anticipation (look-ahead bias) et comment l'évitez-vous ?**
Utiliser une information future pour décider. Le signal est calculé à la clôture de *t* et la position n'agit qu'à *t+1*, par un seul décalage dans le code. Trois vérifications : un test qui montre qu'un signal en *t* ne produit aucun rendement en *t* ; un contrôle qui retire les 20 % de données les plus récentes sans changer le z-score passé ; et l'initialisation du Test avec le passé sans compter ses rendements.

**9. Pourquoi séparer Réglage et Test, et pourquoi chronologiquement ?**
Pour mesurer hors échantillon. Mélanger les dates au hasard ferait fuiter des informations postérieures dans la période de réglage et rendrait l'évaluation trop optimiste.

**10. Pourquoi 70/30 ?**
Convention courante, choix méthodologique non optimisé, modifiable dans l'application. Le point important est que le Test soit postérieur au Réglage.

**11. Qu'est-ce que le surajustement (overfitting) ?**
Choisir des paramètres qui épousent le bruit du passé. Avec peu de transactions et plusieurs combinaisons testées, on peut trouver un « bon » réglage par hasard. D'où la séparation, la grille minuscule (18 combinaisons) et l'exigence d'au moins 10 transactions.

**12. Le Test a-t-il servi à choisir les paramètres ?**
Non : ils ont été fixés avant de regarder le Test et n'ont pas été modifiés depuis. Mais deux réserves honnêtes : l'interface affiche les résultats du Test pendant le réglage (c'est une discipline, pas une interdiction technique), et les scénarios de sensibilité ont été calculés sur le Test, à titre descriptif seulement.

**13. Comment prouvez-vous que votre code ne triche pas ?**
322 tests automatiques, dont un test de coût recalculé à la main, et 16 contrôles à la demande dans l'application. Chaque contrôle a été éprouvé en lui injectant volontairement une erreur (décalage oublié, frais qui améliorent le résultat, drawdown incohérent…). Mais des tests prouvent que le code fait ce qui est écrit, pas que la stratégie est bonne.

**14. Qu'est-ce que le glissement (slippage) ?**
L'écart entre le prix théorique et le prix réellement obtenu à l'exécution. Ici, une hypothèse fixe de 2 points de base par unité échangée, en plus de 5 pb de frais.

### C. Données

**15. D'où viennent vos données et sont-elles fiables ?**
De Yahoo Finance via `yfinance`, source gratuite et non officielle, sans garantie de continuité. Le prix est ajusté des dividendes et splits (`Adj Close`). Nettoyage vérifié : 0 doublon, 0 valeur invalide, 0 saut supérieur à 40 % sur la collecte du 2026-12-05.

**16. Pourquoi le prix ajusté ?**
Un dividende détache une partie du prix sans perte pour l'investisseur ; sans ajustement le rendement serait faussé. Contrepartie : Yahoo réajuste rétroactivement le passé.

**17. Que se passe-t-il si Yahoo est indisponible ?**
L'application conserve le cache, l'affiche avec un bandeau orange et le motif de l'erreur en langage clair, et propose « Réessayer ». Chaque tentative est consignée dans `data/trace.csv`.

**18. Pourquoi cinq ETF et pourquoi ceux-là ?**
Choix méthodologique : des ETF liquides, tous cotés en USD (aucune conversion de devise), couvrant plusieurs classes d'actifs (actions, petites capitalisations, or, obligations). Cela ne permet pas de généraliser à d'autres marchés.

### D. Résultats

**19. La stratégie est-elle performante ?**
Pas au sens du rendement : sur le Test, SPY fait 84,1 % net contre 179,9 % pour l'achat-conservation. Elle subit des pertes maximales plus faibles (−10,5 % contre −24,5 %) parce qu'elle n'est exposée que 12 % du temps. Le résultat est instructif, pas concluant.

**20. Pourquoi comparer à l'achat-conservation ?**
C'est la référence la plus simple : si une stratégie active ne fait pas mieux qu'acheter et attendre, il faut un autre argument (risque plus faible, par exemple). Comparer les rendements bruts serait trompeur car l'exposition est très différente ; seule la lecture rendement/risque a un sens, et elle reste limitée.

**21. Votre Sharpe de 0,86 est-il significatif ?**
Partiellement établi : 36 transactions ; l'intervalle bootstrap à 90 % du Sharpe de SPY va de 0,46 à 1,28 et le test face au hasard donne p ≈ 0,0002 (page Significativité), mais sur un seul actif et une seule période. *Ordre de grandeur pédagogique, non calculé dans le projet :* sous l'hypothèse (forte) de rendements indépendants, l'erreur-type d'un Sharpe annualisé est environ √[(1 + SR²/2) / T] avec T en années, soit √[(1 + 0,37) / 6,57] ≈ 0,46. Un intervalle à 95 % serait donc large (environ 0 à 1,8). Ne présentez ce calcul que comme illustration, pas comme résultat du projet.

**22. Pourquoi TLT perd-il de l'argent ?**
Son prix baisse de 39,6 % sur le Test ; la stratégie fait −7,3 % net, perte maximale −24,7 %. L'explication habituelle est que, en tendance durable, acheter chaque baisse accumule des pertes. À dire avec prudence : la page *Diagnostic* ne la confirme pas. Hurst (0,48 contre 0,42 pour SPY, tous deux dans l'intervalle d'une marche aléatoire), test ADF (non rejeté pour les deux) et demi-vie (317 et 499 jours) donnent le même verdict pour TLT et SPY, et le rendement moyen après un signal n'est pas plus faible pour TLT (+0,44 point à 10 jours) que pour SPY (+0,54). Le mécanisme exact n'est pas isolé (question 43).

**23. Un taux de gain de 89 % n'est-il pas excellent ?**
Pas en soi : il compte les transactions gagnantes, pas leur taille. Quelques pertes plus grandes que les gains peuvent annuler un taux de gain élevé. Il faut le lire avec le rendement net et la perte maximale, et sur 36 transactions il reste fragile.

**24. Pourquoi la stratégie souffre-t-elle moins des baisses ?**
Parce qu'elle est exposée 12 à 23 % du temps : être rarement en marché réduit mécaniquement les pertes, comme les gains. Ce n'est pas la preuve d'un talent de prévision.

**25. Quelle est la sensibilité aux hypothèses ?**
Forte. Sur SPY (Test) : fenêtre de 40 jours, 35,6 % ; seuil d'entrée 2,5, 37,7 % ; frais et glissement ×4, 58,3 % ; décalage de 2 barres, 73,6 %. Cela montre un risque de surajustement si l'on choisissait ces valeurs a posteriori.

### E. Limites et pistes

**26. Quelle est la principale limite du projet ?**
Le faible nombre de transactions (31 à 40 par actif sur le Test), associé à des tests de significativité dont seule la page Robustesse corrige les essais multiples entre actifs. Viennent ensuite l'exécution à la clôture du signal (mesurée à l'ouverture suivante : l'effet va de −23 à +15 points selon l'actif), les données Yahoo non officielles, l'absence de coût d'emprunt dans le résultat de base et d'impôts, et un univers d'ETF américains (cinq, puis vingt dans la page Robustesse).

**27. Que faudrait-il pour conclure ?**
Des données réellement nouvelles après le Test, d'abord. Nous avons déjà élargi à 20 actifs avec une correction de Bonferroni, mesuré l'exécution à l'ouverture et les coûts (questions 39 à 42) ; il resterait un historique plus long, d'autres marchés, des coûts mesurés (écart achat-vendre) et des essais de paramètres corrigés.

**28. L'exécution à la clôture du signal est-elle réaliste ?**
Elle est discutable : le prix de clôture n'est connu qu'à la clôture, on ne peut pas toujours agir à ce prix. Le décalage de 2 barres (exécution à la clôture suivante) coûte environ 10 points sur SPY (84,1 % → 73,6 %). L'exécution à l'ouverture suivante donne 76,1 % (question 40). C'est une limite assumée et documentée.

**29. Les régimes de marché apportent-ils une conclusion ?**
Descriptive seulement. Sur SPY (période complète), la contribution se concentre dans le régime « volatilité haute / tendance » (+127,8 % cumulés, 187 jours exposés). Les seuils sont arbitraires et la période inclut le Réglage.

**30. Pourquoi ne pas avoir optimisé les paramètres ?**
Pour limiter le surajustement : avec 36 à 40 transactions, une optimisation fine apprendrait surtout le bruit. Une grille réduite existe dans l'outil, mais elle n'est évaluée que sur le Réglage.

### F. Reproductibilité et outil

**31. Vos résultats seraient-ils les mêmes demain ?**
Pas exactement, et nous l'avons mesuré. Entre la collecte du 2026-12-01 (5 513 barres) et celle du 2026-12-05 (5 516 barres), trois barres ont été ajoutées et la coupure 70/30 s'est décalée de deux jours. Les chiffres de SPY, QQQ, IWM et TLT sont restés identiques ; ceux de GLD sur le Test ont changé (net 13,9 % → 18,1 %), ainsi que les références d'achat-conservation. Les résultats sont donc datés, et le journal de traçabilité enregistre chaque téléchargement.

**32. Pourquoi Streamlit ?**
Pour une interface interactive en Python avec peu de code : l'utilisateur modifie les hypothèses et voit les effets immédiatement. L'interface est testée par `AppTest` (pas par un navigateur de test automatisé).

**33. Quelle est la valeur ajoutée d'une interface par rapport à un carnet ?**
Rendre visibles et modifiables les hypothèses, les signaux, les coûts et les limites, avec des contrôles intégrés et un bandeau de qualité des données, pour quelqu'un qui n'exécute pas le code.

**34. Comment le projet a-t-il été réalisé ?**
Répondez honnêtement et précisément, y compris sur l'aide d'un assistant d'IA si elle a été utilisée, et soyez capable d'expliquer chaque partie : c'est exactement le but de cette fiche. Un jury accepte l'aide d'un outil ; il n'accepte pas qu'on ne sache pas expliquer ce qu'on présente.

**35. Qu'est-ce qui n'a pas été fait ?**
Significativité limitée au test face au hasard (correction de Bonferroni seulement entre actifs, sur la page Robustesse) ; pas de coût d'emprunt dans le résultat de base (scénarios seulement), de levier financé ni d'impôts ; pas de vérification de l'interface dans un navigateur de test automatisé ; pas de fichier Power BI ; textes intégraux des références non lus ; clauses d'utilisation de Yahoo non vérifiées.

### G. Significativité

**36. Comment savez-vous que le résultat de SPY n'est pas dû au hasard ?**
On ne le « sait » pas : on le teste. En plaçant au hasard les mêmes 36 transactions (mêmes durées, mêmes coûts), le rendement net médian est 8,3 % ; la stratégie fait 84,1 % et aucun des 5 000 tirages ne fait mieux (p ≈ 0,0002, le plancher). Le résultat est donc distinguable d'un timing aléatoire sur SPY. Limites à dire : un seul actif, une seule période, et le test ne distingue pas le retour à la moyenne de l'effet « acheter une baisse dans un marché haussier ».

**37. Et sur les autres actifs ?**
QQQ : p ≈ 0,015 ; IWM : p ≈ 0,09 ; GLD : p ≈ 0,28 ; TLT : p ≈ 0,25. Cinq actifs ont été testés : avec une correction de Bonferroni (seuil 0,05 / 5 = 0,01), seul SPY passe. Pour GLD et TLT, le hasard explique aussi bien le résultat.

**38. Le walk-forward confirme-t-il que la stratégie est bonne ?**
Il montre que la stratégie reste positive (13 fenêtres sur 16 pour SPY) mais loin derrière l'achat-conservation (+92 % réoptimisée et +149 % à réglages fixes, contre +709 % sur 2010-2026), et qu'elle ne bat l'achat-conservation que dans 3 fenêtres sur 16. Réoptimiser à chaque fenêtre fait moins bien que garder les réglages fixes : choisir sur le passé récent n'apporte rien ici. Ne pas conclure « la stratégie est rentable ».

### H. Robustesse et réalisme

**39. Votre résultat tient-il si on change un peu les réglages ?**
Pas vraiment. Sur le Réglage de SPY, le Sharpe de 28 combinaisons fenêtre × seuil va de −0,50 à 0,26 ; 46 % sont positives et la meilleure case (fenêtre 40, seuil 2,0) se détache de ses voisines de 0,31 : c'est un pic plutôt qu'un plateau. Notre réglage par défaut, choisi avant, se classe 3ᵉ. À dire : la carte mesure la fragilité, elle ne sert pas à choisir un réglage (cela contaminerait le Test).

**40. L'exécution à la clôture du signal n'est-elle pas irréaliste ?**
C'est une hypothèse optimiste, et nous l'avons mesurée : exécuter à l'ouverture suivante donne 76,1 % au lieu de 84,1 % sur SPY, 50,3 % au lieu de 73,2 % sur QQQ, mais 32,6 % au lieu de 18,1 % sur GLD. L'effet n'a donc pas le même signe partout, et il est mesuré sur un seul historique par actif. Les stops restent évalués sur les clôtures.

**41. À partir de quels frais la stratégie cesse-t-elle de gagner de l'argent ?**
Sur le Test de SPY, le rendement net s'annule vers 91 points de base par unité échangée, soit 13 fois l'hypothèse (7 bps) ; 95 bps pour QQQ, 32 bps pour GLD. Mais face à l'achat-conservation, aucun coût n'explique l'écart : même gratuite, la stratégie reste dessous sur les quatre actifs qui ont fortement monté. Le modèle de coût est linéaire et constant : pas d'écart achat-vendre variable ni d'impact de marché.

**42. Avez-vous essayé d'autres actifs ? Qu'est-ce que cela change ?**
Oui, 20 ETF (secteurs américains, pays, obligations d'entreprises, argent). 7 ont une valeur p sous 5 %, alors que le hasard seul en donnerait environ 1 ; après correction de Bonferroni (seuil 0,0025), 2 restent : SPY et XLI. 18 actifs sur 20 sont positifs sur 2020-2026, mais un seul bat l'achat-conservation. À dire : ces actifs sont corrélés, ce ne sont pas 20 expériences indépendantes, et un marché haussier peut expliquer le signe positif (nous ne l'avons pas isolé).

### I. Diagnostic et profondeur du modèle

**43. Comment savez-vous qu'un actif revient vraiment vers sa moyenne ?**
Nous avons essayé de le mesurer, sans succès net. Trois outils (page *Diagnostic*) : l'exposant de Hurst sort de l'intervalle d'une marche aléatoire pour 0 série sur 10 ; le test ADF ne rejette la racine unitaire pour aucune des 10 séries ; la demi-vie médiane est de 599 jours, très loin d'une fenêtre de 20 jours. Le rendement moyen après un signal est de bon signe pour SPY (+0,54 point à 10 jours) mais indistinguable de zéro (t = 1,1). À dire : ces tests ne mesurent pas ce que la stratégie exploite (des écarts de 20 jours) aussi bien que la stationnarité sur des années, et un test non rejeté ne prouve pas la marche aléatoire ; mais nous ne pouvons pas affirmer que le retour à la moyenne est établi.

**44. Pourquoi cet actif plutôt qu'un autre : qu'est-ce qui distingue SPY de TLT ?**
Ce que mesurent les diagnostics : rien de net. Hurst, ADF et demi-vie donnent le même verdict pour les deux, et le rendement après signal n'est pas plus faible pour TLT. Ce qui les sépare sur le Test, c'est la tendance du prix (+180,1 % contre −39,6 %). À éviter : dire que TLT « n'a pas de retour à la moyenne » (la mesure ne le montre pas) ou que SPY en a un (idem).

**45. À quoi sert la cible de volatilité, et qu'a-t-elle changé ?**
À répartir le risque dans le temps : la taille de la position est réduite quand le marché est agité (cible ÷ volatilité sur 20 jours à l'entrée, plafonnée à 1, figée jusqu'à la sortie). Sur SPY, Test : taille fixe 84,1 %, Sharpe 0,86, perte maximale −10,5 % ; cible 15 % : 66,3 %, 0,88, −7,5 %. Le rendement baisse avec la taille, le Sharpe bouge peu, et le sens de l'écart de Sharpe n'est le même sur le Réglage et le Test que pour 2 cibles sur 4. Les dates d'entrée sont identiques : la taille ne crée pas d'avantage de signal.

**46. Avez-vous essayé le trading de paires (deux actifs) ?**
Oui, comme extension : écart log A − β·log B, β estimé sur le Réglage. Pour QQQ / SPY : statistique d'Engle-Granger −1,56 pour un seuil de −3,34, donc cointégration non établie ; β passe de 1,39 (Réglage) à 1,16 (Test). Sur les 10 paires de l'univers, 0 est cointégrée sur le Réglage (≈ 0,5 attendue par hasard). La stratégie sur l'écart fait −11,8 % sur le Test avant coût d'emprunt (63 transactions, p ≈ 0,17 face au hasard). À dire : deux ETF très corrélés (0,92) ne sont pas pour autant cointégrés ; l'extension ne remplace pas la stratégie sur un actif.

---

## 7. Ce qu'il ne faut pas dire (et quoi dire à la place)

| À éviter | À dire plutôt | Pourquoi |
|---|---|---|
| « La stratégie est rentable » | « Elle rapporte 84,1 % net sur le Test de SPY, moins que l'achat-conservation, sur 36 transactions » | Rentable suppose une conclusion que les données ne permettent pas |
| « Elle bat le marché » | « Elle fait moins bien en rendement, avec des pertes maximales plus faibles » | Faux sur le rendement pour 4 actifs sur 5 |
| « Le Test est totalement propre » | « Les paramètres ont été fixés avant ; l'interface affiche pourtant le Test » | Discipline, pas barrière technique |
| « Il n'y a aucune fuite d'information » | « Le décalage est appliqué une fois, vérifié par tests et contrôles ; l'exécution à la clôture reste une hypothèse, mesurée à l'ouverture suivante (page Robustesse) » | On prouve des vérifications, pas l'absence de toute erreur |
| « Les données sont exactes » | « Données Yahoo non officielles, ajustées rétroactivement, nettoyées et tracées » | Source gratuite sans garantie |
| « Ça marchera dans le futur » | « Le passé ne garantit pas le futur ; projet éducatif, pas un conseil en investissement » | Mention obligatoire |
| « J'ai lu Bollinger / Poterba & Summers / Sharpe… » | « Références citées dans `Sources.md` ; textes intégraux non lus » | Les références ont été recoupées, pas lues en entier |

---

## 8. Auto-test

**Questions éclair** (réponses en dessous)

1. Que vaut z si P = 95, μ = 100, σ = 2,5 ? Le signal d'entrée est-il déclenché ?
2. Capital 10 000 $, position prise ; premier jour : l'actif gagne +1 %, coût d'entrée 7 pb ; deuxième jour : l'actif perd 2 %. Quel est le capital à la fin du deuxième jour ?
3. Un capital passe de 12 000 $ à 10 800 $. Quel est le drawdown ?
4. Rendement quotidien net moyen 0,04 %, écart-type quotidien 0,5 %, taux sans risque quotidien 0,008 % : quel est le Sharpe annualisé ?
5. Pourquoi le signal du 28 octobre ne gagne-t-il pas le rendement du 28 octobre ?
6. Pourquoi le net est-il toujours inférieur ou égal au brut ?
7. Citez deux raisons pour lesquelles 89 % de taux de gain ne prouvent pas que la stratégie est bonne.
8. Que se passe-t-il si σ = 0 sur la fenêtre ?
9. Pourquoi la coupure Réglage/Test est-elle chronologique ?
10. Que signifie « exposée 12 % du temps » et pourquoi cela complique-t-il la comparaison avec l'achat-conservation ?

**Réponses**

1. z = (95 − 100) / 2,5 = **−2** : le seuil est atteint ; l'entrée n'a lieu que si z était > −2 la veille (franchissement).
2. Jour 1 : +1 % − 0,07 % = +0,93 % → 10 093 $. Jour 2 : 10 093 × (1 − 0,02) = **9 891,14 $**.
3. 10 800 / 12 000 − 1 = **−10 %**.
4. (0,04 % − 0,008 %) / 0,5 % × √252 = 0,064 × 15,87 ≈ **1,02**.
5. Parce que la position du jour *t* est l'état calculé en *t−1* : le signal de la clôture du 28 n'agit qu'à partir du 29.
6. Les coûts (frais + glissement) sont ≥ 0 et sont soustraits du rendement brut.
7. Il compte des transactions, pas leur taille (quelques grosses pertes peuvent l'annuler) ; et 36 transactions sont trop peu pour conclure.
8. Le z-score est indéfini (NaN) : pas de division par zéro, pas de signal.
9. Pour que le Test soit postérieur au Réglage et mesure vraiment ce qu'on ne connaissait pas ; mélanger les dates ferait fuiter l'avenir.
10. Elle n'a une position que 12 % des jours ; un achat-conservation est exposé 100 % du temps : on ne peut comparer ni les rendements bruts ni les pertes sans tenir compte de cette différence.

---

## 9. Plan de révision et démonstration

**Dans l'application** (`python -m streamlit run app.py`, actif SPY) : ouvrir *Signal › Z-score* et repérer le trade d'octobre 2020 ; changer la fenêtre de 20 à 40 jours et voir le nombre de transactions passer de 36 à 17 (Test) ; porter les frais à 20 pb ; sélectionner TLT pour voir l'échec ; ouvrir *Contrôle et aide › Contrôles* et exécuter les 16 contrôles. Le scénario d'oral minuté (5 minutes, 8 étapes, avec repli si l'application tombe) est dans `DEMO.md` ; la fiche d'une page est `Projet9_Fiche_1page.pdf` ; `python soutenance/repetition.py` vous pose les questions du §6 au hasard et minute vos réponses.

**Pour le diaporama** : les diapositives 16 à 23 (annexes) reprennent les idées clés, les formules, le trade pas à pas, huit questions probables, le test face au hasard et la robustesse. Les notes de l'orateur contiennent un texte à dire pour chaque diapositive.

**Dernier conseil** : vous n'avez pas à savoir tout réciter. Il suffit de savoir expliquer simplement les cinq choses qui comptent : *l'idée, le z-score, le décalage, la séparation Réglage/Test, et pourquoi le résultat n'est pas concluant*. Le reste se retrouve dans ce document.
