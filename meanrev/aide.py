"""Contenu de l'onglet « Aide et sources » : guide, glossaire, limites. Texte uniquement, aucun calcul."""
from __future__ import annotations

from . import config


def _guide() -> list[tuple[str, str]]:
    """Guide des pages, dérivé de navigation.GROUPES (une seule source de vérité)."""
    from . import navigation
    lateral = ("Barre latérale", "Choix de l'actif, bouton de mise à jour, hypothèses modifiables, période analysée.")
    return [lateral] + [(f"{groupe} : {', '.join(p for p, _ in pages)}", " ".join(d for _, d in pages))
                        for groupe, pages in navigation.GROUPES]


GUIDE = _guide()

# (terme, définition, formule LaTeX ou None)
GLOSSAIRE = [
    ("Rendement simple", "Variation relative du prix d'une barre à la suivante. Utilisé partout dans le code.", r"r_t = \frac{P_t}{P_{t-1}} - 1"),
    ("Rendement logarithmique", "Logarithme du rapport de deux prix ; additif dans le temps. Non utilisé dans ce projet.", r"\ln\frac{P_t}{P_{t-1}}"),
    ("Moyenne mobile", "Moyenne des N derniers prix, barre du jour incluse : niveau « normal » récent.", r"MM_t = \frac{1}{N}\sum_{i=0}^{N-1} P_{t-i}"),
    ("Écart-type glissant", "Dispersion des N derniers prix autour de leur moyenne (estimateur non biaisé, ddof=1).", r"s_t = \sqrt{\frac{\sum_{i=0}^{N-1}(P_{t-i}-MM_t)^2}{N-1}}"),
    ("Z-score", "Distance du prix à sa moyenne mobile, en écarts-types ; sans unité. Vide si l'écart-type est nul ou la fenêtre incomplète.", r"z_t = \frac{P_t - MM_t}{s_t}"),
    ("Bandes de Bollinger", "Enveloppe autour de la moyenne mobile à ± k écarts-types. Ici k est le seuil d'entrée.", r"MM_t \pm k\, s_t"),
    ("Fuite temporelle", "Utilisation d'une information inconnue à la date du signal ; elle gonfle artificiellement les résultats. Prévenue par des fenêtres causales et un décalage, et testée.", None),
    ("Décalage d'exécution", "Délai entre le signal (clôture de t) et la prise de position effective (t+1). Appliqué une seule fois.", r"e_t = \text{état}_{t-d}\times \text{levier}"),
    ("Turnover", "Quantité d'exposition échangée à une barre ; un aller-retour complet vaut 2.", r"|e_t - e_{t-1}|"),
    ("Rendement net", "Rendement après frais et slippage ; plafonné à −100 %.", r"r^{net}_t = e_t r_t - \text{turnover}_t\cdot\frac{\text{frais}+\text{slippage}}{10\,000}"),
    ("Courbe de capital", "Valeur du portefeuille à partir du capital initial, par composition des rendements nets.", r"C_t = C_0\prod_{s\le t}(1+r^{net}_s)"),
    ("Drawdown", "Baisse relative du capital depuis son plus haut précédent.", r"DD_t = \frac{C_t}{\max_{s\le t} C_s} - 1"),
    ("Perte maximale cumulée", "Plus forte baisse observée entre un sommet et un creux (maximum drawdown).", r"\min_t DD_t"),
    ("Résultat par transaction", "Gain ou perte d'une transaction, coûts d'entrée et de sortie inclus, en devise.", r"C_{\text{avant entrée}}\Big(\prod (1+r^{net})-1\Big)"),
    ("Taux de réussite", "Part des transactions de résultat net strictement positif ; non calculable (n/d) sans transaction.", r"\frac{\#\{\text{résultat}>0\}}{\#\text{transactions}}"),
    ("CAGR", "Rendement annualisé composé, sur la base de 252 barres par an.", r"\Big(\frac{C_{fin}}{C_0}\Big)^{252/n}-1"),
    ("Volatilité annualisée", "Écart-type des rendements nets quotidiens, ramené à l'année.", r"s(r^{net})\sqrt{252}"),
    ("Ratio de Sharpe", "Rendement excédentaire par unité de volatilité, annualisé ; non calculable si la volatilité est nulle.", r"\frac{\overline{r^{net}}-r_{f,j}}{s(r^{net})}\sqrt{252},\quad r_{f,j}=(1+r_f)^{1/252}-1"),
    ("Exposition", "Part du capital investie (négative si short). Le « temps exposé » est la part des barres où elle est non nulle.", r"e_t"),
    ("Séparation Réglage / Test", "Découpage chronologique : le Réglage sert à examiner ou choisir les paramètres, le Test (hors échantillon) à évaluer la performance finale.", None),
    ("Surajustement", "Paramètres ou règles qui épousent le bruit de l'échantillon et se généralisent mal ; le risque croît avec le nombre d'essais.", None),
    ("Biais du backtest", "Écart systématique entre le backtest et la réalité : fuite temporelle, exécution optimiste, coûts sous-estimés, sélection a posteriori, données révisées.", None),
    ("Régime de marché", "Contexte durable (ici : volatilité haute/basse × tendance/range) dans lequel le comportement des prix diffère. Seuils saisis, non justifiés statistiquement.", None),
    ("Valeur p", "Probabilité d'obtenir un résultat au moins aussi bon si l'hypothèse « dates d'entrée au hasard » était vraie. Une petite valeur dit que le hasard explique mal le résultat ; elle ne dit ni que la stratégie est rentable ni qu'elle le restera.", ""),
    ("Bootstrap par blocs", "Reconstitution d'historiques plausibles en retirant au hasard des blocs de jours consécutifs ; l'intervalle obtenu mesure l'incertitude d'échantillonnage du rendement ou du Sharpe.", ""),
    ("Walk-forward", "Validation répétée : choisir les réglages sur une fenêtre passée, les évaluer sur la fenêtre suivante, puis faire glisser les deux. Montre si un résultat hors échantillon est stable.", ""),
    ("Exposition égale", "Référence d'achat-conservation réduite à la même part de temps investi que la stratégie : elle sépare le choix des dates de la quantité de marché détenue.", ""),
    ("Carte de sensibilité", "Tableau coloré du Sharpe sur le Réglage pour plusieurs fenêtres et seuils d'entrée. Une zone étendue de valeurs voisines est rassurante ; une case isolée parmi des voisines faibles est suspecte.", ""),
    ("Coût d'équilibre", "Coût de transaction (points de base par unité échangée) pour lequel le rendement net de la stratégie s'annule ou rejoint une référence. C'est une marge de sécurité observée sur le passé, pas une prévision.", ""),
    ("Exécution à l'ouverture", "Variante où le signal de la clôture t est exécuté au prix d'ouverture de t+1 au lieu du prix de clôture de t : la nuit est gagnée par la position encore tenue la veille, le jour par la position de la barre.", ""),
    ("Correction de Bonferroni", "Quand on teste m actifs, on exige une valeur p inférieure à 5 % / m pour compenser les essais multiples. Prudente : elle suppose des tests indépendants, ce que des actifs corrélés ne sont pas.", ""),
    ("Exposant de Hurst", "Mesure de la mémoire d'une série : 0,5 = marche aléatoire, en dessous les mouvements se compensent (retour à la moyenne), au-dessus ils se prolongent (tendance). Estimation bruitée : on la compare à un intervalle obtenu en mélangeant les rendements.", r"\text{sd}(x_{t+k}-x_t)\propto k^{H}"),
    ("Test de Dickey-Fuller augmenté (ADF)", "Teste l'hypothèse « la série a une racine unitaire » (elle ne revient pas vers une moyenne). Rejeter l'hypothèse = la statistique est plus négative que la valeur critique. Ne pas la rejeter ne prouve pas la marche aléatoire : le test a peu de puissance.", r"\Delta x_t = c + \gamma x_{t-1} + \sum_i \varphi_i \Delta x_{t-i} + \varepsilon_t"),
    ("Demi-vie", "Nombre de jours que met un écart à la moyenne pour se réduire de moitié, dans un modèle d'Ornstein-Uhlenbeck ajusté sur les prix. Définie seulement si la série est ramenée vers sa moyenne (0 < φ < 1).", r"\frac{\ln 2}{-\ln \varphi},\quad \varphi = 1 + b"),
    ("Cible de volatilité", "Taille de position inversement proportionnelle à la volatilité récente : on engage moins de capital quand le marché est agité. Ici la taille est fixée à l'entrée de chaque transaction, plafonnée au levier.", r"\text{taille} = \min\Big(\text{levier},\ \frac{\text{cible}}{\sigma_{20\,j}}\Big)"),
    ("Cointégration", "Deux prix non stationnaires dont une combinaison (écart log A − β·log B) l'est : ils peuvent s'éloigner mais reviennent l'un vers l'autre. Testée par la méthode d'Engle-Granger ; deux séries très corrélées ne sont pas nécessairement cointégrées.", r"s_t = \ln A_t - \beta \ln B_t"),
    ("Sharpe glissant", "Ratio de Sharpe recalculé sur une fenêtre mobile d'un an (252 barres) : montre comment la performance ajustée du risque varie dans le temps. Chaque point repose sur peu de transactions, il est donc très bruité.", ""),
    ("Épisode de perte", "Période allant d'un plus haut de la courbe de capital jusqu'au retour à ce niveau. On en donne la profondeur, les dates du plus haut, du creux et de la reprise, et la durée en jours de bourse ; un épisode non regagné reste ouvert à la fin des données.", ""),
    ("Scénarios A et B", "Deux jeux d'hypothèses évalués de la même façon sur le même actif : A vient de la barre latérale, B est saisi dans la page. Choisir B parce qu'il fait mieux sur le Test revient à régler sur le Test.", ""),
    ("Cache", "Copie locale des dernières données valides, relue quand le téléchargement échoue (fichiers CSV et JSON dans data/cache/).", None),
    ("Horodatage de barre", "Date du jour de bourse d'une barre quotidienne (minuit, fuseau de la bourse). Ce n'est pas une heure de cotation temps réel.", None),
    ("Filtre de tendance", "Condition ajoutée aux entrées : un achat n'est permis que si le prix de clôture est au-dessus de sa moyenne mobile (50, 100 ou 200 jours), un short que s'il est en dessous. Il retire des entrées, pas des sorties. Les fenêtres sont fixées d'avance ; la comparaison ne désigne aucun filtre gagnant.", ""),
    ("Règle de sortie", "Ce qui ferme une position : retour du z-score vers la moyenne, stop sur z, stop de perte, durée maximale. La comparaison retire ou modifie un seul garde-fou à la fois (valeurs fixées d'avance). Un garde-fou qui ne s'est jamais déclenché sur l'échantillon ne change aucun chiffre, ce qui ne prouve pas qu'il est inutile.", ""),
    ("Coupure Réglage / Test", "Date qui sépare la période de Réglage de la période de Test. La comparaison ne fait varier que cette date (parts de 50 à 80 %), réglages inchangés. Les Tests se chevauchent : ce n'est pas de la confirmation indépendante.", ""),
    ("Ordre des transactions", "Les mêmes transactions réarrangées au hasard : le rendement total ne change pas, mais la perte maximale et la série de pertes consécutives, si. Mesure à quel point la perte observée dépend de la chance de l'ordre ; ne borne pas le risque futur.", ""),
    ("Pires jours du marché", "Les jours où l'actif a le plus baissé sur la période, avec l'exposition que la stratégie détenait ces jours-là. Un constat sur le passé : il ne dit pas comment la stratégie réagirait à un krach futur.", ""),
    ("Règle de signal", "Façon de mesurer l'écart du prix qui déclenche les entrées. Le z-score est la règle de base ; « acheter la baisse » (rendement sur 5 jours rapporté à la volatilité) et le z robuste lui sont comparés avec les mêmes seuils, stops et coûts. Les seuils ayant été pensés pour le z-score, la comparaison ne désigne aucune règle gagnante.", ""),
    ("Z robuste (médiane)", "Variante du z-score qui remplace la moyenne par la médiane et l'écart-type par l'écart absolu médian de la fenêtre : un jour extrême la déforme moins.", r"z^{rob}_t = \frac{P_t - \mathrm{med}_N}{1{,}4826 \cdot \mathrm{MAD}_N}"),
    ("Portefeuille équipondéré", "La stratégie tourne sur chaque actif séparément ; chaque jour, le rendement du portefeuille est la moyenne des rendements nets des actifs (même capital par actif, rééquilibrage quotidien). Aucun coût de rééquilibrage n'est ajouté.", r"r^{pf}_t = \frac{1}{n}\sum_{i=1}^{n} r^{net}_{i,t}"),
    ("Coût dépendant de la volatilité", "Scénario où le coût par unité échangée monte avec la volatilité quotidienne connue la veille. Le facteur est une valeur de scénario, jamais une mesure : le projet n'a aucune donnée d'écart acheteur-vendeur.", r"c_t = c_{base} + k\,\sigma_{t-1}\times 10^{4}"),
]

