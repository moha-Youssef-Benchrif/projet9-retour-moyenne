"""Fabrique les deux documents de la soutenance : la fiche d'une page (affiche) et le PDF de repli de la démonstration.

- `Projet9_Fiche_1page.pdf` : question, méthode, résultat, limites. Les chiffres viennent de REVISION.md §5
  (collecte Yahoo Finance du 2026-12-05, hypothèses par défaut) ; un test vérifie qu'ils y figurent.
- `Projet9_Repli_demo.pdf` : une page par étape de DEMO.md, avec les captures RÉELLES de `soutenance/repli/`
  (à montrer si le réseau ou l'application tombe).

Usage :  python soutenance/build_soutenance.py        (Edge ou Chrome requis, comme pour le rapport)
Les champs d'identité sont lus dans identite.json (« [à renseigner] » tant qu'ils sont vides).
"""
from __future__ import annotations

import html
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(RACINE / "dossier"))
from identite import charger as charger_identite  # noqa: E402

DATE_COLLECTE = "2026-12-05"

# Résultats sur le Test (2020-05-06 -> 2026-12-04), paramètres par défaut, long seulement : copie de REVISION.md §5.
RESULTATS = [
    # actif, transactions, net, Sharpe, perte max., achat-conservation (rendement), achat-conservation (perte max.)
    ("SPY", "36", "84,1 %", "0,86", "−10,5 %", "+179,9 %", "−24,5 %"),
    ("QQQ", "31", "73,2 %", "0,57", "−11,2 %", "+209,9 %", "−35,1 %"),
    ("IWM", "32", "40,2 %", "0,36", "−13,2 %", "+137,1 %", "−31,9 %"),
    ("GLD", "33", "18,1 %", "0,11", "−10,0 %", "+118,1 %", "−34,9 %"),
    ("TLT", "40", "−7,3 %", "−0,38", "−24,7 %", "−39,6 %", "−48,4 %"),
]

