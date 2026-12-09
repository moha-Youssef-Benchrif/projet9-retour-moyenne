"""Mode quiz : les questions et les réponses sont LUES dans REVISION.md (aucune copie), donc toujours à jour avec la fiche.

Deux sources : les « Questions du jury » (§6, regroupées par thème A à I) et les « Questions éclair » de l'auto-test (§8).
Aucun calcul de note « intelligent » : l'utilisateur dit lui-même s'il savait ; l'outil ne fait que tirer, montrer et compter.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path

from . import config

REVISION = config.ROOT / "REVISION.md"
JURY, ECLAIR = "jury", "éclair"

_RE_QUESTION = re.compile(r"^\*\*(\d+)\.\s+(.+?)\*\*\s*$")
_RE_THEME = re.compile(r"^###\s+([A-Z])\.\s+(.+?)\s*$")
_RE_LISTE = re.compile(r"^(\d+)\.\s+(.+?)\s*$")


@dataclass(frozen=True)
class Question:
    id: str            # « J12 » (jury) ou « E3 » (éclair) : stable, sert de clé de suivi
    source: str        # JURY ou ECLAIR
    theme: str         # « A. Concept et stratégie » ou « Questions éclair »
    question: str
    reponse: str       # markdown


def _section(texte: str, debut: str, fin: str) -> list[str]:
    """Lignes comprises entre le titre qui commence par `debut` et celui qui commence par `fin` (exclus)."""
    lignes, dedans = [], False
    for ligne in texte.splitlines():
        if ligne.startswith(debut):
            dedans = True
            continue
        if dedans and ligne.startswith(fin):
            break
        if dedans:
            lignes.append(ligne)
    return lignes


def _parser_jury(lignes: list[str]) -> list[Question]:
    out: list[Question] = []
    corps: list[str] = []
    theme, courant = "", None

    def clore() -> None:
        if courant is not None:
            reponse = "\n".join(corps).strip()
            if reponse:
                out.append(Question(f"J{courant[0]}", JURY, theme, courant[1], reponse))

    for ligne in lignes:
        t = _RE_THEME.match(ligne)
        q = _RE_QUESTION.match(ligne)
        if t or q or ligne.strip() == "---":
            clore()
            courant, corps = None, []
            if t:
                theme = f"{t.group(1)}. {t.group(2)}"
            if q:
                courant = (int(q.group(1)), q.group(2))
        elif courant is not None:
            corps.append(ligne)
    clore()
    return out


def _parser_eclair(lignes: list[str]) -> list[Question]:
    questions: dict[int, str] = {}
    reponses: dict[int, str] = {}
    cible = None
    for ligne in lignes:
        if ligne.startswith("**Questions"):
            cible = questions
        elif ligne.startswith("**Réponses"):
            cible = reponses
        elif ligne.strip() == "---":
            break
        elif cible is not None and (m := _RE_LISTE.match(ligne)):
            cible[int(m.group(1))] = m.group(2)
    return [Question(f"E{n}", ECLAIR, "Questions éclair", questions[n], reponses[n]) for n in sorted(questions) if n in reponses]


def parser(texte: str) -> list[Question]:
    """Toutes les questions d'un texte au format de REVISION.md (liste vide si le format n'est pas reconnu)."""
    jury = _parser_jury(_section(texte, "## 6.", "## 7."))
    eclair = _parser_eclair(_section(texte, "## 8.", "## 9."))
    return jury + eclair


def charger(chemin: Path | None = None) -> list[Question]:
    """Lit REVISION.md ; liste vide si le fichier est absent (le quiz le signale, il n'invente rien)."""
    chemin = chemin or REVISION
    try:
        return parser(chemin.read_text(encoding="utf-8"))
    except OSError:
        return []


def themes(questions: list[Question]) -> list[str]:
    """Thèmes dans l'ordre d'apparition."""
    return list(dict.fromkeys(q.theme for q in questions))


def ordre(questions: list[Question], theme: str | None, graine: int) -> list[str]:
    """Identifiants des questions d'un thème (ou de tous) dans un ordre mélangé reproductible pour une graine donnée."""
    ids = [q.id for q in questions if theme is None or q.theme == theme]
    random.Random(graine).shuffle(ids)
    return ids


def bilan(suivi: dict[str, bool], questions: list[Question], theme: str | None = None) -> dict:
    """Décompte à partir de ce que l'utilisateur a déclaré : {"vues", "sues", "a_revoir", "total", "ids_a_revoir"}."""
    ids = {q.id for q in questions if theme is None or q.theme == theme}
    vus = {i: v for i, v in suivi.items() if i in ids}
    a_revoir = [i for i, v in vus.items() if not v]
    return {"vues": len(vus), "sues": sum(vus.values()), "a_revoir": len(a_revoir), "total": len(ids), "ids_a_revoir": a_revoir}
