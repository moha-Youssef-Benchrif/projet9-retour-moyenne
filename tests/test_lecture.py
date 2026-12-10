"""Lectures automatiques, formats signés et cartes KPI : les phrases doivent refléter les chiffres, sans sur-promesse."""
import pandas as pd
from streamlit.testing.v1 import AppTest

from meanrev import fmt, lecture
from meanrev.config import Params

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")


def test_formats_signes():
    assert fmt.points(0.141) == "+14,1" + fmt.ESPACE + "pts"
    assert fmt.points(-0.958) == "−95,8" + fmt.ESPACE + "pts"
    assert fmt.ecart(-0.35) == "−0,35" and fmt.ecart(0.5) == "+0,50"
    assert fmt.points(float("nan")) == "n/d" and fmt.ecart(None) == "n/d"


def _trades(resultats, raisons=None):
    n = len(resultats)
    return pd.DataFrame({"statut": ["clôturée"] * n, "resultat_net": resultats,
                         "rendement_net": [r / 10_000 for r in resultats],
                         "raison_sortie": raisons or ["retour à la moyenne"] * n})


def test_lecture_transactions_signale_la_fragilite_et_ne_conclut_pas():
    txt = " ".join(lecture.lecture_transactions(_trades([100.0, -50.0, 30.0])))
    assert "3" in txt and "2" in txt                       # 3 transactions, 2 gagnantes
    assert "fragiles" in txt                               # moins de 30 : avertissement
    assert "rentable" not in txt.lower()
    vide = lecture.lecture_transactions(pd.DataFrame(columns=["statut", "resultat_net", "rendement_net", "raison_sortie"]))
    assert len(vide) == 1 and "Aucune" in vide[0]


def test_lecture_reglage_test_compare_a_la_reference_sans_ambiguite():
    m_r = dict(rendement_total=0.7, max_drawdown=-0.2, sharpe=0.2, nb_transactions=75, exposition_temps=0.14)
    m_t = dict(rendement_total=0.84, max_drawdown=-0.10, sharpe=0.86, nb_transactions=36, exposition_temps=0.12)
    ref_r, ref_t = dict(rendement_total=2.2, max_drawdown=-0.55, sharpe=0.39), dict(rendement_total=1.8, max_drawdown=-0.25, sharpe=0.89)
    txt = " ".join(lecture.lecture_reglage_test(m_r, m_t, ref_r, ref_t))
    assert "inférieur" in txt and "supérieur" not in txt   # 84 % < 180 % : le texte le dit
    assert "aucun test de significativité" in txt          # 36 transactions : décrire, pas prouver
    m_t["nb_transactions"] = 5
    assert "aucune conclusion statistique" in " ".join(lecture.lecture_reglage_test(m_r, m_t, ref_r, ref_t))


def test_lecture_reglage_test_tolere_les_valeurs_non_calculables():
    nan = float("nan")
    m = dict(rendement_total=nan, max_drawdown=nan, sharpe=nan, nb_transactions=0, exposition_temps=0.0)
    assert lecture.lecture_reglage_test(m, m, m, m)         # ne plante pas, renvoie au moins l'avertissement


def test_lecture_regimes_ignore_les_regimes_fragiles():
    perf = pd.DataFrame({"regime": ["a", "b", "c"], "rendement_net_cumule": [0.5, -0.1, 9.0], "fiable": [True, True, False]})
    txt = " ".join(lecture.lecture_regimes(perf))
    assert "**a**" in txt and "**b**" in txt and "**c**" not in txt   # le régime fragile (9,0) n'est pas cité en tête
    assert "1 régime(s) fragile(s)" in txt


def test_lecture_comparaison():
    lignes = [{"Actif": "SPY", "Rendement net": 0.8, "Transactions": 36}, {"Actif": "TLT", "Rendement net": -0.07, "Transactions": 40}]
    txt = " ".join(lecture.lecture_comparaison(lignes))
    assert "**SPY**" in txt and "TLT" in txt and "négatif" in txt
    assert lecture.lecture_comparaison([]) == ["Aucun actif comparable : téléchargez d'abord les données."]


def test_puces_et_methode_refletent_les_hypotheses():
    p = Params(fenetre=40, seuil_entree=2.5)
    puces = dict(lecture.puces_methode(p))
    assert puces["Fenêtre"] == "40 jours" and "2,5" in puces["Entrée"]
    assert "**40**" in lecture.methode(p) and "pas un conseil" in lecture.methode(p)


def test_cartes_kpi_de_synthese_affichees_avec_leur_contexte(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["onb_termine"] = True
    at.run()
    assert not at.exception
    libelles = {m.label for m in at.metric}
    assert {"Rendement net", "Perte maximale", "Sharpe", "Transactions"} <= libelles
    rn = next(m for m in at.metric if m.label == "Rendement net")
    assert "pts" in rn.delta    # écart en points face à l'achat-conservation


def test_resume_de_methode_suit_les_curseurs(cache_synthetique):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["onb_termine"] = True
    at.run()
    at.sidebar.slider(key="hyp_fenetre").set_value(30).run()
    assert not at.exception
    assert any("**30**" in m.value for m in at.markdown)


def test_les_lectures_tolerent_des_entrees_vides_sans_lever_d_exception():
    """Une page sans donnée exploitable doit afficher une liste vide (ou une phrase prudente), jamais planter."""
    import pandas as pd

    vide = pd.DataFrame()
    appels = [
        lambda: lecture.lecture_transactions(vide), lambda: lecture.lecture_regimes(vide), lambda: lecture.lecture_trace(vide),
        lambda: lecture.lecture_hypotheses(vide), lambda: lecture.lecture_executions(vide), lambda: lecture.lecture_annees(vide),
        lambda: lecture.lecture_regles(vide), lambda: lecture.lecture_portefeuille(None), lambda: lecture.lecture_cout_variable(vide, {}),
        lambda: lecture.lecture_panorama({}), lambda: lecture.lecture_emprunt(vide), lambda: lecture.lecture_comparaison([]),
        lambda: lecture.lecture_evenements(vide, "SPY", "Test"), lambda: lecture.lecture_tailles(vide, "SPY"),
        lambda: lecture.lecture_drawdowns(vide, "Test"), lambda: lecture.lecture_distribution(vide),
        lambda: lecture.lecture_sharpe_glissant(pd.Series(dtype=float), float("nan")),
    ]
    for appel in appels:
        resultat = appel()
        assert isinstance(resultat, list) and all(isinstance(x, str) for x in resultat)
