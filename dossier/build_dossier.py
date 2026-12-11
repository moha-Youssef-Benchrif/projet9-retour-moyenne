"""Assemble le dossier PDF de présentation.

Étapes : (1) figures matplotlib sur DONNÉES FICTIVES ; (2) diagrammes Mermaid -> PNG via `mmdc` ;
(3) contenu.md -> HTML ; (4) HTML -> PDF avec Edge ou Chrome en mode headless.

Usage :  python dossier/build_dossier.py
Les étapes impossibles dans l'environnement sont signalées « NON EXÉCUTÉ » (jamais passées sous silence).
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
AVEC_RAPPORT = "--avec-rapport" in sys.argv  # ajoute RAPPORT.md à la suite, dans le MÊME document (pagination continue)
SORTIE = (RACINE / "Projet9_Presentation_et_Rapport.pdf") if AVEC_RAPPORT else (ICI / "Projet9_Dossier_Presentation.pdf")
sys.path.insert(0, str(ICI))
from identite import charger as charger_identite  # noqa: E402

CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; @bottom-center { content: counter(page); font-size: 9pt; color: #666; } }
@page :first { @bottom-center { content: none; } }
@page land { size: A4 landscape; margin: 13mm 14mm 15mm 14mm; @bottom-center { content: counter(page); font-size: 9pt; color: #666; } }
.land { page: land; break-before: page; break-after: page; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; line-height: 1.42; color: #1a1a1a; overflow-wrap: anywhere; }
h1 { font-size: 17pt; color: #12456e; border-bottom: 2px solid #1f77b4; padding-bottom: 3px; margin: 0 0 8px; }
h2 { font-size: 12.5pt; color: #1f77b4; margin: 14px 0 5px; }
p { margin: 5px 0; }
.pb { page-break-after: always; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 9px; font-size: 8.3pt; }
tr { page-break-inside: avoid; }
table { break-inside: avoid; }
.long table { break-inside: auto; }
.long td:nth-child(2) { min-width: 27mm; }   /* évite les coupures de mots dans la colonne des noms (chapitre 7) */
h2 { break-after: avoid; }
th, td { border: 1px solid #bbb; padding: 3px 5px; text-align: left; vertical-align: top; }
th { background: #eaf2f9; }
th:first-child, td:first-child { min-width: 17mm; }
code { background: #f1f1f1; padding: 0 2px; font-size: 8.8pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 6px 8px; font-size: 8pt; white-space: pre-wrap; }
pre.code { font-size: 5.7pt; line-height: 1.15; }
figure { margin: 8px 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 64mm; width: auto; height: auto; }
figure.wide img { max-height: none; width: 100%; }
figure.wide.flux img { max-height: 98mm; width: auto; }
figcaption { font-size: 8.5pt; color: #555; margin-top: 3px; }
.cover { padding-top: 38mm; }
.kicker { text-transform: uppercase; letter-spacing: 2px; color: #1f77b4; font-size: 11pt; }
.coverh { font-size: 30pt; border: none; color: #12456e; margin: 6px 0 10px; }
.sub { font-size: 13pt; color: #444; margin-bottom: 22mm; }
table.meta { width: 100%; font-size: 10.5pt; } table.meta td:first-child { width: 38mm; background: #eaf2f9; font-weight: 600; }
.warn { margin: 16mm 0 8mm; padding: 8px 12px; border-left: 4px solid #d62728; background: #fdeeee; font-size: 10.5pt; }
.legend-box { font-size: 9.5pt; padding: 8px 12px; border: 1px solid #ccc; }
.b { display: inline-block; font-size: 7.6pt; padding: 0 5px; border-radius: 3px; color: #fff; vertical-align: 1px; font-weight: 600; }
.b.fait { background: #2ca02c; } .b.choix { background: #1f77b4; } .b.hyp { background: #c98a00; }
.b.av { background: #7f7f7f; } .b.non { background: #d62728; }
blockquote { margin: 6px 0; padding: 3px 10px; border-left: 3px solid #ff7f0e; background: #fff6ec; }
"""


def etape(titre: str) -> None:
    print(f"\n== {titre}")


