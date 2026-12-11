# 1. Avant de commencer

## 1.1 À quoi sert ce site, et ce qu'il n'est pas

Ce site est un **laboratoire pour comprendre une idée de trading**, le *retour à la moyenne* : quand un prix s'éloigne fortement de sa moyenne récente, revient-il vers elle assez régulièrement et assez nettement pour qu'une règle simple en tire un gain, **après frais**, sur des données que la règle n'a jamais vues ?

Il fonctionne sur cinq ETF cotés en dollars (SPY, QQQ, IWM, GLD, TLT) avec des prix quotidiens de Yahoo Finance, du 1<sup>er</sup> janvier 2005 à aujourd'hui. Vous y changez des hypothèses, vous voyez immédiatement l'effet sur le capital, les pertes et le nombre de transactions, et vous disposez d'outils pour juger si le résultat est crédible.

<div class="encadre avert" markdown="1">

**Ce que le site n'est pas.** Ce n'est pas un conseil en investissement, ni un outil de trading réel : aucun ordre n'est passé, les prix d'exécution sont des prix de référence, et une performance passée ne garantit pas les performances futures. La bonne question n'est pas « combien cela rapporte-t-il ? » mais « **qu'est-ce que ce résultat prouve, et qu'est-ce qu'il ne prouve pas ?** ». Tout ce guide vous apprend à y répondre.

</div>

## 1.2 Démarrer le site

Dans un terminal, depuis le dossier du projet :

```
python -m streamlit run app.py
```

