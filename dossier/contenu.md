<div class="cover">
<div class="kicker">Dossier de présentation à l'enseignant</div>
<h1 class="coverh">Projet 9 — Trading par retour à la moyenne</h1>
<div class="sub">Conception de l'outil et de son interface : menu, méthodes, formules, visualisations et glossaire</div>
<table class="meta">
<tr><td>Date de rédaction</td><td>5 décembre 2026 ; <b>mise à jour le 11 décembre 2026</b> (phases 7 à 18, version 1.1.0 : voir le chapitre 7)</td></tr>
<tr><td>Auteur</td><td>{{auteur}}</td></tr>
<tr><td>Code décrit</td><td>dossier <code>Projet9_RetourMoyenne</code> (Streamlit, <code>yfinance</code> 1.8.0, version 1.1.0 ; 420 tests pytest passés le 2026-12-11)</td></tr>
</table>
<div class="warn">Projet éducatif d'analyse historique. Ce document ne constitue pas un conseil en investissement : une performance passée ne garantit pas les performances futures.</div>
<div class="legend-box">
<b>Légende des statuts utilisée dans ce dossier</b><br>
<span class="b fait">Fait</span> exécuté ou observé dans le code ·
<span class="b choix">Choix</span> méthodologique ·
<span class="b hyp">Hypothèse</span> saisie ·
<span class="b av">À vérifier</span> non contrôlé · <span class="b non">Non implémenté</span>
</div>
</div>

{{pb}}

# Résumé exécutif

**Objectif.** Étudier, sur cinq ETF américains cotés en USD (SPY, QQQ, IWM, GLD, TLT), une stratégie de retour à la moyenne fondée sur le z-score du prix, et fournir un outil interactif qui rend visibles les données, les hypothèses, les signaux et leurs limites.

**Ce qui existe** <span class="b fait">Fait</span>

- Une application Streamlit : barre latérale (actif, période, mise à jour, hypothèses) et dix-sept pages réparties en cinq groupes (navigation à deux niveaux, liens directs), avec un bandeau d'état des données toujours visible.
- Une collecte Yahoo Finance avec cache disque, statut explicite (`a_jour`, `cache`, `aucune`) et journal de traçabilité.
- Un moteur causal : indicateurs glissants, signal à la clôture de *t*, exécution en *t+1* (décalage appliqué une seule fois), coûts sur le turnover, capital net, drawdown.
- Une séparation chronologique Réglage/Test (70/30) et une optimisation limitée au Réglage.
- Trois pages d'analyse et d'aide : *Régimes* (performance par volatilité × tendance), *Contrôles* (contrôles de cohérence et suite pytest lancés à la demande), *Aide et sources* (guide, glossaire de 50 termes, limites, sources).
- Une page *Robustesse* : carte de sensibilité sur le Réglage, coût d'équilibre, exécution à l'ouverture suivante, performance par année, univers élargi à 20 ETF avec correction de Bonferroni, scénarios de coût d'emprunt.
- Une page *Diagnostic* : exposant de Hurst, test de Dickey-Fuller augmenté et demi-vie par actif et par période, rendement après un signal, taille de position par cible de volatilité, paires et cointégration (QQQ / SPY).
- Une introduction guidée en quatre étapes, qui mène à un premier résultat hors échantillon (passable à tout moment, sans donnée personnelle).
- Une exploration des résultats (phase 4) : zoom sur une transaction cliquée, rendements mensuels, Sharpe glissant, cinq pires pertes avec dates et durées, histogramme des résultats par transaction, page *Scénarios* (deux jeux d'hypothèses A et B côte à côte, écarts en points sur le Réglage et le Test), lien partageable (hypothèses dans l'URL), exports CSV et fiche PDF d'une page, quiz de révision tiré de `REVISION.md`.
- Une chaîne d'ingénierie (phase 5) : intégration continue (`ruff`, `mypy`, `pytest` avec couverture), tests par propriétés sur la causalité, dépendances épinglées, `Dockerfile`, source de secours Stooq (prix non ajustés), version 1.0.0 et journal des modifications.
- 322 tests pytest, tous passés le 2026-12-09 ; un carnet exécuté sans erreur.
- **Mise à jour du 2026-12-11 (phases 7 à 18, version 1.1.0)** <span class="b fait">Fait</span> : neuf analyses supplémentaires (règles de signal, portefeuille multi-actifs, coût dépendant de la volatilité, filtre de tendance, règles de sortie, coupure Réglage / Test, ordre des transactions, pires jours du marché), l'aide et les limites mises en cohérence, `mypy` sur 28 modules, un test d'honnêteté sur les textes affichés ; 420 tests passés le 2026-12-11, couverture de 94,5 %. Voir le chapitre 7.

