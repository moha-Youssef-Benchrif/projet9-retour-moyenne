"""Moteur de calcul causal et backtest (étape 3).

Conventions (toutes documentées, aucune implicite) :

* Indicateurs : fenêtre de N barres QUI INCLUT la barre du jour t (rolling classique).
      moyenne_t = mean(P_{t-N+1..t}),   sigma_t = std(P_{t-N+1..t}, ddof=1)
      z_t = (P_t - moyenne_t) / sigma_t        (NaN si sigma_t == 0 ou fenêtre incomplète)
  Aucune observation postérieure à t n'est utilisée.
* Un signal est calculé à la CLÔTURE de t. L'état de la stratégie est `etat_t`.
* Décalage : exposition_t = etat_{t-d} * levier (d = 1 par défaut). C'est le SEUL décalage du code
  (fonction `appliquer_decalage`). Avec d=1 la position tenue pendant la barre t+1 gagne le rendement
  P_{t+1}/P_t - 1 : l'exécution est donc supposée à la clôture du jour du signal (hypothèse optimiste,
  voir README ; d=2 donne l'exécution à la clôture suivante).
* Coûts : turnover_t = |exposition_t - exposition_{t-1}| ; coût_t = turnover_t * (frais+slippage)/1e4,
  débité sur le rendement de la barre où la nouvelle exposition est effective.
  Entrée = 1 unité, sortie = 1 unité, retournement direct = 2 unités (mais interdit ici).
* Exécution à l'OUVERTURE (variante, `Params.execution == "ouverture"`) : le signal de la clôture t est exécuté à l'ouverture de t+1 et
  non plus à la clôture de t. Pour la barre k, avec e_k l'exposition effective (même décalage de 1) :
      rendement_k = (1 + e_{k-1} * (O_k/C_{k-1} - 1)) * (1 + e_k * (C_k/O_k - 1)) - 1
  La partie « nuit » (clôture → ouverture) est gagnée par la position encore tenue la veille ; la partie « jour » (ouverture → clôture)
  par la position effective de la barre. Les coûts de turnover sont inchangés. Les stops restent évalués sur les clôtures.
* Coût d'emprunt (`Params.cout_emprunt_pct`) : débité chaque barre sur la part SHORT de l'exposition, au taux annuel / 252.
* Taille de position (`Params.cible_vol_pct`) : 0 = taille fixe (= levier). > 0 = taille FIXÉE À L'ENTRÉE de chaque transaction :
      taille = min(levier, cible / volatilité_réalisée_20j)    (volatilité annualisée, calculée sur les rendements jusqu'à la clôture du signal)
  puis conservée jusqu'à la sortie (pas de rééquilibrage quotidien : il créerait du turnover et des coûts non voulus). Les stops restent
  évalués sur le mouvement du PRIX de l'actif, non sur la perte de la position.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

import numpy as np
import pandas as pd

from . import config
from .config import Params


# ----------------------------------------------------------------------------------------
# Indicateurs
# ----------------------------------------------------------------------------------------
def indicateurs(prix: pd.Series, fenetre: int, k_bandes: float = 2.0) -> pd.DataFrame:
    """Moyenne mobile, écart-type, z-score et bandes de Bollinger (± k_bandes écarts-types)."""
    roll = prix.rolling(window=fenetre, min_periods=fenetre)  # période d'échauffement -> NaN
    moyenne = roll.mean()
    sigma = roll.std(ddof=1)
    sigma_sure = sigma.where(sigma > 0)  # sigma nul -> NaN : évite la division par zéro
    z = (prix - moyenne) / sigma_sure
    return pd.DataFrame({
        "prix": prix, "moyenne": moyenne, "sigma": sigma, "z": z,
        "bande_haute": moyenne + k_bandes * sigma, "bande_basse": moyenne - k_bandes * sigma,
    })


# ----------------------------------------------------------------------------------------
# Machine à états des signaux
# ----------------------------------------------------------------------------------------
def generer_etats(z: np.ndarray, prix: np.ndarray, p: Params, premier_trade: int = 0, tendance: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Calcule l'état voulu à la clôture de chaque barre : +1 long, -1 short, 0 flat.

    Règles :
    * ENTRÉE par franchissement : z_t <= -seuil et z_{t-1} > -seuil (long) ; symétrique pour le short.
      Un franchissement évite de rouvrir immédiatement après un stop tant que z reste extrême.
    * SORTIE : retour vers la moyenne (long : z >= -seuil_sortie), OU stop sur z, OU stop de perte
      depuis l'entrée, OU durée maximale atteinte, OU z indisponible (NaN).
    * Une barre de sortie ne peut pas être aussi une barre d'entrée : pas de retournement direct,
      une position inverse nécessite d'abord un état flat.
    * Aucune entrée avant l'indice `premier_trade` (début de la période évaluée).
    * `tendance` (facultatif, phase 14) : +1 haussière, -1 baissière, 0 inconnue ; un long n'est ouvert qu'en tendance haussière, un short qu'en
      tendance baissière. Le filtre ne porte que sur les ENTRÉES : une position ouverte suit ses règles de sortie habituelles.
    """
    n = len(z)
    etat = np.zeros(n, dtype=int)
    raison = np.full(n, "", dtype=object)
    cur, i_entree, p_entree = 0, 0, 0.0
    for i in range(n):
        zi = z[i]
        if cur != 0:
            if np.isnan(zi):
                cur, raison[i] = 0, "donnée indisponible"
            else:
                retour = zi >= -p.seuil_sortie if cur == 1 else zi <= p.seuil_sortie
                stop_z = p.stop_z > 0 and ((cur == 1 and zi <= -p.stop_z) or (cur == -1 and zi >= p.stop_z))
                stop_perte = p.stop_perte_pct > 0 and cur * (prix[i] / p_entree - 1) <= -p.stop_perte_pct
                duree = p.duree_max > 0 and (i - i_entree) >= p.duree_max
                if stop_z or stop_perte:
                    cur, raison[i] = 0, "stop"
                elif retour:
                    cur, raison[i] = 0, "retour à la moyenne"
                elif duree:
                    cur, raison[i] = 0, "durée maximale"
        elif i >= max(premier_trade, 1) and not np.isnan(zi) and not np.isnan(z[i - 1]):
            tend = 0 if tendance is None else tendance[i]
            if zi <= -p.seuil_entree and z[i - 1] > -p.seuil_entree and (tendance is None or tend > 0):
                cur = 1
            elif p.mode == "long_short" and zi >= p.seuil_entree and z[i - 1] < p.seuil_entree and (tendance is None or tend < 0):
                cur = -1
            if cur != 0:
                i_entree, p_entree = i, prix[i]
        etat[i] = cur
    return etat, raison