Le navigateur s'ouvre sur **http://localhost:8501** (si ce n'est pas le cas, ouvrez cette adresse). La première fois, une **introduction guidée** en quatre étapes (environ 3 minutes : choisir un actif, charger les données, lire le premier résultat, essayer un réglage) se déroule en haut de page ; vous pouvez la passer (« Passer l'introduction ») et la revoir plus tard depuis *Contrôle et aide › Aide et sources*.

Les données sont lues dans le **cache local** (dossier `data/`). Sans réseau, le site fonctionne donc, et il le dit : un bandeau orange « Données issues du CACHE » signale que rien n'a été rafraîchi. Cliquer sur **Mettre à jour les données** (barre latérale) télécharge les barres les plus récentes.

## 1.3 Comment lire ce guide

- Le chapitre 2 donne la **carte d'ensemble** et un parcours de 20 minutes.
- Le chapitre 3 explique **l'écran** : barre latérale, bandeaux, cartes de chiffres, navigation.
- Le chapitre 4 passe en revue **chacune des 17 pages** : à quoi elle sert, ce que vous voyez, ce que vous pouvez faire, comment l'interpréter, quels pièges éviter.
- Le chapitre 5 est une **méthode de jugement** : comment décider si un résultat est crédible.
- Le chapitre 6 propose **sept expériences guidées** avec les résultats attendus.
- Le chapitre 7 est le **récapitulatif des concepts** (carte mentale, formules, termes).
- Le chapitre 8 répond aux **problèmes courants**. Les annexes regroupent les tableaux de référence.

<div class="encadre note" markdown="1">

**Sur les chiffres de ce guide.** Les exemples chiffrés viennent de la collecte Yahoo Finance du **2026-12-05** (5 516 barres par actif, dernière barre le 2026-12-04), avec les hypothèses par défaut et la stratégie « long seulement ». Ils sont recalculables avec `python dossier/resultats_reels.py`. Les **captures d'écran** ont été prises le 2026-12-09 avec le cache du moment : si vous avez mis les données à jour depuis, vos chiffres peuvent différer légèrement des nôtres (trois barres de plus peuvent déplacer la coupure Réglage/Test de deux jours). Dans nos captures, par exemple, SPY va jusqu'au 2026-12-09 et son achat-conservation sur le Test affiche 170,8 % au lieu des 179,9 % de la collecte du 2026-12-05, alors que les chiffres de la stratégie (36 transactions, 84,1 % net) sont identiques. C'est normal : ce qui compte, c'est la logique du résultat, pas la troisième décimale.

</div>

# 2. La carte d'ensemble

<figure>
<img src="build/carte_usage.png" alt="Carte mentale de l'usage du site en cinq étapes">
<figcaption><b>Figure 2.1.</b> Les cinq temps d'une analyse : préparer, lire le signal, mesurer le résultat, juger la crédibilité, vérifier et partager.</figcaption>
</figure>

## 2.1 L'idée en une phrase par étape

1. **Préparer** : choisir un actif, vérifier que les données sont à jour, fixer des hypothèses (fenêtre, seuils, coûts).
2. **Lire le signal** : voir quand la règle entre et sort, et comprendre pourquoi (pages *Prix*, *Z-score*, *Positions*).
3. **Mesurer le résultat** : capital net, pertes, transactions, et surtout la comparaison **Réglage contre Test**.
4. **Juger la crédibilité** : le résultat résiste-t-il au hasard, aux frais, aux changements de réglage, à une autre période ou un autre actif ?
5. **Vérifier et partager** : les contrôles internes, le quiz, un lien qui restaure votre scénario, des exports CSV et une fiche PDF.

## 2.2 Un parcours de 20 minutes pour tout voir

| # | Où aller | Ce que vous faites | Ce que vous devez retenir |
|---|---|---|---|
| 1 | Barre latérale | Actif **SPY**, laissez les hypothèses par défaut | Chaque paramètre est une hypothèse saisie, pas une donnée de marché |
| 2 | Signal › Prix | Repérez les triangles verts (entrées) et les croix rouges (sorties) | Une entrée a lieu quand le prix sort de sa bande basse |
| 3 | Signal › Z-score | Repérez les seuils −2 (entrée), −0,5 (sortie), −4 (stop) | Le z-score mesure l'écart en écarts-types |
| 4 | Résultat › Capital | Comparez la courbe au pointillé « achat-conservation » | Seule la partie **Test** est hors échantillon |
| 5 | Résultat › Transactions | Cliquez une ligne du tableau | Chaque transaction est un petit scénario, avec son zoom |
| 6 | Analyse › Réglage vs Test | Lisez l'écart Réglage / Test | Un grand écart signale un surajustement ou un changement de régime |
| 7 | Barre latérale | Passez la fenêtre de 20 à 40 jours | Une seule hypothèse peut diviser le résultat par plus de 2 |
| 8 | Analyse › Robustesse | Ouvrez la carte de sensibilité | Cherchez un **plateau**, méfiez-vous d'un **pic isolé** |
| 9 | Analyse › Significativité | Onglet « Face au hasard » | Une valeur p basse dit « pas seulement de la chance de date » |
| 10 | Contrôle et aide › Contrôles | Exécutez les 16 contrôles | Le site vérifie sa propre cohérence, à la demande |

# 3. Prendre en main l'écran

<figure>
<img src="captures/accueil.png" alt="Capture de la page d'accueil de l'application">
<figcaption><b>Figure 3.1.</b> L'écran à l'ouverture : barre latérale à gauche (actif, mise à jour, hypothèses), en-tête avec les hypothèses résumées, bandeau d'état des données, séparation Réglage/Test, cartes de synthèse sur le Test, puis navigation.</figcaption>
</figure>

## 3.1 L'écran, de haut en bas

1. **Le titre et les « pastilles » d'hypothèses** (Série Adj Close, fenêtre, entrée, sortie, exécution, coûts, séparation Réglage/Test) : un résumé permanent de ce que vous êtes en train de calculer. Elles se mettent à jour quand vous changez une hypothèse.
2. **« Méthode en bref »** (dépliable) : la règle expliquée avec vos valeurs.
3. **Le bandeau d'état des données** (voir 3.3) : le plus important pour savoir si vous pouvez vous fier à ce que vous voyez.
4. **« Données : provenance, horodatages et nettoyage »** (dépliable) : série de prix, devise, nombre de barres, dernière barre, moment du téléchargement.
5. **La séparation chronologique** : dates du **Réglage** (les premiers 70 %) et du **Test** (les derniers 30 %, hors échantillon).
6. **Les quatre cartes de synthèse sur le Test** (voir 3.4).
7. **La navigation** à deux niveaux (voir 3.5), la description de la page, puis la page elle-même.
8. **Les boutons « ← page précédente / page suivante → »** en bas, qui suivent l'ordre de lecture logique.

## 3.2 La barre latérale : vos hypothèses

<figure>
<img src="captures/barre_laterale.png" alt="Capture de la barre latérale avec toutes les hypothèses" class="etroit">
<figcaption><b>Figure 3.2.</b> La barre latérale entière, rubriques dépliées.</figcaption>
</figure>

Tout ce qui n'est pas une donnée de marché est ici, et chaque changement **recalcule tout le site**. En haut :

| Réglage | Ce qu'il fait | Défaut |
|---|---|---|
| **Actif** | SPY (S&P 500), QQQ (Nasdaq-100), IWM (petites capitalisations), GLD (or), TLT (obligations longues du Trésor) | SPY |
| **Début du téléchargement** | Première date demandée à Yahoo | 2005-01-01 |
| **Mettre à jour les données** | Télécharge, nettoie, met en cache et inscrit une ligne au journal | |
| **Période analysée** | Curseur qui restreint les dates étudiées | toute la série |
| **Rétablir les valeurs par défaut** | Remet toutes les hypothèses d'origine | |

Puis trois rubriques dépliables :

**Signal : entrée, sortie et stop**

| Hypothèse | Plage | Défaut | Effet |
|---|---|---|---|
| **Stratégie** | Long seulement / Long/short | Long seulement | Le long/short peut aussi vendre à découvert quand le prix est anormalement **haut** ; il suppose alors un coût d'emprunt (non modélisé par défaut) |
| **Fenêtre glissante** | 5 à 120 jours | 20 | Nombre de jours de la moyenne et de l'écart-type : courte = réactive mais bruitée, longue = lente |
| **Seuil d'entrée \|z\|** | 0,5 à 4 | 2,0 | Plus il est élevé, plus on attend un écart extrême, donc moins de transactions |
| **Seuil de sortie \|z\|** | 0 à 2 | 0,5 | On sort quand le prix est revenu près de sa moyenne |
| **Stop sur \|z\|** | 0 à 6 (0 = off) | 4,0 | On sort si l'écart **s'aggrave** jusque-là |
| **Stop de perte** | 0 à 30 % (0 = off) | 10 % | On sort si la transaction perd autant depuis l'entrée |
| **Durée maximale** | 0 à 120 jours (0 = off) | 20 | On sort après autant de jours de détention |

**Coûts, capital et exécution**

| Hypothèse | Plage | Défaut | Effet |
|---|---|---|---|
| **Frais** | 0 à 100 bps | 5 | Coût par unité d'exposition échangée (1 bps = 0,01 %) |
| **Slippage** | 0 à 100 bps | 2 | Écart entre le prix visé et le prix obtenu |
| **Capital initial** | 100 à 10 M USD | 10 000 | N'affecte pas les rendements en % |
| **Levier / exposition max.** | 1 à 3 | 1 | Le coût de financement du levier n'est **pas** modélisé |
| **Décalage d'exécution** | 1 ou 2 barres | 1 | Délai entre le signal et la position ; 2 = test de sensibilité |

**Validation et mesure**

| Hypothèse | Plage | Défaut | Effet |
|---|---|---|---|
| **Part Réglage** | 50 à 90 % | 70 % | Part chronologique réservée au réglage ; le reste est le Test |
| **Taux sans risque annuel** | 0 à 20 % | 2 % | Utilisé **seulement** dans le calcul du Sharpe |

En bas, la rubrique **Partager et exporter** (voir 3.6). Les infobulles « ? » à côté de chaque réglage rappellent son rôle.

<div class="encadre note" markdown="1">

**Si une combinaison est impossible** (par exemple un seuil de sortie qui n'est pas inférieur au seuil d'entrée, ou un stop sur |z| qui ne dépasse pas le seuil d'entrée), le site affiche « Hypothèses incohérentes » avec la raison et s'arrête : corrigez la valeur ou rétablissez les valeurs par défaut.

</div>

## 3.3 Le bandeau d'état des données

| Bandeau | Signification | Que faire |
|---|---|---|
| **Vert** « Données à jour : téléchargées avec succès à … (UTC) » | Le dernier téléchargement a réussi | Rien |
| **Orange** « Données issues du CACHE (non rafraîchies) : aucune mise à jour n'a été demandée » | Vous lisez les données enregistrées, sans tentative de mise à jour | Cliquer sur *Mettre à jour les données* si vous voulez les plus récentes |
| **Orange** « … CACHE … » suivi d'une explication | Un téléchargement a **échoué** ; le site garde les données précédentes et le dit | Lire l'explication, utiliser *Réessayer le téléchargement* |
| **Orange** « Données de SECOURS (Stooq) » | Yahoo était indisponible et aucune donnée Yahoo n'existait ; prix **non ajustés des dividendes** | Ne pas comparer ces résultats à ceux d'une série Yahoo |
| **Bleu** « Aucune donnée locale pour cet actif » | Rien en cache | Cliquer sur *Mettre à jour les données* |

L'échec d'un téléchargement ne détruit jamais le cache. Chaque tentative est inscrite dans le journal de la page *Traçabilité*.

## 3.4 Les cartes de synthèse sur le Test

Quatre cartes résument le **Test**, la seule période hors échantillon :

| Carte | Se lit… | La petite flèche |
|---|---|---|
| **Rendement net** | Gain total après frais et slippage | Écart en points face à l'achat-conservation (« vs réf. ») |
| **Perte maximale** | Pire baisse depuis un plus haut | Un écart **positif** veut dire une perte **moins profonde** que la référence |
| **Sharpe** | Rendement par unité de risque, annualisé | Écart face à la référence ; « Réglage : x » en dessous |
| **Transactions** | Nombre de transactions | Avertissement « Trop peu pour conclure » sous 30 |

Une flèche verte n'est pas un jugement : elle dit seulement « mieux que l'achat-conservation sur cette mesure ». Une stratégie peut avoir une perte maximale plus faible **et** un rendement plus faible, ce qui est justement le cas par défaut.

## 3.5 Naviguer : deux niveaux et des liens directs

La navigation est à **deux niveaux** : une ligne de cinq **sections**, puis les **pages** de la section choisie. Une ligne de texte sous la barre rappelle le chemin (par exemple « Analyse › Régimes ») et le rôle de la page. Seule la page ouverte est calculée : changer de page est rapide.

| Section | Pages |
|---|---|
| **Signal** | Prix, Z-score, Positions |
| **Résultat** | Capital, Drawdown, Transactions |
| **Analyse** | Régimes, Réglage vs Test, Scénarios, Significativité, Robustesse, Diagnostic, Comparaison actifs |
| **Données** | Traçabilité, Hypothèses |
| **Contrôle et aide** | Contrôles, Aide et sources |

Chaque page a une **adresse directe** que vous pouvez enregistrer ou partager, par exemple :

- `http://localhost:8501/?nav_groupe=Analyse&nav_page=Régimes`
- `http://localhost:8501/?nav_groupe=Résultat&nav_page=Capital&hyp_fenetre=40`
- `http://localhost:8501/?nav_groupe=Analyse&nav_page=Réglage%20vs%20Test&ticker=TLT`

Les hypothèses et l'actif sont aussi dans l'adresse (voir l'annexe C) : coller le lien dans un navigateur **restaure le scénario**, à condition que les données de l'actif soient en cache.

## 3.6 Partager et exporter

La rubrique **Partager et exporter**, en bas de la barre latérale, propose :

- le **lien du scénario** (actif, hypothèses modifiées, page ouverte) ;
- **Transactions (CSV)**, **Métriques (CSV)** et **Hypothèses (CSV)** : séparateur « ; », virgule décimale, rendements en fractions (0,05 = 5 %), ouvrables directement dans Excel en français ;
- **Fiche d'une page (PDF)** : question, méthode, résultat et limites de **votre** scénario, générée au clic.

## 3.7 Lire un graphique et un tableau

- **Graphiques** : survolez un point pour voir sa valeur ; la zone grisée marque la période **Test** (hors échantillon). Le texte alternatif de chaque graphique est lisible par un lecteur d'écran.
- **Encadré « Lecture »** sous chaque page : la phrase de lecture, calculée à partir de **vos** hypothèses.
- **Encadré « Ce que montrent les chiffres »** : des puces calculées à partir des chiffres affichés, avec les mises en garde adaptées (peu de transactions, pic isolé, résultat négatif…). Elles changent quand vous changez une hypothèse.
- **Tableaux** : triables en cliquant sur un en-tête ; les valeurs positives sont en vert, les négatives en rouge ; « n/d » veut dire « non calculable » (jamais « zéro »).

# 4. Page par page

Chaque fiche suit le même plan : **À quoi sert-elle ?** · **Ce que vous voyez** · **Ce que vous pouvez faire** · **Comment l'interpréter** · **Pièges**.

## 4.1 Signal › Prix

<figure>
<img src="captures/p_prix.png" alt="Capture de la page Prix">
<figcaption><b>Figure 4.1.</b> Page Prix : prix ajusté, moyenne mobile, bandes, entrées et sorties.</figcaption>
</figure>

**À quoi sert-elle ?** À voir le prix, son niveau « normal » récent, et les moments où la règle intervient.

**Ce que vous voyez.** Le prix ajusté (dividendes et splits inclus), la **moyenne mobile** (moyenne des *N* derniers prix, jour inclus), les **bandes de Bollinger** à ± le seuil d'entrée en écarts-types, des marqueurs **▲ d'entrée** et **✕ de sortie**, et la zone grise du Test.

**Ce que vous pouvez faire.** Changer la fenêtre ou le seuil d'entrée dans la barre latérale : la moyenne se lisse ou s'agite, les bandes s'écartent ou se resserrent, et les marqueurs se déplacent.

**Comment l'interpréter.** Un prix **sous la bande basse** est un écart « extrême » par rapport à la période récente. C'est un *candidat* à une entrée, pas une opportunité garantie : il faut encore que le prix revienne. Observez ce qui se passe après chaque ▲ : le prix remonte-t-il vers la moyenne (bon cas) ou continue-t-il de baisser (tendance) ?

**Pièges.** Une bande n'est pas une prédiction. Pendant l'« échauffement » (les *N* premiers jours), moyenne et bandes n'existent pas. Les triangles d'entrée sont placés à la barre où la position est **effectivement prise** (le lendemain du signal).

## 4.2 Signal › Z-score

<figure>
<img src="captures/p_zscore.png" alt="Capture de la page Z-score">
<figcaption><b>Figure 4.2.</b> Page Z-score : l'écart à la moyenne en écarts-types, avec les seuils.</figcaption>
</figure>

**À quoi sert-elle ?** À lire le signal sous sa forme brute : le *z-score* **z = (prix − moyenne mobile) / écart-type mobile**, sans unité.

**Ce que vous voyez.** La courbe de z et trois lignes horizontales : seuil d'**entrée** (par défaut −2), seuil de **sortie** (−0,5) et **stop** (−4).

**Ce que vous pouvez faire.** Déplacer les seuils et voir lesquels des franchissements deviennent des entrées.

**Comment l'interpréter.** On **entre** quand z *franchit* le seuil d'entrée vers l'extérieur (de −1,9 à −2,1, par exemple) et non « tant que z reste en dessous » : cela évite de rouvrir une position juste après un stop alors que l'écart reste extrême. On **sort** quand |z| redevient ≤ 0,5, ou sur un stop. z vaut zéro quand le prix est exactement sur sa moyenne ; −2 signifie « deux écarts-types **sous** la moyenne ».

**Pièges.** z est vide pendant l'échauffement et quand l'écart-type est nul. Un z très négatif peut aussi signaler le **début d'une vraie tendance baissière** : c'est la raison d'être des stops.

## 4.3 Signal › Positions

<figure>
<img src="captures/p_positions.png" alt="Capture de la page Positions">
<figcaption><b>Figure 4.3.</b> Page Positions : l'exposition réellement tenue, décalée d'une barre.</figcaption>
</figure>

**À quoi sert-elle ?** À vérifier que la stratégie **ne triche pas sur le temps**.

**Ce que vous voyez.** L'exposition tenue au fil du temps : 1 = 100 % du capital investi, 0 = hors marché (et −1 en position vendeuse en mode long/short).

**Comment l'interpréter.** Le signal calculé à la clôture du jour *t* n'agit qu'à *t+1* : la position est **décalée d'une barre** par rapport au signal. C'est la protection contre le *biais d'anticipation*, qui consiste à utiliser une information avant qu'elle soit connue. Avec le décalage porté à 2 (barre latérale), la position est décalée de deux barres.

**Pièges.** Vous verrez que la stratégie est **hors marché la plupart du temps** : par défaut, elle est exposée environ 12 à 23 % du temps selon l'actif. Comparer son rendement à celui d'un achat-conservation exposé à 100 % mélange donc deux effets (voir 4.11).

## 4.4 Résultat › Capital

<figure>
<img src="captures/p_capital.png" alt="Capture de la page Capital">
<figcaption><b>Figure 4.4.</b> Page Capital, onglet « Courbe » : capital net, Réglage puis Test, face à l'achat-conservation (pointillés).</figcaption>
</figure>

**À quoi sert-elle ?** À voir ce que vaudrait un capital de départ après frais, avec trois onglets : **Courbe**, **Rendements mensuels**, **Sharpe glissant**.

**Ce que vous voyez (Courbe).** La valeur nette du portefeuille (frais et slippage déduits), la période Réglage puis la période Test à droite de la ligne verticale, et en pointillés l'**achat-conservation** (un seul coût d'entrée).

**Comment l'interpréter.**
- **Seule la partie Test est une évaluation non biaisée** par le choix des paramètres. Une belle courbe sur le Réglage est à moitié normale : on a regardé ces données pour choisir les réglages.
- Comparez la **pente** et surtout les **creux** : par défaut, la stratégie gagne moins que l'achat-conservation mais descend moins bas.
- La partie Test est un backtest **distinct** (position initiale nulle) raccordé à la fin du Réglage pour la lisibilité.

<figure>
<img src="captures/p_mensuel.png" alt="Capture de la page Capital, onglet Rendements mensuels">
<figcaption><b>Figure 4.5.</b> Onglet « Rendements mensuels » : une case par mois, une ligne par année.</figcaption>
</figure>

**Rendements mensuels.** Chaque case est le rendement net composé d'un mois civil : vert clair = positif, rouge clair = négatif, **gris = rendement nul** (la stratégie n'était pas en position). Le total de l'année est à gauche, entre parenthèses ; survoler une case donne le nombre de barres. Un bouton choisit la période (Test, Réglage, Tout). Lisez les **mois gris** : ils sont nombreux, et c'est normal.

**Sharpe glissant.** Le Sharpe recalculé à chaque barre sur les 252 dernières barres (un an) : il montre si la performance ajustée du risque est **stable ou concentrée** sur quelques périodes. La stratégie étant souvent hors marché, la fenêtre contient peu de transactions et la courbe est **très bruitée**.

**Pièges.** Un rendement « net » n'est pas un rendement « garanti » : l'exécution à la clôture est une hypothèse optimiste (voir 4.12, onglet Exécution).

## 4.5 Résultat › Drawdown

<figure>
<img src="captures/p_drawdown.png" alt="Capture de la page Drawdown">
<figcaption><b>Figure 4.6.</b> Page Drawdown : la baisse depuis le plus haut précédent, les cinq pires épisodes, et les dix pires jours de l'actif face à l'exposition de la stratégie.</figcaption>
</figure>

**À quoi sert-elle ?** À mesurer le **risque vécu** : combien de temps, et de combien, on perd depuis un sommet.

**Ce que vous voyez.** La baisse en % depuis le plus haut précédent de la courbe de capital **nette** ; son minimum est la **perte maximale** (*maximum drawdown*). Un tableau liste les **cinq pires épisodes** (Réglage ou Test, au choix) : date du plus haut, du creux, de la reprise, profondeur, durée de la baisse, durée de la reprise, durée totale. « **non regagné** » signifie que le plus haut n'a jamais été retrouvé.

**Comment l'interpréter.** Une perte maximale de −10 % est psychologiquement et financièrement très différente de −25 %. Un épisode **long** peut être plus pénible qu'un épisode **profond** mais bref. Chaque période (Réglage, Test) repart de son propre plus haut.

**Les pires jours du marché.** Sous le tableau des épisodes, la page liste les **10 jours où l'actif a le plus baissé** sur la période choisie, avec l'exposition que la stratégie détenait ces jours-là et son rendement net. **Comment l'interpréter :** une stratégie qui achète les baisses est exposée *après* une chute, pas toujours *pendant* ; mais une baisse qui s'enchaîne la touche. Ces jours sont passés : ils ne disent rien de la réaction à un krach futur.

**Pièges.** La perte maximale est un minimum *observé* : le prochain épisode peut être pire.

## 4.6 Résultat › Transactions

<figure>
<img src="captures/p_transactions.png" alt="Capture de la page Transactions, onglet Données détaillées et zoom">
<figcaption><b>Figure 4.7.</b> Page Transactions, onglet « Données détaillées et zoom » : cliquer une ligne du tableau affiche le zoom correspondant.</figcaption>
</figure>

**À quoi sert-elle ?** À regarder les transactions une à une, avec trois onglets : **Graphique** (résultat net de chaque transaction), **Distribution** (histogramme, à partir de 5 transactions clôturées) et **Données détaillées et zoom**.

**Ce que vous pouvez faire.** Dans le tableau, **cliquez une ligne** : le graphique en dessous zoome sur cette transaction (prix, bandes, z-score, entrée ✕ et sortie). Par défaut, la plus récente est affichée.

**Comment l'interpréter.**
- Le **taux de gain** (part de transactions gagnantes) seul est trompeur : une stratégie qui gagne souvent de petites sommes et perd rarement de grosses sommes peut avoir un taux de gain élevé et un résultat faible. Regardez aussi la **distribution** : la queue de gauche (grosses pertes) compte.
- La colonne **Raison de sortie** dit si la transaction s'est terminée par « retour à la moyenne » (le cas favorable) ou par un stop (perte, écart, durée).
- Une transaction **ouverte** est valorisée au dernier prix.

**Pièges.** Les prix affichés sont des **prix de référence d'exécution** (clôture du signal), pas des prix réellement obtenus. Le résultat inclut les frais et le slippage d'entrée et de sortie.

## 4.7 Analyse › Régimes

<figure>
<img src="captures/p_regimes.png" alt="Capture de la page Régimes">
<figcaption><b>Figure 4.8.</b> Page Régimes : performance de la stratégie selon le contexte de marché.</figcaption>
</figure>

**À quoi sert-elle ?** À savoir si la stratégie marche **mieux ou moins bien selon le contexte**. Le retour à la moyenne est attendu quand le marché fait du *range* (oscille), et peut échouer en *tendance*.

**Ce que vous voyez.** Deux axes combinés en quatre régimes : volatilité **haute** ou **basse** (écart-type des rendements comparé à sa médiane calculée sur le passé seulement) et marché en **tendance** (le prix s'écarte de plus du seuil de sa moyenne mobile) ou en **range**. Pour chaque régime : jours, jours exposés, rendement net cumulé, rendement moyen par jour exposé, et un tableau des transactions classées par régime à l'entrée.

**Ce que vous pouvez faire.** Régler trois curseurs : fenêtre de volatilité (20 jours), fenêtre de tendance (100 jours), seuil de tendance (5 %). Ces seuils sont des **hypothèses saisies**, non justifiées statistiquement.

**Comment l'interpréter.** Le régime observé à la clôture de *t−1* est associé au rendement de *t* : pas de fuite temporelle. Une barre **grise** ou la pastille d'échantillon fragile signifie **moins de 30 jours exposés** : n'en tirez rien.

**Pièges.** Sur une seule série et peu de transactions, ces écarts peuvent être dus au hasard. Changer les seuils jusqu'à obtenir un joli résultat est exactement le *surajustement* que ce site veut vous apprendre à repérer.

## 4.8 Analyse › Réglage vs Test

<figure>
<img src="captures/p_reglage.png" alt="Capture de la page Réglage vs Test">
<figcaption><b>Figure 4.9.</b> Page Réglage vs Test : dix mesures sur le Réglage, le Test et l'achat-conservation.</figcaption>
</figure>

**À quoi sert-elle ?** C'est **la page centrale du projet**. Elle compare, mesure par mesure, la période où l'on a pu regarder (Réglage) et la période mise de côté (Test), plus la référence achat-conservation.

**Ce que vous voyez.** Jours, transactions, rendement net et brut, rendement annualisé, volatilité, Sharpe, perte maximale, taux de gain, temps exposé. La référence achat-conservation n'est définie que pour trois mesures (rendement, Sharpe, perte maximale).

**Ce que vous pouvez faire.** Dans la rubrique dépliable **« Optimisation sur la période Réglage uniquement »**, le bouton **Lancer la grille** teste une grille de réglages avec un critère fixé à l'avance (Sharpe net sur le Réglage, au moins 10 transactions). Le Test n'est jamais vu pendant l'optimisation.

**Comment l'interpréter.**
- **Test proche du Réglage** : bon signe (pas de preuve).
- **Test bien plus faible que le Réglage** : signe de *surajustement* (la règle a appris le bruit du passé) ou de *changement de régime*.
- **Rendement net inférieur à l'achat-conservation mais perte maximale plus faible** : c'est le cas par défaut. La stratégie « paie » moins mais protège plus, parce qu'elle est exposée 12 à 23 % du temps.

*Exemple SPY (capture)* : Sharpe de 0,20 sur le Réglage et de 0,86 sur le Test ; perte maximale de −23,7 % puis −10,5 % ; temps exposé de 14 % puis 12 %. Ici le Test est **meilleur** que le Réglage : ce n'est pas une preuve de robustesse, cela peut refléter une période (2020-2026) plus favorable à l'achat des baisses. Les lignes « Réf. » montrent l'achat-conservation (170,8 % sur le Test dans la capture, 179,9 % dans la collecte du 2026-12-05 : la coupure s'est décalée avec les barres ajoutées).

**Pièges.** Optimiser sur le Réglage puis regarder le Test **une seule fois** est légitime ; ré-optimiser après avoir vu le Test le **contamine**. L'interface affiche le Test mais **ne l'interdit pas** : la discipline est la vôtre.

## 4.9 Analyse › Scénarios

<figure>
<img src="captures/p_scenarios.png" alt="Capture de la page Scénarios">
<figcaption><b>Figure 4.10.</b> Page Scénarios : deux jeux d'hypothèses côte à côte. À l'ouverture, B est identique à A, donc tous les écarts sont nuls.</figcaption>
</figure>

**À quoi sert-elle ?** À répondre à « **que change une hypothèse ?** » sans jongler d'un réglage à l'autre.

**Ce que vous voyez.** **A** est le jeu de la barre latérale ; **B** se règle sur la page, avec neuf hypothèses (stratégie, fenêtre, seuils, stops, durée, frais, slippage). Quatre cartes comparent B à A sur le Test, un tableau donne les écarts **B − A** sur le Réglage **et** le Test, et un graphique superpose le capital de A, de B et de l'achat-conservation.

**Ce que vous pouvez faire.** Cliquer **Copier A dans B**, puis modifier une seule hypothèse de B, et lire les écarts. Une hypothèse change-t-elle le résultat de quelques points ou le divise-t-elle par deux ?

**Comment l'interpréter.** Les écarts sont en **points de pourcentage** pour les rendements et les pertes. Regardez le **Réglage et le Test côte à côte** : si B ne s'améliore que sur le Test, méfiez-vous.

**Pièges.** Chaque essai de B augmente la chance de trouver, **par hasard**, un réglage meilleur sur le Test. Dix essais, et le « meilleur » B est en partie de la chance.

## 4.10 Analyse › Significativité

<figure>
<img src="captures/p_hasard.png" alt="Capture de la page Significativité, onglet Face au hasard">
<figcaption><b>Figure 4.11.</b> Page Significativité, onglet « Face au hasard » : la stratégie réelle contre des milliers de stratégies aux dates tirées au hasard.</figcaption>
</figure>

**À quoi sert-elle ?** À répondre à : « le résultat du **Test** est-il distinguable de ce que donnerait du hasard ? ». Quatre outils, tous reproductibles (graine fixe) et calculés **sur le Test seulement**. **Aucun ne prouve qu'une stratégie marche.**

**Onglet « Face au hasard ».** On tire des stratégies qui ont le même nombre de transactions, les mêmes durées, le même sens et les mêmes coûts, mais à des **dates au hasard**. La tendance de l'actif profite donc autant aux tirages qu'au réel : seule la **date** d'entrée change. Cartes : rendement net réel, médiane au hasard, **rang** du réel (part des tirages battus) et **valeur p** (part des tirages au moins aussi bons ; plancher 1/(tirages + 1)). Un curseur choisit le nombre de tirages (500 à 5 000).
*Exemple SPY (Test)* : sur la capture, 1 000 tirages donnent une médiane au hasard de 7,2 % contre 84,1 % réel, et une valeur p de 0,001, qui est le **plancher** possible avec 1 000 tirages (aucun tirage ne fait aussi bien). Avec 5 000 tirages (collecte du 2026-12-05) : médiane 8,3 %, p environ 0,0002.

**Onglet « Incertitude ».** On retire au hasard des **blocs** de jours du Test pour reconstituer d'autres historiques plausibles, puis on recalcule rendement et Sharpe : la **largeur de l'intervalle à 90 %** dit à quel point le chiffre observé dépend de la chance de l'échantillon. Le curseur « Longueur des blocs » (20 jours par défaut) garde l'autocorrélation locale.

**Onglet « Exposition égale ».** Compare la stratégie à un achat-conservation **exposé le même pourcentage du temps** : cela isole l'effet du **choix des dates** de l'effet de la **quantité de marché détenue**.

**Onglet « Walk-forward ».** Le bouton **Lancer le walk-forward** répète « choisir sur 5 ans, évaluer sur l'année suivante, avancer d'un an » sur toute la période (il faut au moins 6 ans de données). Il montre si un résultat hors échantillon est **stable** ou dû à une seule période. Si vous changez d'actif, de période ou d'hypothèse, un avertissement « résultats **obsolètes** » vous invite à relancer.

**Onglet « Ordre des transactions ».** Les transactions clôturées du Test sont réarrangées au hasard : le rendement total ne change pas, mais la **perte maximale** et la **série de pertes consécutives** changent. **Comment l'interpréter :** si beaucoup d'ordres aléatoires sont plus sévères que l'ordre réel, l'historique observé a été clément. La courbe n'est construite qu'à la clôture des transactions, donc ses pertes sont plus faibles que celles de la page Drawdown ; et ce réarrangement ne borne pas le risque futur.

**Comment l'interpréter.** Une valeur p basse dit « ce n'est probablement pas *que* de la chance de date ». Elle ne dit **pas** que la stratégie marche : le test ne distingue pas le retour à la moyenne de l'effet « acheter une baisse dans un marché haussier ».

**Pièges.** Un seul actif, une seule période. Et la valeur p ne tient pas compte du nombre d'essais que **vous** avez faits.

## 4.11 Analyse › Robustesse

<figure>
<img src="captures/p_sensibilite.png" alt="Capture de la page Robustesse, onglet Sensibilité">
<figcaption><b>Figure 4.12.</b> Page Robustesse, onglet « Sensibilité » : le Sharpe sur le Réglage selon la fenêtre (lignes) et le seuil d'entrée (colonnes).</figcaption>
</figure>

**À quoi sert-elle ?** À mesurer la **fragilité** du résultat : tient-il quand on change un peu les réglages, les coûts, le moment d'exécution, la période ou l'actif ? Cinq onglets.

**Onglet « Sensibilité ».** Chaque case est un backtest complet sur le **Réglage** avec une fenêtre et un seuil d'entrée différents. Dans chaque case : le **Sharpe**, puis entre parenthèses le **nombre de transactions**. Cadre noir : votre réglage courant. Case vide : moins de 10 transactions. Les cartes donnent le nombre de cellules fiables, la part de Sharpe positif, le meilleur et le pire Sharpe, et le **rang** de votre réglage.
*Comment lire.* Une zone de cases voisines de même couleur est un **plateau** : le résultat ne dépend pas d'un réglage précis. Une case **isolée** est un **pic** : probablement un hasard. *Exemple SPY* : Sharpe de −0,50 à 0,26 ; le réglage par défaut est 3<sup>e</sup> sur 28 ; la meilleure case est un pic isolé, au-dessus de ses voisines.

**Onglet « Coûts ».** Recalcule le rendement net du Test pour d'autres coûts, avec exactement les mêmes positions. Le **coût d'équilibre** est celui qui annule le rendement (*exemple SPY : environ 91 bps*, contre 7 bps supposés) ; l'autre est celui qui ramène le rendement au niveau de l'achat-conservation ; la **rotation annuelle** est le volume échangé par an. En dessous, un tableau de **scénarios de coût d'emprunt** pour le long/short (taux de scénario, jamais mesurés).

**Sous-section « Un coût qui monte avec la volatilité » (onglet Coûts).** Le coût réel d'un ordre grimpe quand le marché s'agite. Cinq scénarios ajoutent au coût de base un supplément égal à un **facteur × la volatilité quotidienne connue la veille** ; les positions ne changent pas. Le tableau donne le coût moyen payé, le rendement net, le Sharpe et la perte maximale ; le facteur 0 redonne exactement le résultat de base. **Comment l'interpréter :** le facteur est un scénario, jamais une mesure (aucun écart acheteur-vendeur n'est dans le projet) ; regardez de combien le rendement fond quand le coût moyen double, pas la valeur exacte.

