"""Fabrique le guide d'utilisation et d'interprétation du site (PDF).

Sources : guide/guide.md (texte), guide/diagrammes/*.mmd (cartes mentales et arbre de décision), guide/captures/*.png (captures RÉELLES
de l'application, faites par guide/capture_guide.js). Les annexes (pages, hypothèses par défaut, glossaire, limites) sont GÉNÉRÉES à partir
du code (`navigation`, `config`, `aide`) : elles ne peuvent pas diverger de l'application.

Étapes : (1) diagrammes Mermaid -> PNG (mmdc) ; (2) formules du glossaire -> PNG (matplotlib) ; (3) Markdown -> HTML ; (4) HTML -> PDF avec Edge ou
Chrome, en deux passes pour que la table des matières porte les bons numéros de page.

Usage :  python guide/build_guide.py
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402
from pypdf import PdfReader  # noqa: E402

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
SORTIE = RACINE / "Projet9_Guide_utilisation.pdf"
sys.path.insert(0, str(RACINE))

from meanrev import __version__, aide, config, navigation  # noqa: E402

DATE = "9 décembre 2026"
DPI_EQ = 240

CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; @bottom-center { content: counter(page); font-size: 9pt; color: #666; } }
@page :first { margin: 0; @bottom-center { content: none; } }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #1a1a1a; overflow-wrap: anywhere; }
h1 { font-size: 20pt; color: #12456e; border-bottom: 2px solid #1f77b4; padding-bottom: 3px; margin: 0 0 10px; break-before: page; }
h2 { font-size: 13.5pt; color: #1f77b4; margin: 16px 0 5px; break-after: avoid; }
h3 { font-size: 11pt; color: #12456e; margin: 10px 0 3px; break-after: avoid; }
p { margin: 5px 0; }
ul, ol { margin: 4px 0 6px 18px; padding: 0; }
li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 7px 0 10px; font-size: 8.7pt; }
th, td { border: 1px solid #b9c3cc; padding: 3px 6px; text-align: left; vertical-align: top; }
th:first-child, td:first-child { min-width: 7mm; }
th { background: #e8eff5; color: #12456e; }
tr { break-inside: avoid; }
code { font-family: Consolas, 'Courier New', monospace; font-size: 9pt; background: #f1f3f5; padding: 0 3px; border-radius: 2px; }
pre { background: #f1f3f5; padding: 6px 10px; border-radius: 3px; font-size: 9pt; break-inside: avoid; }
pre code { background: none; padding: 0; }
figure { margin: 10px 0 12px; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 150mm; border: 1px solid #ccd3d9; }
figure img.haute { max-height: 205mm; max-width: 120mm; }
figure img.etroit { max-height: 190mm; max-width: 62mm; }
figcaption { font-size: 8.8pt; color: #444; margin-top: 3px; text-align: left; }
.encadre { border-left: 4px solid #1f77b4; background: #eef4f9; padding: 6px 10px; margin: 9px 0; break-inside: avoid; }
.encadre p { margin: 3px 0; }
.encadre.avert { border-color: #7a5416; background: #f3ead7; }
.encadre.note { border-color: #5b7083; background: #eef1f4; }
.cover { height: 295mm; overflow: hidden; padding: 38mm 24mm 20mm; background: #12456e; color: #fff; break-after: page; box-sizing: border-box; }
.cover .type { font-size: 12pt; letter-spacing: .12em; text-transform: uppercase; opacity: .85; }
.cover .titre { font-size: 34pt; font-weight: 700; line-height: 1.1; margin: 12mm 0 6mm; }
.cover .sous { font-size: 14pt; line-height: 1.35; max-width: 150mm; opacity: .95; }
.cover table { width: auto; margin-top: 22mm; font-size: 11pt; }
.cover td { border: none; padding: 2px 14px 2px 0; color: #fff; }
.cover .mention { margin-top: 26mm; padding: 8px 12px; border: 1px solid rgba(255,255,255,.5); font-size: 10pt; max-width: 150mm; }
.toc { break-after: page; }
.toc h1 { break-before: auto; }
.toc .l1 { font-weight: 600; margin-top: 5px; }
.toc .l2 { margin-left: 16px; font-size: 9pt; line-height: 1.25; }
.toc .l { display: flex; gap: 6px; }
.toc .l .t { flex: 0 1 auto; }
.toc .l .p { flex: 0 0 auto; margin-left: auto; color: #444; }
img.eq { vertical-align: middle; }
td.eq { text-align: center; }
"""


