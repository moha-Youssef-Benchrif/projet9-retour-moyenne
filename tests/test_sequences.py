"""Ordre des transactions (phase 17) : invariants du réarrangement, reproductibilité, refus si trop peu de transactions."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from meanrev import lecture, sequences


def _trades(rendements) -> pd.DataFrame:
    return pd.DataFrame({"rendement_net": list(rendements), "statut": ["clôturée"] * len(rendements)})


R = [0.03, -0.02, 0.04, -0.01, 0.02, -0.03, 0.05, 0.01, -0.02, 0.02, 0.03, -0.01]


def test_le_rendement_total_est_celui_du_produit_quel_que_soit_l_ordre():
    res = sequences.melanger_transactions(_trades(R), n_tirages=200)
    assert res is not None
    assert res.rendement_total == pytest.approx(np.prod(1 + np.array(R)) - 1)


def test_la_perte_observee_est_celle_du_calcul_direct():
    cap = np.cumprod(1 + np.array(R))
    pic = np.maximum.accumulate(np.concatenate([[1.0], cap]))[1:]
    res = sequences.melanger_transactions(_trades(R), n_tirages=50)
    assert res is not None and res.perte_observee == pytest.approx((cap / pic - 1).min())


def test_les_pertes_sont_negatives_ou_nulles_et_les_quantiles_ordonnes():
    res = sequences.melanger_transactions(_trades(R), n_tirages=500)
    assert res is not None
    assert (res.pertes <= 0).all()
    lo, med, hi = res.perte_quantiles
    assert lo <= med <= hi <= 0
    assert 0.0 <= res.part_plus_severe <= 1.0


def test_resultat_reproductible_avec_la_meme_graine_et_different_avec_une_autre():
    a = sequences.melanger_transactions(_trades(R), n_tirages=300, graine=1)
    b = sequences.melanger_transactions(_trades(R), n_tirages=300, graine=1)
    c = sequences.melanger_transactions(_trades(R), n_tirages=300, graine=2)
    assert a is not None and b is not None and c is not None
    assert np.array_equal(a.pertes, b.pertes) and not np.array_equal(a.pertes, c.pertes)


def test_toutes_gagnantes_aucune_perte_ni_serie():
    res = sequences.melanger_transactions(_trades([0.01] * 12), n_tirages=50)
    assert res is not None
    assert res.perte_observee == 0 and res.serie_observee == 0 and res.part_plus_severe == 0


def test_la_serie_perdante_observee_est_comptee_dans_l_ordre_reel():
    res = sequences.melanger_transactions(_trades([0.02] * 5 + [-0.01] * 4 + [0.02] * 3), n_tirages=50)
    assert res is not None and res.serie_observee == 4


def test_trop_peu_de_transactions_ou_aucune_donne_none():
    assert sequences.melanger_transactions(_trades(R[:9])) is None
    assert sequences.melanger_transactions(pd.DataFrame()) is None
    ouvertes = _trades(R)
    ouvertes["statut"] = "ouverte"
    assert sequences.melanger_transactions(ouvertes) is None


def test_lecture_ordre_est_prudente_et_tolere_le_vide():
    assert lecture.lecture_ordre(None) == []
    texte = " ".join(lecture.lecture_ordre(sequences.melanger_transactions(_trades(R), n_tirages=100)))
    assert "ne bornent pas le risque futur" in texte and "même rendement total" in texte