**Onglet « Exécution ».** La base suppose qu'on exécute **au prix de clôture** qui a produit le signal, ce qui est **optimiste**. Cet onglet compare : clôture (base), **ouverture de la barre suivante** (la nuit entre les deux est subie) et **clôture de la barre suivante (2 barres)**. Pour l'ouverture, le bouton **Collecter les prix d'ouverture** télécharge ces prix (ajoutés au cache sans le modifier). *Exemple SPY* : 84,1 % / 76,1 % / 73,6 %.

**Onglet « Sous-périodes ».** Rendement net **année par année** (réglages non réoptimisés) face à l'achat-conservation, avec les colonnes ombrées 2008, 2020 et 2022. « Période » indique Réglage, Test ou mixte ; les années partielles sont signalées par leur nombre de jours. Un bon résultat **concentré sur une seule année** est suspect.

**Onglet « Univers élargi ».** La même stratégie sur **20 actifs** (les 5 initiaux et 15 de plus : secteurs américains, pays, obligations d'entreprises, argent). Le bouton **Télécharger les N actifs manquants** complète le cache. Il compte combien d'actifs franchissent le seuil de 5 % de valeur p, **combien on en attendait par pur hasard**, et combien passent la **correction de Bonferroni** (seuil = 5 % divisé par le nombre d'actifs). *Exemple* : 7 valeurs p sous 5 % (1 attendue), 2 après Bonferroni (SPY, XLI).

**Onglet « Règles de signal ».** Trois détecteurs d'écart avec **les mêmes seuils, stops et coûts** : le z-score (base), « acheter la baisse » (rendement sur 5 jours rapporté à la volatilité, sans moyenne) et un z robuste fondé sur la médiane. Le graphique et le tableau donnent, pour le Réglage et le Test, le rendement net, le Sharpe, la perte maximale, le nombre de transactions et la valeur p face au hasard. **Comment l'interpréter :** si une règle plus simple fait presque aussi bien, le z-score n'apporte pas grand-chose ; un classement qui change entre Réglage et Test ne se transporte pas. Les seuils ont été pensés pour le z-score : la comparaison peut désavantager les autres règles et ne désigne aucune règle gagnante.

**Onglet « Filtre de tendance ».** La même stratégie, mais un achat n'est permis que si le prix est au-dessus de sa moyenne mobile (50, 100 ou 200 jours, fixées d'avance). Le filtre ne touche que les **entrées** : sorties, stops et coûts sont inchangés. Le tableau donne, pour le Réglage et le Test, le rendement net, le Sharpe, la perte maximale, le nombre de transactions et la valeur p. **Comment l'interpréter :** un filtre retire des transactions, perdantes comme gagnantes, et réduit la fiabilité de la comparaison ; regardez le nombre de transactions avant le rendement.

**Onglet « Règles de sortie ».** Sept variantes qui ne changent chacune qu'**un** garde-fou de sortie (durée maximale, stop de perte, stop sur z), entrées et coûts identiques. La colonne « Sorties par retour à la moyenne » dit quelle part des sorties est une sortie normale. **Comment l'interpréter :** si une variante donne exactement le même résultat que la base, le garde-fou ne s'est jamais déclenché sur cet échantillon ; cela ne prouve pas qu'il est inutile, car il sert aux cas rares.

**Onglet « Coupure Réglage / Test ».** Les réglages restent les mêmes ; seule la date qui sépare Réglage et Test change (parts de Réglage de 50 à 80 %). Chaque ligne compare la stratégie à l'achat-conservation **de la même période**. **Comment l'interpréter :** un résultat qui garde le même signe quelle que soit la coupure est plus rassurant qu'un résultat qui n'existe que pour une date ; mais les Tests se chevauchent et utilisent les mêmes données, donc ce n'est pas une confirmation indépendante. Les rendements de lignes différentes portent sur des durées différentes : ne les comparez pas entre eux.

**Pièges.** Ces outils **ne choisissent aucun paramètre** : ils mesurent la fragilité. Les actifs d'un même marché sont **corrélés** : leurs résultats ne sont pas indépendants.

## 4.12 Analyse › Diagnostic

<figure>
<img src="captures/p_diagnostic.png" alt="Capture de la page Diagnostic">
<figcaption><b>Figure 4.13.</b> Page Diagnostic, onglet « Retour à la moyenne » : trois mesures de mémoire et de retour.</figcaption>
</figure>

**À quoi sert-elle ?** À répondre à : « la série de prix revient-elle **vraiment** vers sa moyenne, et la stratégie en tire-t-elle parti ? ». Ces mesures **décrivent** le passé ; elles ne choisissent aucun paramètre. Trois onglets.

**Onglet « Retour à la moyenne ».** Trois outils :
- **Exposant de Hurst** : 0,5 = marche aléatoire ; en dessous de 0,5 les mouvements tendent à se compenser. Il n'est « significatif » que **hors de l'intervalle** d'une marche aléatoire (obtenu en mélangeant les rendements).
- **Test ADF** (Dickey-Fuller augmenté) : si la statistique est **plus négative que le seuil**, la série est ramenée vers une moyenne ; sinon le test **ne tranche pas** (il manque de puissance).
- **Demi-vie** : jours nécessaires pour que l'écart à la moyenne se réduise de moitié. « aucune » = pas de retour dans l'échantillon.
Une section « **Que fait le prix après un signal ?** » donne le rendement moyen *h* jours après un franchissement du seuil, moins le rendement d'un jour quelconque. *Exemple* : aucune racine unitaire rejetée sur les 10 séries, aucun Hurst hors intervalle, demi-vies de 156 à 1 925 jours (Test), sans rapport avec une fenêtre de 20 jours.

**Onglet « Taille de position ».** Même signal, même actif, mais la **taille** de chaque transaction change : 100 % du capital ou **cible de volatilité** (taille = cible ÷ volatilité sur 20 jours, plafonnée par le levier). La cible réduit la taille quand le marché est agité : le rendement baisse avec la taille ; seul le **Sharpe** et la **perte maximale** disent si le risque a été mieux rémunéré.

**Onglet « Paires ».** Extension à **deux actifs** : on suit l'écart *s = log A − β·log B* (β estimé sur le **Réglage** seulement) et on lui applique la stratégie en long/short. La **cointégration** (test d'Engle-Granger) demande que l'écart revienne ; elle est testée sur le Réglage puis vérifiée sur le Test avec le même β. Plusieurs paires sont testées : à 5 %, on en attend environ une sur vingt « cointégrée » par hasard.