# ---------------------------------------------------------------------------------------------------- diagrammes et formules
def navigateur() -> str:
    cands = [os.environ.get("NAVIGATEUR_PDF", ""), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
    nav = next((c for c in cands if c and Path(c).exists()), None)
    if nav is None:
        sys.exit("NON EXÉCUTÉ : ni Edge ni Chrome trouvé (variable NAVIGATEUR_PDF possible)")
    return nav


def rogner_blanc(chemin: Path, marge: int = 16) -> None:
    im = Image.open(chemin).convert("RGB")
    boite = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    if boite:
        g, h, d, b = boite
        im.crop((max(0, g - marge), max(0, h - marge), min(im.width, d + marge), min(im.height, b + marge))).save(chemin)


def rendre_mermaid() -> None:
    bin_dir = RACINE / "dossier" / "tools" / "node_modules" / ".bin"
    mmdc = next((str(b) for b in (bin_dir / "mmdc.cmd", bin_dir / "mmdc") if b.exists()), None) or shutil.which("mmdc")
    cfg = RACINE / "dossier" / "tools" / "puppeteer-config.json"
    for nom in ("carte_usage", "carte_concepts", "decision"):
        cible = BUILD / f"{nom}.png"
        if mmdc is None:
            if cible.exists():
                print(f"NON EXÉCUTÉ : mmdc introuvable ; {cible.name} existant réutilisé")
                continue
            sys.exit(f"ÉCHEC : mmdc introuvable et {cible.name} absent")
        cmd = [mmdc, "-i", str(ICI / "diagrammes" / f"{nom}.mmd"), "-o", str(cible), "-w", "1800", "-s", "2", "-b", "white"]
        if cfg.exists():
            cmd[1:1] = ["-p", str(cfg)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        rogner_blanc(cible)
        print("OK", cible.name)


def rendre_equation(cle: str, latex: str) -> tuple[Path, float] | None:
    """Formule LaTeX -> PNG transparent ; renvoie (fichier, hauteur en points CSS) ou None si matplotlib ne sait pas la rendre."""
    plt.rcParams["mathtext.fontset"] = "cm"
    chemin = BUILD / f"eq_{cle}.png"
    # mathtext ignore \Big et ne connaît pas \le : on les ramène à leurs équivalents acceptés (le sens est inchangé)
    latex = re.sub(r"\\(?:Bigg|bigg|Big|big)(?![a-zA-Z])", "", latex)
    latex = re.sub(r"\\le(?![a-zA-Z])", r"\\leq", latex)
    fig = plt.figure(figsize=(0.1, 0.1))
    try:
        fig.text(0, 0, f"${latex}$", fontsize=11)
        fig.savefig(chemin, dpi=DPI_EQ, bbox_inches="tight", pad_inches=0.03, transparent=True)
    except Exception as e:  # noqa: BLE001 - une formule non rendable est signalée, jamais passée sous silence
        print(f"ATTENTION : formule « {cle} » non rendue ({type(e).__name__}) : affichée en texte")
        return None
    finally:
        plt.close(fig)
    return chemin, Image.open(chemin).height * 72 / DPI_EQ


# ---------------------------------------------------------------------------------------------------- annexes générées
def _tableau(en_tetes: list[str], lignes: list[list[str]]) -> str:
    th = "".join(f"<th>{html.escape(e)}</th>" for e in en_tetes)
    tr = "".join("<tr>" + "".join(c if c.startswith("<td") else f"<td>{c}</td>" for c in ligne) + "</tr>" for ligne in lignes)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


def annexe_pages() -> str:
    lignes = []
    for groupe, pages in navigation.GROUPES:
        for page, desc in pages:
            lignes.append([html.escape(groupe), f"<b>{html.escape(page)}</b>", html.escape(desc)])
    return _tableau(["Section", "Page", "Ce qu'elle montre"], lignes)


def annexe_parametres() -> str:
    lignes = [[f"<b>{html.escape(str(r['Paramètre']))}</b>", html.escape(str(r["Valeur"])), html.escape(str(r["Statut"])), html.escape(str(r["Justification"]))]
              for r in config.tableau_parametres(config.Params())]
    return _tableau(["Paramètre", "Valeur par défaut", "Statut", "Justification"], lignes)


def annexe_glossaire() -> str:
    lignes = []
    for i, (terme, definition, formule) in enumerate(aide.GLOSSAIRE):
        eq = rendre_equation(f"g{i}", formule) if formule else None
        if eq:
            png, h = eq
            cellule = f'<td class="eq"><img class="eq" src="{png.as_uri()}" style="height:{h:.1f}pt" alt="{html.escape(formule)}"></td>'
        else:
            cellule = f"<td>{html.escape(formule)}</td>" if formule else "<td>—</td>"
        lignes.append([f"<b>{html.escape(terme)}</b>", html.escape(definition), cellule])
    return _tableau(["Terme", "Définition", "Formule"], lignes)


def annexe_limites() -> str:
    return "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in aide.LIMITES) + "</ul>"


# ---------------------------------------------------------------------------------------------------- assemblage HTML
def titres(corps: str) -> list[tuple[int, str]]:
    return [(int(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))) for m in re.finditer(r"<h([12])[^>]*>(.*?)</h\1>", corps)]


def table_des_matieres(entrees: list[tuple[int, str]], pages: dict[str, int] | None) -> str:
    return '<section class="toc"><h1>Table des matières</h1>' + "".join(
        f'<div class="{"l1" if niv == 1 else "l2"}"><div class="l"><span class="t">{html.escape(tit)}</span><span class="p">{"…" if pages is None else pages.get(tit, "?")}</span></div></div>'
        for niv, tit in entrees) + "</section>"


def couverture() -> str:
    return (f'<section class="cover"><div class="type">Guide de l\'utilisateur</div>'
            '<div class="titre">Utiliser et interpréter le site</div>'
            '<div class="sous">Projet 9 : trading par retour à la moyenne. Comment interagir avec chaque page, comment lire et commenter les résultats, '
            'carte mentale et récapitulatif des concepts.</div>'
            f'<table><tr><td>Version du projet</td><td>{html.escape(__version__)}</td></tr>'
            f'<tr><td>Rédigé le</td><td>{DATE}</td></tr>'
            '<tr><td>Données des exemples</td><td>collecte Yahoo Finance du 2026-12-05</td></tr>'
            '<tr><td>Pour qui</td><td>toute personne qui ouvre le site pour la première fois, ou qui prépare un oral</td></tr></table>'
            '<div class="mention">Projet éducatif d\'analyse historique. Ce guide ne constitue pas un conseil en investissement : '
            'une performance passée ne garantit pas les performances futures.</div></section>')


def corps_html() -> str:
    md = (ICI / "guide.md").read_text(encoding="utf-8")
    remplacements = {"{{PAGES}}": annexe_pages(), "{{PARAMS}}": annexe_parametres(), "{{GLOSSAIRE}}": annexe_glossaire(), "{{LIMITES}}": annexe_limites()}
    for cle, bloc in remplacements.items():
        assert cle in md, f"repère {cle} absent de guide.md"
        md = md.replace(cle, f'\n<div markdown="0">{bloc}</div>\n')
    return markdown.markdown(md, extensions=["extra", "md_in_html", "sane_lists"], output_format="html5")


def assembler(corps: str, pages: dict[str, int] | None) -> str:
    entrees = titres(corps)
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><base href="{ICI.as_uri()}/">'
            f"<title>Projet 9 : guide d'utilisation et d'interprétation</title><style>{CSS}</style></head><body>"
            f"{couverture()}{table_des_matieres(entrees, pages)}{corps}</body></html>")


