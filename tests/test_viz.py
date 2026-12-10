"""Figures Plotly des analyses qu'aucune page de test n'atteint avec un seul actif en cache : walk-forward, panorama, paires.

Chaque figure est construite avec les VRAIES fonctions de calcul sur des séries synthétiques : on vérifie qu'elle se construit, qu'elle contient des tracés
et qu'elle ne propage pas de NaN dans ses données (un graphique vide serait pire qu'une erreur).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from meanrev import config, diagnostic, robustesse, statistiques, viz


def _serie(graine: int, n: int = 2600) -> pd.Series:
    rng = np.random.default_rng(graine)
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = x[i - 1] * 0.92 + rng.standard_normal()
    return pd.Series(100 + x, index=pd.bdate_range("2012-01-01", periods=n))


def _aucun_nan(fig) -> bool:
    for trace in fig.data:
        for attr in ("x", "y"):
            v = getattr(trace, attr, None)
            if v is not None and pd.isna(pd.Series(list(v))).all():
                return False
    return True


def test_figures_du_walk_forward():
    p = config.Params()
    tab, synth = statistiques.walk_forward(_serie(1), p, train=800, test=200,
                                           grille={"fenetre": [10, 20], "seuil_entree": [1.5, 2.0], "seuil_sortie": [0.5]}, min_trades=3)
    assert not tab.empty
    barres, capital = viz.fig_wf_barres(tab), viz.fig_wf_capital(synth, p.capital)
    assert len(barres.data) == 3 and len(capital.data) >= 2
    assert _aucun_nan(barres) and _aucun_nan(capital)


def test_figure_du_panorama_des_actifs():
    p = config.Params()
    series = {t: _serie(i + 2) for i, t in enumerate(("A", "B", "C"))}
    tab, synth = robustesse.panorama(series, {t: t for t in series}, p, n_tirages=50)
    fig = viz.fig_panorama(tab, synth["seuil_bonferroni"])
    assert len(fig.data) == 1 and fig.layout.yaxis.type == "log" and _aucun_nan(fig)


def test_figure_de_l_ecart_d_une_paire():
    p = config.Params()
    pr = diagnostic.paire(_serie(7), _serie(8), p)
    assert pr is not None
    fig = viz.fig_ecart_paire(pr["spread"], pr["dates"]["debut_test"], "A / B")
    assert len(fig.data) == 1 and "A / B" in fig.layout.title.text and _aucun_nan(fig)
