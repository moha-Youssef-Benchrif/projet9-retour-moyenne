"""Fabrique le catalogue illustré des fonctionnalités du projet (PDF).

Sources : fonctionnalites/fonctionnalites.md (texte), fonctionnalites/diagrammes/*.mmd (cartes mentales, schémas, feuilles de route),
fonctionnalites/visuels.py (figures calculées avec le vrai code sur le cache local), guide/captures/*.png (captures réelles de l'application).
Les annexes (pages, hypothèses, modules, tests) sont GÉNÉRÉES à partir du code : elles ne peuvent pas diverger du projet.

Usage :  python fonctionnalites/build_fonctionnalites.py
"""
from __future__ import annotations

import ast
import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
from pypdf import PdfReader

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
SORTIE = RACINE / "Projet9_Catalogue_fonctionnalites.pdf"
sys.path.insert(0, str(RACINE / "guide"))
sys.path.insert(0, str(RACINE))

import build_guide as bg  # noqa: E402

from meanrev import __version__  # noqa: E402

DATE = "10 décembre 2026"
DIAGRAMMES = ["carte_fonctionnalites", "architecture", "flux_calcul", "etats", "validation", "navigation", "ingenierie", "roadmap_realisee", "roadmap_suite"]
CSS = bg.CSS + """
figure img.large { max-height: 215mm; }
figure img.moyen { max-height: 120mm; }
.cover .type { letter-spacing: .1em; }
"""


def rendre_diagrammes() -> None:
    bin_dir = RACINE / "dossier" / "tools" / "node_modules" / ".bin"
    mmdc = next((str(b) for b in (bin_dir / "mmdc.cmd", bin_dir / "mmdc") if b.exists()), None) or shutil.which("mmdc")
    cfg = RACINE / "dossier" / "tools" / "puppeteer-config.json"
    for nom in DIAGRAMMES:
        cible = BUILD / f"{nom}.png"
        source = ICI / "diagrammes" / f"{nom}.mmd"
        if mmdc is None:
            if cible.exists():
                print(f"NON EXÉCUTÉ : mmdc introuvable ; {cible.name} existant réutilisé")
                continue
            sys.exit(f"ÉCHEC : mmdc introuvable et {cible.name} absent")
        cmd = [mmdc, "-i", str(source), "-o", str(cible), "-w", "1800", "-s", "2", "-b", "white"]
        if cfg.exists():
            cmd[1:1] = ["-p", str(cfg)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            sys.exit(f"ÉCHEC mmdc sur {nom} : {(res.stderr or res.stdout)[-400:]}")
        bg.rogner_blanc(cible)
        print("OK", cible.name)


# ---------------------------------------------------------------------------------------------------- annexes générées
def annexe_modules() -> str:
    lignes = []
    for f in sorted((RACINE / "meanrev").glob("*.py")):
        if f.name == "__init__.py":
            continue
        src = f.read_text(encoding="utf-8")
        doc = (ast.get_docstring(ast.parse(src)) or "").strip().splitlines()
        lignes.append([f"<code>meanrev/{f.name}</code>", str(len(src.splitlines())), html.escape(doc[0] if doc else "—")])
    app = (RACINE / "app.py").read_text(encoding="utf-8")
    lignes.append(["<code>app.py</code>", str(len(app.splitlines())), "Interface Streamlit (pages, barre latérale, navigation)"])
    return bg._tableau(["Module", "Lignes", "Rôle (première ligne de sa documentation)"], lignes)


def _compter_tests(f: Path) -> int:
    return sum(1 for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))


def annexe_tests() -> str:
    fichiers = sorted((RACINE / "tests").glob("test_*.py"))
    lignes = [[f"<code>tests/{f.name}</code>", str(_compter_tests(f))] for f in fichiers]
    lignes.append(["<b>Total des fonctions de test</b>", f"<b>{sum(_compter_tests(f) for f in fichiers)}</b>"])
    return bg._tableau(["Fichier", "Fonctions de test"], lignes)


def corps_html() -> str:
    md = (ICI / "fonctionnalites.md").read_text(encoding="utf-8")
    blocs = {"{{PAGES}}": bg.annexe_pages(), "{{PARAMS}}": bg.annexe_parametres(), "{{MODULES}}": annexe_modules(), "{{TESTS}}": annexe_tests()}
    for cle, bloc in blocs.items():
        assert cle in md, f"repère {cle} absent de fonctionnalites.md"
        md = md.replace(cle, f'\n<div markdown="0">{bloc}</div>\n')
    return markdown.markdown(md, extensions=["extra", "md_in_html", "sane_lists"], output_format="html5")


def couverture() -> str:
    return ('<section class="cover"><div class="type">Catalogue des fonctionnalités</div>'
            '<div class="titre">Tout ce que fait le projet</div>'
            '<div class="sous">Projet 9 : trading par retour à la moyenne. Chaque fonctionnalité expliquée, avec ses schémas, ses visualisations, '
            'ses cartes mentales et les feuilles de route.</div>'
            f'<table><tr><td>Version du projet</td><td>{html.escape(__version__)}</td></tr>'
            f'<tr><td>Rédigé le</td><td>{DATE}</td></tr>'
            '<tr><td>Visualisations</td><td>calculées avec le code du projet sur le cache local de données (SPY, hypothèses par défaut)</td></tr>'
            '<tr><td>Pour qui</td><td>toute personne qui veut comprendre ce que le projet contient, avant de l\'ouvrir ou de le présenter</td></tr></table>'
            '<div class="mention">Projet éducatif d\'analyse historique. Ce document ne constitue pas un conseil en investissement : '
            'une performance passée ne garantit pas les performances futures.</div></section>')


def assembler(corps: str, pages: dict[str, int] | None) -> str:
    entrees = bg.titres(corps)
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><base href="{ICI.as_uri()}/">'
            f"<title>Projet 9 : catalogue des fonctionnalités</title><style>{CSS}</style></head><body>"
            f"{couverture()}{bg.table_des_matieres(entrees, pages)}{corps}</body></html>")


def imprimer(contenu: str, pdf: Path) -> None:
    src = BUILD / "catalogue.html"
    src.write_text(contenu, encoding="utf-8")
    if pdf.exists():
        pdf.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([bg.navigateur(), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--user-data-dir={Path(tmp) / 'profil'}", f"--print-to-pdf={pdf}", src.as_uri()],
                       capture_output=True, text=True, timeout=300, check=False)
    if not pdf.exists():
        sys.exit("ÉCHEC : PDF non créé")


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    rendre_diagrammes()
    subprocess.run([sys.executable, str(ICI / "visuels.py")], check=True)
    corps = corps_html()
    entrees = [t for _, t in bg.titres(corps)]
    pages: dict[str, int] | None = None
    brut = BUILD / "catalogue_brut.pdf"
    for passe in (1, 2, 3):
        imprimer(assembler(corps, pages), brut)
        sig = bg.signets(brut)
        nouveau = {t: sig.get(t.strip(), 0) for t in entrees if t.strip() in sig}
        print(f"passe {passe} : {len(PdfReader(str(brut)).pages)} pages, {len(nouveau)}/{len(entrees)} titres repérés")
        if nouveau == pages:
            break
        pages = nouveau
    shutil.copyfile(brut, SORTIE)
    print("OK", SORTIE.name, ":", len(PdfReader(str(SORTIE)).pages), "pages")


if __name__ == "__main__":
    main()