**Résultats observés** (paramètres par défaut, long seulement, exécutés le 2026-12-05 sur des données réelles Yahoo allant jusqu'au 2026-12-04) <span class="b fait">Fait</span>

| | Réglage (2005-01-03 → 2020-05-05) | Test (2020-05-06 → 2026-12-04) |
|---|---|---|
| SPY, rendement net | 72,5 % (75 transactions) | 84,1 % (36 transactions) |
| SPY, Sharpe / drawdown max | 0,20 / −23,7 % | 0,86 / −10,5 % |
| SPY, achat-conservation | — | +179,9 % |
| TLT, rendement net | 4,1 % | −7,3 % (drawdown −24,7 %) |

**Lecture prudente.** La stratégie n'est exposée qu'environ 12–23 % du temps : comparer son rendement brut à celui d'un achat-conservation n'est pas équitable. Le nombre de transactions du Test (31 à 40 selon l'actif) est trop faible pour conclure statistiquement. Sur TLT (prix en baisse de 39,6 % sur le Test), la stratégie perd 7,3 % ; l'explication par la tendance est plausible mais les diagnostics de la page *Diagnostic* ne la confirment pas. Les résultats sont sensibles aux hypothèses (fenêtre, seuil, frais, exécution).

**Écarts avec le menu envisagé.** Les dix entrées envisagées existent désormais : *Accueil* et *Données* sont réalisés par le bandeau d'état, la barre latérale et la page *Traçabilité* (pas de page dédiée) ; *Régimes*, *Contrôles* et *Aide et sources* sont des pages. Écarts restants : la coupure Réglage/Test se règle par une part et non par une date, les transactions n'ont pas de filtre, et les contrôles ne tournent qu'à la demande.

**Limites principales.** Données Yahoo non officielles et ajustées rétroactivement ; exécution supposée à la clôture du signal (hypothèse optimiste, comparée à l'ouverture suivante dans la page *Robustesse*) ; pas de financement du levier ni d'impôts, coût d'emprunt seulement par scénarios ; cinq ETF (vingt dans la page *Robustesse*) ; significativité testée face à un timing aléatoire, par bootstrap et par walk-forward (page *Significativité*), avec une correction de Bonferroni seulement entre actifs. Les analyses ajoutées depuis (chapitre 7) ont leurs propres limites, résumées au chapitre 8.

{{pb}}

# 1. Menu et navigation de l'interface

## 1.1 Structure réelle

L'application a **deux zones de navigation**, lues dans le code (`app.py`) <span class="b fait">Fait</span> :

1. **Barre latérale**, toujours présente : choix de l'actif, date de début du téléchargement, bouton *Mettre à jour les données*, quatorze réglages d'hypothèses, et (une fois les données chargées) le curseur *Période analysée*.
2. **Bandeau d'état** puis **une navigation à deux niveaux : cinq groupes (*Signal*, *Résultat*, *Analyse*, *Données*, *Contrôle et aide*) et dix-sept pages** (*Prix · Z-score · Positions · Capital · Drawdown · Transactions · Régimes · Réglage vs Test · Scénarios · Significativité · Robustesse · Diagnostic · Comparaison actifs · Traçabilité · Hypothèses · Contrôles · Aide et sources*), avec fil d'Ariane, boutons précédent/suivant et liens directs (`?nav_groupe=…&nav_page=…`).

Logique de navigation : l'utilisateur choisit un actif, met à jour (ou lit le cache), règle les hypothèses dans la barre latérale, puis parcourt les groupes du signal vers le résultat (*Signal*, *Résultat*), l'analyse conditionnelle et la validation (*Analyse*), la traçabilité (*Données*) et enfin l'auto-vérification et l'aide (*Contrôle et aide*). Tout est dans un seul script ; la page courante est conservée dans l'état de session et dans l'URL, et seule la page ouverte exécute son contenu.

## 1.2 Correspondance avec le menu envisagé dans la consigne

| Entrée envisagée | Ce qui existe réellement | Écart |
|---|---|---|
| Accueil | Bandeau d'état au-dessus des pages : statut vert « à jour » ou orange « cache », série, devise, dernière barre, récupération UTC, dernière cotation, nombre de barres, dates de séparation | Pas de page dédiée |
| Données | Bouton de mise à jour et date de début (barre latérale) ; page *Traçabilité* | La fréquence est fixe (quotidienne) ; la fin de période n'est pas réglable |
| Hypothèses | Widgets de la barre latérale + page *Hypothèses* (tableau avec statut) | Aucun |
| Signaux | Pages *Prix*, *Z-score*, *Positions* | Aucun |
| Backtest | Pages *Capital* (courbe, rendements mensuels, Sharpe glissant) et *Drawdown* (cinq pires épisodes) ; métriques dans *Réglage vs Test* ; comparaison de deux jeux d'hypothèses dans *Scénarios* | Les métriques annualisées ne sont pas dans la page *Capital* |
| Réglage / Test | Page *Réglage vs Test* | La coupure se règle par la **part** de Réglage (50–90 %), pas par une date ; critère d'optimisation fixe (Sharpe) |
| Transactions | Page *Transactions* (graphique, distribution, tableau cliquable avec zoom) | Pas de filtres ; gain moyen et perte moyenne non affichés (taux de gain dans *Réglage vs Test*) |
| Régimes | Page *Régimes* : performance par volatilité × tendance, transactions par régime à l'entrée | Seuils réglables dans la page, non dans la barre latérale ; seuils arbitraires |
| Contrôles | Page *Contrôles* : 16 contrôles de cohérence sur la configuration courante et bouton de lancement de la suite pytest | Exécutés **à la demande** (rien n'est affiché comme vérifié avant le clic) ; pas de réglage propre |
| Aide et sources | Page *Aide et sources* : guide des pages, quiz de révision (questions de `REVISION.md`), glossaire filtrable (41 termes, formules), limites, contenu de `Sources.md` ; légende « Lecture » sous chaque graphique | Glossaire et limites dupliqués entre l'application et ce dossier : risque de divergence |

La page *Comparaison actifs* n'était pas prévue dans la consigne ; elle a été ajoutée pour comparer les cinq actifs en cache.

## 1.3 Détail de chaque élément

**Cache et recalcul.** Deux niveaux existent <span class="b fait">Fait</span> : (1) un **cache disque** des prix par actif (`data/cache/*.csv` + `.json`), mis à jour seulement après un téléchargement valide ; (2) l'état de session Streamlit (`st.session_state`) qui garde le dernier résultat de mise à jour de chaque actif. Il n'y a **pas** de `st.cache_data` : indicateurs, backtests et découpage Réglage/Test sont **recalculés à chaque interaction** avec la barre latérale ; en revanche, seule la **page ouverte** exécute son contenu (la comparaison des actifs, par exemple, ne tourne que sur sa page). Mesure sur les données réelles de SPY (`AppTest`, 6 interactions, deux séries) : environ 0,76 s par interaction avec les 13 onglets de l'ancienne navigation rendus, environ 0,28 s depuis que seule la page ouverte s'exécute.

{{long}}

| Élément | Objectif | Ce que l'utilisateur voit | Ce qu'il peut modifier | Recalculé à chaque interaction | Mis en cache |
|---|---|---|---|---|---|
| Bandeau d'état | Dire si les données sont fraîches | Statut, série `Adj Close`, devise, dernière barre, récupération UTC, dernière cotation (ou « heure de cotation non disponible »), nombre de barres, rapport de nettoyage, dates Réglage/Test | Rien (le bouton est dans la barre latérale) | Lecture des métadonnées | Prix et métadonnées sur disque |
| Prix | Voir prix, moyenne mobile, bandes, entrées/sorties | Courbes et marqueurs, ligne Réglage &#124; Test | Fenêtre, seuil d'entrée (largeur des bandes), mode, période | Indicateurs et backtest complet | Prix en cache disque |
| Z-score | Voir les seuils | z avec seuils d'entrée, de sortie, de stop | Seuils, stop, fenêtre | Idem | Idem |
| Positions | Voir l'exposition réellement tenue | Exposition au cours du temps | Décalage (1 ou 2 barres), mode, levier | Idem | Idem |
| Capital | Voir la valeur nette du portefeuille, ses rendements mensuels et la stabilité du Sharpe | Trois onglets : courbe (Réglage, Test raccordé, référence achat-conservation), carte thermique des rendements mensuels, Sharpe glissant sur 252 jours | Frais, slippage, capital, part Réglage/Test ; période de la carte thermique | Deux backtests (Réglage, Test) et la référence, **mis en cache** | Résultats des backtests (`st.cache_data`) et prix en cache disque |
| Drawdown | Voir les pertes depuis le sommet | Drawdown Réglage et Test ; les cinq pires épisodes (plus haut, creux, reprise, profondeur, durées) | Période du tableau | Idem | Idem |
| Transactions | Voir et explorer le résultat par trade | Trois onglets : graphique, histogramme des résultats, tableau (dates, prix de référence, rendement brut/net, résultat, raison de sortie, statut) avec zoom sur la ligne cliquée | Les hypothèses ci-dessus ; la ligne sélectionnée | Extraction des transactions (backtest mis en cache) | Idem |
| Régimes | Voir si la stratégie dépend du contexte de marché | Graphique et tableaux : jours, jours exposés et rendement net cumulé par régime ; transactions par régime à l'entrée ; avertissement si moins de 30 jours exposés | Fenêtre de volatilité (5–60), fenêtre de tendance (20–250), seuil de tendance (1–15 %) ; plus toutes les hypothèses | Classement des régimes et agrégations (calcul léger) | Non |
| Réglage vs Test | Comparer et avertir | Tableau de métriques, référence, avertissement si moins de 30 transactions de Test ; optimisation en option | Part Réglage, hypothèses ; bouton de grille | Métriques ; la grille seulement au clic (18 combinaisons évaluées sur le Réglage) | Idem |
| Scénarios | Mesurer l'effet d'une hypothèse | Tableau A / B / écart (B − A) sur le Réglage et sur le Test, cartes de synthèse, courbes de capital du Test, lectures calculées | Neuf hypothèses de B ; bouton « Copier A dans B » | Deux évaluations (A et B) | Résultat de B (`st.cache_data`) |
| Comparaison actifs | Comparer les 5 actifs | Métriques de Test pour chaque actif en cache, avec les hypothèses courantes | Hypothèses | Un backtest par actif en cache (le filtre de dates ne s'applique pas) | Cache disque de chaque actif |
| Traçabilité | Auditer les téléchargements | Contenu de `data/trace.csv` | Rien | Relecture du fichier | Fichier journal |
| Hypothèses | Séparer hypothèses et données | Tableau Paramètre / Valeur courante / Justification / Statut | Rien (les valeurs viennent de la barre latérale) | Reconstruit avec les valeurs courantes | Non |
| Contrôles | Vérifier la cohérence de la configuration courante | 16 contrôles (données, non-anticipation, alignement, coûts, capital, Réglage/Test) avec statut OK, ÉCHEC ou non applicable ; sortie brute de pytest | Rien ; deux boutons : exécuter les contrôles, lancer pytest | **Seulement au clic** (relance des backtests ; pytest dans un sous-processus) | Dernier résultat en `st.session_state` avec la configuration testée ; signalé « obsolète » si elle change |
| Aide et sources | Documenter l'outil | Guide des pages, glossaire de 50 termes filtrable (formules LaTeX), limites, contenu de `Sources.md` | Filtre du glossaire | Filtre uniquement | Non |

{{/long}}

**Contrôles exécutés le 2026-12-05** <span class="b fait">Fait</span> : sur les données réelles en cache des cinq actifs (hypothèses par défaut), la page Contrôles a donné 16 contrôles OK et 0 échec pour chacun (exécution via `AppTest`, pas par clic dans un navigateur). La suite pytest lancée par `controles.lancer_pytest()` a renvoyé 110 tests passés en 40 s (exécution du 2026-12-05). Des tests vérifient aussi que chaque contrôle **détecte** une erreur injectée (décalage oublié, frais qui améliorent le résultat, drawdown incohérent, transactions qui ne reconstituent pas le capital, donnée invalide). Sur les données réelles de SPY, la page Régimes signale par exemple le régime « vol. basse / tendance » comme non fiable (2 jours exposés seulement).

**Audit ergonomique** <span class="b fait">Fait</span> : une revue heuristique de Nielsen (lecture du code et captures réelles, sans test avec des utilisateurs) a donné une note moyenne de 3,3 sur 5. Cinq corrections ont été appliquées et testées (15 tests) : bouton « Rétablir les valeurs par défaut », messages d'erreur en langage clair avec détail technique à part et bouton « Réessayer », formats français (« 5 516 », « 72,5 % »), rapport de nettoyage en phrase, hypothèses regroupées en trois volets avec info-bulles. Limite : les curseurs et champs numériques suivent la langue du navigateur et gardent le point décimal.

**Introduction guidée** <span class="b fait">Fait</span> : un bandeau en quatre étapes (actif, données, premier résultat, essai d'un réglage) mène l'utilisateur à lire un résultat hors échantillon et à comprendre pourquoi s'en méfier. Elle ne collecte aucune donnée personnelle, se passe à tout moment et se rejoue depuis la page « Aide et sources ». Les chiffres affichés sont calculés sur les données chargées ; sans données, aucun résultat n'est montré.

**Navigation à deux niveaux** <span class="b fait">Fait</span> : cinq groupes et dix-sept pages, liens directs, boutons précédent/suivant ; seule la page ouverte s'exécute. Mesure `AppTest` sur les données réelles de SPY : environ 0,76 s par interaction avec les 13 onglets de l'ancienne navigation rendus, environ 0,28 s depuis que seule la page ouverte s'exécute (la page *Comparaison actifs*, qui calcule les cinq actifs, reste plus lente quand on l'ouvre). Comportement vérifié dans un navigateur réel (11 contrôles sur 11 : clic, URL, rechargement, bouton précédent, URL invalides, précédent/suivant, largeur de 700 px). Limites : la mesure vient d'`AppTest` et non d'un navigateur ; à 700 px de large, deux horodatages du bandeau sont tronqués.

**Diagnostic** <span class="b fait">Fait</span> : page *Diagnostic* (module `meanrev/diagnostic.py`), trois onglets. Sur les 10 séries (5 actifs × Réglage et Test), le test de racine unitaire n'est rejeté pour aucune, l'exposant de Hurst ne sort jamais de l'intervalle d'une marche aléatoire, la demi-vie médiane est de 599 jours (fenêtre : 20 jours) ; SPY et TLT reçoivent le même verdict. Cible de volatilité : SPY, Test, 84,1 % en taille fixe contre 66,3 % à 15 % de cible (Sharpe 0,86 contre 0,88, perte maximale −10,5 % contre −7,5 %). Paire QQQ / SPY : cointégration non établie (Engle-Granger −1,56 pour un seuil de −3,34), 0 paire sur 10 cointégrée. Limites : estimations bruitées sur des séries courtes, descriptives et non prédictives ; valeurs critiques de MacKinnon (2010) recopiées dans le code et vérifiées par simulation.

**Exploration des résultats (phase 4)** <span class="b fait">Fait</span> : zoom sur une transaction (clic sur la case d'une ligne), rendements mensuels, Sharpe glissant, cinq pires pertes, histogramme, page *Scénarios*, lien partageable, exports CSV et PDF, quiz. Mesure `AppTest` sur les données réelles de SPY (deux passages) : un changement de page passe d'une médiane de 0,38 s à environ 0,24 s grâce au cache des backtests ; le premier chargement (~2,6 s) ne change pas. Un défaut de la phase 3 a été corrigé au passage : cinq formules LaTeX du glossaire contenaient des caractères de contrôle (échappements mal interprétés) et s'affichaient mal. Audit d'accessibilité partiel <span class="b fait">Fait</span> : navigation au clavier, focus, langue de la page, contrastes (trois couleurs corrigées : pastille « ouverte », courbe de référence, contour des champs), textes alternatifs ; <span class="b non">Non implémenté</span> : test avec un lecteur d'écran et audit WCAG complet.

**Ingénierie et livraison (phase 5)** <span class="b fait">Fait</span> : `ruff` et `mypy` (seize modules) sans erreur, 302 tests (322 avec la phase 6) dont six par propriétés (`hypothesis`) sur la causalité, couverture de 92 % de `meanrev/`, `requirements.lock` testé dans un environnement propre, CI GitHub Actions, `Dockerfile`, version 1.0.0 ; CI exécutée avec succès sur GitHub (Ubuntu, Python 3.11, 302 tests à cette date, 2026-12-09), après correction d'une erreur de syntaxe du premier envoi. <span class="b non">Non implémenté</span> en pratique : la source de secours Stooq (une vérification de navigateur JavaScript est servie aux clients automatiques le 2026-12-09 ; elle n'est pas contournée). <span class="b av">À vérifier</span> : la construction de l'image Docker (Docker absent de la machine de développement).

{{pb}}

# 2. Choix de conception

## 2.1 Interface : une application Python unique

| Critère | Streamlit (Python unique) | Python + Power BI |
|---|---|---|
| Simplicité | Un langage, un dépôt, pas d'export | Deux outils, fichiers intermédiaires à maintenir |
| Déploiement | `streamlit run` ; hébergement possible | Fichier .pbix, service ou passerelle pour partager |
| Actualisation | Bouton dans l'application, état visible | Actualisation planifiée de fichiers |
| Maintenance | Code testable (`AppTest`) | Mesures DAX hors de la suite de tests |

<span class="b choix">Choix</span> **Streamlit**, car aucune contrainte Power BI n'est indiquée, que le bouton de mise à jour et le bandeau d'état s'intègrent directement et que l'interface est testable automatiquement. <span class="b non">Non implémenté</span> : aucun fichier Power BI n'est fourni et aucun rafraîchissement Power BI n'est revendiqué.

## 2.2 Architecture modulaire

| Module | Rôle | Dépend de |
|---|---|---|
| `meanrev/config.py` | Univers, `Params`, tableau des hypothèses avec statuts | — |
| `meanrev/data.py` | Collecte Yahoo, nettoyage, cache, journal | `config` |
| `meanrev/engine.py` | Indicateurs, machine à états, décalage, coûts, transactions, drawdown | `config` |
| `meanrev/metrics.py` | Métriques, découpage Réglage/Test, référence, optimisation | `config`, `engine` |
| `meanrev/viz.py` | Figures Plotly (aucun calcul) | — |
| `meanrev/regimes.py` | Classement causal des régimes ; performance et transactions par régime | `engine` |
| `meanrev/controles.py` | Contrôles de cohérence sur la configuration courante ; lancement de pytest | `config`, `engine`, `metrics` |
| `meanrev/navigation.py` | Groupes et pages, validation des liens directs, page précédente et suivante | — |
| `meanrev/aide.py` | Texte de la page Aide : guide, glossaire, limites | `config`, `navigation` |
| `app.py` | Interface et assemblage | tous |

Séparation voulue : un module de calcul (`engine`, `metrics`) ne connaît ni Streamlit ni Plotly ; il peut donc être testé sans interface. Au 2026-12-08, 119 tests pytest couvraient (420 au 2026-12-11, voir le chapitre 7) `data`, `engine`, `metrics`, `regimes`, `controles`, `navigation`, les lectures de tableaux (`lecture`), l'application, son ergonomie et son introduction guidée.

## 2.3 Erreurs et cache lors d'un échec de téléchargement

Séquence de `data.mettre_a_jour` <span class="b fait">Fait</span> :

1. Tentative de téléchargement. Une exception, une réponse vide ou une devise différente de l'USD lève une erreur.
2. En cas de succès : nettoyage, **écriture atomique** du cache (fichier temporaire puis remplacement), statut `a_jour`, ligne dans `trace.csv`.
3. En cas d'échec : le cache n'a pas été touché. S'il existe, il est relu avec le statut `cache` et le message d'erreur ; sinon le statut est `aucune`. Dans les deux cas, une ligne d'échec est journalisée.

| Statut | Signification | Affichage |
|---|---|---|
| `a_jour` | Téléchargement réussi lors de cette session | Bandeau vert, horodatage UTC de récupération |
| `cache` | Échec, ou lecture du cache sans mise à jour demandée | Bandeau orange avec le motif |
| `aucune` | Aucun téléchargement valide et aucun cache | Message d'erreur, arrêt de l'affichage |

Tests correspondants (exécutés) : `test_echec_conserve_le_cache_et_le_signale`, `test_reponse_vide_ne_remplace_pas_le_cache`, `test_echec_sans_cache`, `test_devise_inattendue_refusee`, `test_app_depuis_le_cache_ne_pretend_pas_etre_a_jour`.

## 2.4 Prévention de la fuite temporelle

- **Indicateurs causaux** <span class="b fait">Fait</span> : moyenne et écart-type sur les N dernières barres, barre du jour incluse, sans aucune observation postérieure ; fenêtre incomplète ou écart-type nul donnent `NaN`, donc aucun signal.
- **Exécution en t+1** <span class="b choix">Choix</span> : l'état calculé à la clôture de *t* n'agit qu'en *t+1* ; le décalage est appliqué **une seule fois**, dans `appliquer_decalage`. Avec 1 barre, le rendement gagné entre *t* et *t+1* utilise le signal de *t*, donc l'exécution est supposée au prix de clôture de *t* (<span class="b hyp">Hypothèse</span> **optimiste**). L'option « 2 barres » mesure la sensibilité.
- **Tests exécutés** : `test_signal_en_t_pas_applique_au_rendement_de_t`, `test_decalage_deux_est_un_cran_plus_tard`, `test_alignement_positions_rendements_calcul_manuel`, `test_indicateurs_causaux_futur_sans_effet`.
- **Entrée par franchissement** : l'entrée exige que z franchisse le seuil (&#124;z&#124; passe au-delà) ; cela évite de rouvrir une position juste après un stop tant que z reste extrême. Il n'y a pas de retournement direct : une position inverse exige d'abord un état flat.

## 2.5 Séparation Réglage / Test

- Coupure **chronologique** à 70 % de l'historique (jamais de mélange aléatoire) ; dates affichées dans l'interface : Réglage 2005-01-03 → 2020-05-05, Test 2020-05-06 → 2026-12-04 pour les cinq actifs.
- Le Test est initialisé avec les observations antérieures pour remplir les fenêtres glissantes, **sans** compter leurs rendements et sans position héritée.
- L'optimisation (`optimiser_sur_reglage`) coupe elle-même les données à la fin du Réglage : le Test lui est inaccessible. Critère fixé à l'avance : Sharpe net sur le Réglage, avec au moins 10 transactions. Test exécuté : `test_reglage_independant_du_test`.

**Limites honnêtes de cette règle.** La règle « le Test ne sert jamais à choisir les paramètres » est ici une **discipline de l'utilisateur**, que l'interface n'impose pas : la page *Réglage vs Test* et la page *Comparaison actifs* affichent les métriques de Test, et rien n'empêche de bouger un curseur en les regardant. De plus, l'analyse de sensibilité du rapport (fenêtre 40, seuil 2,5, frais ×4, décalage 2, long/short) a été calculée **sur le Test à titre descriptif** ; aucun paramètre n'a été modifié ensuite, mais ces scénarios ne doivent pas servir à choisir de nouveaux paramètres. Enfin, Bailey et coll. (2017) jugent un simple échantillon de validation insuffisant face au surajustement : la séparation réduit le risque sans l'éliminer.

{{land}}

# 3. Mind map du projet

{{img:mindmap.png|Mind map Mermaid (sources dans diagrammes/mindmap.mmd). Huit branches ; profondeur maximale de quatre niveaux par branche.|wide}}

Lecture : les branches « Menu de l'interface » et « Choix de conception » décrivent l'outil ; « Méthodes et formules », « Données et traçabilité » et « Validation Réglage / Test » décrivent le calcul ; « Visualisations », « Livrables » et « Sources » décrivent ce qui est remis et comment c'est étayé.

{{/land}}

{{land}}

# 4. Diagramme explicatif : parcours des données

{{img:flux.png|Parcours des données (Mermaid, diagrammes/flux.mmd). Traits pleins : flux de données ; pointillés : influence des paramètres ou contrôle.|wide flux}}

**Légende.** Jaune : entrée utilisateur ou donnée externe. Bleu : calcul. Rouge : contrôle. Vert : sortie.

**Points à retenir.**

- Les paramètres utilisateur n'influencent que les indicateurs, le signal et les coûts ; ils ne modifient jamais les données téléchargées.
- Le statut du cache est transmis séparément à l'interface (trait pointillé) : l'état des données est donc affiché même si les calculs réussissent.
- Les tests automatiques (119 au 2026-12-08, 420 au 2026-12-11) vérifient le décalage, les coûts et la courbe de capital sur données synthétiques ; la page Contrôles les relance à la demande (sous-processus) et y ajoute 16 contrôles sur les données réelles chargées.
- Les flèches entre phases relient des blocs entiers ; l'ordre détaillé à l'intérieur de chaque phase suit exactement la chaîne Yahoo Finance → cache → nettoyage → indicateurs → signal → décalage → position → rendement brut → coûts → rendement net → capital → métriques → interface.

{{/land}}

# 5. Visualisations

**Toutes les figures de cette section sont calculées sur des données fictives de démonstration** (prix simulé avec graine fixe, trois phases : volatilité faible, forte, puis dérive haussière), avec le moteur réel du projet et les hypothèses par défaut. Elles illustrent la lecture des vues ; **elles ne représentent aucun résultat de marché** et aucun chiffre qu'elles contiennent ne doit être cité comme performance. Le code est dans `dossier/figures.py` (annexe). Dans l'application, les mêmes vues sont produites par `meanrev/viz.py` sur les données réelles.

## 5.1 Prix et bandes de Bollinger

{{img:fig_prix.png|Prix fictif, moyenne mobile et bandes (extrait de 350 barres)}}

| Rubrique | Contenu |
|---|---|
| Objectif | Repérer les écarts du prix par rapport à sa moyenne récente et visualiser les entrées et sorties |
| Données | Prix ajusté `Adj Close` ; moyenne et écart-type glissants (fenêtre 20, jour inclus) ; transactions du backtest |
| Axes, unités, période | Abscisse : date de jour de bourse ; ordonnée : prix ajusté en USD (réel) ; période : celle de l'analyse (extrait ici) |
| Interprétation | Un prix sous la bande basse est un écart extrême ; le signal d'entrée suppose un retour vers la moyenne. Triangle : première barre exposée ; croix : première barre à nouveau hors marché |
| Limites | Dans l'application, la largeur des bandes suit le seuil d'entrée (2,0 par défaut), pas une valeur indépendante ; la série ajustée est recalculée par Yahoo à chaque dividende ; un écart extrême n'annonce pas forcément un retour (tendance) |

## 5.2 Z-score avec seuils

{{img:fig_z.png|Z-score fictif et seuils d'entrée, de sortie et de stop (extrait)}}

| Rubrique | Contenu |
|---|---|
| Objectif | Montrer sur une échelle sans unité quand les règles se déclenchent |
| Données | z = (prix − moyenne) / écart-type glissant ; seuils des hypothèses |
| Axes, unités, période | Ordonnée : écarts-types, sans unité ; z vide pendant l'échauffement (19 premières barres) et si l'écart-type est nul |
| Interprétation | Entrée long au franchissement de −2 ; sortie quand &#124;z&#124; redevient ≤ 0,5 ; stop si z ≤ −4 ; la ligne +2 n'agit qu'en mode long/short |
| Limites | z suppose une dispersion stable : en régime de forte volatilité, un &#124;z&#124; élevé est plus fréquent ; le z du prix (et non du rendement) est sensible aux tendances |

## 5.3 Positions détenues

{{img:fig_positions.png|Exposition fictive détenue (extrait)}}

| Rubrique | Contenu |
|---|---|
| Objectif | Montrer quand le capital est réellement exposé, après le décalage |
| Données | Exposition = état de *t−1* × levier |
| Axes, unités, période | Ordonnée : multiple du capital (1 = 100 % long ; négatif = short, mode long/short) |
| Interprétation | Les créneaux sont toujours **postérieurs** aux signaux d'une barre ; la durée maximale (20 jours par défaut) borne leur largeur |
| Limites | Pas de position partielle ni de dimensionnement par le risque ; levier au-delà de 1 sans coût de financement modélisé |

## 5.4 Courbe de capital nette, Réglage / Test

{{img:fig_capital.png|Capital net fictif : Réglage, puis Test raccordé, et référence achat-conservation}}

| Rubrique | Contenu |
|---|---|
| Objectif | Voir la valeur du portefeuille après coûts et séparer la partie Test hors échantillon |
| Données | Rendement net = exposition × rendement − turnover × (frais + slippage) ; capital initial 10 000 USD (hypothèse) |
| Axes, unités, période | Ordonnée : capital en USD ; ligne verticale : début du Test ; le Test est un backtest distinct, raccordé à la fin du Réglage pour la lisibilité |
| Interprétation | Seule la partie Test est une évaluation non biaisée par le choix des paramètres. Pointillés : achat-conservation (un seul coût d'entrée) |
| Limites | Comparer le capital de la stratégie (exposée une fraction du temps) à celui d'un achat-conservation ne mesure pas le rendement par unité de risque ; peu de transactions donnent des courbes en escalier peu informatives |

## 5.5 Drawdown

{{img:fig_drawdown.png|Drawdown fictif de la courbe nette, Réglage et Test}}

| Rubrique | Contenu |
|---|---|
| Objectif | Mesurer la profondeur et la durée des pertes depuis le dernier sommet |
| Données | DD<sub>t</sub> = capital<sub>t</sub> / max(capital<sub>s≤t</sub>) − 1, sur la courbe **nette** |
| Axes, unités, période | Ordonnée : pourcentage ≤ 0 ; chaque période repart de son propre sommet |
| Interprétation | Le minimum de la courbe est la perte maximale cumulée |
| Limites | Dépend du chemin et de la période choisie ; un drawdown faible sur peu de transactions ne garantit rien |

## 5.6 Résultats par transaction

{{img:fig_trades.png|Résultat net fictif par transaction clôturée}}

| Rubrique | Contenu |
|---|---|
| Objectif | Voir la distribution des gains et pertes individuels |
| Données | Résultat net = capital avant entrée × rendement net composé de la transaction (frais et slippage inclus) |
| Axes, unités, période | Ordonnée : USD ; abscisse : date d'entrée |
| Interprétation | Un taux de gain élevé avec quelques grosses pertes est un profil typique du retour à la moyenne : les stops et la durée maximale en limitent le coût |
| Limites | Prix d'entrée et de sortie = prix de référence (clôture du signal), pas des exécutions réelles ; les transactions ouvertes sont exclues du graphique |

## 5.7 Régimes de marché

{{img:fig_regimes.png|Rendement net cumulé fictif par régime (volatilité / tendance) ; barres grises : moins de 30 jours exposés}}

| Rubrique | Contenu |
|---|---|
| Objectif | Montrer dans quels contextes le retour à la moyenne fonctionne ou échoue, et combien de jours exposés étayent chaque conclusion |
| Données | Régimes connus à la clôture précédente et associés au rendement du lendemain : volatilité haute si l'écart-type des rendements sur 20 jours dépasse sa médiane **causale** (expansive) ; « tendance » si le prix s'écarte de plus de 5 % de sa moyenne sur 100 jours, sinon « range » (<span class="b hyp">hypothèse</span> : seuils arbitraires, réglables dans la page Régimes) |
| Axes, unités, période | Ordonnée : rendement net cumulé (composé) en % sur la période analysée ; texte : jours observés et jours exposés dans chaque régime |
| Interprétation | Comparer les contributions et surtout le nombre de jours exposés : un régime peu exposé ne permet aucune conclusion (barre grise, avertissement affiché) |
| Limites | Seuils non justifiés statistiquement ; régimes définis sur la même série que celle tradée ; la période analysée inclut le Réglage et le Test ; un petit nombre de transactions par régime donne des estimations très instables |

{{pb}}

# 6. Glossaire des concepts clés

Les formules sont celles du code (`meanrev/engine.py` et `meanrev/metrics.py`) sauf mention contraire. *N* : fenêtre (20 par défaut) ; *n* : nombre de barres ; *P<sub>t</sub>* : prix ajusté de la barre *t* ; *e<sub>t</sub>* : exposition.

{{long}}

| Concept | Définition | Formule ou statut |
|---|---|---|
| Rendement simple | Variation relative du prix d'une barre à la suivante. Utilisé partout dans le code. | r<sub>t</sub> = P<sub>t</sub> / P<sub>t−1</sub> − 1 |
| Rendement logarithmique | Logarithme du rapport de deux prix ; additif dans le temps. **Non utilisé** dans le code. | ln(P<sub>t</sub> / P<sub>t−1</sub>) |
| Moyenne mobile | Moyenne des N derniers prix, barre du jour incluse ; décrit le niveau « normal » récent. | MM<sub>t</sub> = (1/N) Σ<sub>i=0..N−1</sub> P<sub>t−i</sub> |
| Écart-type glissant | Dispersion des N derniers prix autour de leur moyenne (estimateur non biaisé, `ddof=1`). | s<sub>t</sub> = √[ Σ (P<sub>t−i</sub> − MM<sub>t</sub>)² / (N−1) ] |
| Z-score | Distance du prix à sa moyenne mobile, en écarts-types ; sans unité. Vide si s<sub>t</sub> = 0 ou fenêtre incomplète. | z<sub>t</sub> = (P<sub>t</sub> − MM<sub>t</sub>) / s<sub>t</sub> |
| Bandes de Bollinger | Enveloppe autour de la moyenne mobile, à ± k écarts-types. Dans l'application k = seuil d'entrée. | MM<sub>t</sub> ± k · s<sub>t</sub> |
| Fuite temporelle | Utilisation, dans un calcul, d'une information qui n'était pas connue à la date du signal ; elle gonfle artificiellement les résultats. | Prévenue par fenêtres causales et décalage ; testée |
| Décalage d'exécution | Délai entre le calcul du signal (clôture de *t*) et la prise de position effective (*t+1*). | e<sub>t</sub> = état<sub>t−d</sub> × levier, d = 1 par défaut |
| Turnover | Quantité d'exposition échangée à une barre ; un aller-retour complet vaut 2. | &#124;e<sub>t</sub> − e<sub>t−1</sub>&#124; |
| Rendement net | Rendement de la stratégie après frais et slippage ; plafonné à −100 %. | r<sub>net,t</sub> = e<sub>t</sub> · r<sub>t</sub> − turnover<sub>t</sub> · (frais + slippage) / 10 000 |
| Courbe de capital | Valeur du portefeuille à partir du capital initial, par composition des rendements nets. | C<sub>t</sub> = C<sub>0</sub> · Π (1 + r<sub>net,s</sub>) |
| Drawdown | Baisse relative de la courbe de capital depuis son plus haut précédent. | DD<sub>t</sub> = C<sub>t</sub> / max<sub>s≤t</sub> C<sub>s</sub> − 1 |
| Perte maximale cumulée | Plus forte baisse observée entre un sommet et un creux (*maximum drawdown*). | min<sub>t</sub> DD<sub>t</sub> |
| Résultat par transaction | Gain ou perte d'une transaction, coûts d'entrée et de sortie inclus, en devise. | capital avant entrée × (Π(1 + r<sub>net</sub>) − 1) |
| Taux de réussite | Part des transactions de résultat net strictement positif ; sans transaction, la valeur est non calculable (« n/d »). | nb(résultat > 0) / nb(transactions) |
| CAGR | Rendement annualisé composé, sur la base de 252 barres par an. | (C<sub>fin</sub> / C<sub>0</sub>)<sup>252/n</sup> − 1 |
| Volatilité annualisée | Écart-type des rendements nets quotidiens, ramené à l'année. | s(r<sub>net</sub>) · √252 |
| Ratio de Sharpe | Rendement excédentaire par unité de volatilité, annualisé ; non calculable si la volatilité est nulle. | (moy(r<sub>net</sub>) − r<sub>f,j</sub>) / s(r<sub>net</sub>) · √252, avec r<sub>f,j</sub> = (1 + r<sub>f</sub>)<sup>1/252</sup> − 1 |
| Exposition | Part du capital investie (négative si short). Le « temps exposé » est la part des barres où elle est non nulle. | e<sub>t</sub> ; temps exposé = moy(e<sub>t</sub> ≠ 0) |
| Séparation Réglage / Test | Découpage chronologique : le Réglage sert à examiner ou choisir les paramètres, le Test (hors échantillon) à évaluer la performance finale. | Coupure à 70 % par défaut |
| Surajustement | Paramètres ou règles qui épousent le bruit de l'échantillon et se généralisent mal ; le risque croît avec le nombre d'essais. | Voir Bailey et coll. (2014, 2017) |
| Biais du backtest | Écart systématique entre le backtest et la réalité : fuite temporelle, exécution optimiste, coûts sous-estimés, sélection a posteriori, données révisées. | Atténué, non éliminé |
| Régime de marché | Contexte durable (volatilité, tendance) dans lequel le comportement des prix diffère. Dans l'application : volatilité haute/basse × tendance/range, seuils réglables et non justifiés statistiquement. | Voir 5.7 |
| Valeur p | Probabilité d'obtenir un résultat au moins aussi bon si l'hypothèse « dates d'entrée au hasard » était vraie. Une petite valeur dit que le hasard explique mal le résultat ; elle ne dit ni que la stratégie est rentable ni qu'elle le restera. | Plancher 1/(tirages + 1) |
| Bootstrap par blocs | Reconstitution d'historiques plausibles en retirant au hasard des blocs de jours consécutifs ; l'intervalle obtenu mesure l'incertitude d'échantillonnage du rendement ou du Sharpe. | Blocs de 20 jours (hypothèse saisie) |
| Walk-forward | Validation répétée : choisir les réglages sur une fenêtre passée, les évaluer sur la fenêtre suivante, puis faire glisser les deux. Montre si un résultat hors échantillon est stable. | Réglage 1 260 jours, test 252 jours |
| Exposition égale | Référence d'achat-conservation réduite à la même part de temps investi que la stratégie : elle sépare le choix des dates de la quantité de marché détenue. | w × rendement de l'actif |
| Carte de sensibilité | Tableau coloré du Sharpe sur le Réglage pour plusieurs fenêtres et seuils d'entrée. Un plateau est rassurant ; une case isolée parmi des voisines faibles est suspecte. | 30 combinaisons, Réglage seulement |
| Coût d'équilibre | Coût de transaction (points de base par unité échangée) pour lequel le rendement net s'annule ou rejoint une référence. Marge de sécurité observée, pas prévision. | Bissection sur le rendement net |
| Exécution à l'ouverture | Variante où le signal de la clôture *t* est exécuté au prix d'ouverture de *t+1* ; la position tenue subit l'écart de nuit. | (1 + e·nuit) × (1 + e·jour) − 1 |
| Correction de Bonferroni | Quand on teste *m* actifs, on exige une valeur p inférieure à 5 % / *m*. Prudente : suppose des tests indépendants. | 0,05 / 20 = 0,0025 |
| Cache | Copie locale des dernières données valides, relue quand le téléchargement échoue. Ici : fichiers CSV et JSON dans `data/cache/`. | Statut `cache` affiché |
| Horodatage de barre | Date du jour de bourse d'une barre quotidienne (minuit, fuseau de la bourse). Ce n'est **pas** une heure de cotation en temps réel. | Heure de cotation fournie séparément par Yahoo, sinon « non disponible » |
| Règle de signal | Façon de mesurer l'écart du prix qui déclenche les entrées. Le z-score est la règle de base ; « acheter la baisse » (rendement sur 5 jours rapporté à la volatilité) et le z robuste lui sont comparés avec les mêmes seuils, stops et coûts. Aucune règle gagnante n'est désignée. | Voir 7 (phase 7) |
| Z robuste (médiane) | Variante du z-score qui remplace la moyenne par la médiane et l'écart-type par l'écart absolu médian de la fenêtre : un jour extrême la déforme moins. | (P<sub>t</sub> − médiane<sub>N</sub>) / (1,4826 · MAD<sub>N</sub>) |
| Portefeuille équipondéré | La stratégie tourne sur chaque actif séparément ; chaque jour, le rendement du portefeuille est la moyenne des rendements nets des actifs. Aucun coût de rééquilibrage n'est ajouté. | r<sub>pf,t</sub> = (1/n) Σ r<sub>net,i,t</sub> |
| Coût dépendant de la volatilité | Scénario où le coût par unité échangée monte avec la volatilité quotidienne connue la veille. Le facteur est une valeur de scénario, jamais une mesure : aucune donnée d'écart acheteur-vendeur n'est disponible. | c<sub>t</sub> = c<sub>base</sub> + k · σ<sub>t−1</sub> · 10 000 |
| Filtre de tendance | Condition ajoutée aux entrées : un achat n'est permis que si le prix de clôture est au-dessus de sa moyenne mobile (50, 100 ou 200 jours) ; il retire des entrées, pas des sorties. Fenêtres fixées d'avance. | Voir 7 (phase 14) |
| Règle de sortie | Ce qui ferme une position : retour du z-score vers la moyenne, stop sur z, stop de perte, durée maximale. Un garde-fou jamais déclenché sur l'échantillon ne change aucun chiffre, ce qui ne prouve pas qu'il est inutile. | Voir 7 (phase 15) |
| Coupure Réglage / Test | Date qui sépare le Réglage du Test. La comparaison ne fait varier que cette date (parts de 50 à 80 %) ; les Tests se chevauchent : ce n'est pas de la confirmation indépendante. | Voir 7 (phase 16) |
| Ordre des transactions | Les mêmes transactions réarrangées au hasard : le rendement total ne change pas, mais la perte maximale et la série de pertes consécutives, si. Ne borne pas le risque futur. | Voir 7 (phase 17) |
| Pires jours du marché | Les jours où l'actif a le plus baissé sur la période, avec l'exposition détenue ce jour-là. Constat sur le passé, pas un test de krach futur. | Voir 7 (phase 18) |

{{/long}}

{{pb}}

# 7. Analyses ajoutées après le 5 décembre (phases 7 à 18)

Les chapitres 1 à 6 décrivent l'application telle qu'elle était à la rédaction initiale (5 décembre 2026). Ce chapitre résume ce qui a été ajouté ensuite, jusqu'à la version 1.1.0 (11 décembre 2026). Les sujets des phases 7 à 18 n'étaient pas définis par la consigne : ils ont été **choisis par l'auteur du code** <span class="b choix">Choix</span>. Aucune de ces analyses ne change le calcul de base : les options ajoutées au moteur (`score`, `tendance`) sont sans effet quand elles reproduisent la règle de base, ce que des tests d'équivalence vérifient <span class="b fait">Fait</span>.

**Lecture des chiffres.** Mesurés les 2026-12-10 et 2026-12-11 sur le cache de SPY (jusqu'au 2026-12-09), hypothèses par défaut, long seulement, période Test (2020-05-08 → 2026-12-09) sauf mention contraire ; ils ne sont pas comparables terme à terme avec ceux du résumé (autre date de fin : l'achat-conservation du Test y est de +179,9 %, contre +170,8 % ici). Ce sont des constats sur **un actif et une période** : aucun ne désigne un réglage, une règle ou un filtre à retenir.

{{long}}

| Phase | Analyse (où la trouver) | Question posée | Constat sur SPY | Limite |
|---|---|---|---|---|
| 7 | **Règles de signal** (Robustesse) | Le z-score fait-il mieux que des déclencheurs plus simples ? | Test : z-score 84,1 % net (36 transactions, p ≈ 0,002) ; « acheter la baisse » 14,2 % (12 transactions, p ≈ 0,050) ; z robuste 19,0 % (16 transactions, p ≈ 0,056) | Les seuils ont été pensés pour le z-score |
| 8 | **Portefeuille équipondéré** (Comparaison actifs) | Que donne la stratégie sur les cinq ETF combinés ? | Test commun (2020-05-06 → 2026-12-04) : stratégie +39,8 % (Sharpe 0,52, perte maximale −6,7 %) ; achat-conservation équipondéré +105,0 % (Sharpe 0,72, perte maximale −25,5 %) ; corrélation moyenne des rendements de la stratégie 0,27 | Pas de coût de rééquilibrage ; quatre ETF sur cinq sont américains |
| 9 | **Coût dépendant de la volatilité** (Robustesse › Coûts) | Que devient le résultat si le coût monte avec la volatilité ? | Facteur de 0 à 0,20 : coût moyen de 7,0 à 28,9 points de base, Sharpe du Test de 0,86 à 0,59 | Le facteur est un scénario : aucun écart acheteur-vendeur mesuré |
| 14 | **Filtre de tendance** (Robustesse) | Éviter d'acheter une baisse qui s'installe améliore-t-il le résultat ? | Sans filtre : 84,1 % (36 transactions) ; tendance 200 jours : 44,5 % (25) ; 100 jours : 34,7 % (17) ; 50 jours : 10,4 % (5) | Un filtre retire des transactions : moins de fiabilité statistique ; fenêtres non optimisées |
| 15 | **Règles de sortie** (Robustesse) | Que valent la durée maximale et les stops ? | Test : retirer tous les garde-fous donne le même résultat que la base (aucun ne s'est déclenché) ; durée de 10 jours : 75,5 %. Réglage : sans stop de perte, 30,8 % net contre 72,5 % et perte maximale −30,9 % contre −23,7 % | Un garde-fou jamais déclenché n'est pas pour autant inutile |
| 16 | **Coupure Réglage / Test** (Robustesse) | Le résultat dépend-il de la date de coupure ? | Rendement net du Test pour 50, 60, 70, 80 % de Réglage : 92,9 %, 68,6 %, 84,1 %, 40,7 % ; achat-conservation de la même période : 322,9 %, 204,4 %, 170,8 %, 95,3 % | Les Tests se chevauchent et utilisent les mêmes données |
| 17 | **Ordre des transactions** (Significativité) | Et si les mêmes transactions étaient arrivées dans un autre ordre ? | 36 transactions : perte maximale −2,4 % dans l'ordre réel, −4,1 % pour le cas défavorable (5 % des tirages) ; 17,9 % des ordres aléatoires sont plus sévères ; plus longue série perdante 1 (95 % des tirages : jusqu'à 2) | Courbe à la clôture des transactions seulement (la perte maximale journalière du Test est de −10,5 %) ; ne borne pas le risque futur |
| 18 | **Pires jours du marché** (Drawdown) | Que faisait la stratégie les jours où l'actif chutait le plus ? | Test : pire jour −5,9 %, exposée 3 jours sur 10, effet cumulé −36,8 % (actif) contre −12,9 % (stratégie). Réglage : pire jour −10,9 % (2020-03-16, exposée) ; −57,6 % contre −23,2 % | Dix jours passés d'un seul actif : pas un test de krach |

{{/long}}

**Ce que ces constats permettent de dire, et de ne pas dire.** Le résultat du Test reste positif pour les quatre coupures de la phase 16 mais inférieur à l'achat-conservation de la même période : la stratégie n'est exposée que peu de temps. Le filtre de tendance et les règles de signal alternatives font moins bien que la règle de base **sur cet actif et cette période** ; cela ne prouve pas que la règle de base est « la bonne » (elle a été choisie avant, les autres ont été comparées avec ses seuils). Les garde-fous de sortie ne se sont jamais déclenchés sur le Test mais le stop de perte a joué un rôle sur le Réglage (sans lui, 30,8 % net au lieu de 72,5 %) ; les épisodes de marché concernés n'ont pas été identifiés.

**Ingénierie associée (phases 10 à 13, 19, 20)** <span class="b fait">Fait</span> : glossaire et limites de l'aide mis en cohérence avec chaque analyse (50 termes, 16 limites) ; `mypy` sur les 28 modules de calcul et d'affichage ; un test qui refuse les promesses de gain dans les textes affichés (détection par motifs, donc non exhaustive) ; seuil de couverture de 90 % en intégration continue (94,5 % mesurés le 2026-12-11) ; 420 tests ; captures du guide remises à jour ; version 1.1.0 (balise `v1.1.0`). Deux documents complémentaires décrivent ces analyses page par page : le *guide d'utilisation* (46 pages) et le *catalogue des fonctionnalités* (31 pages).

{{pb}}

# 8. Limites et décisions restant à confirmer

**Limites des données Yahoo** : données non officielles ; l'historique ajusté peut être recalculé à chaque dividende ou split ; la dernière barre peut être provisoire en séance ; pas d'heure de cotation dans les barres quotidiennes ; disponibilité non garantie. Ces points influencent la série `Adj Close`, donc les signaux et les rendements de toutes les vues. Seul le premier fait (usage prévu de `yfinance`) est confirmé par une source citée ; les autres relèvent de la connaissance générale (voir Sources).

**Limites de la méthode** : exécution supposée à la clôture du signal (hypothèse optimiste, comparée à l'ouverture suivante : effet de −23 à +15 points selon l'actif) ; pas de financement du levier, d'impôts ni d'intérêts sur le cash, coût d'emprunt des shorts seulement par scénarios ; taux sans risque fixe ; ETF américains seulement (cinq, puis vingt dans la page *Robustesse*, corrélés) ; significativité limitée au test face au hasard, au bootstrap par blocs et au walk-forward de la page *Significativité* (un test par actif ; Bonferroni seulement entre actifs, page *Robustesse*) ; nombre de transactions du Test faible (31 à 40) ; le régime 2020–2026 est particulier.

**Limites de l'outil** : pas de filtres sur les transactions ; seuils de régimes arbitraires ; Test visible pendant le réglage (discipline non imposée) ; les contrôles ne tournent qu'à la demande et ne couvrent que la configuration courante (ils ne prouvent pas l'absence de toute erreur) ; glossaire et sources dupliqués entre l'application et le dossier ; recalcul complet à chaque interaction, non chronométré ; rendu de l'interface vérifié par `AppTest` seulement, **pas dans un navigateur réel**.

**Limites des analyses ajoutées (chapitre 7)** : seuils pensés pour le z-score (règles de signal) ; portefeuille sans coût de rééquilibrage, quatre ETF sur cinq américains ; facteur de volatilité du coût = scénario, sans donnée d'écart acheteur-vendeur ni de données intrajournalières ; filtre de tendance et garde-fous : moins de transactions ou garde-fou jamais déclenché, donc peu d'information ; Tests de coupures différentes chevauchants ; ordre des transactions et pires jours : constats sur le passé, pas des bornes de risque. Sous le seuil de 30 transactions, les comparaisons sont fragiles.

**Décisions à confirmer avec l'enseignant** : (1) les seuils de régimes par défaut (20 jours, 100 jours, 5 %) conviennent-ils, ou faut-il les justifier ? (2) l'univers de cinq ETF et la coupure 70/30 conviennent-ils ? (3) faut-il masquer les métriques de Test tant que les paramètres ne sont pas figés ? (4) un fichier Power BI est-il attendu ?

{{pb}}

# 9. Sources

{{include:Sources.md}}

## Outils utilisés pour produire ce dossier

| Réf. | Outil | URL | Statut |
|---|---|---|---|
| O1 | Mermaid CLI (`mmdc`), version 11.12.0 | https://github.com/mermaid-js/mermaid-cli | Installé et exécuté localement (npm) : <span class="b fait">Fait</span>. Page web **non consultée**, <span class="b av">à vérifier</span>. |
| O2 | Mermaid (syntaxe `mindmap` et `flowchart`) | https://mermaid.js.org | Non consultée, <span class="b av">à vérifier</span> |
| O3 | matplotlib 3.11.2 | https://matplotlib.org | Installé et exécuté localement. Page web non consultée, <span class="b av">à vérifier</span> |
| O4 | Microsoft Edge 158 (mode headless, impression PDF) | — | Utilisé localement pour le rendu des diagrammes et du PDF |

# 10. Annexe : régénérer les figures et le PDF

## 10.1 Dépendances et commandes

```
pip install -r requirements-dev.txt      # exécution + tests + génération des documents (matplotlib, markdown, ...)
cd dossier/tools && npm install @mermaid-js/mermaid-cli@11.12.0   # fournit mmdc (Node requis)
python dossier/build_dossier.py           # figures, diagrammes, PDF
```

## 10.2 Convertir les blocs Mermaid en image

Les sources sont `dossier/diagrammes/mindmap.mmd` et `flux.mmd`. Commande utilisée (Windows ; le fichier `tools/puppeteer-config.json` indique à Puppeteer d'utiliser Edge installé plutôt que de télécharger Chromium) :

```
tools/node_modules/.bin/mmdc -p tools/puppeteer-config.json -i diagrammes/flux.mmd -o build/flux.png -w 1400 -s 2 -b white
```

L'option `-o` accepte aussi `.svg` ou `.pdf`. Le script `build_dossier.py` appelle `mmdc` pour les deux diagrammes, puis référence les PNG dans le HTML d'où Edge produit le PDF.

## 10.3 Étapes non exécutées ou limitées dans cet environnement

- Le PDF final n'a pas été relu page par page dans un lecteur PDF : seuls le nombre de pages, le texte extrait et des captures du HTML source ont été contrôlés.
- L'interface a été ouverte dans un navigateur réel (Edge piloté par Puppeteer) pour les captures du guide d'utilisation, mais sans test avec des utilisateurs ; les pages sont par ailleurs exécutées via `AppTest` ; aucun fichier Power BI.
- Pas de relecture du site officiel de Mermaid, de Mermaid CLI ni de matplotlib (statut « à vérifier »).
- Les textes intégraux des articles payants cités dans les sources n'ont pas été lus.

## 10.4 Correspondance sections du dossier ↔ exigences

| Exigence de la mission | Section |
|---|---|
| Détail du menu et logique de navigation | 1 |
| Choix de conception (interface, architecture, erreurs, fuite temporelle, Réglage/Test) | 2 |
| Mind map Mermaid, huit branches | 3 |
| Diagramme du parcours des données avec légende | 4 |
| Visualisations : objectif, données, axes, interprétation, limites, code | 5 et annexe 10.5 |
| Méthodes, formules et glossaire des 25 concepts | 2.4, 5, 6 |
| Limites et décisions à confirmer | 8 |
| Sources avec statuts et dates | 9 |
| Analyses ajoutées après le 5 décembre (phases 7 à 18) | 7 |
| Instructions de régénération | 10 |

## 10.5 Code des figures (`dossier/figures.py`)

Données fictives de démonstration ; moteur réel du projet.

{{code:figures.py}}
