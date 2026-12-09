# Introduction générale

## Contexte

Les marchés financiers produisent des séries de prix que l'on cherche à exploiter par des règles systématiques. L'une des plus anciennes repose sur le *retour à la moyenne* : lorsqu'un prix s'écarte fortement de son niveau récent, il tendrait à y revenir. Cette idée, intuitive et facile à programmer, est aussi l'une des plus faciles à surestimer : un backtest mal construit la confirme presque toujours, par fuite d'information, oubli des coûts ou choix des paramètres sur les données mêmes qui servent à conclure.

Le présent projet de fin d'année est un projet **éducatif** d'analyse historique. Il ne constitue en aucun cas un conseil en investissement : une performance passée ne garantit pas les performances futures.

## Problématique

La question posée est la suivante : *une règle mécanique de retour à la moyenne, appliquée à cinq fonds indiciels cotés (ETF) américains, produit-elle un résultat exploitable après coûts et hors échantillon, et comment concevoir l'évaluation pour que la réponse soit honnête ?*

La seconde moitié de la question compte autant que la première. Le projet cherche moins à démontrer qu'une stratégie « marche » qu'à fournir une chaîne de calcul dans laquelle chaque chiffre est traçable, chaque hypothèse visible et chaque limite déclarée.

## Objectifs

Le projet poursuit quatre objectifs :

1. concevoir un outil reproductible couvrant la collecte des données, le nettoyage, le calcul des signaux, le backtest, les métriques et l'interface ;
2. éviter les erreurs classiques du backtest : fuite temporelle, frais oubliés, paramètres choisis sur les données de test ;
3. rendre visibles les hypothèses et les limites, afin que chaque résultat soit lisible et contestable ;
4. fournir des supports d'explication : application, carnet exécuté, diaporama et présent rapport.

## Démarche et organisation du rapport

Le travail a suivi six étapes imposées par le cahier des charges : cadrage, collecte et traçabilité des données, moteur de calcul causal, validation statistique, interface et visualisations, finalisation. Les affirmations issues de l'exécution du code sont distinguées des choix méthodologiques et des hypothèses saisies ; ce qui n'a pas été vérifié est signalé comme tel.

Le rapport est organisé en six chapitres. Le chapitre 1 présente le cadre et l'état de l'art. Le chapitre 2 décrit les données et le cadrage. Le chapitre 3 expose la conception et les méthodes. Le chapitre 4 décrit la réalisation de l'outil. Le chapitre 5 présente la validation et les résultats. Le chapitre 6 discute les résultats et leurs limites. Une conclusion générale et des perspectives closent le document.

# Chapitre 1 — Cadre du projet et état de l'art

## 1.1 Cahier des charges

Le cahier des charges définit six étapes ; chacune a une réalisation vérifiable dans le code et au moins un contrôle ({{ref:etapes}}).

{{tab:etapes|Les six étapes du cahier des charges et leur réalisation}}

| Étape | Exigence principale | Réalisation | Contrôle |
| --- | --- | --- | --- |
| 1. Cadrage | Actifs, période, tableau des hypothèses, choix d'interface | `config.py`, matrice de décision | Hypothèses affichées avec leur statut |
| 2. Données | Collecte, cache, horodatages séparés, traçabilité | `data.py`, journal `trace.csv` | 8 tests (cache conservé après échec) |
| 3. Moteur | Indicateurs sans fuite, décalage t+1, coûts, drawdown | `engine.py` | 18 tests (décalage, frais, alignement) |
| 4. Validation | Séparation Réglage/Test, optimisation sur le Réglage | `metrics.py` | Test d'indépendance du Test |
| 5. Interface | Filtres, bandeau d'état, graphiques expliqués | `app.py`, `viz.py` | Tests d'interface (`AppTest`) |
| 6. Finalisation | Modularité, sources, rapport, démonstration | README, `Sources.md`, carnet, diaporama | Carnet exécuté sans erreur |

Trois règles ont guidé l'ensemble : ne rien inventer (données, horodatages, résultats, références) ; ne jamais déclarer un test réussi sans l'avoir exécuté ; signaler toute hypothèse plutôt que la modifier en silence.

## 1.2 Le retour à la moyenne en finance

L'hypothèse de retour à la moyenne des prix d'actions a été étudiée notamment par Poterba et Summers (1988), qui examinent les preuves et leurs implications sur des données américaines et internationales. Les auteurs montrent que les tests fondés sur les rapports de variance sont parmi les plus puissants pour détecter ce phénomène, tout en ayant peu de puissance contre les principales alternatives intéressantes à la marche aléatoire, et discutent deux explications : des rendements requis variables dans le temps et des écarts durables aux valeurs fondamentales.

La robustesse de ces preuves a ensuite été discutée : Kim, Nelson et Startz (1988) soutiennent que l'évidence de retour à la moyenne est nettement plus faible que celle rapportée initialement. Ce dernier document n'a pas été lu en texte intégral dans le cadre du projet ; il est cité d'après son résumé et doit être vérifié avant tout usage comme argument central.

Ce débat justifie la posture adoptée : le retour à la moyenne est traité ici comme une **hypothèse à tester**, jamais comme un fait acquis.

## 1.3 Écarts normalisés et bandes de Bollinger

La mesure retenue pour détecter un « écart extrême » est le *z-score* du prix, c'est-à-dire sa distance à la moyenne mobile exprimée en écarts-types. Cette mesure est la base des bandes de Bollinger, décrites par Bollinger (2001) : une enveloppe située à plus ou moins *k* écarts-types autour de la moyenne mobile. Dans l'application, *k* est égal au seuil d'entrée, ce qui rend les bandes directement lisibles comme le déclencheur du signal.

## 1.4 Évaluer un backtest : surajustement et métriques

Bailey, Borwein, López de Prado et Zhu (2014) montrent qu'il est facile d'obtenir une performance élevée en essayant un nombre modeste de configurations, et que ce nombre est rarement divulgué. Bailey et coll. (2017) proposent une mesure de la probabilité de surajustement et jugent les méthodes simples de type échantillon de validation peu fiables dans ce contexte. Ce second point est important pour le présent travail : la séparation Réglage/Test réduit le risque de surajustement, sans l'éliminer.

Les métriques utilisées sont classiques : le ratio de Sharpe (Sharpe, 1994) pour le rendement excédentaire par unité de volatilité, et la perte maximale cumulée (*maximum drawdown*) étudiée par Magdon-Ismail et Atiya (2004). Elles sont définies précisément au chapitre 3.

## 1.5 Positionnement du projet

Le projet n'apporte pas de nouveau résultat théorique. Sa contribution est d'ingénierie et de méthode : une chaîne complète, testée, dans laquelle les protections contre les biais usuels sont des composants vérifiables plutôt que des intentions.

# Chapitre 2 — Données et cadrage

## 2.1 Univers et période

L'univers est composé de cinq ETF liquides cotés en USD ({{ref:actifs}}). Ce choix couvre plusieurs classes d'actifs sans conversion de devise, ce qui évite de mélanger des conventions différentes. Il ne permet pas de généraliser à d'autres marchés ni à des actions individuelles.

{{tab:actifs|Univers étudié}}

| Actif | Description | Classe |
| --- | --- | --- |
| SPY | S&P 500, grandes capitalisations américaines | Actions |
| QQQ | Nasdaq-100, technologie américaine | Actions |
| IWM | Russell 2000, petites capitalisations | Actions |
| GLD | Or physique | Matières premières |
| TLT | Obligations du Trésor américain à 20 ans et plus | Obligations |