def tailles_positions(etat: np.ndarray, prix: pd.Series, p: Params) -> tuple[np.ndarray, int]:
    """Taille (en multiple du capital) de chaque barre : levier fixe, ou cible de volatilité fixée à l'entrée de la transaction.

    Renvoie (tailles, nombre d'entrées sans volatilité calculable). Une entrée dont la volatilité n'est pas disponible
    (début de série) prend le levier plein et est comptée, jamais masquée.
    """
    n = len(etat)
    tailles = np.full(n, float(p.levier))
    if p.cible_vol_pct <= 0:
        return tailles, 0
    vol = prix.pct_change().rolling(config.VOL_FENETRE, min_periods=config.VOL_FENETRE).std(ddof=1).to_numpy() * np.sqrt(config.PERIODES_ANNEE)
    cible = p.cible_vol_pct / 100.0
    sans_vol, courant = 0, p.levier
    for i in range(n):
        if etat[i] != 0 and (i == 0 or etat[i - 1] != etat[i]):        # entrée : la taille se fige ici
            v = vol[i]
            if np.isnan(v) or v <= 0:
                courant, sans_vol = p.levier, sans_vol + 1
            else:
                courant = min(p.levier, cible / v)
        tailles[i] = courant
    return tailles, sans_vol


def appliquer_decalage(etat: pd.Series, decalage: int) -> pd.Series:
    """UNIQUE point où le décalage est appliqué : l'état de t n'agit qu'à t+decalage."""
    return etat.shift(decalage).fillna(0)


# ----------------------------------------------------------------------------------------
# Backtest
# ----------------------------------------------------------------------------------------
def drawdown(capital: pd.Series) -> pd.Series:
    """Perte depuis le plus haut précédent, calculée sur la courbe de capital NETTE."""
    return capital / capital.cummax() - 1.0