LIMITES = [
    "Données Yahoo Finance non officielles : retards, interruptions ou changements de format possibles ; l'historique ajusté peut être recalculé à chaque dividende ou split ; la dernière barre peut être provisoire en séance.",
    "Barres quotidiennes sans heure de cotation : l'heure de dernière cotation n'est affichée que si Yahoo la fournit.",
    "Exécution supposée au prix de clôture du jour du signal (hypothèse optimiste) ; l'option « 2 barres » et la page Robustesse (ouverture de la barre suivante) mesurent la sensibilité.",
    "Non modélisés : financement du levier, impôts, intérêts sur le cash ; le coût d'emprunt des shorts n'est exploré que par scénarios (page Robustesse), sans taux mesuré.",
    "Les diagnostics de retour à la moyenne (Hurst, ADF, demi-vie) sont des estimations bruitées sur des séries courtes ; ils décrivent le passé, ne choisissent aucun paramètre et ne prédisent pas l'avenir. Les valeurs critiques de l'ADF sont celles de MacKinnon (2010), recopiées dans le code et vérifiées par simulation.",
    "Paires : β estimé sur le Réglage, qui dérive ; coût d'emprunt de la jambe vendue par scénarios ; ni appel de marge ni dividende de la jambe vendue.",
    "Le Test ne doit jamais servir à choisir les paramètres : l'interface l'affiche mais ne l'impose pas.",
    "Peu de transactions en Test (souvent moins de 40) : aucune conclusion statistique ferme ; la page Significativité compare au hasard mais ne corrige pas les essais multiples et ne dit rien de l'avenir.",
    "Règles de signal et portefeuille : les seuils sont ceux du z-score, ce qui peut désavantager les autres règles ; le portefeuille n'inclut aucun coût de rééquilibrage et repose sur cinq ETF dont quatre américains (page Robustesse, onglet Règles de signal ; page Comparaison actifs, onglet Portefeuille).",
    "Pires jours du marché : constat sur dix jours passés de l'actif choisi, pas un test de résistance à un krach futur (page Drawdown).",
    "Ordre des transactions : la courbe n'est construite qu'à la clôture des transactions (pertes plus faibles que la perte maximale journalière) ; le réarrangement n'est pas une prévision (page Significativité, onglet Ordre des transactions).",
    "Coupure Réglage / Test : les quatre parts de Réglage (50, 60, 70, 80 %) sont fixées d'avance mais les Tests se chevauchent et reposent sur les mêmes données (page Robustesse, onglet Coupure Réglage / Test).",
    "Règles de sortie : un garde-fou jamais déclenché sur l'échantillon n'a aucun effet mesurable ; les variantes (10 et 40 jours, sans stop) sont des scénarios fixés d'avance, non optimisés (page Robustesse, onglet Règles de sortie).",
    "Filtre de tendance : il réduit le nombre de transactions, donc la fiabilité statistique ; les trois fenêtres sont des valeurs usuelles non optimisées (page Robustesse, onglet Filtre de tendance).",
    "Coût dépendant de la volatilité : le facteur est un scénario, aucun écart acheteur-vendeur ni donnée intrajournalière n'est mesuré (page Robustesse, onglet Coûts).",
    "Projet éducatif : ce n'est pas un conseil en investissement ; une performance passée ne garantit pas les performances futures.",
]


def texte_sources() -> str:
    """Contenu de Sources.md (sans son titre), tel que rédigé et daté dans le fichier."""
    chemin = config.ROOT / "Sources.md"
    if not chemin.exists():
        return "Fichier Sources.md introuvable : sources non affichées."
    return "\n".join(ligne for ligne in chemin.read_text(encoding="utf-8").splitlines() if not ligne.startswith("# Sources"))