# Étapes de la démonstration : (fichier de capture, titre, ce qu'on y montre et dit, minutage cumulé indicatif).
ETAPES = [
    ("01_hypotheses", "Cadrage : les hypothèses", "Chaque paramètre est une hypothèse saisie, pas une donnée de marché. Projet éducatif.", "0:00"),
    ("02_tracabilite", "Données : traçabilité", "Chaque téléchargement est journalisé (statut, lignes, horodatages, erreurs). Sans réseau : données du cache, signalées.", "0:30"),
    ("03_zscore", "Signal : le z-score", "Entrée au franchissement de −2, sortie à −0,5, stops. Le signal de la barre t n'agit qu'en t+1.", "1:15"),
    ("04_positions", "Signal : les positions", "L'exposition réelle est décalée d'une barre par rapport au signal : pas d'anticipation.", "1:45"),
    ("05_capital_base", "Résultat : situation de départ", "SPY, Test, réglages par défaut : 36 transactions, rendement net 84,1 %, perte max. −10,5 %.", "2:15"),
    ("06_capital_fenetre40", "Hypothèse modifiée : fenêtre 40 jours", "17 transactions, rendement net 35,6 % : le résultat dépend fortement des hypothèses.", "2:45"),
    ("07_reglage_test_spy", "Réglage vs Test : SPY", "Le Test (hors échantillon) n'a pas servi à choisir les réglages ; comparaison à l'achat-conservation.", "3:30"),
    ("08_reglage_test_tlt", "Réglage vs Test : TLT, un échec", "−7,3 % net pendant que le prix baisse de 39,6 % : la stratégie ne fonctionne pas partout.", "4:15"),
]

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', Arial, sans-serif; color: #1a1a1a; }
.fiche { width: 210mm; height: 296mm; padding: 11mm 13mm 9mm; display: flex; flex-direction: column; overflow: hidden; }
h1 { font-size: 21pt; margin: 0; color: #12456e; line-height: 1.1; }
.sous { font-size: 10.5pt; color: #444; margin: 2px 0 8px; }
.bandeau { background: #12456e; color: #fff; padding: 5px 10px; font-size: 8.5pt; margin-bottom: 8px; }
.bloc { margin: 0 0 7px; }
.bloc h2 { font-size: 11pt; margin: 0 0 2px; color: #1f77b4; text-transform: uppercase; letter-spacing: .04em; }
.bloc p, .bloc li { font-size: 9.6pt; line-height: 1.38; margin: 2px 0; }
.bloc ul { margin: 2px 0 2px 16px; padding: 0; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 3px 0 2px; }
th, td { border: 1px solid #b9c3cc; padding: 2px 5px; text-align: right; }
th:first-child, td:first-child { text-align: left; }
th { background: #e8eff5; }
td.neg { color: #8a1c1c; }
.figure { display: flex; gap: 10px; align-items: center; margin: 3px 0; }
.figure img { width: 98mm; border: 1px solid #ccc; }
.figure .legende { font-size: 8.8pt; line-height: 1.35; color: #333; }
.pied { margin-top: auto; border-top: 1px solid #999; padding-top: 4px; font-size: 7.8pt; color: #444; display: flex; justify-content: space-between; gap: 8px; }
.mention { font-weight: 600; }
.page-repli { width: 297mm; height: 209mm; padding: 8mm 10mm; page-break-after: always; overflow: hidden; display: flex; flex-direction: column; }
.page-repli h2 { margin: 0; font-size: 17pt; color: #12456e; }
.page-repli .temps { font-size: 10pt; color: #666; }
.page-repli p { margin: 2px 0 6px; font-size: 11.5pt; }
.page-repli img { max-width: 100%; max-height: 150mm; object-fit: contain; border: 1px solid #ccc; align-self: flex-start; }
"""

PAGE_PAYSAGE = "@page { size: A4 landscape; margin: 0; }"


def _classe(valeur: str) -> str:
    return ' class="neg"' if valeur.startswith("−") else ""


def html_fiche(ident: dict[str, str]) -> str:
    lignes = "".join(
        f"<tr><td>{a}</td><td>{t}</td><td{_classe(n)}>{n}</td><td{_classe(s)}>{s}</td><td{_classe(p)}>{p}</td>"
        f"<td{_classe(bh)}>{bh}</td><td{_classe(bp)}>{bp}</td></tr>"
        for a, t, n, s, p, bh, bp in RESULTATS)
    crop = (RACINE / "presentation" / "assets" / "crop_zoom.png").as_uri()
    e = {k: html.escape(v) for k, v in ident.items()}
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Projet 9 : fiche d'une page</title><style>{CSS}</style></head><body>
<div class="fiche">
  <h1>Trading par retour à la moyenne</h1>
  <div class="sous">Projet 9 : un outil d'analyse historique sur cinq ETF américains (SPY, QQQ, IWM, GLD, TLT)</div>
  <div class="bandeau">Projet éducatif : ce n'est pas un conseil en investissement. Une performance passée ne garantit pas les performances futures.</div>

  <div class="bloc"><h2>La question</h2>
    <p>Quand un prix s'éloigne fortement de sa moyenne récente, revient-il vers elle <b>assez régulièrement, et assez nettement</b>, pour qu'une règle simple en tire un gain
    <b>après frais</b>, sur des données que la règle n'a jamais vues ?</p></div>

  <div class="bloc"><h2>La méthode</h2>
    <ul>
      <li><b>Signal</b> : z-score sur 20 jours ; on achète quand il passe sous −2, on sort à −0,5 ou sur un stop (|z| ≥ 4, perte de 10 %, 20 jours).</li>
      <li><b>Sans anticipation</b> : le signal de la barre <i>t</i> n'agit qu'en <i>t+1</i> (un seul décalage, vérifié par des tests, dont des propriétés aléatoires).</li>
      <li><b>Séparation chronologique</b> : Réglage 70 % (2005-01-03 → 2020-05-05), puis Test hors échantillon 30 % (2020-05-06 → 2026-12-04).</li>
      <li><b>Coûts</b> : frais et glissement de 7 points de base par unité échangée ; prix ajustés (dividendes) ; données tracées à chaque téléchargement.</li>
    </ul></div>

  <div class="bloc"><h2>Le résultat (Test, long seulement, réglages par défaut)</h2>
    <table><tr><th>Actif</th><th>Transactions</th><th>Net</th><th>Sharpe</th><th>Perte max.</th><th>Achat-conservation</th><th>Perte max. A-C</th></tr>{lignes}</table>
    <p>Moins de rendement que l'achat-conservation sur les cinq actifs, mais des pertes maximales plus faibles (exposé 12 à 23 % du temps). Sur TLT la stratégie perd.
    Contre le hasard (5 000 tirages) : SPY et, de justesse, QQQ ressortent ; avec la correction de Bonferroni, seul SPY passe.</p>
    <div class="figure"><img src="{crop}" alt="Une transaction réelle sur SPY, novembre-décembre 2026"><div class="legende"><b>Un trade réel</b> (SPY, 2026-11-20 → 2026-12-01) : entrée sous −2 σ,
    sortie au retour vers la moyenne, +2,2 % net en 6 jours. <br>Les bandes grises sont ±2 écarts-types.</div></div></div>

  <div class="bloc"><h2>Les limites (à dire en premier)</h2>
    <ul>
      <li><b>Peu de transactions</b> (31 à 40) : trop peu pour conclure sans précaution.</li>
      <li><b>Forte sensibilité aux hypothèses</b> : fenêtre de 40 jours → 35,6 % au lieu de 84,1 % pour SPY (17 transactions) ; seuil de 2,5 → 37,7 %.</li>
      <li><b>Réalisme</b> : exécution à la clôture (optimiste), pas de coût d'emprunt dans le résultat de base, une seule période (2020-2026), pas d'impôts.</li>
      <li><b>Daté</b> : collecte Yahoo Finance du {DATE_COLLECTE} ; une collecte plus récente peut modifier les chiffres.</li>
    </ul></div>

  <div class="pied">
    <span class="mention">Verdict : instructif, pas concluant.</span>
    <span>Auteur : {e["auteur"]} · {e["etablissement"]} · {e["filiere"]}<br>Encadrant : {e["encadrant"]} · Année : {e["annee"]}</span>
    <span>Code, tests et traçabilité : dépôt privé du projet (v1.0.0)</span>
  </div>
</div></body></html>"""


def html_repli(ident: dict[str, str]) -> str:
    pages = []
    for fichier, titre, texte, temps in ETAPES:
        chemin = ICI / "repli" / f"{fichier}.png"
        if not chemin.exists():
            sys.exit(f"NON EXÉCUTÉ : capture manquante {chemin.name} (lancer soutenance/capture_repli.js)")
        pages.append(f'<div class="page-repli"><div class="temps">Repli de la démonstration · étape à {temps} · données du cache, collecte du {DATE_COLLECTE}</div>'
                     f'<h2>{html.escape(titre)}</h2><p>{html.escape(texte)}</p><img src="{chemin.as_uri()}" alt="{html.escape(titre)}"></div>')
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Projet 9 : repli de la démonstration</title>
<style>{CSS}{PAGE_PAYSAGE}</style></head><body>{''.join(pages)}</body></html>"""


def navigateur() -> str:
    cands = [os.environ.get("NAVIGATEUR_PDF", ""), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or ""]
    nav = next((c for c in cands if c and Path(c).exists()), None)
    if nav is None:
        sys.exit("NON EXÉCUTÉ : ni Edge ni Chrome trouvé (variable NAVIGATEUR_PDF possible)")
    return nav


def imprimer(contenu: str, pdf: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(contenu, encoding="utf-8")
        if pdf.exists():
            pdf.unlink()
        subprocess.run([navigateur(), "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={Path(tmp) / 'profil'}",
                        f"--print-to-pdf={pdf}", src.as_uri()], capture_output=True, text=True, timeout=240, check=False)
    if not pdf.exists():
        sys.exit(f"ÉCHEC : {pdf.name} non créé")


def main() -> None:
    from pypdf import PdfReader
    ident = charger_identite()
    for contenu, nom, attendu in ((html_fiche(ident), "Projet9_Fiche_1page.pdf", 1), (html_repli(ident), "Projet9_Repli_demo.pdf", len(ETAPES))):
        pdf = RACINE / nom
        imprimer(contenu, pdf)
        n = len(PdfReader(str(pdf)).pages)
        print(("OK" if n == attendu else "ATTENTION"), nom, f": {n} page(s), attendu {attendu}")
        if n != attendu:
            sys.exit(1)


if __name__ == "__main__":
    main()