**Comment l'interpréter.** Si les diagnostics ne distinguent pas SPY (qui marche) de TLT (qui perd), alors l'explication « TLT est en tendance » n'est **pas confirmée** par les données.

## 4.13 Analyse › Comparaison actifs

<figure>
<img src="captures/p_comparaison.png" alt="Capture de la page Comparaison actifs">
<figcaption><b>Figure 4.14.</b> Page Comparaison actifs : les cinq ETF sur leur Test, avec vos hypothèses.</figcaption>
</figure>

**À quoi sert-elle ?** À comparer les cinq actifs d'un coup d'œil : rendement net, Sharpe, perte maximale, transactions, temps exposé, et la date de la dernière barre en cache.

**Comment l'interpréter.** Les chiffres suivent vos hypothèses courantes et portent sur le **Test propre à chaque actif**, calculé sur la totalité de ses données en cache (pas sur le filtre de dates). Comparez les actifs **entre eux**, pas à un objectif de rendement. Par défaut, TLT (obligations longues) est le seul à perdre sur le Test : le retour à la moyenne n'est pas une loi.

**Onglet « Portefeuille ».** La stratégie tourne sur chaque actif du cache **séparément**, puis les rendements sont combinés **à parts égales avec rééquilibrage quotidien**, sur la période Test commune à tous les actifs. Un graphique compare le capital du portefeuille de la stratégie à celui du même mélange en achat-conservation ; un tableau donne rendement, volatilité, Sharpe et perte maximale du portefeuille et de chaque actif ; une matrice donne la corrélation des rendements de la stratégie. **Comment l'interpréter :** un portefeuille moins volatil n'est pas forcément meilleur, comparez le Sharpe et la perte maximale à la référence. La corrélation porte sur les rendements de la stratégie (souvent nuls hors position), pas sur les prix. Aucun coût de rééquilibrage n'est modélisé.

