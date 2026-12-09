"""Génère le rapport de fin d'année en PDF (structure académique).

Chaîne : figures (matplotlib, chiffres RÉELS du 2026-12-05) + équations (mathtext) + diagrammes Mermaid (mmdc)
-> Markdown -> HTML -> PDF (Edge/Chrome headless) en deux passes : la table des matières, la liste des figures et
celle des tableaux sont remplies avec les numéros de page lus dans les signets du PDF de la première passe.

Usage : python rapport/build_rapport.py
Prérequis : pip install markdown matplotlib pypdf pillow ; Node + dossier/tools (mermaid-cli) ; Edge ou Chrome.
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
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dossier"))
from identite import charger as charger_identite  # noqa: E402

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
BUILD = ICI / "build"
SORTIE = RACINE / "Projet9_Rapport_fin_annee.pdf"
TITRE_COURT = "Projet 9 — Rapport de fin d'année"

TEAL, GRIS, ROUGE, AMBRE = "#0b7a75", "#9aa5ad", "#c0392b", "#e3a02e"

# --------------------------------------------------------------------------------------------- figures de données
# Chiffres RÉELS exécutés le 2026-12-05, données jusqu'au 2026-12-04 (paramètres par défaut, long seulement), repris de RAPPORT.md.
ACTIFS = ["SPY", "QQQ", "IWM", "GLD", "TLT"]
NET_REGLAGE = [72.5, 109.1, 29.4, 13.0, 4.1]
NET_TEST = [84.1, 73.2, 40.2, 18.1, -7.3]
NET_ACHAT_CONSERVATION_TEST = [179.9, 209.9, 137.1, 118.1, -39.6]
SENSIBILITE_SPY = [("Base (paramètres par défaut)", 84.1), ("Décalage de 2 barres", 73.6), ("Frais ×4", 58.3),
                   ("Long/short", 52.2), ("Seuil d'entrée 2,5", 37.7), ("Fenêtre de 40 jours", 35.6)]


def _fr(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def figures_donnees() -> None:
    plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})
    # Rendement net sur le Test : stratégie vs achat-conservation
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = range(len(ACTIFS))
    l = ax.bar([i - 0.2 for i in x], NET_TEST, 0.38, color=TEAL, label="Stratégie (net)")
    r = ax.bar([i + 0.2 for i in x], NET_ACHAT_CONSERVATION_TEST, 0.38, color=GRIS, label="Achat-conservation")
    for bars in (l, r):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + (4 if v >= 0 else -4), _fr(v), ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(list(x), ACTIFS)
    ax.set_ylabel("Rendement net sur le Test (%)")
    ax.legend(frameon=False, loc="upper right")
    _style(ax)
    fig.tight_layout()
    fig.savefig(BUILD / "fig_rendements.png", dpi=200)
    plt.close(fig)

    # Stabilité Réglage -> Test
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    l = ax.bar([i - 0.2 for i in x], NET_REGLAGE, 0.38, color=GRIS, label="Réglage (2005-01-03 → 2020-05-05)")
    r = ax.bar([i + 0.2 for i in x], NET_TEST, 0.38, color=TEAL, label="Test (2020-05-06 → 2026-12-04)")
    for bars in (l, r):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + (2.5 if v >= 0 else -2.5), _fr(v), ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(list(x), ACTIFS)
    ax.set_ylabel("Rendement net (%)")
    ax.legend(frameon=False, loc="upper right")
    _style(ax)
    fig.tight_layout()
    fig.savefig(BUILD / "fig_stabilite.png", dpi=200)
    plt.close(fig)

    # Sensibilité de SPY
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    noms = [n for n, _ in SENSIBILITE_SPY][::-1]
    vals = [v for _, v in SENSIBILITE_SPY][::-1]
    couleurs = [TEAL if n.startswith("Base") else GRIS for n in noms]
    barres = ax.barh(noms, vals, color=couleurs)
    for b, v in zip(barres, vals, strict=True):
        ax.text(v + 1.2, b.get_y() + b.get_height() / 2, _fr(v), va="center", fontsize=9)
    ax.axvline(SENSIBILITE_SPY[0][1] / 2, color=ROUGE, ls="--", lw=1)
    ax.text(SENSIBILITE_SPY[0][1] / 2 + 1, -0.62, "moitié de la base", color=ROUGE, fontsize=8.5, va="center")
    ax.set_xlabel("Rendement net de SPY sur le Test (%)")
    ax.set_xlim(0, 98)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(BUILD / "fig_sensibilite.png", dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------------------------- équations
DPI_EQ = 240


def rendre_equation(cle: str, latex: str) -> tuple[Path, float]:
    """Rend une équation en PNG transparent ; renvoie (fichier, hauteur en points CSS à l'échelle 1:1)."""
    plt.rcParams["mathtext.fontset"] = "cm"
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, f"${latex}$", fontsize=12)
    chemin = BUILD / f"eq_{cle}.png"
    fig.savefig(chemin, dpi=DPI_EQ, bbox_inches="tight", pad_inches=0.03, transparent=True)
    plt.close(fig)
    h = Image.open(chemin).height
    return chemin, h * 72 / DPI_EQ


