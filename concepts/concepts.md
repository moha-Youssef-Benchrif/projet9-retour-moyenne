# 1. Comment lire ce document

Ce PDF rassemble en un seul endroit **ce qu'il faut comprendre pour lire le site** : les concepts utilisés, la façon d'**interpréter** chaque page, et ce que dit la **présentation** (diaporama).

Il ne contient pas de texte nouveau sur les résultats : chaque partie est **extraite de la source qui fait foi**.

| Partie | Source | Contenu |
|---|---|---|
| 3. Concepts clés | `guide/guide.md`, chapitre 7 | Les concepts par famille : définition et page où les voir |
| 4. Interprétation page par page | `guide/guide.md`, chapitre 4 | Pour chacune des 17 pages : à quoi elle sert, comment lire ses onglets, quels pièges |
| 5. Juger un résultat | `guide/guide.md`, chapitre 5 | Les sept questions à se poser, les sept erreurs de lecture |
| 6. La présentation | `Projet9_Presentation.pptx` | Le texte de chacune des 25 diapositives et les notes de l'orateur |
| Annexe A | `meanrev/aide.py` | Le glossaire complet du site (termes, définitions, formules) |
| Annexe B | `meanrev/aide.py` | Les limites à connaître |

<div class="encadre avert"><p><b>Dates à ne pas mélanger.</b> Les chiffres du <b>guide</b> viennent de la collecte du 2026-12-05 (SPY jusqu'au 2026-12-09 pour les captures reprises le 2026-12-11). La <b>présentation</b> a été écrite le 5 décembre 2026 sur la version 1.0.0 (données jusqu'au 2026-12-04, 322 tests) ; depuis, le projet est passé en version 1.1.0 avec des analyses supplémentaires (filtre de tendance, règles de sortie, sensibilité à la coupure, ordre des transactions, pires jours). Un chiffre peut donc différer d'une partie à l'autre : à chaque fois, <b>la date de la source prime</b>.</p></div>

<div class="encadre note"><p><b>Rappel.</b> Projet éducatif d'analyse historique. Aucun chiffre de ce document n'est une prédiction ni un conseil en investissement.</p></div>

# 2. Le raisonnement en une page

Tout le site suit une chaîne de sept maillons. Chaque concept des chapitres suivants appartient à l'un d'eux.

| # | Maillon | La question | Concepts clés |
|---|---|---|---|
| 1 | **L'idée** | Un prix très éloigné de sa moyenne récente revient-il vers elle ? | retour à la moyenne (une hypothèse, pas une garantie) |
| 2 | **Le signal** | Quand est-il « très éloigné » ? | moyenne mobile, écart-type glissant, z-score, seuils d'entrée et de sortie, stops |
| 3 | **L'exécution** | À quel moment prend-on réellement position ? | décalage t → t+1, biais d'anticipation, long seulement ou long/short |
| 4 | **Les coûts** | Que reste-t-il après les frais ? | frais, slippage, rotation, rendement net |
| 5 | **Les mesures** | Comment résumer le résultat ? | capital, perte maximale, Sharpe, exposition, taux de gain, achat-conservation |
| 6 | **La validation** | Le résultat est-il dû au hasard ou à un réglage chanceux ? | Réglage / Test, hors échantillon, surajustement, valeur p, bootstrap, walk-forward, essais multiples |
| 7 | **Le diagnostic** | Le prix revient-il vraiment à une moyenne ? | Hurst, test ADF, demi-vie, régimes, cointégration |

La présentation suit le même fil : diapositives 3 et 4 (l'idée et le signal), 5 (l'exécution sans fuite temporelle), 8 (les mesures), 9 (la validation), 10 et 11 (les résultats et leur fragilité), puis les annexes (hasard, robustesse, diagnostic).

# 3. Les concepts clés

Chaque concept est donné avec sa **définition** et la **page du site où le voir**. Les formules de tous les termes sont reprises dans l'annexe A.

{{CONCEPTS}}

# 4. Interprétation de chaque page

Pour chaque page : son rôle, puis, dans les paragraphes suivants, **comment lire ce qu'elle affiche** (par onglet quand elle en a) et les **pièges** à éviter. Les chiffres cités sont ceux du guide (SPY, Test, hypothèses par défaut).

{{PAGES}}

{{JUGEMENT}}

# 6. Ce que dit la présentation

Le diaporama `Projet9_Presentation.pptx` raconte le projet en 25 diapositives : 17 diapositives principales (de l'idée aux sources) et 8 diapositives d'annexe (idées clés, formules, un trade pas à pas, questions probables, hasard, robustesse, diagnostic). Voici leur contenu **tel qu'il est dans le fichier**.

{{PRESENTATION}}

# Annexe A. Glossaire complet du site

Les {{NB_TERMES}} termes du glossaire de la page *Aide et sources*, avec leur formule.

{{GLOSSAIRE}}

# Annexe B. Les limites à connaître

Ces limites sont affichées dans la page *Aide et sources*. Les connaître fait partie de la bonne lecture des résultats.

{{LIMITES}}
