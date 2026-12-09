"""Formats d'affichage français : espace fine pour les milliers, virgule décimale, « n/d » si inconnu.

Les curseurs et champs numériques de Streamlit suivent la langue du navigateur : ils ne passent pas par ici.
"""
from __future__ import annotations

import math

ESPACE = "\u202f"  # espace fine insécable


def _inconnu(x: float | None) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


def entier(n: float | None) -> str:
    """5513 -> « 5 513 »."""
    return "n/d" if n is None or _inconnu(n) else f"{int(n):,}".replace(",", ESPACE)


def nombre(x: float | None, decimales: int = 2) -> str:
    """1234.5 -> « 1 234,50 »."""
    if x is None or _inconnu(x):    # `x is None` rend le rétrécissement de type explicite pour mypy
        return "n/d"
    return f"{x:,.{decimales}f}".replace(",", ESPACE).replace(".", ",")


def pct(x: float | None, decimales: int = 1) -> str:
    """0.725 -> « 72,5 % » (la valeur est une fraction)."""
    if x is None or _inconnu(x):    # `x is None` rend le rétrécissement de type explicite pour mypy
        return "n/d"
    return nombre(x * 100, decimales) + ESPACE + "%"


def points(x: float | None, decimales: int = 1) -> str:
    """Écart signé en points de pourcentage : 0.141 -> « +14,1 pts » (la valeur est une différence de fractions)."""
    if x is None or _inconnu(x):    # `x is None` rend le rétrécissement de type explicite pour mypy
        return "n/d"
    signe = "+" if x >= 0 else "−"
    return f"{signe}{nombre(abs(x) * 100, decimales)}{ESPACE}pts"


def ecart(x: float | None, decimales: int = 2) -> str:
    """Écart signé d'une grandeur sans unité (par ex. un Sharpe) : « +0,35 » ou « −0,35 »."""
    if x is None or _inconnu(x):    # `x is None` rend le rétrécissement de type explicite pour mypy
        return "n/d"
    return ("+" if x >= 0 else "−") + nombre(abs(x), decimales)


def _pluriel(n: int, mot: str) -> str:
    return f"{entier(n)} {mot}" + ("s" if n > 1 else "")


def resume_nettoyage(rap: dict) -> str:
    """Rapport de nettoyage en phrase lisible (au lieu d'un dictionnaire Python brut)."""
    return ("Nettoyage : " + _pluriel(rap.get("lignes_brutes", 0), "ligne") + " reçue" + ("s" if rap.get("lignes_brutes", 0) > 1 else "")
            + ", " + _pluriel(rap.get("doublons", 0), "doublon") + " supprimé" + ("s" if rap.get("doublons", 0) > 1 else "")
            + ", " + _pluriel(rap.get("invalides", 0), "valeur") + " invalide" + ("s" if rap.get("invalides", 0) > 1 else "") + " retirée"
            + ("s" if rap.get("invalides", 0) > 1 else "")
            + ", " + _pluriel(rap.get("sauts_extremes", 0), "saut") + " de plus de 40 % signalé" + ("s" if rap.get("sauts_extremes", 0) > 1 else "")
            + " (non supprimé" + ("s" if rap.get("sauts_extremes", 0) > 1 else "") + "), "
            + _pluriel(rap.get("lignes_nettes", 0), "ligne") + " retenue" + ("s" if rap.get("lignes_nettes", 0) > 1 else "") + ".")
