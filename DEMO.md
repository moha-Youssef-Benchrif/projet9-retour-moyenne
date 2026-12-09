# Démonstration de soutenance : 5 minutes minutées

*Projet éducatif : rien ici n'est un conseil en investissement. Tous les chiffres viennent de la collecte du 2026-12-05 (REVISION.md §5) ; les captures de repli ont été prises dans l'application réelle avec le cache de données local.*

Le fil conducteur tient en une phrase : **« on teste une règle simple, sans tricher sur le temps, et on dit honnêtement ce qu'on ne sait pas. »**

## Avant de commencer (2 minutes, la veille puis 5 minutes avant)

| Vérification | Comment | Si ça ne va pas |
|---|---|---|
| L'application démarre | `python -m streamlit run app.py` (actif SPY) | Passer au PDF de repli, voir plus bas |
| Les données sont en cache | Le bandeau « Données issues du CACHE » s'affiche sans réseau, c'est normal et honnête | Cliquer une fois sur « Mettre à jour les données » avec le réseau, la veille |
| Le diaporama s'ouvre | `Projet9_Presentation.pptx`, mode présentateur | Exporter en PDF la veille |
| Le PDF de repli est ouvert dans un onglet | `Projet9_Repli_demo.pdf` (8 pages, une par étape) | Le régénérer : `python soutenance/build_soutenance.py` |
| La fiche d'une page est imprimée | `Projet9_Fiche_1page.pdf` | L'imprimer, ou la montrer à l'écran |

Conseil : ne pas cliquer sur « Mettre à jour » **pendant** la démonstration. Un téléchargement peut échouer ou changer les chiffres affichés, et il n'apporte rien de plus au propos que la page Traçabilité.

## Les 8 étapes (5 min 00 au total)

Chaque étape correspond à une page du PDF de repli, dans le même ordre. L'adresse indiquée s'ouvre directement sur la bonne page ; `http://localhost:8501` est l'adresse par défaut de l'application.

| # | Minutage | Page de l'application | Ce qu'on montre | Ce qu'on dit (en une ou deux phrases) |
|---|---|---|---|---|
| 1 | 0:00 → 0:30 | Données › Hypothèses | Le tableau des hypothèses et leur statut | « Chaque paramètre est une hypothèse que je saisis, aucune n'est une donnée de marché. Le projet est éducatif. » |
| 2 | 0:30 → 1:15 | Données › Traçabilité | Le journal des téléchargements ; le bandeau de provenance | « Chaque téléchargement est journalisé. Sans réseau, l'outil le dit : il affiche le cache, il ne fait pas semblant. » |
| 3 | 1:15 → 1:45 | Signal › Z-score | Les seuils −2 (entrée), −0,5 (sortie), −4 (stop) | « Le z-score mesure l'écart à la moyenne en écarts-types. On entre quand il passe sous −2. » |
| 4 | 1:45 → 2:15 | Signal › Positions | L'exposition, décalée d'une barre | « Le signal de la barre *t* n'agit qu'en *t+1* : c'est la protection contre le biais d'anticipation. » |
| 5 | 2:15 → 2:45 | Résultat › Capital | SPY, Test : 36 transactions, 84,1 % net, perte max. −10,5 % | « Voici la situation de départ, hors échantillon, après frais. » |
| 6 | 2:45 → 3:30 | Résultat › Capital, fenêtre 40 jours | Même page après avoir réglé la fenêtre à 40 : 17 transactions, 35,6 % net | « Je change une seule hypothèse et le résultat est divisé par plus de deux. Le résultat dépend fortement des hypothèses. » |
| 7 | 3:30 → 4:15 | Analyse › Réglage vs Test | La comparaison avec l'achat-conservation (+179,9 % pour SPY) | « Le Test n'a pas servi à choisir les réglages. La stratégie fait moins que l'achat-conservation, avec une perte maximale plus faible. » |
| 8 | 4:15 → 5:00 | Analyse › Réglage vs Test, actif TLT | −7,3 % net quand le prix baisse de 39,6 % | « Sur TLT elle perd : le retour à la moyenne n'est pas une loi. 31 à 40 transactions, c'est trop peu pour conclure : instructif, pas concluant. » |

Adresses directes (si l'on ne veut pas cliquer) :

- étape 6 : `http://localhost:8501/?nav_groupe=Résultat&nav_page=Capital&hyp_fenetre=40`
- étape 8 : `http://localhost:8501/?nav_groupe=Analyse&nav_page=Réglage%20vs%20Test&ticker=TLT`

Pour revenir aux réglages par défaut : bouton « Rétablir les valeurs par défaut » de la barre latérale.

## Si quelque chose tombe

| Panne | Réaction | Ce qu'il faut dire |
|---|---|---|
| Pas de réseau | Rien à faire : l'application fonctionne avec le cache et le signale | « C'est exactement le comportement prévu : données du cache, signalées. » |
| L'application ne démarre pas ou se fige | Ouvrir `Projet9_Repli_demo.pdf` et suivre la même page numérotée | « Ce sont des captures réelles de l'application, prises avec les données du 2026-12-05. » |
| Un chiffre affiché diffère de celui de la fiche | Ne pas le corriger à l'oral : lire le chiffre affiché et préciser sa date | « Les résultats sont datés ; une collecte plus récente peut les modifier (REVISION.md, question 31). » |
| Question hors sujet ou trop technique | Revenir à la phrase clé de l'étape | « Je ne le sais pas / je ne l'ai pas mesuré » est une bonne réponse (REVISION.md §7) |

## Après la démonstration : les 3 questions les plus probables

1. *Pourquoi le Test ne sert-il pas à choisir les paramètres ?* Pour éviter le surajustement : choisir sur ce qu'on évalue donnerait un résultat trop flatteur.
2. *Pourquoi un décalage d'une barre ?* Pour ne pas utiliser l'information de *t* afin de gagner le rendement de *t*.
3. *Est-ce rentable ?* Ne pas répondre « oui » : *« 84,1 % net sur le Test de SPY, moins que l'achat-conservation, sur 36 transactions ; le résultat est instructif, pas concluant. »*

Pour s'entraîner à toutes les questions (46 réponses modèles dans REVISION.md §6) : `python soutenance/repetition.py` pose 10 questions au hasard, minute votre réponse à voix haute et affiche la réponse modèle. Options : `--section H` (une section), `--nombre 20`, `--liste`.

## Documents de la soutenance

| Document | Fichier | Usage |
|---|---|---|
| Diaporama (17 diapositives + 8 annexes, notes de l'orateur) | `Projet9_Presentation.pptx` | Support de présentation |
| Fiche d'une page | `Projet9_Fiche_1page.pdf` | Affiche ou aide-mémoire : question, méthode, résultat, limites |
| Repli de la démonstration | `Projet9_Repli_demo.pdf` | À ouvrir si l'application ou le réseau tombe |
| Fiche de révision | `REVISION.md` | Concepts, formules, chiffres, 46 questions-réponses |
| Rapport | `Projet9_Rapport_fin_annee.pdf` | Document de fond |

Régénération : `python soutenance/build_soutenance.py` (fiche et repli ; Edge ou Chrome requis) et `node soutenance/capture_repli.js` (captures ; l'application doit tourner, adresse par `APP_URL`).
