# Sources

> **Vérification en ligne effectuée le 2026-12-01** : les pages ont été chargées (HTTP 200) et les références bibliographiques recoupées par recherche web. Les statuts ci-dessous distinguent ce qui a été réellement contrôlé de ce qui ne l'a pas été. Les articles payants (Risk, JPM, JCF) n'ont **pas** été lus en texte intégral : seules leurs données bibliographiques et leurs résumés ont été confirmés.

## 1. Sources de données

| Réf. | Source | URL | Statut (2026-12-01) |
|---|---|---|---|
| D1 | Yahoo Finance (cours des ETF SPY, QQQ, IWM, GLD, TLT) | https://finance.yahoo.com | Page accessible (HTTP 200), mais elle affichait un bandeau « Oops, something went wrong » ; contenu lu partiellement. Les **données** ont été téléchargées via `yfinance` le 2026-12-01, puis de nouveau pour les cinq actifs le 2026-12-05 (vérifié localement). |
| D2 | Conditions d'utilisation de Yahoo | https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html | Page accessible, titre « Yahoo Terms of Service » confirmé. Seule une partie du texte a été lue : **les clauses précises (garantie, usage des données) n'ont pas été vérifiées**. |

**Limites des données Yahoo.**

- *Confirmé* (README de `yfinance`, GitHub) : « yfinance is not affiliated, endorsed, or vetted by Yahoo, Inc. It's an open-source tool that uses Yahoo's publicly available APIs, and is intended for research and educational purposes », et plus loin « the Yahoo! finance API is intended for personal use only ». Le README renvoie aux conditions d'utilisation de Yahoo pour les droits sur les données.
- *Observé localement* : les barres quotidiennes sont à minuit, fuseau America/New_York, sans heure de cotation ; l'heure de dernière cotation vient des métadonnées (`regularMarketTime`).
- *Connaissance générale non sourcée* : l'historique ajusté se recalcule rétroactivement à chaque dividende ou split ; la dernière barre peut être provisoire en séance ; pas de garantie de continuité du service. Ces points ne figurent pas dans une source citée ici.

## 2. Documentation technique

| Réf. | Source | URL | Statut |
|---|---|---|---|
| T1 | `yfinance` (dépôt GitHub) | https://github.com/ranaroussi/yfinance | Page accessible ; le README traite de `auto_adjust` et de l'avertissement ci-dessus. `Ticker.history` n'y est pas cité par son nom : son comportement (colonne `Adj Close` avec `auto_adjust=False`, métadonnées) a été **vérifié en exécutant `yfinance 1.8.0`**. |
| T2 | pandas (`rolling`, `std` avec `ddof`) | https://pandas.pydata.org/docs/ | Page accessible (documentation 3.1.2). Pages précises `rolling`/`std` non ouvertes. |
| T3 | Streamlit | https://docs.streamlit.io | Page accessible. Les docs locales de Streamlit 1.66.1 ont aussi été utilisées. |
| T4 | Plotly Python | https://plotly.com/python/ | Page accessible. |
| T5 | pytest | https://docs.pytest.org | Page accessible. |

## 3. Références méthodologiques

Données bibliographiques recoupées par recherche web ; textes intégraux non lus.

| Réf. | Référence | Sert à étayer | Statut |
|---|---|---|---|
| M1 | Bollinger, J. (2001). *Bollinger on Bollinger Bands*. McGraw-Hill. ISBN 0-07-137368-3. | Bandes de Bollinger (moyenne ± k écarts-types) | Existence, éditeur, année et ISBN confirmés par des fiches libraires et de bibliothèque. Date exacte de parution (juillet ou août 2001) et nombre de pages varient selon les listings : non tranché. |
| M2 | Poterba, J. M. & Summers, L. H. (1988). « Mean reversion in stock prices: Evidence and implications ». *Journal of Financial Economics*, 22(1), 27–59. (NBER WP 2343, 1987) | Retour à la moyenne des prix d'actions : preuves et limites des tests | Confirmé (EconPapers, NBER). Résumé : les tests de rapport de variance sont puissants mais peu contre les alternatives intéressantes. |
| M2b | Kim, Nelson & Startz (1988), NBER WP 2795, « Mean reversion in stock prices? A reappraisal of the empirical evidence » | Preuves de retour à la moyenne jugées nettement plus faibles que rapportées | Trouvé dans les résultats de recherche ; **non lu** (affirmation tirée de son résumé), à vérifier avant d'en faire un argument central. |
| M3 | Sharpe, W. F. (1994). « The Sharpe Ratio ». *Journal of Portfolio Management*, 21(1), 49–58. DOI 10.3905/jpm.1994.409501 | Ratio de Sharpe | Confirmé ; reproduction par l'auteur sur https://web.stanford.edu/~wfsharpe/art/sr/sr.htm. |
| M4 | Bailey, D. H., Borwein, J. M., López de Prado, M. & Zhu, Q. J. (2014). « Pseudo-mathematics and financial charlatanism: The effects of backtest overfitting on out-of-sample performance ». *Notices of the AMS*, 61(5), 458–471. DOI 10.1090/noti1105 | Risque de surajustement ; nécessité d'un échantillon hors échantillon | Confirmé. |
| M5 | Bailey, D. H., Borwein, J. M., López de Prado, M. & Zhu, Q. J. (2017). « The probability of backtest overfitting ». *Journal of Computational Finance*, 20(4). DOI 10.21314/JCF.2016.322 | Surajustement ; les méthodes de type hold-out sont jugées peu fiables pour les backtests | Confirmé. **Nuance** : cet article affirme qu'un simple hold-out est insuffisant ; notre séparation Réglage/Test réduit le risque mais ne l'élimine pas. |
| M6 | Magdon-Ismail, M. & Atiya, A. (2004). « Maximum drawdown ». *Risk*, 17(10), 99–102. | Définition et propriétés du maximum drawdown | Confirmé (SSRN 874069). Page Risk.net payante, non lue. |

## Où chaque source est utilisée

- **D1, T1** : collecte, série `Adj Close`, devise, métadonnées (`meanrev/data.py`).
- **T2** : fenêtre glissante, `ddof=1` (`meanrev/engine.py`).
- **M1** : bandes de Bollinger (`engine.indicateurs`).
- **M2, M2b** : prudence sur l'hypothèse de retour à la moyenne (README, rapport).
- **M3** : Sharpe annualisé (`meanrev/metrics.py`).
- **M4, M5** : séparation Réglage/Test et mise en garde sur l'optimisation (`metrics.py`, rapport).
- **M6** : drawdown sur la courbe nette (`engine.drawdown`).
- **T3, T4, T5** : interface, graphiques, tests.