# ---------------------------------------------------------------------------------------------------- PDF
def imprimer(contenu: str, pdf: Path) -> None:
    BUILD.mkdir(exist_ok=True)
    src = BUILD / "guide.html"
    src.write_text(contenu, encoding="utf-8")
    if pdf.exists():
        pdf.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([navigateur(), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--user-data-dir={Path(tmp) / 'profil'}", f"--print-to-pdf={pdf}", src.as_uri()],
                       capture_output=True, text=True, timeout=300, check=False)
    if not pdf.exists():
        sys.exit("ÉCHEC : PDF non créé")


def signets(pdf: Path) -> dict[str, int]:
    """Titre -> numéro de page imprimé (la couverture est la page 1 sans numéro)."""
    lecteur = PdfReader(str(pdf))
    sortie: dict[str, int] = {}

    def parcourir(noeuds: list) -> None:
        for n in noeuds:
            if isinstance(n, list):
                parcourir(n)
            else:
                sortie.setdefault(str(n.title).strip(), lecteur.get_destination_page_number(n) + 1)
    parcourir(lecteur.outline)
    return sortie


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    rendre_mermaid()
    corps = corps_html()
    entrees = [t for _, t in titres(corps)]
    pages: dict[str, int] | None = None
    brut = BUILD / "guide_brut.pdf"
    for passe in (1, 2, 3):
        imprimer(assembler(corps, pages), brut)
        sig = signets(brut)
        nouveau = {t: sig.get(t.strip(), 0) for t in entrees if t in sig or t.strip() in sig}
        manquants = [t for t in entrees if t not in nouveau]
        print(f"passe {passe} : {len(PdfReader(str(brut)).pages)} pages, {len(nouveau)}/{len(entrees)} titres repérés")
        if manquants:
            print("ATTENTION titres sans signet :", manquants[:5])
        if nouveau == pages:
            break
        pages = nouveau
    shutil.copyfile(brut, SORTIE)
    print("OK", SORTIE.name, ":", len(PdfReader(str(SORTIE)).pages), "pages")


if __name__ == "__main__":
    main()