@dataclass
class Backtest:
    df: pd.DataFrame
    trades: pd.DataFrame
    params: Params
    avertissements: list = field(default_factory=list)


def backtest(prix: pd.Series, p: Params, debut: pd.Timestamp | str | None = None, fin: pd.Timestamp | str | None = None, ouverture: pd.Series | None = None, score: pd.Series | None = None, tendance: pd.Series | None = None) -> Backtest:
    """Backtest causal sur [debut, fin].

    Les observations AVANT `debut` initialisent seulement les fenêtres glissantes : aucune position
    n'y est ouverte et leurs rendements ne sont pas comptés. Couper les données à `fin` ne change pas
    le passé (tout est causal), ce qui permet d'optimiser sur le Réglage sans voir le Test.
    `score` : série CAUSALE de remplacement du z-score (même convention : négatif = survendu), fournie par `regles` ; le moteur, les stops, les coûts
    et les transactions sont inchangés. Sans `score`, le z-score classique est utilisé.
    `tendance` : série CAUSALE (+1 haussière, -1 baissière, 0 inconnue), fournie par `filtre` : elle ne conditionne que les entrées (phase 14).
    `ouverture` : prix d'ouverture ajustés (même échelle que `prix`), obligatoires si `p.execution == "ouverture"`.
    """
    p.valider()
    if p.execution == "ouverture" and ouverture is None:
        raise ValueError("L'exécution à l'ouverture exige la série des prix d'ouverture.")
    prix = prix.sort_index()
    prix = prix[~prix.index.duplicated(keep="last")].dropna()
    prix = prix[prix > 0]
    avert: list[str] = []
    if fin is not None:
        prix = prix[prix.index <= pd.Timestamp(fin)]
    if len(prix) < p.fenetre + 2:
        avert.append(f"Série trop courte ({len(prix)} points pour une fenêtre de {p.fenetre}) : aucun calcul.")
        return Backtest(_df_vide(), _trades_vides(), p, avert)

    ind = indicateurs(prix, p.fenetre, p.seuil_entree)
    if score is not None:
        ind["z"] = score.reindex(prix.index)
    i0 = int(prix.index.searchsorted(pd.Timestamp(debut))) if debut is not None else 0
    tend_arr = None if tendance is None else tendance.reindex(prix.index).fillna(0).to_numpy()
    etat_arr, raison = generer_etats(ind["z"].to_numpy(), prix.to_numpy(), p, premier_trade=i0, tendance=tend_arr)
    etat = pd.Series(etat_arr, index=prix.index)
    tailles, sans_vol = tailles_positions(etat_arr, prix, p)
    if sans_vol:
        avert.append(f"{sans_vol} entrée(s) sans volatilité calculable ({config.VOL_FENETRE} jours) : taille égale au levier plein.")
    expo = appliquer_decalage(pd.Series(etat_arr * tailles, index=prix.index), p.decalage)

    ret_actif = prix.pct_change().fillna(0.0)
    open_s = None
    if p.execution == "ouverture":
        open_s = pd.to_numeric(pd.Series(ouverture), errors="coerce").reindex(prix.index)
        open_s = open_s.where(open_s > 0)
        manquantes = int(open_s.isna().sum())
        if manquantes:   # pas de prix inventé : sans ouverture, on suppose ouverture = clôture de la veille (aucun écart de nuit)
            avert.append(f"{manquantes} barre(s) sans prix d'ouverture : ouverture supposée égale à la clôture de la veille.")
            open_s = open_s.fillna(prix.shift(1)).fillna(prix)
        nuit = (open_s / prix.shift(1) - 1.0).fillna(0.0)
        jour = prix / open_s - 1.0
        brut = (1.0 + expo.shift(1).fillna(0.0) * nuit) * (1.0 + expo * jour) - 1.0
    else:
        brut = expo * ret_actif
    turnover = expo.diff().abs()
    turnover.iloc[0] = abs(expo.iloc[0])
    cout = turnover * (p.frais_bps + p.slippage_bps) / 1e4
    emprunt = (-expo).clip(lower=0.0) * (p.cout_emprunt_pct / 100.0) / config.PERIODES_ANNEE
    net = (brut - cout - emprunt).clip(lower=-1.0)  # une perte > 100 % est plafonnée (ruine)

    df = ind.copy()
    df["etat"], df["exposition"] = etat, expo
    df["ret_actif"], df["ret_brut"], df["turnover"], df["cout"], df["ret_net"] = ret_actif, brut, turnover, cout, net
    df["cout_emprunt"] = emprunt
    df = df.iloc[i0:].copy()  # seule la période évaluée est comptée
    df["capital"] = p.capital * (1.0 + df["ret_net"]).cumprod()
    df["capital_brut"] = p.capital * (1.0 + df["ret_brut"]).cumprod()
    df["drawdown"] = drawdown(df["capital"])
    df.attrs["debut_evalue"] = df.index[0]

    tr = _extraire_transactions(df, prix, raison, p, i0, open_s)
    if tr.empty:
        avert.append("Aucune transaction sur la période : les métriques de transaction sont indisponibles.")
    return Backtest(df, tr, p, avert)