Les données sont des barres quotidiennes du 2005-01-03 au 2026-12-04, soit 5 516 barres par actif. L'accessibilité de Yahoo Finance pour ces actifs a été vérifiée le 2026-12-05.

## 2.2 Série de prix et devise

La série utilisée pour les signaux comme pour les rendements est `Adj Close`, ajustée des dividendes et des fractionnements, téléchargée avec `auto_adjust=False`. Le rendement calculé est donc un rendement total. Aucune série de convention différente n'est mélangée avec elle. La devise de cotation attendue est l'USD ; une devise différente est traitée comme une erreur de téléchargement.

## 2.3 Collecte, nettoyage et horodatages

La collecte utilise la bibliothèque `yfinance`. Le nettoyage convertit l'index en dates de jour de bourse, trie par ordre chronologique, supprime les doublons (en conservant la dernière observation) et retire les valeurs manquantes, infinies ou négatives, sans interpolation, car un prix inventé fausserait les rendements. Les sauts de plus de 40 % en un jour sont signalés mais jamais supprimés. Sur le téléchargement réel du 2026-12-05, aucune ligne n'a été retirée ni signalée pour les cinq actifs.

Trois informations temporelles sont enregistrées et affichées séparément : la date de la dernière barre quotidienne, l'horodatage de récupération en UTC et, seulement si la source la fournit, l'heure de dernière cotation. Pour des données quotidiennes, la dernière barre n'est pas une cotation en temps réel ; lorsque l'heure de cotation manque, l'interface l'indique plutôt que de la déduire.

## 2.4 Limites des données

Les données Yahoo Finance sont non officielles. Le dépôt de `yfinance` précise que l'outil n'est pas affilié à Yahoo et qu'il est destiné à la recherche et à l'éducation, l'API étant prévue pour un usage personnel. Par connaissance générale, non sourcée dans ce projet, l'historique ajusté peut être recalculé à chaque dividende ou fractionnement, et la dernière barre peut être provisoire en séance. Ces limites ont une conséquence concrète sur la reproductibilité, discutée en section 5.7.

## 2.5 Hypothèses saisies

Tous les paramètres qui ne viennent pas des données de marché sont des **hypothèses saisies**, à l'exception du décalage d'exécution d'une barre, imposé par le cahier des charges ({{ref:hypotheses}}). Leur statut est affiché dans l'application.

{{tab:hypotheses|Hypothèses retenues et leur statut}}

| Paramètre | Valeur retenue | Statut |
| --- | --- | --- |
| Fenêtre glissante | 20 jours, jour inclus | Hypothèse saisie |
| Seuil d'entrée | &#124;z&#124; ≥ 2,0, par franchissement | Hypothèse saisie |
| Seuil de sortie | &#124;z&#124; ≤ 0,5 | Hypothèse saisie |
| Stop | &#124;z&#124; ≥ 4 ou perte ≥ 10 % depuis l'entrée | Hypothèse saisie |
| Durée maximale | 20 jours | Hypothèse saisie |
| Mode | Long seulement (long/short en option) | Hypothèse saisie |
| Frais et slippage | 5 bps + 2 bps par unité échangée | Hypothèse saisie |
| Capital initial, levier | 10 000 USD, 1× | Hypothèse saisie |
| Part Réglage / Test | 70 % / 30 % | Hypothèse saisie |
| Taux sans risque (Sharpe) | 2 % annuel | Hypothèse saisie |
| Annualisation | 252 jours de bourse | Hypothèse saisie |
| Décalage d'exécution | 1 barre | Valeur fournie |

## 2.6 Choix de l'interface

Deux options ont été comparées avant toute implémentation : une application Python unique (Streamlit) et une chaîne Python alimentant Power BI ({{ref:interface}}). Streamlit a été retenu car aucune contrainte Power BI n'était indiquée, que le bouton de mise à jour et le bandeau d'état s'y intègrent directement et que l'interface est testable automatiquement. Aucun fichier Power BI n'est fourni et aucun rafraîchissement Power BI n'est revendiqué.