**Pièges.** Regardez la colonne **Dernière barre (cache)** : dans la capture, SPY va jusqu'au 2026-12-09 et les autres actifs jusqu'au 2026-12-04, car seul SPY a été mis à jour. Comparer des actifs qui n'ont pas la même date de fin décale un peu leurs Tests. Un actif absent du tableau n'a pas encore été téléchargé. Cinq actifs ne font pas un échantillon statistique : voir l'« Univers élargi » (4.11).

## 4.14 Données › Traçabilité

<figure>
<img src="captures/p_tracabilite.png" alt="Capture de la page Traçabilité">
<figcaption><b>Figure 4.15.</b> Page Traçabilité : le journal de chaque téléchargement.</figcaption>
</figure>

**À quoi sert-elle ?** À savoir **d'où viennent les chiffres** et quand.

**Ce que vous voyez.** Une ligne par tentative : actif, période demandée, fréquence, nombre de lignes, dernière barre, devise, horodatages UTC, **statut** et erreur éventuelle. Statuts : `a_jour` (téléchargement réussi), `cache` (échec, données précédentes conservées), `secours` (source de secours), `aucune` (aucune donnée).

**Comment l'interpréter.** Les puces sous le tableau résument le journal. Une ligne `cache` avec une erreur dit « le téléchargement a échoué, vous voyez d'anciennes données » : c'est de la transparence, pas un défaut. Ce journal explique aussi pourquoi **deux jours d'écart dans la collecte peuvent changer un chiffre**.