# --------------------------------------------------------------------------------------------- diagrammes
def rogner_blanc(chemin: Path, marge: int = 16) -> None:
    """Supprime les marges blanches d'un PNG (les diagrammes Mermaid en laissent beaucoup)."""
    from PIL import ImageChops
    im = Image.open(chemin).convert("RGB")
    boite = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    if boite:
        g, h, d, b = boite
        im = im.crop((max(0, g - marge), max(0, h - marge), min(im.width, d + marge), min(im.height, b + marge)))
    im.save(chemin)


def rendre_mermaid() -> None:
    bin_dir = RACINE / "dossier" / "tools" / "node_modules" / ".bin"
    mmdc = next((str(b) for b in (bin_dir / "mmdc.cmd", bin_dir / "mmdc") if b.exists()), None) or shutil.which("mmdc")
    cfg = RACINE / "dossier" / "tools" / "puppeteer-config.json"
    # le diagramme de flux est rendu SANS sa légende intégrée (plus grand) ; la légende passe dans la légende de la figure
    src_flux = (RACINE / "dossier" / "diagrammes" / "flux.mmd").read_bytes().decode("utf-8")
    src_flux = src_flux.replace(chr(13) + chr(10), chr(10))
    # bloc de légende : de la ligne « subgraph L » jusqu'au « end » qui suit, puis la ligne « style L »
    lignes, sortie, saut = src_flux.split(chr(10)), [], False
    for ligne in lignes:
        if ligne.strip().startswith("subgraph L["):
            saut = True
            continue
        if saut:
            if ligne.strip() == "end":
                saut = False
            continue
        if ligne.strip().startswith("style L "):
            continue
        sortie.append(ligne)
    sans = chr(10).join(sortie)
    assert "gende" not in sans, "légende non retirée du diagramme de flux"
    (BUILD / "flux_sans_legende.mmd").write_text(sans, encoding="utf-8")
    jobs = [(ICI / "diagrammes" / "architecture.mmd", BUILD / "fig_architecture.png"),
            (BUILD / "flux_sans_legende.mmd", BUILD / "fig_flux.png")]
    for src, out in jobs:
        if mmdc is None:
            if out.exists():
                print(f"NON EXÉCUTÉ : mmdc introuvable ; {out.name} existant réutilisé")
                continue
            sys.exit(f"ÉCHEC : mmdc introuvable et {out.name} absent")
        cmd = f'"{mmdc}"' + (f' -p "{cfg}"' if cfg.exists() else "") + f' -i "{src}" -o "{out}" -w 1800 -s 2 -b white'
        subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        rogner_blanc(out)
        print("OK", out.name)


# --------------------------------------------------------------------------------------------- contenu
def numeroter(lignes: list[str]) -> dict:
    """Parcourt les marqueurs {{fig|tab|eq:...}} (une ligne chacun) et leur attribue un numéro dans l'ordre."""
    cpt = {"fig": 0, "tab": 0, "eq": 0}
    infos: dict[str, dict] = {}
    for l in lignes:
        m = re.match(r"^\{\{(fig|tab|eq):([^|]+)\|(.*)\}\}\s*$", l)
        if m:
            t, cle, reste = m.group(1), m.group(2), m.group(3)
            cpt[t] += 1
            infos[cle] = {"type": t, "n": cpt[t], "reste": reste}
    return infos


