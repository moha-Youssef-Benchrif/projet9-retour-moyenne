# 1. Comment lire ce guide

Ce guide décrit **l'écran du site, élément par élément**. Il complète le *Guide d'utilisation* (qui explique comment juger un résultat) et le *Catalogue des fonctionnalités* (qui explique ce que fait le projet) : ici, on répond à la question « **à quoi sert ce bouton, ce curseur, cet onglet ?** ».

Trois choses à savoir :

- **Les libellés, les valeurs possibles, les valeurs par défaut et les bulles d'aide sont relevés dans l'application réelle**, pas recopiés. Ils sont produits par le script `interface/inventaire.py`, qui ouvre chaque page du site dans un banc d'essai automatique et lit ses contrôles. Si le site change, on relance le script et le guide suit.
- **Les captures sont celles du site réel** (données SPY du cache local, hypothèses par défaut).
- **Une bulle « pas de bulle »** signale un contrôle qui n'a pas de texte d'aide intégré : son rôle est alors expliqué dans la page elle-même.

<div class="encadre note"><p><b>Rappel.</b> Le site est un outil d'apprentissage et d'analyse historique. Aucun écran n'est un conseil en investissement ni une prédiction.</p></div>

# 2. L'écran d'ensemble

<figure>
<img src="../guide/captures/accueil.png" alt="Capture de l'écran d'accueil">
<figcaption><b>Figure 2.1.</b> L'écran à l'ouverture : barre latérale à gauche, contenu à droite.</figcaption>
</figure>

L'écran se lit en deux colonnes. À gauche, la **barre latérale** regroupe tous les réglages. À droite, le **contenu** s'empile de haut en bas :

1. **Le titre et les pastilles d'hypothèses** : un résumé permanent de ce qui est calculé (série, fenêtre, seuils, exécution, coûts, séparation Réglage / Test).
2. **« Méthode en bref »** (zone dépliable) : la règle expliquée avec vos valeurs.
3. **Le bandeau d'état des données** : vert, orange ou bleu selon l'état du téléchargement.
4. **« Données : provenance, horodatages et nettoyage »** (zone dépliable) : les six indicateurs de la série.
5. **La séparation chronologique** Réglage / Test.
6. **Les quatre cartes de synthèse** sur le Test.
7. **La navigation à deux niveaux**, la description de la page ouverte, puis **la page**.
8. **Les boutons « page précédente / page suivante »** en bas de page.

Les chapitres suivants reprennent chaque zone dans cet ordre, en commençant par la barre latérale.

# 3. La barre latérale, contrôle par contrôle

<figure>
<img src="../guide/captures/barre_laterale.png" alt="Capture de la barre latérale" class="etroit">
<figcaption><b>Figure 3.1.</b> La barre latérale entière, rubriques dépliées.</figcaption>
</figure>

Les tableaux ci-dessous donnent, pour chaque contrôle : son **type**, ses **valeurs possibles**, sa **valeur par défaut**, le texte de sa **bulle d'aide (?)** et sa **clé technique** (le nom du paramètre dans l'adresse du site, voir le chapitre 5).

{{BARRE}}

# 4. Le bandeau d'état et les cartes de synthèse

## 4.1 Le bandeau d'état des données

Il indique si vous lisez des données fraîches ou enregistrées. Il est toujours placé avant les résultats pour que vous le voyiez avant de lire un chiffre.

| Bandeau | Signification | Que faire |
|---|---|---|
| **Vert** « Données à jour : téléchargées avec succès à … (UTC) » | Le dernier téléchargement a réussi | Rien |
| **Orange** « Données issues du CACHE (non rafraîchies) » | Lecture des données enregistrées, sans tentative de mise à jour (ou tentative échouée, avec explication) | Cliquer sur *Mettre à jour les données* si vous voulez les plus récentes |
| **Orange** « Données de SECOURS (Stooq) » | Source de repli : prix **non ajustés des dividendes** | Ne pas comparer ces résultats à ceux d'une série principale |
| **Bleu** « Aucune donnée locale pour cet actif » | Rien en cache | Cliquer sur *Mettre à jour les données* |

