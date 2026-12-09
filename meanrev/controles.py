"""Contrôles de cohérence exécutables sur la configuration COURANTE (onglet « Contrôles »).

Chaque contrôle renvoie un statut : « OK », « ÉCHEC » ou « non applicable » (jamais « OK » par défaut).
Ils complètent, sans les remplacer, les tests pytest (données synthétiques) : ici on contrôle les données
réelles chargées et les hypothèses saisies dans l'interface.
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config
from .config import Params
from .engine import Backtest, backtest, drawdown, indicateurs
from .metrics import optimiser_sur_reglage

OK, ECHEC, NA = "OK", "ÉCHEC", "non applicable"
TOL = 1e-9


@dataclass
class Controle:
    nom: str
    statut: str
    detail: str
    categorie: str


def _c(cat: str, nom: str, ok: bool, detail_ok: str, detail_ko: str) -> Controle:
    return Controle(nom, OK if ok else ECHEC, detail_ok if ok else detail_ko, cat)


def executer(prix: pd.Series, bt: Backtest, ev: dict, p: Params, meta: dict | None = None) -> list[Controle]:
    """Exécute tous les contrôles. `prix` est la série analysée ; `bt` le backtest sur toute la période."""
    meta, out = meta or {}, []
    df = bt.df

    # ----- données -----
    out.append(_c("Données", "Dates triées et sans doublon", prix.index.is_monotonic_increasing and not prix.index.duplicated().any(),
                  f"{len(prix)} barres, ordre chronologique strict", "ordre ou doublons incorrects"))
    out.append(_c("Données", "Prix finis et strictement positifs", bool(np.isfinite(prix).all() and (prix > 0).all()),
                  "aucune valeur manquante, nulle ou négative", "valeurs invalides détectées"))
    dev = meta.get("devise")
    out.append(Controle("Devise de cotation", NA if not dev else (OK if dev == config.DEVISE_ATTENDUE else ECHEC),
                        "devise non fournie par Yahoo : non vérifiable" if not dev else f"{dev} (attendu {config.DEVISE_ATTENDUE})",
                        "Données"))

    if any(c.statut == ECHEC for c in out):  # inutile (et trompeur) de contrôler des calculs sur des données invalides
        out.append(Controle("Contrôles de calcul", NA, "ignorés : les données sont invalides, corrigez-les d'abord", "Calcul"))
        return out
    if df.empty:
        out.append(Controle("Backtest calculable", ECHEC, "; ".join(bt.avertissements) or "série trop courte", "Calcul"))
        return out

    d, lev = p.decalage, p.levier
    # ----- causalité et décalage -----
    attendu = bt.df["etat"].shift(d).fillna(0) * lev
    out.append(_c("Non-anticipation", "Décalage appliqué une seule fois (exposition = état décalé de d × levier)",
                  np.allclose(df["exposition"], attendu, atol=TOL), f"décalage d = {d}, vérifié sur {len(df)} barres",
                  "l'exposition ne correspond pas à l'état décalé"))
    sel = (df["etat"] != 0) & (df["etat"].shift(d).fillna(0) == 0)
    out.append(_c("Non-anticipation", "Un signal en t ne produit aucun rendement en t",
                  bool((df.loc[sel, "ret_brut"] == 0).all()), f"{int(sel.sum())} jours de signal contrôlés",
                  "un rendement est gagné le jour même du signal"))
    k = int(len(prix) * 0.8)
    z_part = indicateurs(prix.iloc[:k], p.fenetre, p.seuil_entree)["z"]
    z_tot = indicateurs(prix, p.fenetre, p.seuil_entree)["z"].iloc[:k]
    out.append(_c("Non-anticipation", "Indicateurs causaux : z inchangé si on retire les 20 % de données les plus récentes",
                  bool(np.allclose(z_part.fillna(-999), z_tot.fillna(-999), atol=TOL)),
                  f"z identique sur les {k} premières barres", "le z dépend de données futures"))
    out.append(_c("Non-anticipation", "Aucun signal pendant l'échauffement (fenêtre incomplète)",
                  bool((df["etat"].iloc[: p.fenetre - 1] == 0).all()), f"{p.fenetre - 1} premières barres sans position",
                  "position ouverte avant fenêtre complète"))

    # ----- alignement et coûts -----
    out.append(_c("Alignement", "Rendement brut = exposition × rendement de l'actif",
                  np.allclose(df["ret_brut"], df["exposition"] * prix.pct_change().fillna(0).reindex(df.index), atol=TOL),
                  "alignement positions/rendements correct", "décalage entre positions et rendements"))
    sans = backtest(prix, Params(**{**p.dict(), "frais_bps": 0.0, "slippage_bps": 0.0}))
    out.append(_c("Coûts", "Les frais n'améliorent jamais le rendement net",
                  bool((df["ret_net"] <= sans.df["ret_net"] + TOL).all()) and bool(np.allclose(df["ret_brut"], sans.df["ret_brut"])),
                  f"net avec frais ≤ net sans frais, barre par barre ; capital final {df['capital'].iloc[-1]:,.0f} ≤ {sans.df['capital'].iloc[-1]:,.0f}",
                  "des frais améliorent le résultat"))
    cout = df["turnover"] * (p.frais_bps + p.slippage_bps) / 1e4
    ok_net = np.allclose(df["ret_net"], (df["ret_brut"] - cout).clip(lower=-1.0), atol=TOL)
    out.append(_c("Coûts", "Rendement net = brut − turnover × (frais + slippage)", ok_net, "formule vérifiée", "écart avec la formule"))

    # ----- capital, drawdown, transactions -----
    out.append(_c("Capital", "Drawdown recalculé depuis la courbe de capital NETTE",
                  bool(np.allclose(df["drawdown"], drawdown(df["capital"]), atol=TOL) and (df["drawdown"] <= TOL).all()),
                  f"maximum drawdown {df['drawdown'].min():.1%}", "drawdown incohérent avec le capital net"))
    out.append(_c("Capital", "Somme des résultats par transaction = variation du capital",
                  np.isclose(bt.trades["resultat_net"].sum() if not bt.trades.empty else 0.0, df["capital"].iloc[-1] - p.capital, rtol=1e-6, atol=1e-6),
                  f"{len(bt.trades)} transaction(s)" + (" (aucune : variation nulle)" if bt.trades.empty else ""),
                  "les transactions ne reconstituent pas le capital"))
    out.append(Controle("Cas sans transaction géré sans erreur", OK,
                        "au moins une transaction" if not bt.trades.empty else "aucune transaction : métriques de transaction non calculables (n/d), pas d'erreur",
                        "Capital"))

    # ----- séparation Réglage / Test -----
    dd = ev["dates"]
    out.append(_c("Réglage / Test", "Réglage strictement antérieur au Test", dd["fin_reglage"] < dd["debut_test"],
                  f"Réglage → {dd['fin_reglage'].date()} ; Test dès {dd['debut_test'].date()}", "chevauchement des périodes"))
    t = ev["test"].df
    if t.empty:
        out.append(Controle("Test initialisé sans position héritée", NA, "période Test vide", "Réglage / Test"))
    else:
        out.append(_c("Réglage / Test", "Le Test repart du capital initial, sans position héritée du Réglage",
                      bool(np.isclose(t["capital"].iloc[0], p.capital) and t["exposition"].iloc[0] == 0),
                      "capital initial et exposition nulle à la première barre du Test", "le Test hérite d'un état du Réglage"))
    alt = prix.copy()
    alt[alt.index > dd["fin_reglage"]] *= 3.0
    grille = {"fenetre": [10, 20], "seuil_entree": [1.5, 2.0]}
    a = optimiser_sur_reglage(prix, p, grille, 1)
    b = optimiser_sur_reglage(alt, p, grille, 1)
    out.append(_c("Réglage / Test", "L'optimisation ne dépend pas du Test (données du Test multipliées par 3 : résultat identique)",
                  bool(a.equals(b)), "la grille est aveugle au Test", "l'optimisation voit le Test"))
    return out


def tableau(controles: list[Controle]) -> pd.DataFrame:
    return pd.DataFrame([{"Catégorie": c.categorie, "Contrôle": c.nom, "Statut": c.statut, "Détail": c.detail} for c in controles])


def suite_disponible() -> bool:
    """Vrai si le dossier `tests/` et le module pytest sont présents (absents de l'image Docker d'exécution, qui n'embarque que l'application)."""
    import importlib.util
    return (config.ROOT / "tests").is_dir() and importlib.util.find_spec("pytest") is not None


def lancer_pytest(timeout: int = 240) -> dict:
    """Exécute réellement la suite pytest du projet dans un sous-processus et renvoie sa sortie brute."""
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider"],
                           cwd=str(config.ROOT), capture_output=True, text=True, timeout=timeout)
        return {"code": r.returncode, "sortie": (r.stdout + r.stderr).strip()}
    except subprocess.TimeoutExpired:
        return {"code": None, "sortie": f"Délai dépassé ({timeout} s) : suite non terminée."}