def ref(infos: dict, cle: str) -> str:
    i = infos[cle]
    return {"fig": f"Figure {i['n']}", "tab": f"Tableau {i['n']}", "eq": f"{i['n']}"}[i["type"]]


def md_vers_html(md: str, infos: dict) -> str:
    sortie = []
    en_code = False
    for l in md.split("\n"):
        if l.startswith("```"):
            en_code = not en_code
            sortie.append(l)
            continue
        if en_code:
            sortie.append(l)
            continue
        m = re.match(r"^\{\{(fig|tab|eq):([^|]+)\|(.*)\}\}\s*$", l)
        if not m:
            sortie.append(l)
            continue
        t, cle = m.group(1), m.group(2)
        n, reste = infos[cle]["n"], m.group(3)
        if t == "fig":
            fichier, legende = reste.split("|", 1)
            sortie.append(f'\n<figure id="fig-{cle}"><img src="{fichier}" alt="{html.escape(legende)}">'
                          f'<h6 class="legende"><b>Figure {n} —</b> {html.escape(legende)}</h6></figure>\n')
        elif t == "tab":
            sortie.append(f'\n<h6 class="legende tab" id="tab-{cle}"><b>Tableau {n} —</b> {html.escape(reste)}</h6>\n')
        else:
            png, h_pt = rendre_equation(cle, reste)
            sortie.append(f'\n<div class="eq"><span class="eq-vide"></span><img src="{png.name}" style="height:{h_pt:.1f}pt" '
                          f'alt="équation {n}"><span class="eq-num">({n})</span></div>\n')
    texte = "\n".join(sortie)
    texte = re.sub(r"\{\{ref:([^}]+)\}\}", lambda m: ref(infos, m.group(1)), texte)
    return markdown.markdown(texte, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])


def titres(md: str) -> list[tuple[int, str]]:
    """Titres de niveau 1 et 2 du Markdown (hors blocs de code)."""
    out, en_code = [], False
    for l in md.split("\n"):
        if l.startswith("```"):
            en_code = not en_code
        if en_code:
            continue
        m = re.match(r"^(#{1,2}) (.+)$", l)
        if m:
            out.append((len(m.group(1)), m.group(2).strip()))
    return out


# --------------------------------------------------------------------------------------------- pages liminaires
RESUME_FR = ("Ce rapport présente un projet éducatif d'analyse historique d'une stratégie de retour à la moyenne appliquée à "
             "cinq ETF américains cotés en USD (SPY, QQQ, IWM, GLD, TLT), sur 5 516 barres quotidiennes par actif de 2005 à 2026. "
             "L'outil développé comprend une collecte Yahoo Finance avec cache et journal de traçabilité, un moteur de calcul causal "
             "dans lequel le signal calculé à la clôture de <i>t</i> n'agit qu'en <i>t</i>+1, une séparation chronologique "
             "Réglage/Test, une application Streamlit à navigation à deux niveaux (dix-sept pages) avec introduction guidée, et 322 tests automatiques. "
             "Sur la période Test (2020-05-06 → 2026-12-04), la stratégie rapporte moins que l'achat-conservation sur quatre actifs "
             "sur cinq, avec des pertes maximales plus faibles sur les cinq, mais sur 31 à 40 transactions seulement et avec une "
             "forte sensibilité aux hypothèses. Le travail conclut que la chaîne de calcul est reproductible et testée, mais que "
             "les résultats ne permettent pas de conclure à l'efficacité de la stratégie.")
MOTS_FR = "retour à la moyenne ; z-score ; backtest ; fuite temporelle ; validation hors échantillon ; Streamlit"
RESUME_EN = ("This report presents an educational project analysing a mean-reversion trading strategy on historical data for five "
             "US-listed ETFs quoted in USD (SPY, QQQ, IWM, GLD, TLT), using 5,516 daily bars per asset from 2005 to 2026. The tool "
             "includes a Yahoo Finance collector with a cache and a download log, a causal computation engine in which a signal "
             "computed at the close of <i>t</i> only takes effect at <i>t</i>+1, a chronological tuning/test split, a seventeen-page "
             "Streamlit application with two-level navigation and a guided introduction, and 322 automated tests. On the test period (2020-05-06 to "
             "2026-12-04), the strategy earns less than buy-and-hold on four assets out of five, with smaller maximum drawdowns on "
             "all five, but over only 31 to 40 trades and with strong sensitivity to its assumptions. The work concludes that the "
             "computation chain is reproducible and tested, but that the results do not allow concluding that the strategy is "
             "effective.")
