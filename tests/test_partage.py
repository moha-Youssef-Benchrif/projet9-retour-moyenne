"""Tests du partage et de l'export : lien d'un scénario, CSV, fiche PDF d'une page."""
import io
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pandas as pd
import pypdf

from meanrev import fiche, partage
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import evaluer_reglage_test, reference_achat_conserve


def test_hypotheses_par_defaut_donnent_un_lien_sans_parametre():
    assert partage.parametres_url(Params()) == {}
    assert partage.lien("http://localhost:8501/?x=1", Params()) == "http://localhost:8501/"      # base nettoyée de ses paramètres


def test_seules_les_valeurs_modifiees_sont_dans_le_lien():
    p = Params(fenetre=40, stop_perte_pct=0.05, mode="long_short", decalage=2)
    q = partage.parametres_url(p, "TLT", groupe="Résultat", page="Capital")
    assert q == {"nav_groupe": "Résultat", "nav_page": "Capital", "ticker": "TLT", "hyp_fenetre": "40",
                 "hyp_stop_perte": "5", "hyp_mode": "Long/short", "hyp_decalage": "2 barres (sensibilité)"}
    lien = partage.lien("http://exemple.test/", p, "TLT")
    assert parse_qs(urlsplit(lien).query)["hyp_fenetre"] == ["40"]
    assert "ticker=SPY" not in partage.lien("http://exemple.test/", Params(fenetre=30), "SPY")   # actif par défaut : absent


def test_libelles_partages_avec_l_interface():
    assert partage.libelle_mode("long_only") == "Long seulement" and partage.libelle_mode("long_short") == "Long/short"
    assert partage.libelle_decalage(1) == "1 barre" and partage.libelle_decalage(0) == "0 barres (sensibilité)"


def test_csv_format_excel_francais():
    df = pd.DataFrame({"date": pd.to_datetime(["2020-01-02"]), "x": [0.0512345678912345], "n": [3]})
    brut = partage.csv_octets(df)
    assert brut.startswith(b"\xef\xbb\xbf")                                   # BOM UTF-8
    texte = brut.decode("utf-8-sig")
    assert texte.splitlines()[0] == "date;x;n"
    assert texte.splitlines()[1] == "2020-01-02;0,05123456789;3"              # « ; », virgule décimale, dates ISO, fraction brute


def _bt_et_metriques():
    rng = np.random.default_rng(0)
    x = np.zeros(1200)
    for i in range(1, 1200):
        x[i] = x[i - 1] * 0.9 + rng.standard_normal()
    prix = pd.Series(100 + x, index=pd.bdate_range("2018-01-01", periods=1200))
    p = Params()
    ev = evaluer_reglage_test(prix, p)
    d = ev["dates"]
    return prix, p, ev, reference_achat_conserve(prix, p, d["debut_reglage"], d["fin_reglage"]), reference_achat_conserve(prix, p, d["debut_test"], d["fin_test"])


def test_csv_transactions_et_metriques():
    prix, p, ev, ref_r, ref_t = _bt_et_metriques()
    tr = backtest(prix, p).trades
    texte = partage.csv_transactions(tr).decode("utf-8-sig")
    assert texte.splitlines()[0].startswith("Sens;Entrée;Sortie")
    assert len(texte.splitlines()) == len(tr) + 1
    tab = partage.tableau_metriques(ev["m_reglage"], ev["m_test"], ref_r, ref_t)
    assert list(tab["Mesure"])[:2] == ["Jours", "Transactions"]
    assert tab.loc[tab["Mesure"] == "Sharpe", "Test (hors échantillon)"].iloc[0] == ev["m_test"]["sharpe"]
    assert pd.isna(tab.loc[tab["Mesure"] == "Jours", "Réf. Test"].iloc[0])     # pas de référence pour une mesure qui n'en a pas


def test_fiche_pdf_une_page_a4_avec_les_limites():
    prix, p, ev, ref_r, ref_t = _bt_et_metriques()
    pdf = fiche.fiche_pdf("SPY", "S&P 500 (SPY)", p, ev["dates"], ev["m_reglage"], ev["m_test"], ref_r, ref_t,
                          ev["reglage"].df["capital"], ev["test"].df["capital"], ["Une lecture de test."], "2021-10-01",
                          "données issues du cache, non rafraîchies", "2026-12-09")
    lecteur = pypdf.PdfReader(io.BytesIO(pdf))
    assert len(lecteur.pages) == 1
    texte = lecteur.pages[0].extract_text()
    assert "SPY" in texte and "Limites" in texte                               # les limites accompagnent toujours le résultat
    largeur, hauteur = float(lecteur.pages[0].mediabox.width), float(lecteur.pages[0].mediabox.height)
    assert abs(largeur / 72 - 8.27) < 0.05 and abs(hauteur / 72 - 11.69) < 0.05