{{tab:interface|Matrice de décision pour l'interface}}

| Critère | Streamlit (Python unique) | Python + Power BI |
| --- | --- | --- |
| Simplicité | Un langage, un dépôt | Deux outils, fichiers à maintenir |
| Déploiement | Commande unique de lancement | Fichier .pbix, service ou passerelle |
| Actualisation | Bouton dans l'application | Actualisation planifiée de fichiers |
| Maintenance | Code testable (`AppTest`) | Mesures DAX hors des tests |

# Chapitre 3 — Conception et méthodes

## 3.1 Architecture modulaire

L'outil est découpé en modules de responsabilité unique ({{ref:arch}}). Les modules de calcul ne connaissent ni Streamlit ni Plotly, ce qui permet de les tester sans interface. Seul `app.py` dépend de Streamlit ; les autres modules lisent `config` pour les hypothèses.

{{fig:arch|fig_architecture.png|Architecture modulaire : une flèche signifie « utilise »}}

## 3.2 Parcours des données

Les données suivent un chemin linéaire, de la source à l'interface ({{ref:flux}}). Les paramètres de l'utilisateur n'influencent que les indicateurs, le signal et les coûts ; ils ne modifient jamais les données téléchargées. Le statut du cache est transmis séparément à l'interface, de sorte que l'état des données est affiché même lorsque les calculs réussissent.

{{fig:flux|fig_flux.png|Parcours des données, de Yahoo Finance à l'interface}}

*Lecture de la figure :* jaune, entrée ou donnée ; bleu, calcul ; rouge, contrôle ; vert, sortie. Les traits pleins sont des flux de données, les pointillés une influence des paramètres ou un contrôle.

## 3.3 Gestion des erreurs et du cache

Un échec de téléchargement ne supprime jamais les dernières données valides : le cache n'est réécrit, par remplacement d'un fichier temporaire, qu'après un téléchargement valide. Une réponse vide ou une devise inattendue est traitée comme un échec. L'interface n'affiche jamais des données en cache comme fraîchement actualisées ({{ref:statuts}}). Chaque tentative est journalisée : actif, période demandée, fréquence, nombre de lignes, dernière barre, devise, horodatages UTC, statut et erreur éventuelle.

{{tab:statuts|Statuts d'une mise à jour de données}}

| Statut | Signification | Affichage |
| --- | --- | --- |
| `a_jour` | Téléchargement réussi pendant la session | Bandeau vert, horodatage de récupération |
| `cache` | Échec, ou lecture du cache sans mise à jour demandée | Bandeau orange avec le motif en langage clair |
| `aucune` | Ni téléchargement valide, ni cache | Message d'erreur et bouton « Réessayer » |

## 3.4 Indicateurs causaux

Les indicateurs sont calculés sur une fenêtre de *N* = 20 barres qui inclut la barre du jour et n'utilise aucune observation postérieure. Le rendement simple d'une barre est donné par l'équation ({{ref:eq_r}}).

{{eq:eq_r|r_t = \frac{P_t}{P_{t-1}} - 1}}

La moyenne mobile et l'écart-type glissant (estimateur non biaisé) sont donnés par les équations ({{ref:eq_ma}}) et ({{ref:eq_s}}) ; le score normalisé, ou *z-score*, par l'équation ({{ref:eq_z}}).

{{eq:eq_ma|MM_t = \frac{1}{N}\sum_{i=0}^{N-1} P_{t-i}}}

{{eq:eq_s|s_t = \sqrt{\frac{\sum_{i=0}^{N-1}\left(P_{t-i}-MM_t\right)^2}{N-1}}}}

{{eq:eq_z|z_t = \frac{P_t - MM_t}{s_t}}}

Tant que la fenêtre est incomplète, ou que l'écart-type est nul, le z-score n'est pas défini et aucun signal n'est émis ; cela évite toute division par zéro et tout signal pendant l'échauffement.

## 3.5 Règles de trading

L'état voulu à la clôture de chaque barre (long, court ou sans position) suit cinq règles :

- **entrée par franchissement** : le z-score passe sous −2 (long) ; au-dessus de +2 en mode long/short. Le franchissement évite de rouvrir une position immédiatement après un stop tant que le z-score reste extrême ;
- **sortie** lorsque la valeur absolue du z-score redevient inférieure ou égale à 0,5 ;
- **stop** si la valeur absolue du z-score atteint 4, ou si la perte depuis l'entrée atteint 10 % ;
- **durée maximale** de 20 jours ; sortie également si la donnée devient indisponible ;
- **pas de retournement direct** : une position inverse exige d'abord un état sans position.

## 3.6 Décalage d'exécution et fuite temporelle

Un signal calculé à la clôture de *t* ne doit produire d'effet qu'en *t*+1. L'exposition en *t* est l'état voulu en *t*−*d*, multiplié par le levier *L* ({{ref:eq_e}}). Le décalage *d* vaut 1 par défaut.

{{eq:eq_e|e_t = a_{t-d} \times L, \qquad d = 1}}

Ici *a* désigne l'état voulu (−1, 0 ou +1). Ce décalage est appliqué **une seule fois**, à un seul endroit du code, et vérifié par des tests (section 5.1). Avec *d* = 1, le rendement gagné entre *t* et *t*+1 utilise le signal de *t* : l'exécution est donc supposée au prix de clôture du jour du signal, une hypothèse optimiste. L'option *d* = 2 permet d'en mesurer la sensibilité.

## 3.7 Positions, coûts et capital

Les coûts sont proportionnels à la quantité d'exposition échangée (le *turnover*) : une entrée et une sortie valent chacune une unité. Le rendement net d'une barre est donné par l'équation ({{ref:eq_net}}), où *c* est la somme des frais et du slippage en points de base. Il est plafonné à −100 %.

{{eq:eq_net|r^{net}_t = e_t \, r_t - \left|e_t - e_{t-1}\right| \cdot \frac{c}{10\,000}}}

La valeur du portefeuille et la baisse depuis son plus haut précédent sont définies par les équations ({{ref:eq_cap}}) et ({{ref:eq_dd}}). Le drawdown est calculé sur la courbe de capital **nette**, jamais sur le brut.

{{eq:eq_cap|C_t = C_0 \prod_{s \leq t}\left(1 + r^{net}_s\right)}}

{{eq:eq_dd|DD_t = \frac{C_t}{\max_{s \leq t} C_s} - 1}}

## 3.8 Métriques

Le rendement annualisé composé, la volatilité annualisée et le ratio de Sharpe sont définis par les équations ({{ref:eq_cagr}}), ({{ref:eq_vol}}) et ({{ref:eq_sharpe}}), avec 252 barres par an. Le taux sans risque quotidien est *r*<sub>f,j</sub> = (1 + *r*<sub>f</sub>)<sup>1/252</sup> − 1.

{{eq:eq_cagr|CAGR = \left(\frac{C_{fin}}{C_0}\right)^{252/n} - 1}}

{{eq:eq_vol|\sigma_{ann} = s\left(r^{net}\right)\sqrt{252}}}

{{eq:eq_sharpe|S = \frac{\overline{r^{net}} - r_{f,j}}{s\left(r^{net}\right)}\sqrt{252}}}

Une métrique impossible à calculer (volatilité nulle, aucune transaction) est affichée « n/d » plutôt qu'un zéro trompeur. Le résultat de chaque transaction est le capital avant l'entrée multiplié par le rendement net composé de la transaction, coûts d'entrée et de sortie inclus ; le taux de réussite est la part des transactions de résultat strictement positif.

## 3.9 Séparation Réglage/Test et optimisation

L'historique est découpé de façon **chronologique** : le Réglage (2005-01-03 → 2020-05-05, 70 %) sert à examiner les paramètres ; le Test (2020-05-06 → 2026-12-04, 30 %) est la seule évaluation hors échantillon. Le Test est initialisé avec les observations antérieures pour remplir les fenêtres glissantes, sans compter leurs rendements et sans position héritée du Réglage.

L'optimisation, lorsqu'elle est utilisée, porte sur une grille de 18 combinaisons (fenêtre de 10, 20 ou 40 jours ; seuil d'entrée de 1,5, 2 ou 2,5 ; seuil de sortie de 0 ou 0,5). Elle coupe elle-même les données à la fin du Réglage. Son critère, fixé à l'avance, est le Sharpe net avec au moins 10 transactions.

# Chapitre 4 — Réalisation

## 4.1 L'application

L'application Streamlit comporte une barre latérale (actif, mise à jour, quatorze hypothèses regroupées en trois volets, période analysée), un bandeau d'état toujours visible et une navigation à deux niveaux de dix-sept pages ({{ref:app}}, {{ref:pages}}). Le bandeau indique le statut des données, la série, la devise, la dernière barre, l'horodatage de récupération et la dernière cotation.

La navigation compte deux niveaux : cinq groupes, puis les pages de chaque groupe. La page courante est inscrite dans l'URL (`?nav_groupe=Analyse&nav_page=Régimes`) : un lien l'ouvre directement et le bouton précédent du navigateur fonctionne ; des boutons « précédent » et « suivant » parcourent les pages dans l'ordre de lecture. Seule la page ouverte exécute son contenu. Sur les données réelles de SPY, une interaction passe d'environ 0,76 s avec les treize onglets de l'ancienne navigation rendus à environ 0,28 s (mesure `AppTest`, six interactions, deux séries concordantes) ; le comportement a aussi été vérifié dans un navigateur réel (11 contrôles sur 11).

{{fig:app|app_prix.png|Capture réelle de l'application (SPY, données en cache)}}

{{tab:pages|Les dix-sept pages de l'application, par groupe}}

| Groupe | Pages | Rôle |
| --- | --- | --- |
| Signal | Prix, Z-score, Positions | Le signal : écart du prix à sa moyenne, seuils, exposition réellement tenue |
| Résultat | Capital, Drawdown, Transactions | Le résultat net : valeur du portefeuille, rendements mensuels et Sharpe glissant, cinq pires pertes, détail par transaction avec zoom |
| Analyse | Régimes, Réglage vs Test, Scénarios, Significativité, Robustesse, Diagnostic, Comparaison actifs | Performance par régime, comparaison hors échantillon et optimisation, comparaison de deux jeux d'hypothèses (A/B), test face au hasard, bootstrap, walk-forward, sensibilité, coûts, exécution à l'ouverture, sous-périodes, univers élargi, mémoire des prix (Hurst, ADF, demi-vie), taille de position, paires, métriques par actif |
| Données | Traçabilité, Hypothèses | Journal des téléchargements ; hypothèses avec leur statut |
| Contrôle et aide | Contrôles, Aide et sources | Contrôles de cohérence et tests à la demande ; guide, quiz de révision, glossaire de 41 termes, limites, sources |

## 4.2 Régimes de marché

La page *Régimes* classe chaque jour selon deux axes calculés sans fuite temporelle : une volatilité haute ou basse (l'écart-type des rendements sur 20 jours comparé à sa médiane calculée sur le seul passé) et une tendance ou un *range* (le prix s'écarte de plus de 5 % de sa moyenne sur 100 jours, ou non). Le régime observé à la clôture de la veille est associé au rendement du jour. Un régime comptant moins de 30 jours exposés est signalé comme trop fragile. Les seuils de 20 jours, 100 jours et 5 % sont des hypothèses arbitraires, non justifiées statistiquement.

## 4.3 Contrôles intégrés

Seize contrôles s'exécutent sur la configuration courante, uniquement à la demande : rien n'est présenté comme vérifié avant le clic, et le résultat est signalé « obsolète » dès que l'actif, la période ou une hypothèse change. Ils portent sur les données, la non-anticipation, l'alignement, les coûts, le capital et la séparation Réglage/Test. Chaque contrôle est éprouvé par un test qui lui injecte volontairement l'erreur qu'il doit détecter (décalage oublié, frais qui améliorent le résultat, drawdown incohérent, transactions qui ne reconstituent pas le capital, donnée invalide). Un bouton lance aussi la suite de tests dans un sous-processus.

## 4.4 Introduction guidée

Pour la première session, un bandeau en quatre étapes mène l'utilisateur à lire un premier résultat hors échantillon et à comprendre pourquoi s'en méfier ({{ref:onboarding}}). Il ne collecte aucune donnée personnelle, se passe à tout moment et se rejoue depuis la page « Aide et sources ». Les chiffres affichés sont calculés sur les données chargées ; sans données, aucun résultat n'est montré et l'étape reste celle du chargement.

{{tab:onboarding|Étapes de l'introduction guidée}}

| Étape | Contenu |
| --- | --- |
| Introduction | But, durée (environ 3 minutes), rappel « projet éducatif » |
| 1. Actif | SPY présélectionné ; choix par la liste de la barre latérale |
| 2. Données | Nombre de barres, statut, bouton de mise à jour ; « Continuer » grisé sans données |
| 3. Premier résultat | Rendement net, perte maximale et transactions du Test ; phrase de lecture et avertissement de prudence |
| 4. Essai | Frais multipliés par 4, effet montré, puis retour aux valeurs par défaut |
| Fin | Pistes : Régimes, Contrôles, Aide et sources |

## 4.5 Ergonomie

Une revue heuristique des dix principes d'utilisabilité de Nielsen, menée par lecture du code et captures réelles, sans test auprès d'utilisateurs, a donné une note moyenne de 3,3 sur 5. Cinq corrections ont été appliquées et testées : un bouton « Rétablir les valeurs par défaut » ; des messages d'erreur en langage clair, avec le détail technique à part et un bouton « Réessayer » ; des formats français (« 5 516 », « 72,5 % ») ; un rapport de nettoyage en phrase ; des hypothèses regroupées en trois volets avec info-bulles. Une limite subsiste : les curseurs et champs numériques suivent la langue du navigateur et gardent le point décimal. Une capture réelle a aussi révélé que trois horodatages du bandeau étaient tronqués à l'écran ; l'affichage a été corrigé.

## 4.6 Exploration des résultats

Une fois les résultats affichés, plusieurs outils aident à comprendre *pourquoi* ils sont ce qu'ils sont, sans changer la méthode : mêmes données, même moteur, mêmes dates de séparation.

- **Zoom sur une transaction.** Cliquer la case d'une ligne du tableau des transactions zoome le graphique des prix sur cette transaction (bandes, z-score, zones exposées, entrée, sortie, 20 barres de marge). Sans clic, la transaction la plus récente est affichée, et le texte le précise.
- **Analyses du résultat.** Rendements mensuels composés (carte thermique ; un mois d'extrémité est partiel), Sharpe glissant sur 252 barres (même formule que les métriques, vide tant que la fenêtre n'est pas pleine), histogramme des résultats par transaction, et les cinq pires épisodes de perte avec leurs dates et durées (une perte non regagnée n'a pas de date de reprise).
- **Scénarios A/B.** A est la barre latérale, B se règle sur la page ; les écarts B − A sont donnés en points de pourcentage sur le Réglage **et** sur le Test, avec un rappel : garder B parce qu'il fait mieux sur le Test revient à régler les hypothèses sur le Test, qui cesse alors d'être hors échantillon.
- **Partage et export.** Les hypothèses modifiées, l'actif et la page sont dans l'URL ; trois fichiers CSV (transactions, métriques, hypothèses ; séparateur « ; », virgule décimale, rendements en fractions) et une fiche PDF d'une page portant les limites. Un lien restaure l'état à condition que les données de l'actif soient en cache local.
- **Quiz de révision.** Les questions et réponses sont lues dans `REVISION.md` (46 questions du jury, 10 questions éclair). Elles citent les chiffres de la collecte du 2026-12-05 et ne suivent pas un changement d'hypothèses.

**Vitesse.** Les trois backtests et les références sont mis en cache (clé : actif, période, hypothèses, dernière barre, horodatage de collecte). Sur les données réelles de SPY (mesure `AppTest`, deux passages), un changement de page passe d'une médiane de 0,38 s à 0,23–0,25 s, soit environ 37 % de moins ; le premier chargement (environ 2,6 s) ne change pas. Cette mesure vaut pour une machine et un jour donnés.

**Accessibilité.** L'audit est partiel : navigation au clavier vérifiée, anneaux de focus conservés, langue de la page déclarée en français, contrastes mesurés (texte ≥ 4,5:1 ; graphiques et contours de champs ≥ 3:1). Trois couleurs échouaient et ont été corrigées : la pastille « ouverte » (3,9 → 5,65:1), la courbe de référence des graphiques (2,15 → 3,46:1) et le contour des champs de saisie (1,2 → 3,5:1). Non fait : test avec un lecteur d'écran, mode contraste élevé, audit WCAG complet. Un défaut de la phase précédente a aussi été trouvé et corrigé : cinq formules du glossaire contenaient des caractères de contrôle et s'affichaient mal.

## 4.7 Ingénierie et livraison

La version 1.0.0 ajoute une chaîne d'ingénierie autour du code existant, sans changer la méthode.

- **Intégration continue.** À chaque envoi, GitHub Actions (Ubuntu, Python 3.11 ; exécution réussie le 2026-12-09 après correction d'une erreur de syntaxe du premier envoi) exécute `ruff` (erreurs et style), `mypy` (types des neuf modules de calcul) et `pytest` avec couverture (seuil 88 % ; 92 % mesurés en local sur `meanrev/`, branches comprises, le 2026-12-09).
- **Tests par propriétés.** La bibliothèque `hypothesis` génère des séries de prix et des hypothèses pour vérifier que changer le futur ne change jamais le passé (backtest, indicateurs, régimes, Sharpe glissant), que le décalage d'exécution n'est appliqué qu'une fois et que les frais n'améliorent jamais le résultat. Pour s'assurer que ces tests détectent bien une fuite, deux fuites ont été injectées volontairement (z décalé d'une barre vers le futur ; décalage oublié) : toutes deux sont détectées.
- **Dépendances.** `requirements.lock` donne les versions exactes ; la suite a été passée dans un environnement propre installé depuis ce fichier (290 tests à ce moment-là).
- **Source de secours.** Si Yahoo échoue et qu'aucun cache Yahoo n'existe, l'application tente Stooq. Ses prix ne sont pas ajustés des dividendes : le statut `secours` est tracé, un bandeau l'indique et ces prix ne sont jamais mélangés à ceux de Yahoo. **Limite constatée** : le 2026-12-09, Stooq renvoie aux clients automatiques une vérification de navigateur JavaScript ; elle n'est pas contournée, de sorte que ce secours est en pratique indisponible. Le mécanisme est testé avec des réponses simulées.
- **Docker.** Une image d'exécution (application seule, utilisateur sans privilèges, volume de données, contrôle de santé) est décrite par le `Dockerfile`. Elle n'a pas été construite, Docker étant absent de la machine de développement ; son contenu a été vérifié en lançant l'application depuis un dossier ne contenant que les fichiers copiés.

# Chapitre 5 — Validation et résultats

## 5.1 Tests automatiques

La suite compte 322 tests, tous passés le 2026-12-09 ({{ref:tests}}). Ils utilisent des données synthétiques ou un réseau simulé et ne contactent pas Yahoo Finance. L'interface est testée avec `AppTest`, c'est-à-dire sans navigateur automatisé.

{{tab:tests|Répartition des tests automatiques}}

| Fichier | Tests | Ce qui est vérifié |
| --- | --- | --- |
| `test_statistiques.py` | 38 | Placement des tirages au hasard, reproductibilité, bornes de la valeur p, bootstrap par blocs, walk-forward sans regard sur le futur, exposition égale, rendu de la page |
| `test_diagnostic.py` | 29 | Valeurs critiques de MacKinnon et taux de rejet de l'ADF par simulation, Hurst qui distingue retour à la moyenne et tendance, demi-vie, étude d'événements sans regard après la période, taille fixée à l'entrée et sans regard sur l'avenir, cible nulle identique à l'historique, β estimé sur le Réglage seulement, coûts de la paire à l'échelle, page Diagnostic |
| `test_robustesse.py` | 29 | Exécution à l'ouverture (équivalences exactes avec la clôture et avec 2 barres, causalité), coût d'emprunt, prix d'ouverture en cache, carte de sensibilité qui ne voit jamais le Test, coût d'équilibre, années qui se composent, correction de Bonferroni, page Robustesse |
| `test_navigation.py` | 27 | Groupes et pages, liens directs, URL invalides, précédent/suivant, page masquée non exécutée |
| `test_soutenance.py` | 20 | Questions du jury lues sans perte, séance de répétition minutée, chiffres de la fiche présents dans la fiche de révision, étapes de démonstration et repli, identité jamais inventée |
| `test_phase4_ui.py` | 18 | Onglets de *Capital* et de *Transactions*, zoom par défaut, scénarios A/B (identiques, écart, incohérent, copie), quiz, lien de scénario restauré, actif de l'URL, cache : un changement de page ne recalcule pas |
| `test_accessibilite.py` | 18 | Contrastes de la palette (≥ 4,5:1 pour le texte, ≥ 3:1 pour les graphiques), focus jamais supprimé, langue déclarée, textes alternatifs, aucun caractère de contrôle |
| `test_engine.py` | 18 | Décalage unique, signal en *t* sans effet en *t*, frais qui n'améliorent jamais le net, alignement, cas sans transaction, drawdown sur le capital net, séparation Réglage/Test |
| `test_onboarding.py` | 17 | Parcours complet de l'introduction, « Passer », rejouer, liens vers les pages, absence de données sans faux résultat |
| `test_ux.py` | 15 | Formats français, messages d'erreur lisibles, réinitialisation, bandeau d'erreur avec « Réessayer » |
| `test_secours.py` | 13 | Source de secours : repli seulement sans cache Yahoo, jamais de mélange des séries, page de vérification non contournée, double erreur tracée, avertissement dans l'interface |
| `test_analyse.py` | 11 | Rendements mensuels composés, Sharpe glissant égal à la formule des métriques, pires pertes sur courbe construite à la main (dont non regagnée), zoom, scénarios identiques sans écart |
| `test_controles.py` | 11 | Seize contrôles OK sur données saines ; chacun détecte une erreur injectée |
| `test_livraison.py` | 10 | Version identique partout, journal avec ses limites, verrou en versions exactes, CI et Dockerfile cohérents avec le dépôt |
| `test_lecture.py` | 9 | Formats signés, phrases de lecture calculées, cartes KPI, résumé de méthode qui suit les curseurs |
| `test_data.py` | 8 | Nettoyage, cache conservé après échec, réponse vide, devise inattendue, heure de cotation non inventée |
| `test_app.py` | 7 | Démarrage, pages, contrôles au clic, résultats obsolètes, glossaire |
| `test_regimes.py` | 7 | Causalité, alignement sur la veille, indicateur de fiabilité, séries courtes |
| `test_causalite.py` | 6 | Propriétés `hypothesis` : le futur ne change jamais le passé, décalage appliqué une fois, les frais n'améliorent jamais le net |
| `test_partage.py` | 6 | Lien sans paramètre par défaut, CSV (BOM, « ; », virgule décimale), fiche PDF d'une page |
| `test_quiz.py` | 5 | Lecture de `REVISION.md` (46 + 10 questions, identifiants uniques), ordre reproductible, décompte |

## 5.2 Contrôles sur données réelles

Le téléchargement réel du 2026-12-05 a donné cinq actifs au statut `a_jour`, en USD, avec 5 516 barres chacun, 0 doublon, 0 valeur invalide et 0 saut supérieur à 40 %. Sur les données en cache des cinq actifs, avec les hypothèses par défaut, la page *Contrôles* a donné 16 contrôles réussis et aucun échec pour chacun. Le carnet, ré-exécuté le 2026-12-05, s'exécute de bout en bout sans erreur de cellule. Ces contrôles couvrent la configuration courante ; ils ne prouvent pas l'absence de toute erreur.

## 5.3 Résultats sur le Test

Les résultats de cette section ont été exécutés le 2026-12-05 sur des données Yahoo allant jusqu'au 2026-12-04, avec les hypothèses par défaut et la stratégie long seulement. L'achat-conservation de référence supporte un seul coût d'entrée. Sur le Test, la stratégie fait moins bien que l'achat-conservation sur SPY, QQQ, IWM et GLD, mieux sur TLT, et subit des pertes maximales plus faibles sur les cinq actifs ({{ref:rend}}, {{ref:metriques}}).

{{fig:rend|fig_rendements.png|Rendement net sur le Test (2020-05-06 → 2026-12-04), en pourcentage}}

La stratégie n'est exposée que 12 à 23 % du temps, ce qui explique en partie l'écart de rendement et la moindre perte maximale. Comparer son rendement brut à celui d'un achat-conservation n'est donc pas équitable : seule la lecture rendement/risque a un sens, et elle reste limitée.

{{tab:metriques|Métriques par actif (Réglage et Test)}}

| Actif | Net Réglage (%) | Transactions Test | Taux de gain Test | Sharpe Test | Perte max. stratégie (%) | Perte max. achat-conservation (%) |
| --- | --- | --- | --- | --- | --- | --- |
| SPY | 72,5 | 36 | 89 % | 0,86 | −10,5 | −24,5 |
| QQQ | 109,1 | 31 | 77 % | 0,57 | −11,2 | −35,1 |
| IWM | 29,4 | 32 | 72 % | 0,36 | −13,2 | −31,9 |
| GLD | 13,0 | 33 | 73 % | 0,11 | −10,0 | −34,9 |
| TLT | 4,1 | 40 | 58 % | −0,38 | −24,7 | −48,4 |

## 5.4 Stabilité entre Réglage et Test

Le passage du Réglage au Test n'est pas stable ({{ref:stab}}) : le rendement net de SPY monte (72,5 % puis 84,1 %), celui de QQQ baisse (109,1 % puis 73,2 %) et celui de TLT devient négatif (4,1 % puis −7,3 %). Avec 31 à 40 transactions par actif, ces écarts peuvent être dus au hasard.

{{fig:stab|fig_stabilite.png|Rendement net de la stratégie : Réglage puis Test, en pourcentage}}

## 5.5 Sensibilité aux hypothèses

Sur SPY, une fenêtre de 40 jours ou un seuil d'entrée de 2,5 divise le rendement net du Test par plus de 2 ({{ref:sens}}). Quadrupler les frais coûte environ 26 points (84,1 % puis 58,3 %) ; un décalage d'exécution de deux barres coûte environ 10 points (84,1 % puis 73,6 %). Ces scénarios ont été calculés sur le Test à titre descriptif ; aucun paramètre n'a été modifié ensuite, et ils ne doivent pas servir à choisir de nouveaux paramètres.

{{fig:sens|fig_sensibilite.png|Sensibilité du rendement net de SPY sur le Test, un paramètre modifié à la fois}}

## 5.6 Régimes de marché

Sur la période complète de SPY (Réglage et Test réunis), la contribution se concentre dans le régime « volatilité haute / tendance » ({{ref:regimes}}). Le régime « volatilité basse / tendance » ne compte que 2 jours exposés et est signalé comme non fiable par l'application. Cette lecture est illustrative : elle inclut la période de réglage et repose sur des seuils arbitraires.

{{tab:regimes|Performance de SPY par régime, période complète}}

| Régime | Jours | Jours exposés | Rendement net cumulé | Échantillon suffisant |
| --- | --- | --- | --- | --- |
| Volatilité basse / range | 1 645 | 215 | 30,6 % | oui |
| Volatilité basse / tendance | 1 115 | 2 | −0,6 % | non (moins de 30 jours exposés) |
| Volatilité haute / range | 1 725 | 322 | 6,0 % | oui |
| Volatilité haute / tendance | 931 | 187 | 127,8 % | oui |

## 5.7 Reproductibilité

Les résultats dépendent de la série `Adj Close` au moment du téléchargement. Un premier nouveau téléchargement de SPY, le 2026-12-01 à 16:35 UTC, avait déjà fait passer l'achat-conservation du Test de 184,7 % à 184,5 % sans changer les chiffres de la stratégie. La collecte complète du 2026-12-05 va plus loin : trois barres ont été ajoutées (2026-12-02 à 2026-12-04) et la coupure chronologique 70/30 s'est décalée de deux jours (le Test commence le 2020-05-06 au lieu du 2020-05-04). Les chiffres de la stratégie restent identiques pour SPY, QQQ, IWM et TLT ; ils changent pour GLD sur le Test (rendement net 13,9 % → 18,1 %, Sharpe 0,04 → 0,11, taux de gain 70 % → 73 %), pour les références achat-conservation (SPY 184,7 % → 179,9 %, QQQ 221,7 % → 209,9 %, IWM 137,0 % → 137,1 %, GLD 105,9 % → 118,1 %, TLT −41,3 % → −39,6 %) et pour deux scénarios de sensibilité de SPY (fenêtre de 40 jours : 37,6 % → 35,6 % ; décalage de deux barres : 73,7 % → 73,6 %). Nous n'avons pas isolé la part de ces écarts due à la nouvelle coupure de celle due aux trois barres ajoutées. Aucun paramètre n'a été modifié. Ces écarts illustrent pourquoi les résultats sont datés, pourquoi le script `dossier/resultats_reels.py` les recalcule à la demande et pourquoi le journal de traçabilité enregistre chaque téléchargement.

## 5.8 Robustesse et réalisme

La page *Robustesse* mesure la fragilité du résultat sans choisir de paramètre ({{ref:robustesse}}). Prix d'ouverture ajustés : `Adj Close` × (Open / Close du même jour), téléchargés le 2026-12-08 (aucun jour manquant sur 5 516). La carte de sensibilité est calculée sur le Réglage seulement ; les coûts et les exécutions sur le Test.

{{tab:robustesse|Robustesse, cinq actifs (carte sur le Réglage ; coûts et exécutions sur le Test)}}

| Actif | Sharpe de la carte (min à max), rang du réglage courant | Coût qui annule le rendement | Rendement net : clôture / ouverture / 2 barres |
| --- | --- | --- | --- |
| SPY | −0,50 à 0,26, 3ᵉ sur 28 | 91 bps | 84,1 % / 76,1 % / 73,6 % |
| QQQ | −0,23 à 0,30, 1ᵉʳ sur 26 | 95 bps | 73,2 % / 50,3 % / 63,8 % |
| IWM | −0,80 à 0,12, 8ᵉ sur 25 | 60 bps | 40,2 % / 32,6 % / 33,2 % |
| GLD | −0,74 à 0,14, 9ᵉ sur 25 | 32 bps | 18,1 % / 32,6 % / 35,1 % |
| TLT | −1,02 à 0,20, 11ᵉ sur 23 | jamais | −7,3 % / −9,2 % / −2,4 % |

Aucune zone de la grille ne montre d'avantage net sur le Réglage : le meilleur Sharpe va de 0,12 à 0,30, et sur SPY la meilleure case se détache de ses voisines (un pic plutôt qu'un plateau). Le rendement net de SPY s'annule vers 91 points de base par unité échangée, soit environ 13 fois l'hypothèse de 7 points de base ; face à l'achat-conservation, aucun niveau de coût n'explique l'écart sur les quatre actifs qui ont fortement monté. Exécuter à l'ouverture suivante plutôt qu'à la clôture du signal réduit le rendement du Test de 8,0 points sur SPY et de 22,9 points sur QQQ, mais l'augmente de 14,5 points sur GLD : l'effet n'a pas le même signe pour tous les actifs. Sur SPY, la stratégie est positive 20 années sur 22 mais ne dépasse l'achat-conservation que 7 années sur 22 ; en 2008 elle gagne 1,3 % contre −36,8 % en étant exposée 26 % du temps, ce qui reflète en partie un faible temps exposé et non une protection démontrée.

Sur un univers élargi à vingt ETF (cinq actifs initiaux, neuf secteurs américains, EFA, EEM, EWJ, EWZ, LQD et SLV), sept ont une valeur p sous 5 % alors que le hasard seul en donnerait environ un ; avec la correction de Bonferroni (seuil 0,0025), deux restent distinguables du hasard : SPY et XLI. Dix-huit actifs sur vingt ont un rendement net positif sur 2020-2026, mais un seul dépasse l'achat-conservation, et ces actifs sont corrélés : ce ne sont pas vingt expériences indépendantes. Enfin, pour SPY en long/short, le rendement net passe de 52,2 % sans coût d'emprunt à 40,7 % avec un taux de scénario de 5 % par an ; ces taux n'ont pas été mesurés.

## 5.9 Diagnostic de retour à la moyenne

La page *Diagnostic* décrit la mémoire des séries de prix sans choisir de paramètre ({{ref:diagnostic}}). Trois mesures : l'exposant de Hurst (dispersion des variations de log-prix sur 20 horizons de 2 à 100 jours, avec l'intervalle à 95 % obtenu en mélangeant 200 fois les rendements), le test de Dickey-Fuller augmenté (avec constante, retards par le critère d'Akaike, seuils de MacKinnon 2010 recopiés dans le code et vérifiés par simulation : 3,3 % de rejets sous marche aléatoire sur 300 séries de 1 600 jours, niveau nominal 5 %) et la demi-vie d'un processus d'Ornstein-Uhlenbeck.

{{tab:diagnostic|Diagnostic de mémoire sur le Test (période 2020-05-06 → 2026-12-04)}}

| Actif | Hurst (intervalle d'une marche aléatoire) | ADF (seuil 5 % ≈ −2,86) | Demi-vie | Excès à 10 jours après signal (t) | Stratégie nette / variation du prix |
| --- | --- | --- | --- | --- | --- |
| SPY | 0,42 (0,41 à 0,57) | −1,00 | 499 jours | +0,54 point (1,1) | 84,1 % / 180,1 % |
| QQQ | 0,45 (0,41 à 0,57) | −1,32 | 449 jours | −0,72 point (−1,0) | 73,2 % / 210,1 % |
| IWM | 0,45 (0,41 à 0,56) | −2,38 | 156 jours | +0,74 point (1,0) | 40,2 % / 137,3 % |
| GLD | 0,48 (0,40 à 0,57) | −0,42 | 1 925 jours | +0,07 point (0,2) | 18,1 % / 118,3 % |
| TLT | 0,48 (0,41 à 0,57) | −1,68 | 317 jours | +0,44 point (1,1) | −7,3 % / −39,6 % |

Sur les dix séries (cinq actifs, Réglage et Test), le test de racine unitaire n'est rejeté pour aucune, l'exposant de Hurst ne sort de l'intervalle d'une marche aléatoire pour aucune, et la demi-vie médiane (599 jours) est sans rapport avec la fenêtre de 20 jours. SPY et TLT reçoivent le même verdict : ce qui les sépare sur le Test est la tendance du prix, non une mémoire différente mesurable ici. Le rendement moyen après un franchissement du seuil est de bon signe pour SPY (+0,54 point à 10 jours) mais indistinguable de zéro ; TLT est le seul actif avec un |t| supérieur à 2 (+0,59 point à 5 jours, t = 2,6), parmi 14 comparaisons par actif.

La taille de position par cible de volatilité (taille fixée à l'entrée, plafonnée au levier) ne change pas les dates d'entrée. Pour SPY sur le Test : taille fixe 84,1 %, Sharpe 0,86, perte maximale −10,5 % ; cible 15 % : 66,3 %, 0,88, −7,5 % ; cible 10 % : 47,2 %, 0,80, −6,2 %. Le sens de l'écart de Sharpe avec la taille fixe est le même sur le Réglage et sur le Test pour 2 cibles sur 4 : la taille déplace le risque, elle ne crée pas d'avantage.

Extension à deux actifs : pour QQQ / SPY, β = 1,39 sur le Réglage (1,16 réestimé sur le Test), statistique d'Engle-Granger −1,56 pour un seuil de −3,34 : la cointégration n'est pas établie. Sur les dix paires de l'univers, aucune n'est cointégrée sur le Réglage (environ 0,5 attendue par hasard à 5 %). La stratégie sur l'écart, en long/short avec des coûts multipliés par (1 + |β|), fait −11,8 % sur le Test sans coût d'emprunt (63 transactions, p ≈ 0,17 face à des entrées au hasard), et −23,7 % avec un coût d'emprunt de scénario de 5 % par an.

Limites : trois estimations bruitées sur environ 1 650 jours de Test, qui décrivent le passé sans prédire l'avenir ; un test non rejeté ne prouve pas la marche aléatoire ; valeurs critiques non comparées à une bibliothèque tierce ; paire approchée par un pseudo-prix, sans appel de marge ni dividende de la jambe vendue ; taux d'emprunt de scénario.

# Chapitre 6 — Discussion et limites

## 6.1 Interprétation

Les résultats sont cohérents avec l'idée de départ sur quatre actifs, mais trop fragiles pour la valider. La stratégie évite une partie des baisses (pertes maximales plus faibles sur les cinq actifs), ce qui est attendu d'une règle souvent hors du marché. Sur TLT, dont le prix baisse de 39,6 % sur le Test, la stratégie perd 7,3 %. On invoque souvent la tendance durable (acheter la baisse accumule des pertes), mais le diagnostic de la section 5.9 ne la confirme pas : TLT reçoit le même verdict que SPY aux trois mesures de mémoire.

## 6.2 Ce que les résultats ne montrent pas

- **Significativité partielle :** 31 à 40 transactions par actif sur le Test. Un test face à un timing aléatoire (5 000 tirages) donne p ≈ 0,0002 pour SPY, 0,015 pour QQQ, 0,09 pour IWM, 0,28 pour GLD et 0,25 pour TLT ; avec cinq actifs testés, seul SPY passe un seuil corrigé de 0,01 (Bonferroni). Un seul test par actif, une seule période, et le test ne distingue pas le retour à la moyenne de l'effet « acheter après une baisse dans un marché haussier ».
- **Robustesse limitée :** une fenêtre de 40 jours ou un seuil de 2,5 divise par plus de 2 le rendement net de SPY, et la carte de sensibilité sur le Réglage ne montre aucun plateau net (section 5.8). Choisir ces valeurs après coup relèverait du surajustement.
- **Aucune généralité :** la période 2020-2026 est un régime particulier, et cinq ETF américains ne représentent pas d'autres marchés.

## 6.3 Limites de la méthode et des données

- Exécution supposée au prix de clôture du signal (hypothèse optimiste) ; avec deux barres de décalage, SPY perd environ 10 points de rendement net sur le Test, et environ 8 points avec une exécution à l'ouverture suivante (l'effet varie de −23 à +15 points selon l'actif).
- Non modélisés : financement du levier, impôts, intérêts sur le cash ; coût d'emprunt des positions courtes seulement par scénarios (aucun taux mesuré) ; taux sans risque fixe pour le Sharpe.
- Données Yahoo Finance non officielles et susceptibles d'être révisées (section 2.4).

## 6.4 Limites de l'outil

- Le Test reste visible pendant le réglage ; la règle « le Test ne sert jamais à choisir les paramètres » est une discipline de l'utilisateur, que l'interface n'impose pas.
- Les seuils des régimes sont arbitraires et les contrôles ne couvrent que la configuration courante.
- L'interface a été testée avec `AppTest` et inspectée par captures dans un navigateur, mais jamais validée par un test automatisé de rendu.
- L'audit d'ergonomie repose sur la lecture du code et des captures, sans utilisateurs, et la référence aux principes de Nielsen n'a pas été vérifiée dans une source consultée.
- La mesure de vitesse de la navigation vient d'`AppTest`, non d'un navigateur ; à 700 px de large, deux horodatages du bandeau restent tronqués.

## 6.5 Menaces à la validité

La validité *interne* est protégée par le décalage unique, les tests de non-anticipation et la séparation chronologique, mais reste exposée au fait que les scénarios de sensibilité ont été calculés sur le Test. La validité *externe* est limitée par l'univers étroit (cinq ETF américains, une seule période) et par le faible nombre de transactions.

# Conclusion générale et perspectives

Les quatre objectifs sont atteints sur le plan de l'outil : le projet fournit une chaîne reproductible et testée (322 tests), qui rend les hypothèses visibles et empêche les erreurs classiques du backtest. Sur le plan scientifique, il ne permet pas de conclure à l'efficacité de la stratégie : sur le Test, elle rapporte moins que l'achat-conservation sur quatre actifs sur cinq, avec des pertes maximales plus faibles, et sur trop peu de transactions pour conclure.

Le projet a aussi montré la valeur des contrôles : un test a révélé un défaut de robustesse des contrôles eux-mêmes, et une capture réelle a révélé des horodatages tronqués, tous deux corrigés.

Plusieurs prolongements sont possibles :

- corriger rigoureusement les essais de paramètres (la correction de Bonferroni ne porte aujourd'hui que sur le nombre d'actifs) et mesurer la stabilité sur d'autres marchés et d'autres périodes ;
- mesurer des coûts réels (écart achat-vendre, impact de marché) et un taux d'emprunt des positions courtes, au lieu de scénarios ;
- étendre l'univers (autres marchés, actions individuelles) avant toute généralisation ;
- tester le rendu de l'interface de manière automatisée dans un navigateur ;
- adopter par défaut une exécution à *t*+2, plus prudente, ou la comparer systématiquement à *t*+1 ;
- confirmer avec l'encadrant les seuils des régimes, la coupure 70/30 et la visibilité du Test pendant le réglage.

# Bibliographie

Les références marquées d'une dague (†) n'ont pas été lues en texte intégral : leurs données bibliographiques ont été recoupées en ligne le 2026-12-01 et leur contenu est cité d'après les résumés.

**Articles et ouvrages**

- Bailey, D. H., Borwein, J. M., López de Prado, M. et Zhu, Q. J. (2014). Pseudo-mathematics and financial charlatanism: The effects of backtest overfitting on out-of-sample performance. *Notices of the AMS*, 61(5), 458-471. doi:10.1090/noti1105.
- Bailey, D. H., Borwein, J. M., López de Prado, M. et Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance*, 20(4). doi:10.21314/JCF.2016.322.
- Bollinger, J. (2001). *Bollinger on Bollinger Bands*. McGraw-Hill. ISBN 0-07-137368-3. †
- Kim, Nelson et Startz (1988). Mean reversion in stock prices? A reappraisal of the empirical evidence. NBER Working Paper n° 2795. † (cité d'après son résumé ; à vérifier)
- Magdon-Ismail, M. et Atiya, A. (2004). Maximum drawdown. *Risk*, 17(10), 99-102. †
- Poterba, J. M. et Summers, L. H. (1988). Mean reversion in stock prices: Evidence and implications. *Journal of Financial Economics*, 22(1), 27-59.
- Sharpe, W. F. (1994). The Sharpe ratio. *Journal of Portfolio Management*, 21(1), 49-58. doi:10.3905/jpm.1994.409501.

**Webographie** (pages consultées le 2026-12-01)

- Yahoo Finance : https://finance.yahoo.com (page accessible, lue partiellement).
- Conditions d'utilisation de Yahoo : https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html (clauses détaillées non vérifiées).
- `yfinance` : https://github.com/ranaroussi/yfinance (version 1.8.0).
- pandas : https://pandas.pydata.org/docs/ · Streamlit : https://docs.streamlit.io · Plotly : https://plotly.com/python/ · pytest : https://docs.pytest.org (pages d'accueil seulement).

**Références à vérifier** : les dix principes d'utilisabilité de Nielsen (source non consultée) ; la documentation de Mermaid CLI et de matplotlib, outils de production des figures de ce rapport (pages non consultées).

# Annexes

## Annexe A — Glossaire

{{tab:glossaire|Concepts clés}}

| Concept | Définition |
| --- | --- |
| Rendement simple | Variation relative du prix d'une barre à la suivante |
| Moyenne mobile | Moyenne des *N* derniers prix, barre du jour incluse |
| Écart-type glissant | Dispersion des *N* derniers prix autour de leur moyenne (estimateur non biaisé) |
| Z-score | Distance du prix à sa moyenne mobile, en écarts-types ; non défini si l'écart-type est nul ou la fenêtre incomplète |
| Bandes de Bollinger | Enveloppe autour de la moyenne mobile à ± *k* écarts-types |
| Fuite temporelle | Utilisation d'une information inconnue à la date du signal, qui gonfle artificiellement les résultats |
| Décalage d'exécution | Délai entre le signal (clôture de *t*) et la prise de position (*t*+1) |
| Turnover | Quantité d'exposition échangée à une barre ; un aller-retour complet vaut 2 |
| Rendement net | Rendement après frais et slippage |
| Courbe de capital | Valeur du portefeuille par composition des rendements nets |
| Drawdown | Baisse relative du capital depuis son plus haut précédent |
| Perte maximale cumulée | Plus forte baisse observée entre un sommet et un creux |
| Taux de réussite | Part des transactions de résultat net strictement positif |
| CAGR | Rendement annualisé composé, sur 252 barres par an |
| Ratio de Sharpe | Rendement excédentaire par unité de volatilité, annualisé |
| Exposition | Part du capital investie ; négative en position courte |
| Séparation Réglage/Test | Découpage chronologique : examen des paramètres puis évaluation hors échantillon |
| Surajustement | Paramètres qui épousent le bruit de l'échantillon et se généralisent mal |
| Régime de marché | Contexte durable (volatilité, tendance) dans lequel le comportement des prix diffère |
| Cache | Copie locale des dernières données valides, relue quand le téléchargement échoue |
| Horodatage de barre | Date du jour de bourse d'une barre quotidienne ; ce n'est pas une heure de cotation |

## Annexe B — Installation et exécution

```
pip install -r requirements-dev.txt
python -m pytest -q                  # tests (réseau simulé, aucun accès Yahoo requis)
python -m streamlit run app.py       # interface ; cliquer sur « Mettre à jour les données »
```

## Annexe C — Livrables

{{tab:livrables|Livrables du projet}}

| Livrable | Emplacement | Remarque |
| --- | --- | --- |
| Application et modules | `app.py`, `meanrev/` | Modules de calcul et d'affichage, régimes, contrôles, aide, introduction guidée |
| Tests | `tests/` | 322 tests automatiques |
| Carnet exécuté | `Projet9_RetourMoyenne.ipynb` | Exécuté de bout en bout sans erreur |
| Diaporama | `Projet9_Presentation.pptx` | 17 diapositives et 8 d'annexes (révision), avec notes de l'orateur |
| Rapport court | `RAPPORT.md` | Résultats observés et limites |
| Sources | `Sources.md` | Statuts et dates de vérification |
| Présent rapport | `rapport/` | Régénérable avec `python rapport/build_rapport.py` |