MOTS_EN = "mean reversion; z-score; backtest; look-ahead bias; out-of-sample validation; Streamlit"

ABREVIATIONS = [("API", "Interface de programmation applicative"), ("bps", "Points de base (1 bp = 0,01 %)"),
                ("CAGR", "Taux de croissance annuel composé"), ("DD", "Drawdown (baisse depuis un sommet)"),
                ("ETF", "Exchange-Traded Fund (fonds indiciel coté)"), ("MM", "Moyenne mobile"),
                ("NBER", "National Bureau of Economic Research"), ("USD", "Dollar américain"),
                ("UTC", "Temps universel coordonné")]


def page_garde() -> str:
    ident = {k: html.escape(v) for k, v in charger_identite().items()}
    return (f'<section class="cover"><div class="etab">{ident["etablissement"]}<br>{ident["filiere"]}</div>'
            '<div class="type">Rapport de projet de fin d\'année</div>'
            '<div class="titre-couv">Trading par retour à la moyenne</div>'
            '<div class="sous">Conception, validation et évaluation d\'un outil d\'analyse historique sur cinq ETF américains</div>'
            f'<table class="meta"><tr><td>Auteur</td><td>{ident["auteur"]}</td></tr>'
            f'<tr><td>Encadrant</td><td>{ident["encadrant"]}</td></tr>'
            f'<tr><td>Année universitaire</td><td>{ident["annee"]}</td></tr>'
            '<tr><td>Date de rédaction</td><td>5 décembre 2026</td></tr></table>'
            '<div class="mention">Projet éducatif d\'analyse historique. Ce document ne constitue pas un conseil en investissement : '
            'une performance passée ne garantit pas les performances futures.</div></section>')


def liminaires(pages: dict[str, int] | None, entrees_toc, entrees_fig, entrees_tab) -> str:
    def num(cle: str) -> str:
        return str(pages.get(cle, "")) if pages else "–"

    def ligne(classe, texte, cle):
        return (f'<div class="{classe}"><span class="t">{html.escape(texte)}</span><span class="dots"></span>'
                f'<span class="p">{num(cle)}</span></div>')

    toc = "".join(ligne("l1" if n == 1 else "l2", t, t) for n, t in entrees_toc)
    figs = "".join(ligne("l2", t, t) for t in entrees_fig)
    tabs = "".join(ligne("l2", t, t) for t in entrees_tab)
    abrev = "".join(f"<tr><td><b>{a}</b></td><td>{d}</td></tr>" for a, d in ABREVIATIONS)
    return (
        '<h1 class="front">Remerciements</h1>'
        '<p>Je tiens à exprimer ma reconnaissance à [nom de l\'encadrant], pour ses conseils, sa disponibilité et ses remarques '
        'tout au long de ce projet, ainsi qu\'à [établissement] pour le cadre de travail offert.</p>'
        '<p>Mes remerciements vont également à [personnes à citer] pour leur relecture et leur soutien.</p>'
        '<p class="note">Les passages entre crochets sont à compléter par l\'auteur : le texte de cette page n\'a pas pu être '
        'rédigé à sa place.</p>'
        '<h1 class="front">Résumé</h1>'
        f'<p>{RESUME_FR}</p><p><b>Mots-clés :</b> {MOTS_FR}.</p>'
        '<h1 class="front">Abstract</h1>'
        f'<p>{RESUME_EN}</p><p><b>Keywords:</b> {MOTS_EN}.</p>'
        f'<h1 class="front">Table des matières</h1><div class="toc">{toc}</div>'
        f'<h1 class="front">Liste des figures</h1><div class="toc">{figs}</div>'
        f'<h1 class="front">Liste des tableaux</h1><div class="toc">{tabs}</div>'
        f'<h1 class="front">Liste des abréviations</h1><table class="abrev">{abrev}</table>')