## 4.15 Données › Hypothèses

<figure>
<img src="captures/p_hypotheses.png" alt="Capture de la page Hypothèses">
<figcaption><b>Figure 4.16.</b> Page Hypothèses : toutes les valeurs saisies, leur statut et leur justification.</figcaption>
</figure>

**À quoi sert-elle ?** À rappeler que **presque tout est une hypothèse** : chaque ligne donne la valeur courante, son **statut** (« hypothèse saisie » ou « fourni ») et une **justification** (par exemple « ≈ 1 mois de bourse », « convention courante » ou « non mesuré dans les données »). La page se met à jour avec la barre latérale ; les valeurs par défaut sont en annexe B.

## 4.16 Contrôle et aide › Contrôles

<figure>
<img src="captures/p_controles.png" alt="Capture de la page Contrôles après exécution">
<figcaption><b>Figure 4.17.</b> Page Contrôles : seize vérifications de cohérence, lancées à la demande.</figcaption>
</figure>

**À quoi sert-elle ?** À laisser le site **vérifier sa propre cohérence** sur les données chargées et vos hypothèses : par exemple « rendement net = brut − rotation × (frais + slippage) », « drawdown recalculé depuis la courbe de capital », « somme des résultats par transaction = variation du capital ». Rien n'est vérifié **avant** le clic.

**Ce que vous pouvez faire.** **Exécuter les contrôles de cohérence** : le résultat s'affiche (« n OK, n en échec, n non applicable ») avec un tableau. Si vous changez l'actif ou une hypothèse ensuite, un avertissement « résultats **obsolètes** » vous invite à relancer. Plus bas, **Lancer la suite pytest** exécute réellement les tests automatiques du projet (quelques secondes à deux minutes) ; dans l'image Docker, la suite n'est pas installée et un message l'explique.

**Comment l'interpréter.** Des contrôles « OK » prouvent que le **code fait ce qui est écrit**, pas que la **stratégie est bonne**. Ce sont deux choses différentes.

## 4.17 Contrôle et aide › Aide et sources

<figure>
<img src="captures/p_aide.png" alt="Capture de la page Aide et sources">
<figcaption><b>Figure 4.18.</b> Page Aide et sources : guide, glossaire, limites, sources, et quiz de révision.</figcaption>
</figure>