def _df_vide() -> pd.DataFrame:
    cols = ["prix", "moyenne", "sigma", "z", "bande_haute", "bande_basse", "etat", "exposition", "ret_actif",
            "ret_brut", "turnover", "cout", "ret_net", "cout_emprunt", "capital", "capital_brut", "drawdown"]
    return pd.DataFrame(columns=cols, index=pd.DatetimeIndex([], name="Date"), dtype=float)


def _trades_vides() -> pd.DataFrame:
    return pd.DataFrame(columns=["sens", "date_entree", "date_sortie", "prix_entree", "prix_sortie", "jours",
                                 "rendement_brut", "rendement_net", "resultat_net", "raison_sortie", "statut"])


def _extraire_transactions(df: pd.DataFrame, prix: pd.Series, raison: np.ndarray | pd.Series, p: Params, i0: int, open_s: pd.Series | None = None) -> pd.DataFrame:
    """Une transaction = suite de barres d'exposition de même signe.

    Date d'entrée = première barre exposée ; date de sortie = première barre à nouveau flat (barre où
    le coût de sortie est débité). Prix d'entrée/sortie = prix de référence d'exécution : clôture de la
    barre précédant la première / la dernière barre exposée (clôture du signal pour décalage = 1).
    Résultat net en devise = capital avant entrée × rendement net composé (coûts inclus).
    Exécution à l'ouverture : prix d'entrée = ouverture de la première barre exposée, prix de sortie = ouverture de la barre de sortie.
    """
    expo = np.sign(df["exposition"].to_numpy())
    net, brut = df["ret_net"].to_numpy(), df["ret_brut"].to_numpy()
    cap = df["capital"].to_numpy()
    n = len(df)
    lignes, i = [], 0
    while i < n:
        if expo[i] == 0:
            i += 1
            continue
        a, sens = i, expo[i]
        while i < n and expo[i] == sens:
            i += 1
        b = i - 1                        # dernière barre exposée
        ouverte = i >= n                 # toujours ouverte à la fin des données
        e = b if ouverte else i          # barre de sortie (coût de sortie débité)
        g_net = float(np.prod(1 + net[a:e + 1]) - 1)
        g_brut = float(np.prod(1 + brut[a:e + 1]) - 1)
        cap_av = cap[a - 1] if a > 0 else p.capital
        idx = df.index
        def pos(k: int) -> int:   # position de la barre k de `df` dans la série de prix (dates uniques : un entier)
            return cast(int, prix.index.get_loc(df.index[k]))
        lignes.append({
            "sens": "long" if sens > 0 else "short",
            "date_entree": idx[a], "date_sortie": pd.NaT if ouverte else idx[e],
            "prix_entree": (float(open_s.iloc[pos(a)]) if open_s is not None else float(prix.iloc[pos(a) - 1]) if pos(a) > 0 else np.nan),
            "prix_sortie": np.nan if ouverte else float(open_s.iloc[pos(e)]) if open_s is not None else float(prix.iloc[pos(b)]),
            "jours": int(b - a + 1), "rendement_brut": g_brut, "rendement_net": g_net,
            "resultat_net": float(cap_av * g_net),
            "raison_sortie": "position ouverte" if ouverte else str(raison[pos(e) - p.decalage]),
            "statut": "ouverte" if ouverte else "clôturée",
        })
    return pd.DataFrame(lignes) if lignes else _trades_vides()