CSS = """
@page { size: A4; margin: 25mm 24mm 24mm 28mm;
        @top-right { content: "Projet 9 — Rapport de fin d'année"; font-size: 8.5pt; color: #777; font-family: Calibri, Arial, sans-serif; }
        @bottom-center { content: counter(page); font-size: 10pt; color: #444; font-family: Cambria, Georgia, serif; } }
@page :first { margin: 25mm 24mm 24mm 28mm; @top-right { content: none; } @bottom-center { content: none; } }
html { lang: fr; }
body { font-family: Cambria, Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.5; color: #111;
       text-align: justify; hyphens: auto; }
p { margin: 0 0 7pt; orphans: 3; widows: 3; }
h1 { font-size: 20pt; margin: 14mm 0 8mm; padding-bottom: 3mm; border-bottom: 1px solid #333; break-before: page;
     break-after: avoid; text-align: left; font-family: Cambria, Georgia, serif; }
h1.front { font-size: 17pt; margin-top: 4mm; }
h2 { font-size: 13.5pt; margin: 9mm 0 3mm; break-after: avoid; text-align: left; }
h6.legende { font-size: 9.5pt; font-weight: 400; margin: 3mm 0 3mm; font-family: Calibri, Arial, sans-serif; color: #222; }
h6.legende.tab { text-align: left; margin-top: 5mm; margin-bottom: 1.5mm; break-after: avoid; }
figure { margin: 6mm 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 112mm; }
figure h6.legende { text-align: center; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; line-height: 1.35; text-align: left; margin: 0 0 6mm;
        border-top: 1.5px solid #000; border-bottom: 1.5px solid #000; font-family: Calibri, Arial, sans-serif; hyphens: manual; }
th { border-bottom: 1px solid #000; padding: 3pt 5pt; font-weight: 700; vertical-align: bottom; }
td { padding: 3pt 5pt; vertical-align: top; border-bottom: 0.5px solid #ddd; }
tr { break-inside: avoid; }
code { font-family: Consolas, 'Courier New', monospace; font-size: 9pt; background: #f3f3f3; padding: 0 2pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 3mm; font-size: 8.5pt; white-space: pre-wrap; text-align: left; }
pre code { background: none; }
ul, ol { margin: 0 0 7pt; padding-left: 7mm; } li { margin-bottom: 3pt; text-align: left; }
.eq { display: flex; align-items: center; justify-content: space-between; margin: 3mm 0 3mm; break-inside: avoid; }
.eq img { max-width: 80%; } .eq-vide { width: 14mm; } .eq-num { width: 14mm; text-align: right; }
.toc { font-family: Calibri, Arial, sans-serif; font-size: 10.5pt; text-align: left; }
.toc > div { display: flex; align-items: baseline; margin: 2pt 0; }
.toc .l1 { font-weight: 700; margin-top: 6pt; } .toc .l2 { padding-left: 8mm; }
.toc .dots { flex: 1; border-bottom: 1px dotted #777; margin: 0 3pt; } .toc .p { min-width: 8mm; text-align: right; }
.abrev { width: 100%; border: none; } .abrev td { border: none; padding: 2pt 5pt; }
.note { font-size: 9.5pt; color: #666; font-style: italic; }
.cover { text-align: left; font-family: Calibri, Arial, sans-serif; padding-top: 22mm; }
.cover .etab { font-size: 11pt; color: #444; margin-bottom: 38mm; line-height: 1.6; }
.cover .type { text-transform: uppercase; letter-spacing: 2px; font-size: 11pt; color: #0b7a75; margin-bottom: 6mm; }
.cover .titre-couv { font-family: Cambria, Georgia, serif; font-size: 30pt; font-weight: 700; line-height: 1.15; margin-bottom: 6mm; }
.cover .sous { font-size: 13pt; color: #333; margin-bottom: 34mm; }
.cover table.meta { width: 100%; border: none; font-size: 11.5pt; } .cover table.meta td { border: none; padding: 3pt 0; }
.cover table.meta td:first-child { width: 48mm; font-weight: 700; }
.cover .mention { margin-top: 26mm; font-size: 9.5pt; color: #555; border-top: 1px solid #aaa; padding-top: 4mm; }
"""