**Onglet « Guide, glossaire et limites ».** Le bouton **Revoir l'introduction guidée** rejoue la visite ; puis le guide des pages, un **glossaire filtrable** (tapez « drawdown », « Sharpe », « cache »… ; chaque terme a sa définition et, souvent, sa formule), les **limites** et les **sources**. La version du projet est affichée en bas.

**Onglet « Quiz de révision ».** Des questions tirées de la fiche de révision (questions du jury, thèmes A à I, et questions éclair). Vous choisissez un **thème**, lisez la question, **répondez dans votre tête**, cliquez **Voir la réponse**, puis **Je savais** ou **À revoir**. Le bilan de fin de série liste les questions à revoir. Le suivi reste dans la session.

<div class="encadre note" markdown="1">

Les réponses du quiz reprennent les chiffres de la collecte du 2026-12-05 avec les hypothèses par défaut ; elles **ne bougent pas** si vous changez les hypothèses.

</div>

# 5. Comment juger un résultat

Un chiffre de rendement seul ne dit presque rien. Voici une méthode en **sept questions**, dans l'ordre. Chacune renvoie à une page du site.

<figure>
<img class="haute" src="build/decision.png" alt="Arbre de décision : puis-je me fier à ce résultat ?">
<figcaption><b>Figure 5.1.</b> Sept questions, dans l'ordre, avant de croire un résultat. La plupart des chemins se terminent par une mise en garde : c'est le but.</figcaption>
</figure>

| # | Question | Où regarder | Un bon signe | Un mauvais signe |
|---|---|---|---|---|
| 1 | Combien de transactions ? | Carte « Transactions » | 30 et plus | « Trop peu pour conclure » (< 30) |
| 2 | Le Test ressemble-t-il au Réglage ? | Réglage vs Test | Mesures proches | Test bien plus faible : surajustement ou changement de régime |
| 3 | Mieux que l'achat-conservation ? | Cartes du Test, Significativité › Exposition égale | Mieux **en risque** (Sharpe, perte max.) | Moins bien partout |
| 4 | Résiste-t-il aux frais et à l'exécution réaliste ? | Robustesse › Coûts, Exécution | Coût d'équilibre très au-dessus du coût supposé ; peu de baisse à l'ouverture | Résultat qui fond avec les frais |
| 5 | Plateau ou pic ? | Robustesse › Sensibilité | Zone de cases voisines de même couleur | Une case isolée |
| 6 | Mieux que le hasard ? | Significativité › Face au hasard, Univers élargi | Valeur p basse, **et** encore basse après Bonferroni | Valeur p élevée ; un seul actif sur 20 qui passe |
| 7 | Le retour à la moyenne existe-t-il vraiment dans les prix ? | Diagnostic | Hurst hors du bruit, ADF qui rejette, demi-vie courte | Aucun test ne rejette ; demi-vie de centaines de jours |

## 5.1 Sept erreurs de lecture classiques

1. **« 84 % net, donc c'est rentable. »** Non : sur 36 transactions, avec une exposition de 12 à 23 % du temps, face à un achat-conservation plus rentable. Dites : « 84,1 % net sur le Test de SPY, moins que l'achat-conservation, instructif mais pas concluant ».
2. **Choisir les réglages en regardant le Test.** C'est exactement ce qui fabrique de faux bons résultats. Le Test sert à **vérifier**, pas à choisir.
3. **Prendre une case verte de la carte de sensibilité pour un réglage « optimal ».** Un pic isolé est souvent un hasard ; cherchez un plateau.
4. **Comparer des rendements d'expositions différentes.** Une stratégie exposée 12 % du temps ne peut pas battre en rendement un achat-conservation exposé à 100 % dans un marché qui monte ; comparez en **risque** (page Significativité › Exposition égale).
5. **Lire une valeur p comme une probabilité d'avoir raison.** Elle mesure « à quel point un tirage au hasard ferait aussi bien », sous des hypothèses précises.
6. **Oublier les essais multiples.** Vingt actifs testés, c'est une chance sur vingt par actif de passer le seuil de 5 % par hasard ; la correction de Bonferroni relève l'exigence.
7. **Croire que « OK » aux contrôles veut dire « bonne stratégie ».** Les contrôles vérifient le calcul, pas l'idée.

# 6. Sept expériences guidées

Chaque expérience change **une** hypothèse et donne le résultat attendu pour **SPY, Test, long seulement**, collecte du 2026-12-05 (net = après frais). Partez toujours des valeurs par défaut (bouton « Rétablir les valeurs par défaut »).

