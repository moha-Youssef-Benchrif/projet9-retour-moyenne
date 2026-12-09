"""Tests par propriétés (hypothesis) : changer le futur ne doit JAMAIS changer le passé.

Les tests d'exemple vérifient un cas ; ceux-ci laissent `hypothesis` chercher des séries de prix et des hypothèses qui casseraient la règle.
Une violation serait une fuite d'information (biais d'anticipation) : le défaut le plus grave d'un backtest.
"""
import numpy as np
import pandas as pd
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from meanrev import analyse, config
from meanrev.config import Params
from meanrev.engine import backtest, indicateurs
from meanrev.regimes import classer_regimes

REGLAGES = settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.too_slow])

rendements = st.lists(st.floats(min_value=-0.08, max_value=0.08, allow_nan=False, allow_infinity=False), min_size=150, max_size=320)
avenir = st.lists(st.floats(min_value=-0.5, max_value=0.9, allow_nan=False, allow_infinity=False), min_size=1, max_size=120)


def serie(r) -> pd.Series:
    """Série de prix strictement positifs construite à partir de rendements journaliers."""
    return pd.Series(100.0 * np.cumprod(1.0 + np.asarray(r)), index=pd.bdate_range("2015-01-01", periods=len(r)), name=config.SERIE_PRIX)


@st.composite
def hypotheses(draw) -> Params:
    entree = draw(st.floats(min_value=0.8, max_value=3.5))
    return Params(
        fenetre=draw(st.integers(5, 40)), seuil_entree=entree, seuil_sortie=draw(st.floats(min_value=0.0, max_value=entree - 0.3)),
        mode=draw(st.sampled_from(["long_only", "long_short"])), decalage=draw(st.integers(1, 2)),
        stop_z=draw(st.sampled_from([0.0, entree + 1.0, entree + 3.0])), stop_perte_pct=draw(st.sampled_from([0.0, 0.05, 0.10])),
        duree_max=draw(st.sampled_from([0, 10, 30])), frais_bps=draw(st.sampled_from([0.0, 7.0])), slippage_bps=draw(st.sampled_from([0.0, 5.0])))


def coupe_et_modifie(r, futur, k):
    """Même passé jusqu'à la barre k (exclue), futur remplacé par `futur` : renvoie (série d'origine, série au futur modifié)."""
    r = list(r)
    return serie(r), serie(r[:k] + list(futur))


@REGLAGES
@given(r=rendements, futur=avenir, p=hypotheses(), cut=st.floats(min_value=0.3, max_value=0.9))
def test_le_backtest_du_passe_ne_depend_pas_du_futur(r, futur, p, cut):
    k = max(p.fenetre + 5, int(len(r) * cut))
    px, px2 = coupe_et_modifie(r, futur, k)
    a, b = backtest(px, p).df.iloc[:k], backtest(px2, p).df.iloc[:k]
    for col in ("z", "etat", "exposition", "ret_brut", "ret_net", "capital"):
        pd.testing.assert_series_equal(a[col], b[col], check_exact=False, rtol=1e-9, atol=1e-12, obj=col)


@REGLAGES
@given(r=rendements, futur=avenir, fenetre=st.integers(5, 60), cut=st.floats(min_value=0.3, max_value=0.9))
def test_les_indicateurs_ne_regardent_que_le_passe(r, futur, fenetre, cut):
    k = max(fenetre + 5, int(len(r) * cut))
    px, px2 = coupe_et_modifie(r, futur, k)
    pd.testing.assert_frame_equal(indicateurs(px, fenetre).iloc[:k], indicateurs(px2, fenetre).iloc[:k], check_exact=False, rtol=1e-9, atol=1e-12)


@REGLAGES
@given(r=rendements, futur=avenir, cut=st.floats(min_value=0.4, max_value=0.9))
def test_les_regimes_ne_regardent_que_le_passe(r, futur, cut):
    k = max(120, int(len(r) * cut))
    px, px2 = coupe_et_modifie(r, futur, k)
    pd.testing.assert_frame_equal(classer_regimes(px).iloc[:k], classer_regimes(px2).iloc[:k], check_exact=False, rtol=1e-9, atol=1e-12)


@REGLAGES
@given(r=rendements, futur=avenir, cut=st.floats(min_value=0.4, max_value=0.9))
def test_le_sharpe_glissant_ne_regarde_que_le_passe(r, futur, cut):
    k = max(60, int(len(r) * cut))
    px, px2 = coupe_et_modifie(r, futur, k)
    s1, s2 = px.pct_change().dropna(), px2.pct_change().dropna()
    pd.testing.assert_series_equal(analyse.sharpe_glissant(s1, 0.02, 40).iloc[:k - 1], analyse.sharpe_glissant(s2, 0.02, 40).iloc[:k - 1],
                                   check_exact=False, rtol=1e-9, atol=1e-12)


@REGLAGES
@given(r=rendements, p=hypotheses())
def test_l_exposition_du_jour_vient_de_l_etat_de_la_veille(r, p):
    """Le décalage est appliqué une seule fois : exposition(t) = état(t − décalage) × levier, jamais l'état du jour."""
    df = backtest(serie(r), p).df
    attendu = df["etat"].shift(p.decalage).fillna(0.0) * p.levier
    np.testing.assert_allclose(df["exposition"].to_numpy(), attendu.to_numpy(), atol=1e-12)


@REGLAGES
@given(r=rendements, p=hypotheses())
def test_sans_frais_le_rendement_net_egale_le_brut_et_les_frais_ne_l_ameliorent_jamais(r, p):
    px = serie(r)
    sans = backtest(px, Params(**{**p.dict(), "frais_bps": 0.0, "slippage_bps": 0.0})).df
    avec = backtest(px, p).df
    np.testing.assert_allclose(sans["ret_net"].to_numpy(), sans["ret_brut"].to_numpy(), atol=1e-12)
    assert avec["capital"].iloc[-1] <= sans["capital"].iloc[-1] * (1 + 1e-9)
