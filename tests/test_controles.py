"""Tests des contrôles de cohérence (onglet « Contrôles »).

On vérifie deux choses : (1) tous les contrôles passent sur des données saines ; (2) chaque contrôle sait
DÉTECTER une erreur injectée volontairement (un contrôle qui ne peut jamais échouer ne prouve rien).
"""
import subprocess

import numpy as np
import pandas as pd
import pytest

from meanrev import controles
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import evaluer_reglage_test
from test_engine import ou

P = Params()


def monter(px=None, p=P):
    px = ou(seed=6) if px is None else px
    return px, backtest(px, p), evaluer_reglage_test(px, p)


def statuts(liste):
    return {c.nom: c.statut for c in liste}


def test_tous_les_controles_ok_sur_donnees_saines():
    px, bt, ev = monter()
    liste = controles.executer(px, bt, ev, P, {"devise": "USD"})
    assert len(liste) >= 14
    assert [c.nom for c in liste if c.statut == controles.ECHEC] == []


def test_devise_inconnue_ou_inattendue():
    px, bt, ev = monter()
    assert statuts(controles.executer(px, bt, ev, P, {}))["Devise de cotation"] == controles.NA
    assert statuts(controles.executer(px, bt, ev, P, {"devise": "EUR"}))["Devise de cotation"] == controles.ECHEC


def test_detecte_un_decalage_oublie():
    px, bt, ev = monter()
    bt.df["exposition"] = bt.df["etat"] * P.levier  # décalage oublié
    s = statuts(controles.executer(px, bt, ev, P))
    assert s["Décalage appliqué une seule fois (exposition = état décalé de d × levier)"] == controles.ECHEC


def test_detecte_un_rendement_le_jour_du_signal():
    px, bt, ev = monter()
    jours = bt.df.index[(bt.df["etat"] != 0) & (bt.df["etat"].shift(1).fillna(0) == 0)]
    bt.df.loc[jours[0], "ret_brut"] = 0.01
    assert statuts(controles.executer(px, bt, ev, P))["Un signal en t ne produit aucun rendement en t"] == controles.ECHEC


def test_detecte_des_frais_qui_ameliorent_le_resultat():
    px, bt, ev = monter()
    bt.df["ret_net"] = bt.df["ret_net"] + 0.01
    assert statuts(controles.executer(px, bt, ev, P))["Les frais n'améliorent jamais le rendement net"] == controles.ECHEC


def test_detecte_un_drawdown_incoherent():
    px, bt, ev = monter()
    bt.df["drawdown"] = 0.0
    assert statuts(controles.executer(px, bt, ev, P))["Drawdown recalculé depuis la courbe de capital NETTE"] == controles.ECHEC


def test_detecte_des_transactions_qui_ne_reconstituent_pas_le_capital():
    px, bt, ev = monter()
    bt.trades.loc[bt.trades.index[0], "resultat_net"] += 500.0
    assert statuts(controles.executer(px, bt, ev, P))["Somme des résultats par transaction = variation du capital"] == controles.ECHEC


def test_detecte_une_donnee_invalide():
    px, bt, ev = monter()
    px_ko = px.copy()
    px_ko.iloc[10] = -1.0
    s = statuts(controles.executer(px_ko, bt, ev, P))
    assert s["Prix finis et strictement positifs"] == controles.ECHEC


def test_sans_transaction_pas_d_erreur_ni_d_echec():
    px = pd.Series(np.linspace(100, 101, 400), index=pd.bdate_range("2020-01-01", periods=400))
    _, bt, ev = monter(px)
    assert bt.trades.empty
    liste = controles.executer(px, bt, ev, P)
    assert [c.nom for c in liste if c.statut == controles.ECHEC] == []


def test_avec_levier_et_long_short_les_controles_restent_ok():
    p = Params(mode="long_short", levier=2.0, frais_bps=10, slippage_bps=5, decalage=2)
    px, bt, ev = monter(p=p)
    assert [c.nom for c in controles.executer(px, bt, ev, p) if c.statut == controles.ECHEC] == []


def test_lancer_pytest_remonte_sortie_et_code(monkeypatch):
    # on NE relance PAS la vraie suite ici (récursion) : on simule le sous-processus
    faux = subprocess.CompletedProcess(args=[], returncode=0, stdout="45 passed in 3.0s\n", stderr="")
    monkeypatch.setattr(controles.subprocess, "run", lambda *a, **k: faux)
    r = controles.lancer_pytest()
    assert r["code"] == 0 and "passed" in r["sortie"]

    def delai(*a, **k):
        raise subprocess.TimeoutExpired(cmd="pytest", timeout=1)

    monkeypatch.setattr(controles.subprocess, "run", delai)
    r = controles.lancer_pytest(timeout=1)
    assert r["code"] is None and "Délai" in r["sortie"]
