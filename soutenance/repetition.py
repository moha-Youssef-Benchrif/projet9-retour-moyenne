"""Répétition de soutenance : pose au hasard les questions du jury de REVISION.md §6, minute la réponse, puis montre la réponse modèle.

Usage (dans un terminal) :
    python soutenance/repetition.py                    # 10 questions tirées au hasard, 60 s pour répondre à chacune
    python soutenance/repetition.py --nombre 35        # toutes les questions, ou presque
    python soutenance/repetition.py --section H        # seulement une section (A à I)
    python soutenance/repetition.py --liste            # liste les questions sans les poser
    python soutenance/repetition.py --graine 7         # tirage reproductible

Pour chaque question : répondez À VOIX HAUTE, avec vos mots, puis appuyez sur Entrée pour voir la réponse modèle et votre temps.
Rien n'est évalué automatiquement : la comparaison avec la réponse modèle est un exercice de lecture critique, pas une note.
"""
from __future__ import annotations

import argparse
import random
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REVISION = Path(__file__).resolve().parent.parent / "REVISION.md"
DEBUT = "## 6. Questions du jury"
FIN = "## 7. "


@dataclass(frozen=True)
class Question:
    numero: int
    section: str      # lettre A à I
    theme: str        # titre de la section
    enonce: str
    reponse: str


def lire_questions(texte: str | None = None) -> list[Question]:
    """Extrait les questions numérotées de la section 6 de REVISION.md (ordre du document)."""
    if texte is None:
        texte = REVISION.read_text(encoding="utf-8")
    debut = texte.index(DEBUT)
    fin = texte.index(FIN, debut)
    corps = texte[debut:fin]
    questions: list[Question] = []
    section, theme = "", ""
    morceaux = re.split(r"(?m)^(?=### |\*\*\d+\. )", corps)
    for m in morceaux:
        titre = re.match(r"### ([A-Z])\. (.+)", m)
        if titre:
            section, theme = titre.group(1), titre.group(2).strip()
            continue
        q = re.match(r"\*\*(\d+)\. (.+?)\*\*\s*\n(.*)", m, flags=re.S)
        if q:
            reponse = re.sub(r"\n---\s*$", "", q.group(3)).strip()
            questions.append(Question(int(q.group(1)), section, theme, q.group(2).strip(), reponse))
    return questions


def tirer(questions: list[Question], nombre: int, section: str | None = None, graine: int | None = None) -> list[Question]:
    """Tire `nombre` questions au hasard (toutes si `nombre` dépasse le total), éventuellement dans une seule section."""
    pool = [q for q in questions if section is None or q.section == section.upper()]
    rng = random.Random(graine)
    return rng.sample(pool, min(nombre, len(pool)))


_REPLI = {"\u2212": "-", "\u2192": "->", "\u2265": ">=", "\u2264": "<=", "\u2248": "~", "\u03c3": "sigma", "\u00d7": "x", "\u2019": "'", "\u2026": "...", "\u00a0": " ", "\u202f": " "}


def sur_console(texte: str) -> str:
    """Rend `texte` affichable sur la console courante : les consoles Windows en cp1252 ne savent pas écrire « − » ou « → »."""
    encodage = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        texte.encode(encodage)
        return texte
    except UnicodeEncodeError:
        for src, dst in _REPLI.items():
            texte = texte.replace(src, dst)
        return texte.encode(encodage, errors="replace").decode(encodage)


def repeter(questions: list[Question], duree: int, lire: Callable[[str], str] = input, afficher: Callable[[str], None] = lambda t: print(sur_console(t)),
            horloge: Callable[[], float] = time.monotonic) -> list[tuple[int, float]]:
    """Pose les questions une à une ; renvoie les couples (numéro, secondes écoulées)."""
    temps: list[tuple[int, float]] = []
    try:
        _boucle(questions, duree, lire, afficher, horloge, temps)
    except (EOFError, KeyboardInterrupt):   # fin de saisie ou Ctrl+C : on rend ce qui a été travaillé
        afficher("\n(Séance interrompue.)")
    return temps


def _boucle(questions: list[Question], duree: int, lire: Callable[[str], str], afficher: Callable[[str], None],
            horloge: Callable[[], float], temps: list[tuple[int, float]]) -> None:
    for i, q in enumerate(questions, 1):
        afficher(f"\n— Question {i}/{len(questions)} · n° {q.numero} · {q.section}. {q.theme} —")
        afficher(q.enonce)
        debut = horloge()
        lire(f"[Répondez à voix haute (cible : {duree} s), puis Entrée] ")
        ecoule = horloge() - debut
        temps.append((q.numero, ecoule))
        afficher(f"Votre temps : {ecoule:.0f} s" + (" (au-delà de la cible : resserrez)" if ecoule > duree else ""))
        afficher("\nRéponse modèle :\n" + q.reponse)
        if lire("[Entrée pour la suite, q pour arrêter] ").strip().lower() == "q":
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Répétition de soutenance avec les questions de REVISION.md §6")
    parser.add_argument("--nombre", type=int, default=10, help="nombre de questions tirées (défaut : 10)")
    parser.add_argument("--section", help="lettre de section (A à I)")
    parser.add_argument("--duree", type=int, default=60, help="durée cible de réponse en secondes (défaut : 60)")
    parser.add_argument("--graine", type=int, help="graine du tirage (tirage reproductible)")
    parser.add_argument("--liste", action="store_true", help="liste les questions sans les poser")
    args = parser.parse_args()
    questions = lire_questions()
    if args.liste:
        for q in questions:
            print(sur_console(f"{q.numero:>2} [{q.section}] {q.enonce}"))
        print(f"\n{len(questions)} questions.")
        return
    choisies = tirer(questions, args.nombre, args.section, args.graine)
    if not choisies:
        raise SystemExit("Aucune question pour cette section.")
    temps = repeter(choisies, args.duree)
    if temps:
        moyenne = sum(t for _, t in temps) / len(temps)
        print(f"\n{len(temps)} question(s) travaillée(s) ; temps moyen : {moyenne:.0f} s. Reprenez celles où vous avez hésité.")


if __name__ == "__main__":
    main()
