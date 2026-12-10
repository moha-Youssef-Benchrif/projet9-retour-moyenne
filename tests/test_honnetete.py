"""Garde-fou d'honnêteté (phase 12) : aucun texte affiché ne doit promettre un gain ni désigner une « meilleure » stratégie.

Le test lit le CODE (arbre syntaxique), pas des résultats : il couvre toutes les branches de texte, y compris celles qu'aucune donnée de test n'atteint.
Les docstrings sont ignorées (elles décrivent le principe) ; les formules de désaveu (« ne conclut jamais… ») ne contiennent pas les motifs interdits.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
FICHIERS = ["app.py", "meanrev/lecture.py", "meanrev/onboarding.py", "meanrev/aide.py", "meanrev/regles.py", "meanrev/portefeuille.py",
            "meanrev/couts.py", "meanrev/robustesse.py", "meanrev/statistiques.py", "meanrev/diagnostic.py"]
INTERDITS = re.compile(r"rentable|profitable|meilleure strat[ée]gie|strat[ée]gie gagnante|r[èe]gle gagnante|garantit un (gain|rendement)|"
                       r"assur[ée] de gagner|vous allez gagner|achetez |vendez ", re.IGNORECASE)


NEGATION = re.compile(r"\b(ni|aucune?|jamais|pas|ne)\b|n'", re.IGNORECASE)


def formulations_interdites(texte: str) -> list[str]:
    """Motifs interdits, sauf s'ils sont niés juste avant (« ne dit ni que la stratégie est rentable », « aucune règle gagnante »)."""
    return [m.group(0) for m in INTERDITS.finditer(texte) if not NEGATION.search(texte[max(0, m.start() - 70):m.start()])]


def textes_affiches(source: str) -> list[tuple[int, str]]:
    """Toutes les chaînes du code, hors docstrings, avec leur numéro de ligne."""
    arbre = ast.parse(source)
    docstrings = set()
    for n in ast.walk(arbre):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body:
            premier = n.body[0]
            if isinstance(premier, ast.Expr) and isinstance(premier.value, ast.Constant) and isinstance(premier.value.value, str):
                docstrings.add(id(premier.value))
    return [(n.lineno, n.value) for n in ast.walk(arbre) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings]


@pytest.mark.parametrize("fichier", FICHIERS)
def test_aucun_texte_ne_promet_un_gain_ni_ne_designe_une_meilleure_strategie(fichier):
    source = (RACINE / fichier).read_text(encoding="utf-8")
    fautes = [(ligne, t[:90]) for ligne, t in textes_affiches(source) if formulations_interdites(t)]
    assert not fautes, f"{fichier} : formulation interdite {fautes}"


def test_le_garde_fou_detecte_une_formulation_interdite_et_ignore_les_docstrings():
    mauvais = 'def f():\n    """Docstring : stratégie rentable (ignorée)."""\n    return "Cette stratégie est rentable"\n'
    trouves = [t for _, t in textes_affiches(mauvais) if formulations_interdites(t)]
    assert trouves == ["Cette stratégie est rentable"]
    assert not any(formulations_interdites(t) for _, t in textes_affiches('def f():\n    """rentable"""\n    return "ne conclut jamais"\n'))
    assert not formulations_interdites("Elle ne dit ni que la stratégie est rentable ni qu'elle le restera.")
    assert formulations_interdites("Nous pensons que la stratégie est rentable.")