def trouver_navigateur() -> str | None:
    cands = [os.environ.get("NAVIGATEUR_PDF", ""),
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
    return next((c for c in cands if c and Path(c).exists()), None)


def rendre_mermaid() -> None:
    etape("Diagrammes Mermaid -> PNG (mmdc)")
    bin_dir = ICI / "tools" / "node_modules" / ".bin"
    mmdc = next((str(b) for b in (bin_dir / "mmdc.cmd", bin_dir / "mmdc") if b.exists()), None) or shutil.which("mmdc")
    cfg = ICI / "tools" / "puppeteer-config.json"
    for nom in ("mindmap", "flux"):
        cible = BUILD / f"{nom}.png"
        if mmdc is None:
            print(f"NON EXÉCUTÉ : mmdc introuvable ; {'PNG existant réutilisé' if cible.exists() else 'PNG ABSENT'} pour {nom}")
            if not cible.exists():
                sys.exit(1)
            continue
        cmd = [mmdc, "-i", str(ICI / "diagrammes" / f"{nom}.mmd"), "-o", str(cible), "-w", "1400", "-s", "2", "-b", "white"]
        if cfg.exists():
            cmd[1:1] = ["-p", str(cfg)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("OK", cible.name)


def inclure_sources() -> str:
    txt = (RACINE / "Sources.md").read_text(encoding="utf-8").splitlines()
    txt = [l for l in txt if not l.startswith("# Sources")]
    return re.sub(r"(?m)^## (\d)\. ", lambda m: f"## 9.{m.group(1)} ", "\n".join(txt))


def assembler_html() -> Path:
    etape("Assemblage HTML")
    md = (ICI / "contenu.md").read_text(encoding="utf-8")
    if AVEC_RAPPORT:
        md += "\n\n{{pb}}\n\n" + (RACINE / "RAPPORT.md").read_text(encoding="utf-8")
    for champ, valeur in charger_identite().items():
        md = md.replace("{{" + champ + "}}", html.escape(valeur))
    md = md.replace("{{pb}}", '\n<div class="pb"></div>\n')
    # page paysage nommée (mind map) : md_in_html traite le Markdown à l'intérieur du div
    md = md.replace("{{long}}", '\n<div class="long" markdown="1">\n').replace("{{/long}}", "\n</div>\n")
    md = md.replace("{{land}}", '\n<div class="land" markdown="1">\n').replace("{{/land}}", "\n</div>\n")

    def img(m):
        parts = m.group(1).split("|")
        classe = f' class="{parts[2]}"' if len(parts) > 2 else ""
        return f'\n<figure{classe}><img src="{parts[0]}" alt="{html.escape(parts[1])}"><figcaption>{html.escape(parts[1])}</figcaption></figure>\n'

    md = re.sub(r"\{\{img:([^}]+)\}\}", img, md)
    md = md.replace("{{include:Sources.md}}", inclure_sources())
    md = re.sub(r"\{\{code:([^}]+)\}\}",
                lambda m: '\n<pre class="code">' + html.escape((ICI / m.group(1)).read_text(encoding="utf-8")) + "</pre>\n", md)
    corps = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])
    page = (f"<!doctype html><html lang='fr'><head><meta charset='utf-8'>"
            f"<title>Projet 9 - Trading par retour à la moyenne - Dossier de présentation</title>"
            f"<style>{CSS}</style></head><body>{corps}</body></html>")
    chemin = BUILD / "dossier.html"
    chemin.write_text(page, encoding="utf-8")
    print("OK", chemin)
    return chemin


def imprimer_pdf(chemin_html: Path) -> None:
    etape("HTML -> PDF (navigateur headless)")
    nav = trouver_navigateur()
    if nav is None:
        print("NON EXÉCUTÉ : ni Edge ni Chrome trouvé (variable NAVIGATEUR_PDF possible).")
        sys.exit(1)
    subprocess.run([nav, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={SORTIE}",
                    chemin_html.as_uri()], capture_output=True, text=True, timeout=180)
    if not SORTIE.exists():
        print("ÉCHEC : PDF non créé")
        sys.exit(1)
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print(f"OK {SORTIE.name} (signets et nombre de pages non contrôlés : pypdf absent)")
        return
    # signets : chaque titre de niveau 1 est cherché dans l'ordre des pages (texte extrait du PDF)
    titres = ["Résumé exécutif", "1. Menu et navigation", "2. Choix de conception", "3. Mind map du projet",
              "4. Diagramme explicatif", "5. Visualisations", "6. Glossaire des concepts", "7. Analyses ajoutées",
              "8. Limites et décisions", "9. Sources", "10. Annexe"] + (["Rapport court"] if AVEC_RAPPORT else [])
    lecteur = PdfReader(str(SORTIE))
    textes = [(p.extract_text() or "") for p in lecteur.pages]
    ecrivain, debut = PdfWriter(clone_from=lecteur), 0
    for titre in titres:
        page = next((i for i in range(debut, len(textes)) if titre in textes[i]), None)
        if page is None:
            print(f"AVERTISSEMENT : signet « {titre} » introuvable")
            continue
        ecrivain.add_outline_item(titre, page)
        debut = page
    ecrivain.add_metadata({"/Title": "Projet 9 - Trading par retour à la moyenne - " +
                           ("présentation et rapport" if AVEC_RAPPORT else "dossier de présentation")})
    ecrivain.write(str(SORTIE))
    print(f"OK {SORTIE.name} : {len(lecteur.pages)} pages, {len(ecrivain.outline)} signets")


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    etape("Figures (données FICTIVES)")
    import figures
    for f in figures.generer_toutes(BUILD):
        print("OK", f.name)
    rendre_mermaid()
    imprimer_pdf(assembler_html())