La zone dépliable « Données : provenance, horodatages et nettoyage » affiche ensuite les indicateurs de la série :

{{BANDEAU}}

## 4.2 La séparation chronologique

Un encadré rappelle les dates du **Réglage** (les premiers 70 % par défaut, voir « Part Réglage » dans la barre latérale) et du **Test** (le reste, hors échantillon). Les graphiques grisent la zone Test.

## 4.3 Les cartes de synthèse sur le Test

{{SYNTHESE}}

| Carte | Se lit… | La petite flèche |
|---|---|---|
| **Rendement net** | Gain total après frais et slippage | Écart en points face à l'achat-conservation |
| **Perte maximale** | Pire baisse depuis un plus haut | Un écart positif veut dire une perte moins profonde que la référence |
| **Sharpe** | Rendement par unité de risque, annualisé | Écart face à la référence |
| **Transactions** | Nombre de transactions | Avertissement « Trop peu pour conclure » sous 30 |

Une flèche verte dit seulement « mieux que l'achat-conservation sur cette mesure » : ce n'est pas un jugement global.

# 5. La navigation

La navigation est à **deux niveaux** : une ligne de **sections**, puis les **pages** de la section choisie. Changer de section ouvre sa première page. Une ligne de texte sous la barre rappelle le chemin (« Analyse › Régimes ») et le rôle de la page. **Seule la page ouverte est calculée.**

Chaque page a une **adresse directe**, qu'on peut enregistrer ou partager. Les hypothèses et l'actif s'ajoutent à l'adresse avec leurs clés (colonne « Clé » du chapitre 3) : par exemple `?nav_groupe=Résultat&nav_page=Capital&hyp_fenetre=40`. Coller le lien dans un navigateur restaure le scénario, à condition que les données de l'actif soient en cache.

{{NAVIGATION}}

En bas de chaque page, les boutons **« ← page précédente »** et **« page suivante → »** suivent l'ordre du tableau ci-dessus.

# 6. Les 17 pages

Chaque fiche donne : le rôle de la page, une capture réelle, ce qu'elle affiche, ce qu'on peut y faire, puis la liste **relevée dans l'application** de ses onglets, de ses contrôles propres, de ses indicateurs, de ses tableaux et de ses zones dépliables. Les contrôles de la barre latérale agissent sur toutes les pages et ne sont pas répétés.

{{PAGES}}

# 7. Les éléments qui reviennent sur plusieurs pages

- **Bulles d'aide (?)** : à côté de nombreux contrôles, un point d'interrogation affiche une explication au survol. Leur texte est reproduit dans les tableaux de ce guide.
- **Encadré « Lecture »** : une phrase calculée à partir de **vos** hypothèses, sous les graphiques.
- **Encadré « Ce que montrent les chiffres »** : des puces calculées à partir des chiffres affichés, avec les mises en garde adaptées (peu de transactions, résultat négatif…). Elles changent quand vous changez une hypothèse.
- **Graphiques** : survolez un point pour voir sa valeur ; la zone grisée est la période Test.
- **Tableaux** : triables en cliquant sur un en-tête ; « n/d » veut dire « non calculable » (jamais « zéro »).
- **Avertissements** (encadrés jaunes) : période trop courte, données du cache, source de secours.
- **Introduction guidée** : au premier affichage, un parcours en quelques étapes présente l'écran ; elle peut être passée, et rejouée depuis la page *Aide et sources*.
- **Boutons de la barre latérale** : *Mettre à jour les données* (nouveau téléchargement), *Rétablir les valeurs par défaut* (remet les hypothèses de départ) et la rubrique *Partager et exporter* (exports CSV et fiche PDF d'une page).

# Annexe. Index alphabétique des contrôles

Tous les contrôles du site, triés par libellé. La **clé technique** est le nom du paramètre dans l'adresse (pour la barre latérale) ou l'identifiant interne du contrôle.

{{INDEX}}