def assembler_html(md: str, infos: dict, pages: dict[str, int] | None) -> str:
    entrees = titres(md)
    entrees_fig = [f"Figure {i['n']} — {i['reste'].split('|', 1)[1]}" for i in infos.values() if i["type"] == "fig"]
    entrees_tab = [f"Tableau {i['n']} — {i['reste']}" for i in infos.values() if i["type"] == "tab"]
    corps = md_vers_html(md, infos)
    page = (f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><title>{TITRE_COURT}</title><style>{CSS}</style></head>"
            f"<body>{page_garde()}{liminaires(pages, entrees, entrees_fig, entrees_tab)}{corps}</body></html>")
    (BUILD / "rapport.html").write_text(page, encoding="utf-8")
    return str(BUILD / "rapport.html")


# --------------------------------------------------------------------------------------------- PDF
def navigateur() -> str:
    cands = [os.environ.get("NAVIGATEUR_PDF", ""), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
    nav = next((c for c in cands if c and Path(c).exists()), None)
    if nav is None:
        sys.exit("NON EXÉCUTÉ : ni Edge ni Chrome trouvé (variable NAVIGATEUR_PDF possible)")
    return nav


def imprimer(chemin_html: str, pdf: Path) -> None:
    if pdf.exists():
        pdf.unlink()
    subprocess.run([navigateur(), "--headless", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                    f"--print-to-pdf={pdf}", Path(chemin_html).as_uri()], capture_output=True, text=True, timeout=240)
    if not pdf.exists():
        sys.exit("ÉCHEC : PDF non créé")


def lire_signets(pdf: Path) -> list[tuple[int, str, int]]:
    r = PdfReader(str(pdf))
    out = []

    def parcourir(o, niveau):
        for x in o:
            if isinstance(x, list):
                parcourir(x, niveau + 1)
            else:
                out.append((niveau, str(x.title).strip(), r.get_destination_page_number(x) + 1))

    parcourir(r.outline, 1)
    return out


def pages_depuis_signets(signets, attendus: list[str]) -> dict[str, int]:
    """Associe chaque titre attendu à la PREMIÈRE page de signet portant ce titre exact, après la table des matières."""
    debut_corps = next((p for _, t, p in signets if t == "Liste des abréviations"), 0)
    pages: dict[str, int] = {}
    for _, titre, page in signets:
        if page > debut_corps and titre in attendus and titre not in pages:
            pages[titre] = page
    manquants = [t for t in attendus if t not in pages]
    if manquants:
        sys.exit("ÉCHEC : titres introuvables dans les signets du PDF : " + "; ".join(manquants[:6]))
    return pages


def finaliser(brut: Path, signets, md: str) -> None:
    w = PdfWriter()
    w.append(str(brut), import_outline=False)
    parent = None
    for niveau, titre, page in signets:
        if titre.startswith(("Figure ", "Tableau ")):
            continue
        if niveau == 1:
            parent = w.add_outline_item(title=titre, page_number=page - 1)
        elif parent is not None:
            w.add_outline_item(title=titre, page_number=page - 1, parent=parent)
    w.add_metadata({"/Title": "Rapport de projet de fin d'année — Trading par retour à la moyenne"})
    w.write(str(SORTIE))


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    shutil.copy(RACINE / "presentation" / "assets" / "app_prix.png", BUILD / "app_prix.png")
    figures_donnees()
    rendre_mermaid()
    md = (ICI / "rapport.md").read_text(encoding="utf-8")
    infos = numeroter(md.split("\n"))
    entrees = titres(md)
    attendus = [t for _, t in entrees] + [f"Figure {i['n']} — {i['reste'].split('|', 1)[1]}" for i in infos.values() if i["type"] == "fig"] \
        + [f"Tableau {i['n']} — {i['reste']}" for i in infos.values() if i["type"] == "tab"]
    pages = None
    brut = BUILD / "rapport_brut.pdf"
    for passe in range(1, 5):
        imprimer(assembler_html(md, infos, pages), brut)
        signets = lire_signets(brut)
        nouveau = pages_depuis_signets(signets, attendus)
        print(f"passe {passe} : {len(PdfReader(str(brut)).pages)} pages")
        if nouveau == pages:
            break
        pages = nouveau
    else:
        sys.exit("ÉCHEC : la pagination ne se stabilise pas")
    finaliser(brut, signets, md)
    print(f"OK {SORTIE.name} : {len(PdfReader(str(SORTIE)).pages)} pages, pagination stable après {passe} passes")


if __name__ == "__main__":
    main()