| # | Ce que vous faites | Où lire | Résultat attendu (SPY, Test) | Ce que ça montre |
|---|---|---|---|---|
| 0 | **Base** : réglages par défaut | Cartes du Test | 36 transactions, **84,1 %** net, Sharpe 0,86, perte max. −10,5 % ; achat-conservation +179,9 % et −24,5 % | Moins de rendement, mais moins de perte |
| 1 | **Frais et slippage ×4** (frais 20, slippage 8) | Cartes du Test, ou bouton « Multiplier les frais par 4 » de l'introduction | **58,3 %** | Les coûts pèsent, la stratégie reste positive |
| 2 | **Décalage de 2 barres** | Cartes du Test | **73,6 %** | Retarder l'exécution coûte du rendement : l'exécution à la clôture est optimiste |
| 3 | **Seuil d'entrée 2,5** | Cartes du Test | **37,7 %**, 15 transactions | Moins d'entrées, un résultat divisé par plus de 2 |
| 4 | **Fenêtre de 40 jours** | Cartes du Test | **35,6 %**, 17 transactions | La dépendance aux réglages est forte |
| 5 | **Long/short** | Cartes du Test | **52,2 %**, 70 transactions (sans coût d'emprunt ; 40,7 % à 5 % par an) | Vendre à découvert ajoute des transactions, pas du rendement |
| 6 | **Actif TLT** | Cartes du Test | **−7,3 %**, 40 transactions, pendant que son prix baisse de 39,6 % | La stratégie ne marche pas partout |

Après chaque expérience, regardez **trois choses** : le nombre de transactions (a-t-il fortement changé ?), le résultat du **Réglage** (page Réglage vs Test) et la **carte de sensibilité** (page Robustesse). Si le Test s'améliore mais pas le Réglage, ce n'est probablement pas un vrai progrès.

<div class="encadre note" markdown="1">

**Astuce.** La page **Scénarios** fait ces comparaisons pour vous : copiez A dans B, changez une hypothèse de B, et lisez les écarts **B − A** sur le Réglage et sur le Test.

</div>

# 7. Récapitulatif des concepts

<figure>
<img src="build/carte_concepts.png" alt="Carte mentale des concepts du projet">
<figcaption><b>Figure 7.1.</b> Les huit familles de concepts du projet.</figcaption>
</figure>

## 7.1 Signal et exécution

| Concept | Définition | Où le voir |
|---|---|---|
| **Retour à la moyenne** | Idée qu'un prix très éloigné de son niveau récent tend à y revenir. Une hypothèse, pas une loi | Toute l'application |
| **Moyenne mobile** | Moyenne des *N* derniers prix, jour inclus : MM<sub>t</sub> = (1/N) Σ P<sub>t−i</sub> | Prix |
| **Écart-type glissant** | Dispersion des *N* derniers prix autour de leur moyenne (estimateur non biaisé) | Prix, Z-score |
| **Z-score** | z<sub>t</sub> = (P<sub>t</sub> − MM<sub>t</sub>) / s<sub>t</sub> : l'écart en écarts-types, sans unité | Z-score |
| **Bandes de Bollinger** | MM ± seuil × écart-type | Prix |
| **Entrée par franchissement** | On entre quand z *traverse* le seuil, pas tant qu'il reste au-delà | Z-score |
| **Stops** | Sorties de sécurité : \|z\| ≥ 4, perte ≥ 10 %, durée ≥ 20 jours | Z-score, Transactions |
| **Décalage t → t+1** | Le signal de la clôture *t* ne prend position qu'en *t+1* | Positions |
| **Biais d'anticipation** | Utiliser une information avant qu'elle soit connue : le défaut le plus courant des backtests | Positions, Contrôles |

## 7.2 Coûts et mesures

| Concept | Définition | Où le voir |
|---|---|---|
| **Rendement simple** | r<sub>t</sub> = P<sub>t</sub> / P<sub>t−1</sub> − 1 | partout |
| **Rotation (turnover)** | \|variation de l'exposition\| d'une barre à l'autre | Robustesse › Coûts |
| **Frais, slippage** | Coûts par unité échangée, en points de base (1 bps = 0,01 %) | Barre latérale |
| **Rendement net** | r<sub>net</sub> = exposition × r − rotation × (frais + slippage) / 10 000 | Capital |
| **Capital** | Capital<sub>0</sub> × Π (1 + r<sub>net</sub>) | Capital |
| **Perte maximale (drawdown)** | min (capital / plus haut précédent − 1) | Drawdown |
| **Volatilité** | Écart-type des rendements, annualisé (× √252) | Réglage vs Test |
| **Sharpe** | (rendement moyen − taux sans risque) / volatilité, annualisé | Cartes du Test |
| **Taux de gain** | Part des transactions gagnantes (à lire avec la distribution) | Transactions |
| **Exposition** | Part du temps passé en position | Réglage vs Test |
| **Achat-conservation** | Acheter au début, garder jusqu'à la fin ; la référence | Capital |

## 7.3 Validation et statistique

| Concept | Définition | Où le voir |
|---|---|---|
| **Réglage / Test** | Coupure **chronologique** 70/30 : on regarde le Réglage pour choisir, le Test pour vérifier | Réglage vs Test |
| **Hors échantillon** | Données que les réglages n'ont jamais vues : la seule évaluation non biaisée | Cartes du Test |
| **Surajustement** | Un réglage qui a appris le bruit du passé et ne se reproduit pas | Réglage vs Test, Robustesse |
| **Valeur p** | Part des tirages au hasard au moins aussi bons que la stratégie | Significativité |
| **Bootstrap par blocs** | Reconstituer des historiques plausibles en retirant des blocs de jours | Significativité › Incertitude |
| **Walk-forward** | Répéter « choisir sur le passé, évaluer sur la suite » période après période | Significativité › Walk-forward |
| **Essais multiples / Bonferroni** | Plus on teste, plus on trouve par hasard ; seuil = 5 % / nombre d'essais | Robustesse › Univers élargi |
| **Plateau / pic** | Zone stable de bons réglages / réglage isolé suspect | Robustesse › Sensibilité |
| **Coût d'équilibre** | Coût par échange qui annule le rendement | Robustesse › Coûts |

## 7.4 Diagnostic

| Concept | Définition | Où le voir |
|---|---|---|
| **Exposant de Hurst** | 0,5 = marche aléatoire ; < 0,5 : les mouvements se compensent ; > 0,5 : tendance | Diagnostic |
| **Test ADF** | Teste « la série ne revient pas à une moyenne » ; rejeter = la série est ramenée vers une moyenne | Diagnostic |
| **Demi-vie** | Jours pour que l'écart se réduise de moitié : ln 2 / (−ln φ) | Diagnostic |
| **Cible de volatilité** | Taille de position inversement proportionnelle à la volatilité récente | Diagnostic › Taille de position |
| **Cointégration** | Deux séries dont l'écart revient vers une moyenne | Diagnostic › Paires |
| **Régime** | Contexte de marché : volatilité haute ou basse, tendance ou range | Régimes |

## 7.5 Cinq idées à retenir

1. **Moins de rendement que l'achat-conservation, mais des pertes maximales plus faibles** sur les cinq actifs par défaut (exposition de 12 à 23 % du temps).
2. **TLT** : la stratégie perd (−7,3 %) pendant que son prix baisse de 39,6 % ; les diagnostics ne le distinguent pas de SPY.
3. **Le résultat dépend fortement des hypothèses** : 40 jours ou un seuil de 2,5 divisent le rendement de SPY par plus de 2 ; la carte montre un pic plutôt qu'un plateau.
4. **31 à 40 transactions** : trop peu pour conclure sans précaution ; sur 20 actifs seuls 2 passent la correction de Bonferroni.
5. **Données et résultats sont datés** : une collecte plus récente peut les modifier.

# 8. Dépannage

| Symptôme | Cause probable | Que faire |
|---|---|---|
| Bandeau orange « Données issues du CACHE » | Aucune mise à jour demandée, ou téléchargement échoué | Cliquer *Mettre à jour les données* ; lire l'explication ; ouvrir *Traçabilité* |
| « Aucune donnée locale pour cet actif » | Cet actif n'a jamais été téléchargé | Cliquer *Mettre à jour les données* (réseau requis) |
| « Hypothèses incohérentes » | Par exemple un seuil de sortie qui n'est pas inférieur au seuil d'entrée | Corriger la valeur indiquée, ou *Rétablir les valeurs par défaut* |
| « Période trop courte pour séparer Réglage et Test » | Le curseur *Période analysée* est trop resserré | Élargir la période |
| Une carte indique « n/d » | Mesure non calculable (par exemple aucune transaction) | Normal ; changer les hypothèses |
| « Trop peu pour conclure (< 30) » | Peu de transactions sur le Test | Lire le résultat comme une illustration |
| « Résultats obsolètes » (Contrôles, Walk-forward) | L'actif, la période ou les hypothèses ont changé depuis | Relancer le calcul |
| Les prix d'ouverture manquent (Robustesse › Exécution) | Non collectés | Cliquer *Collecter les prix d'ouverture* (réseau requis) |
| Des actifs manquent (Robustesse › Univers élargi) | Non téléchargés | Cliquer *Télécharger les N actifs manquants* (réseau requis) |
| Un chiffre diffère de ce guide | Les données ont été mises à jour depuis la collecte du 2026-12-05 | Normal : voir 1.3 |
| Bandeau orange « SECOURS (Stooq) » | Yahoo indisponible et aucun cache Yahoo | Réessayer plus tard ; ne pas comparer à Yahoo |
| Le site ne démarre pas | Dépendances manquantes | `pip install -r requirements.txt`, puis relancer |
| Le lien partagé n'affiche pas les mêmes chiffres | Les données de l'actif ne sont pas en cache chez le destinataire | Cliquer *Mettre à jour les données* |

# Annexe A. Les 17 pages en un tableau

{{PAGES}}

# Annexe B. Les hypothèses par défaut

Toutes ces valeurs sont des **hypothèses saisies**, aucune n'est une donnée de marché.

{{PARAMS}}

# Annexe C. Adresses directes et paramètres d'URL

Pour ouvrir une page : `?nav_groupe=<section>&nav_page=<page>`. Pour restaurer un scénario, ajoutez les paramètres suivants (seuls ceux qui diffèrent des valeurs par défaut sont écrits quand vous utilisez le lien de la barre latérale) :

| Paramètre d'URL | Hypothèse | Exemple |
|---|---|---|
| `ticker` | Actif | `ticker=TLT` |
| `hyp_mode` | Stratégie | `hyp_mode=Long/short` |
| `hyp_fenetre` | Fenêtre glissante | `hyp_fenetre=40` |
| `hyp_entree` | Seuil d'entrée | `hyp_entree=2.5` |
| `hyp_sortie` | Seuil de sortie | `hyp_sortie=0.5` |
| `hyp_stop_z` | Stop sur \|z\| | `hyp_stop_z=4` |
| `hyp_stop_perte` | Stop de perte (en %) | `hyp_stop_perte=10` |
| `hyp_duree` | Durée maximale | `hyp_duree=20` |
| `hyp_frais` | Frais (bps) | `hyp_frais=20` |
| `hyp_slip` | Slippage (bps) | `hyp_slip=8` |
| `hyp_capital` | Capital initial | `hyp_capital=10000` |
| `hyp_levier` | Levier | `hyp_levier=1` |
| `hyp_part` | Part Réglage | `hyp_part=0.7` |
| `hyp_rf` | Taux sans risque | `hyp_rf=0.02` |
| `hyp_decalage` | Décalage d'exécution | `hyp_decalage=2 barres (sensibilité)` |

Une valeur inconnue est remplacée par la valeur par défaut : un lien erroné ne casse rien.

# Annexe D. Glossaire complet

Ce glossaire est celui de la page *Aide et sources*.

{{GLOSSAIRE}}

# Annexe E. Les limites à connaître

{{LIMITES}}

<div class="encadre avert" markdown="1">

Projet éducatif d'analyse historique. Ce document ne constitue pas un conseil en investissement : une performance passée ne garantit pas les performances futures.

</div>
