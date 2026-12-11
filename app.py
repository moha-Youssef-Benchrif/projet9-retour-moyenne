"""Application Streamlit — Projet 9 : trading par retour à la moyenne (projet éducatif)."""
import pandas as pd
import streamlit as st

from meanrev import (
    __version__,
    aide,
    analyse,
    config,
    controles,
    coupure,
    couts,
    data,
    diagnostic,
    fiche,
    filtre,
    fmt,
    lecture,
    navigation,
    onboarding,
    partage,
    portefeuille,
    quiz,
    regimes,
    regles,
    robustesse,
    sequences,
    sorties,
    statistiques,
    stress,
    ui,
    viz,
)
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import GRILLE_DEFAUT, evaluer_reglage_test, optimiser_sur_reglage, reference_achat_conserve

st.set_page_config(page_title="Retour à la moyenne", page_icon=":material/show_chart:", layout="wide")
ui.injecter_css()   # habillage : voir .streamlit/config.toml (thème) et meanrev/ui.py (CSS, cartes, tableaux)
st.title("Projet 9 — Trading par *retour à la moyenne*")
st.caption("Projet éducatif d'analyse historique. Ce n'est pas un conseil en investissement : "
           "une performance passée ne garantit pas les performances futures.")

slot_hero = st.container()  # résumé de méthode, rempli une fois les hypothèses validées
slot_onb = st.container()   # réservé sous le titre : rempli une fois les données et les résultats connus

# --------------------------------------------------------------------- état de session
st.session_state.setdefault("resultats", {})   # ticker -> data.Resultat
st.session_state.setdefault("onb_etape", 0)         # introduction guidée : étape courante
st.session_state.setdefault("onb_termine", False)   # terminée ou passée

DEFAUTS = Params()
CLES_DEFAUTS = {
    "hyp_mode": DEFAUTS.mode, "hyp_fenetre": DEFAUTS.fenetre, "hyp_entree": DEFAUTS.seuil_entree,
    "hyp_sortie": DEFAUTS.seuil_sortie, "hyp_stop_z": DEFAUTS.stop_z, "hyp_stop_perte": int(DEFAUTS.stop_perte_pct * 100),
    "hyp_duree": DEFAUTS.duree_max, "hyp_frais": DEFAUTS.frais_bps, "hyp_slip": DEFAUTS.slippage_bps,
    "hyp_capital": DEFAUTS.capital, "hyp_levier": DEFAUTS.levier, "hyp_part": DEFAUTS.part_reglage,
    "hyp_rf": DEFAUTS.taux_sans_risque, "hyp_decalage": 1,
}
# Chaque widget de la barre latérale déclare sa valeur par défaut ET se lie à l'URL (bind="query-params") : ouvrir un lien restaure le scénario,
# et un retour arrière du navigateur retombe sur la valeur par défaut. Le bouton de réinitialisation agit sur les clés de l'état de session.


def reinitialiser_hypotheses():
    """Rétablit les 14 hypothèses (callback : exécuté avant la relance du script)."""
    for cle, valeur in CLES_DEFAUTS.items():
        st.session_state[cle] = valeur


def demander_relance():
    """Callback du bouton « Réessayer » : relance le téléchargement au prochain passage du script."""
    st.session_state["relancer"] = True


def aller_etape(n):
    st.session_state["onb_etape"] = n


def changer_groupe():
    """Changer de groupe ouvre sa première page (callback : exécuté avant l'instanciation du sélecteur de pages)."""
    st.session_state["nav_page"] = navigation.pages_du_groupe(st.session_state["nav_groupe"])[0]


def aller_page(page):
    """Ouvre une page donnée (boutons précédent/suivant et liens de l'introduction)."""
    st.session_state["nav_groupe"], st.session_state["nav_page"] = navigation.valider(None, page)


def aller_page_et_terminer(page):
    aller_page(page)
    st.session_state["onb_termine"] = True


def quiz_recommencer(nouvel_ordre: bool):
    """Retour à la première question ; `nouvel_ordre` change la graine (mélange différent) et efface le suivi."""
    st.session_state["quiz_pos"], st.session_state["quiz_montre"] = 0, False
    if nouvel_ordre:
        st.session_state["quiz_graine"] = st.session_state.get("quiz_graine", 0) + 1
        st.session_state["quiz_suivi"] = {}


def quiz_montrer():
    st.session_state["quiz_montre"] = True


def quiz_repondre(qid: str, su):
    """Enregistre ce que l'utilisateur déclare (True = savait, False = à revoir, None = passée) et passe à la suivante."""
    if su is not None:
        st.session_state["quiz_suivi"][qid] = su
    st.session_state["quiz_pos"] += 1
    st.session_state["quiz_montre"] = False


def metriques_sharpe_total(ret, p):
    """Sharpe d'une série de rendements quotidiens (même formule que metrics.metriques), pour le trait de référence."""
    sd = ret.std(ddof=1)
    if not sd > 0:
        return float("nan")
    rf_j = (1 + p.taux_sans_risque) ** (1 / config.PERIODES_ANNEE) - 1
    return float((ret.mean() - rf_j) / sd * config.PERIODES_ANNEE ** 0.5)


def passer_onboarding():
    st.session_state["onb_termine"] = True


def rejouer_onboarding():
    st.session_state["onb_termine"] = False
    st.session_state["onb_etape"] = 0


def essayer_frais_x4():
    st.session_state["hyp_frais"] = DEFAUTS.frais_bps * 4
    st.session_state["hyp_slip"] = DEFAUTS.slippage_bps * 4


def afficher_onboarding(res, resultat, ticker, params):
    """Introduction guidée ; `resultat` vaut None tant que les calculs n'existent pas (aucun faux résultat affiché)."""
    if st.session_state["onb_termine"]:
        return
    etape = st.session_state["onb_etape"]
    donnees_ok = res is not None and res.prix is not None
    if etape >= 3 and (not donnees_ok or resultat is None):
        etape = 2
    n, total = onboarding.progression(etape)
    with st.container(border=True):
        st.progress(n / total, text=onboarding.libelle(etape))
        if etape == 0:
            st.markdown(onboarding.TEXTE_ACCUEIL)
            with st.container(horizontal=True):
                st.button("Commencer", type="primary", on_click=aller_etape, args=(1,), key="onb_next_0")
                st.button("Passer l'introduction", on_click=passer_onboarding, key="onb_skip_0")
        elif etape == 1:
            st.markdown(f"Actif choisi : **{ticker}** — {config.UNIVERS[ticker]}.")
            st.caption("SPY est présélectionné. Pour en changer, utilisez la liste « Actif » de la barre latérale : "
                       "c'est le choix qui modifie le plus le résultat.")
            with st.container(horizontal=True):
                st.button("Continuer", type="primary", on_click=aller_etape, args=(2,), key="onb_next_1")
                st.button("Passer l'introduction", on_click=passer_onboarding, key="onb_skip_1")
        elif etape == 2:
            if donnees_ok:
                etat = ("de SECOURS (Stooq, prix non ajustés des dividendes)" if res.source == data.SOURCE_STOOQ
                        else "à jour" if res.statut == data.A_JOUR else "issues du cache local (non rafraîchies)")
                st.markdown(f"**{fmt.entier(len(res.prix))} barres** chargées, dernière barre le "
                            f"{res.prix.index[-1].date()} : données {etat}.")
            else:
                st.markdown("Aucune donnée locale pour cet actif : il faut les télécharger (quelques secondes).")
            with st.container(horizontal=True):
                st.button("Mettre à jour maintenant", icon=":material/refresh:", on_click=demander_relance,
                          type="secondary" if donnees_ok else "primary", key="onb_maj")
                st.button("Continuer", type="primary", disabled=not donnees_ok, on_click=aller_etape, args=(3,),
                          key="onb_next_2")
                st.button("Passer l'introduction", on_click=passer_onboarding, key="onb_skip_2")
        elif etape == 3:
            mt, rt = resultat["m_test"], resultat["ref_test"]
            if params.frais_bps == DEFAUTS.frais_bps and params.slippage_bps == DEFAUTS.slippage_bps:
                st.session_state["onb_base_test"] = mt["rendement_total"]   # référence pour l'essai de l'étape 4
            c = st.columns(3)
            c[0].metric("Rendement net (Test)", fmt.pct(mt["rendement_total"]), border=True)
            c[1].metric("Perte maximale (Test)", fmt.pct(mt["max_drawdown"]), border=True)
            c[2].metric("Transactions (Test)", fmt.entier(mt["nb_transactions"]), border=True)
            st.markdown(onboarding.phrase_resultat(ticker, mt, rt))
            st.caption(onboarding.phrase_prudence(mt["nb_transactions"]))
            st.caption("Le détail est dans les pages Capital, Drawdown et Transactions.")
            with st.container(horizontal=True):
                st.button("Continuer", type="primary", on_click=aller_etape, args=(4,), key="onb_next_3")
                st.button("Voir le détail du capital", icon=":material/show_chart:", on_click=aller_page, args=("Capital",),
                          key="onb_voir_capital")
                st.button("Passer l'introduction", on_click=passer_onboarding, key="onb_skip_3")
        elif etape == 4:
            mt = resultat["m_test"]
            if params.frais_bps > DEFAUTS.frais_bps:
                st.markdown(onboarding.phrase_effet_frais(st.session_state.get("onb_base_test"), mt["rendement_total"]))
                st.button("Rétablir les valeurs par défaut", icon=":material/restart_alt:",
                          on_click=reinitialiser_hypotheses, key="onb_reset")
            else:
                st.markdown("Essayez : **multipliez les frais par 4** et regardez ce que devient le résultat.")
                st.button("Multiplier les frais par 4", icon=":material/trending_up:", type="primary",
                          on_click=essayer_frais_x4, key="onb_frais")
            with st.container(horizontal=True):
                st.button("Continuer", on_click=aller_etape, args=(onboarding.FIN,), key="onb_next_4")
                st.button("Passer l'introduction", on_click=passer_onboarding, key="onb_skip_4")
        else:
            st.markdown(onboarding.TEXTE_FIN)
            with st.container(horizontal=True):
                st.button("Voir les régimes", on_click=aller_page_et_terminer, args=("Régimes",), key="onb_go_regimes")
                st.button("Lancer les contrôles", on_click=aller_page_et_terminer, args=("Contrôles",), key="onb_go_controles")
                st.button("Ouvrir l'aide", on_click=aller_page_et_terminer, args=("Aide et sources",), key="onb_go_aide")
                st.button("Terminer l'introduction", type="primary", on_click=passer_onboarding, key="onb_done")


# --------------------------------------------------------------------- barre latérale
with st.sidebar:
    st.header("Actif et période")
    ticker = st.selectbox("Actif", list(config.UNIVERS), key="ticker", bind="query-params")   # sans format_func : l'URL porte le code (?ticker=TLT), pas le libellé
    st.caption(config.UNIVERS[ticker])
    debut_tel = st.date_input("Début du téléchargement", pd.Timestamp(config.DEBUT_DEFAUT), key="debut_tel",
                              help="Date de début demandée à Yahoo Finance lors de la mise à jour.")
    maj = st.button("Mettre à jour les données", icon=":material/refresh:", type="primary", width="stretch", key="btn_maj")
    maj = maj or st.session_state.pop("relancer", False)
    slot_periode = st.container()   # le filtre de dates a besoin des données : rempli plus bas, mais affiché ici, avec l'actif

    st.header("Hypothèses modifiables")
    st.button("Rétablir les valeurs par défaut", icon=":material/restart_alt:", on_click=reinitialiser_hypotheses,
              width="stretch", key="btn_reset",
              help="Remet les 14 hypothèses à leurs valeurs initiales. Les données téléchargées ne changent pas.")
    with st.expander("Signal : entrée, sortie et stop", expanded=True):
        mode = st.segmented_control("Stratégie", ["long_only", "long_short"], key="hyp_mode", default=DEFAUTS.mode, bind="query-params",
                                    format_func=partage.libelle_mode,
                                    help="Long seulement : on n'achète que lorsque le prix est bas. Long/short : on peut aussi vendre à découvert lorsque le prix est haut (coût d'emprunt non modélisé ici : voir la page Robustesse).")
        fenetre = st.slider("Fenêtre glissante (jours)", 5, 120, DEFAUTS.fenetre, key="hyp_fenetre", bind="query-params",
                            help="Nombre de jours utilisés pour la moyenne et l'écart-type. Plus petit : plus réactif, mais plus bruité.")
        seuil_entree = st.slider("Seuil d'entrée |z|", 0.5, 4.0, DEFAUTS.seuil_entree, step=0.1, key="hyp_entree", bind="query-params",
                                 help="De combien d'écarts-types le prix doit s'éloigner de sa moyenne pour qu'on entre en position.")
        seuil_sortie = st.slider("Seuil de sortie |z|", 0.0, 2.0, DEFAUTS.seuil_sortie, step=0.1, key="hyp_sortie", bind="query-params",
                                 help="On sort quand l'écart redevient inférieur à ce seuil. 0 = retour exact à la moyenne.")
        stop_z = st.slider("Stop sur |z| (0 = désactivé)", 0.0, 6.0, DEFAUTS.stop_z, step=0.5, key="hyp_stop_z", bind="query-params",
                           help="Coupe la position si l'écart continue de s'aggraver jusqu'à ce niveau (protège contre une tendance). Doit dépasser le seuil d'entrée.")
        stop_perte = st.slider("Stop de perte depuis l'entrée (%, 0 = désactivé)", 0, 30, int(DEFAUTS.stop_perte_pct * 100), key="hyp_stop_perte", bind="query-params",
                               help="Coupe la position si la perte depuis l'entrée atteint ce pourcentage.") / 100
        duree_max = st.slider("Durée maximale (jours, 0 = désactivé)", 0, 120, DEFAUTS.duree_max, key="hyp_duree", bind="query-params",
                              help="Sortie forcée après ce nombre de jours, même sans retour à la moyenne.")
    with st.expander("Coûts, capital et exécution"):
        frais = st.number_input("Frais (bps par unité échangée)", 0.0, 100.0, DEFAUTS.frais_bps, step=0.5, key="hyp_frais", bind="query-params",
                                help="Frais de courtage par unité échangée, en points de base (1 bp = 0,01 %).")
        slip = st.number_input("Slippage (bps par unité échangée)", 0.0, 100.0, DEFAUTS.slippage_bps, step=0.5, key="hyp_slip", bind="query-params",
                               help="Écart entre le prix visé et le prix obtenu, en points de base.")
        capital = st.number_input("Capital initial (USD)", 100.0, 10_000_000.0, DEFAUTS.capital, step=1000.0, key="hyp_capital", bind="query-params",
                                  help="Capital de départ. N'affecte pas les rendements en pourcentage.")
        levier = st.slider("Levier / exposition max.", 1.0, 3.0, DEFAUTS.levier, step=0.5, key="hyp_levier", bind="query-params",
                           help="Le coût de financement du levier n'est PAS modélisé.")
        decalage = st.segmented_control("Décalage d'exécution", [1, 2], key="hyp_decalage", default=1, bind="query-params",
                                        format_func=partage.libelle_decalage,
                                        help="1 barre : le signal de la clôture t agit dès t+1 (cas standard, optimiste). 2 barres : plus prudent.")
    with st.expander("Validation et mesure"):
        part = st.slider("Part Réglage (le reste = Test)", 0.5, 0.9, DEFAUTS.part_reglage, step=0.05, key="hyp_part", bind="query-params",
                         help="Part de l'historique réservée au Réglage ; le reste forme le Test, hors échantillon.")
        rf = st.number_input("Taux sans risque annuel (Sharpe)", 0.0, 0.2, DEFAUTS.taux_sans_risque, step=0.005, format="%.3f", key="hyp_rf", bind="query-params",
                             help="Utilisé uniquement pour le ratio de Sharpe.")
    slot_export = st.container()   # lien du scénario et exports (CSV, fiche PDF) : remplis en fin de script, quand les résultats existent

d = DEFAUTS
params = Params(fenetre=fenetre, seuil_entree=seuil_entree, seuil_sortie=seuil_sortie, stop_z=stop_z,
                stop_perte_pct=stop_perte, duree_max=duree_max, mode=mode or d.mode, frais_bps=frais,
                slippage_bps=slip, capital=capital, levier=levier, part_reglage=part, taux_sans_risque=rf,
                decalage=decalage or 1)
try:
    params.valider()
except AssertionError as e:
    st.error(f"Hypothèses incohérentes : {e} Corrigez la valeur dans la barre latérale, ou rétablissez les valeurs par défaut.",
             icon=":material/error:")
    st.stop()

with slot_hero:
    ui.hero(lecture.puces_methode(params))
    with st.expander("Méthode en bref (calculée à partir des hypothèses courantes)", icon=":material/menu_book:"):
        st.markdown(lecture.methode(params))

# --------------------------------------------------------------------- données
if maj:
    with st.spinner(f"Téléchargement de {ticker} sur Yahoo Finance (source de secours : Stooq si Yahoo échoue et qu'aucun cache n'existe)…"):
        st.session_state.resultats[ticker] = data.mettre_a_jour(ticker, str(debut_tel))
res = st.session_state.resultats.get(ticker)
if res is None:  # première visite : lecture du cache local, SANS prétendre qu'il est à jour
    s_cache, m_cache = data.lire_cache(ticker)
    if s_cache is not None:
        res = data.Resultat(ticker, data.CACHE, s_cache, None, m_cache)
if res is None or res.prix is None:
    st.info("Aucune donnée locale pour cet actif. Cliquez sur « Mettre à jour les données ».", icon=":material/info:")
    if res is not None and res.erreur:
        st.error(f"Échec du téléchargement : {res.erreur_clair or res.erreur}", icon=":material/error:")
        with st.expander("Détail technique de l'erreur"):
            st.code(res.erreur, language="text")
        st.button("Réessayer le téléchargement", icon=":material/refresh:", on_click=demander_relance, key="btn_retry")
    with slot_onb:
        afficher_onboarding(res, None, ticker, params)
    st.stop()

# bandeau d'état
m = res.meta
if res.source == data.SOURCE_STOOQ:   # source de secours : une autre convention de prix, jamais présentée comme équivalente
    st.warning("Données de SECOURS (Stooq) : Yahoo Finance était indisponible. Ces prix ne sont PAS ajustés des dividendes : les rendements "
               "sont des rendements de prix, plus faibles que les rendements totaux. Ne comparez pas ces résultats à ceux d'une série Yahoo. "
               "Un téléchargement Yahoo réussi remplacera ces données.", icon=":material/warning:")
    if res.erreur:
        with st.expander("Détail technique de l'erreur Yahoo"):
            st.code(res.erreur, language="text")
elif res.statut == data.A_JOUR:
    st.success(f"Données à jour : téléchargées avec succès à {m.get('recuperation_utc')} (UTC).", icon=":material/check_circle:")
elif res.erreur:   # un téléchargement a échoué : on explique, on garde le détail technique à part, on propose de réessayer
    st.warning(f"Données issues du CACHE (non rafraîchies). {res.erreur_clair or res.erreur}", icon=":material/warning:")
    with st.expander("Détail technique de l'erreur"):
        st.code(res.erreur, language="text")
    st.button("Réessayer le téléchargement", icon=":material/refresh:", on_click=demander_relance, key="btn_retry")
else:              # simple lecture du cache, aucune tentative de mise à jour dans cette session
    st.warning("Données issues du CACHE (non rafraîchies) : aucune mise à jour n'a été demandée dans cette session. "
               "Cliquez sur « Mettre à jour les données ».", icon=":material/warning:")
with st.expander("Données : provenance, horodatages et nettoyage", icon=":material/database:"):
    c = st.columns(3)
    if res.source == data.SOURCE_STOOQ:
        ui.kpi(c[0], "Série de prix", "Close (secours)", contexte="NON ajusté des dividendes",
               aide="Source de secours Stooq : prix de clôture non ajustés. Les rendements ne contiennent pas les dividendes.")
    else:
        ui.kpi(c[0], "Série de prix", config.SERIE_PRIX, contexte="Dividendes et splits intégrés",
               aide="Prix ajusté dividendes + splits (auto_adjust=False, colonne Adj Close).")
    ui.kpi(c[1], "Devise", m.get("devise") or "non disponible", contexte="Fournie par la source" if m.get("devise") else "Non fournie par cette source")
    ui.kpi(c[2], "Nombre de barres", fmt.entier(len(res.prix)), contexte="Barres quotidiennes retenues après nettoyage")
    c = st.columns(3)
    ui.kpi(c[0], "Dernière barre", str(res.prix.index[-1].date()), contexte="Jour de bourse, pas du temps réel",
           aide="Horodatage de la dernière barre QUOTIDIENNE (jour de bourse). Ce n'est pas une cotation temps réel.")
    ui.kpi(c[1], "Récupération (UTC)", (m.get("recuperation_utc") or "inconnue")[:19].replace("T", " "),
           contexte="Moment du téléchargement")
    ui.kpi(c[2], "Dernière cotation (UTC)",
           (m.get("derniere_cotation_utc") or "heure de cotation non disponible")[:19].replace("T", " "),
           contexte="Heure de cotation fournie par Yahoo",
           aide=f"Fuseau de la bourse : {m.get('fuseau_bourse') or 'non disponible'}. Fournie par Yahoo, pas déduite.")
    if res.nettoyage:
        st.caption(fmt.resume_nettoyage(res.nettoyage))

# filtre de dates (période analysée)
prix_all = res.prix
a, b = prix_all.index[0].date(), prix_all.index[-1].date()
periode = slot_periode.slider("Période analysée", a, b, (a, b), key="periode")
prix = prix_all[(prix_all.index >= pd.Timestamp(periode[0])) & (prix_all.index <= pd.Timestamp(periode[1]))]
if len(prix) < max(100, params.fenetre * 5):
    st.warning("Période trop courte pour séparer Réglage et Test de façon utile. Élargissez la période.")
    st.stop()

# --------------------------------------------------------------------- calculs
@st.cache_data(show_spinner=False, max_entries=24)
def _calculs(_prix, cle):
    """Les trois backtests de base (Réglage, Test, période entière) et les références achat-conservation, mis en cache.

    `cle` (actif, période, hypothèses, dernière barre, longueur) remplace la série, non hachable. Changer de page ou ouvrir un onglet
    ne rejoue donc plus la stratégie ; seul un changement d'actif, de période ou d'hypothèse la recalcule.
    """
    ev_ = evaluer_reglage_test(_prix, params)
    d_ = ev_["dates"]
    return (ev_, backtest(_prix, params), reference_achat_conserve(_prix, params, d_["debut_reglage"], d_["fin_reglage"]),
            reference_achat_conserve(_prix, params, d_["debut_test"], d_["fin_test"]))


cle_calc = (ticker, str(periode), tuple(sorted(params.dict().items())), str(prix.index[-1].date()), len(prix), m.get("recuperation_utc"))   # + horodatage de récupération : un historique ajusté recalculé invalide le cache
ev, bt_full, ref_r, ref_t = _calculs(prix, cle_calc)
dts, m_r, m_t = ev["dates"], ev["m_reglage"], ev["m_test"]
st.info(f"**Séparation chronologique** — Réglage : {dts['debut_reglage'].date()} → {dts['fin_reglage'].date()} · "
        f"Test (hors échantillon) : {dts['debut_test'].date()} → {dts['fin_test'].date()}", icon=":material/call_split:")
for w in bt_full.avertissements:
    st.caption(f":material/warning: {w}")
with slot_onb:
    afficher_onboarding(res, {"m_test": m_t, "ref_test": ref_t}, ticker, params)


pct = fmt.pct       # formats français : « 72,5 % », « 1 234,50 », « n/d » si inconnu
num = fmt.nombre


@st.cache_data(show_spinner=False, max_entries=16)
def _hasard(_bt, cle, n_tirages):
    """Entrées au hasard, mises en cache : `cle` (actif, période, hypothèses) remplace le backtest, non hachable."""
    return statistiques.entrees_au_hasard(_bt, n_tirages)


@st.cache_data(show_spinner=False, max_entries=16)
def _bootstrap(_bt, cle, bloc):
    return statistiques.bootstrap_blocs(_bt.df["ret_net"], _bt.params, bloc)


@st.cache_data(show_spinner=False, max_entries=16)
def _ordre(_bt, cle, n_tirages):
    return sequences.melanger_transactions(_bt.trades, n_tirages)


@st.cache_data(show_spinner=False, max_entries=16)
def _scenarios(_prix, cle, _params_b):
    """Scénarios A (barre latérale) et B évalués de la même façon ; `cle` contient les deux jeux d'hypothèses."""
    return analyse.comparer_scenarios(_prix, params, _params_b)


@st.cache_data(show_spinner=False, max_entries=16)
def _carte(_prix, cle):
    return robustesse.carte_sensibilite(_prix, params)


@st.cache_data(show_spinner=False, max_entries=16)
def _emprunt(_prix, cle):
    return robustesse.scenarios_emprunt(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _regles(_prix, cle):
    return regles.comparer_regles(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _filtres(_prix, cle):
    return filtre.comparer_filtres(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _sorties(_prix, cle):
    return sorties.comparer_sorties(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _coupures(_prix, cle):
    return coupure.comparer_coupures(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _panorama(_series, _libelles, cle, n_tirages):
    return robustesse.panorama(_series, _libelles, params, n_tirages)


@st.cache_data(show_spinner=False, max_entries=8)
def _diag(_series, cle, n_perm):
    return diagnostic.tableau_diagnostic(_series, params, n_perm)


@st.cache_data(show_spinner=False, max_entries=16)
def _tailles(_prix, cle):
    return diagnostic.comparer_tailles(_prix, params)


@st.cache_data(show_spinner=False, max_entries=8)
def _paires(_series, cle):
    return diagnostic.balayage_paires(_series, params)


@st.cache_data(show_spinner=False, max_entries=16)
def _paire(_a, _b, cle):
    pr = diagnostic.paire(_a, _b, params)
    if pr is None:
        return None, pd.DataFrame(), {}
    tab, extra = diagnostic.portage_paire(pr, params, n_tirages=500)
    return pr, tab, extra["hasard"]


# --------------------------------------------------------------------- synthèse hors échantillon (cartes KPI)
def _ecart(a, b, f):
    """Écart formaté a − b, ou None si l'un des deux n'est pas calculable."""
    return None if (a is None or b is None or a != a or b != b) else f(a - b)


st.subheader("Synthèse sur le Test (hors échantillon)")
k = st.columns(4)
ui.kpi(k[0], "Rendement net", pct(m_t["rendement_total"]),
       delta=_ecart(m_t["rendement_total"], ref_t["rendement_total"], fmt.points), delta_description="vs réf.",
       contexte=f"Achat-conservation : {pct(ref_t['rendement_total'])}",
       aide="Rendement total net de frais et de slippage sur la période Test.", synthese=True)
ui.kpi(k[1], "Perte maximale", pct(m_t["max_drawdown"]),
       delta=_ecart(m_t["max_drawdown"], ref_t["max_drawdown"], fmt.points), delta_description="vs réf.",
       contexte=f"Achat-conservation : {pct(ref_t['max_drawdown'])}",
       aide="Pire baisse de la courbe de capital depuis un plus haut. Un écart positif = perte moins profonde.", synthese=True)
ui.kpi(k[2], "Sharpe", num(m_t["sharpe"]),
       delta=_ecart(m_t["sharpe"], ref_t["sharpe"], fmt.ecart), delta_description="vs réf.",
       contexte=f"Réglage : {num(m_r['sharpe'])}",
       aide="(rendement moyen − taux sans risque) / volatilité, annualisé.", synthese=True)
ui.kpi(k[3], "Transactions", fmt.entier(m_t["nb_transactions"]),
       contexte=(f"Trop peu pour conclure (< {lecture.SEUIL_TRANSACTIONS})" if m_t["nb_transactions"] < lecture.SEUIL_TRANSACTIONS
                 else f"Taux de gain {pct(m_t['taux_gain'], 0)} · exposé {pct(m_t['exposition_temps'], 0)} du temps"),
       aide="Nombre de transactions clôturées ou ouvertes sur le Test.", synthese=True)

# --------------------------------------------------------------------- navigation à deux niveaux
# Liens directs : ?nav_groupe=Analyse&nav_page=Régimes. Seule la page ouverte s'exécute (avec st.tabs, les 13 corps étaient
# calculés à chaque interaction). Une valeur d'URL inconnue retombe sur la première page du groupe (comportement de `bind`).
groupe = st.segmented_control("Section", navigation.noms_groupes(), key="nav_groupe", bind="query-params", required=True,
                              default=navigation.GROUPE_DEFAUT, on_change=changer_groupe, width="stretch",
                              label_visibility="collapsed")
pages_groupe = navigation.pages_du_groupe(groupe) or navigation.pages_du_groupe(navigation.GROUPE_DEFAUT)
page = st.segmented_control("Page", pages_groupe, key="nav_page", bind="query-params", required=True,
                            default=pages_groupe[0], width="stretch", label_visibility="collapsed")
page = page if page in pages_groupe else pages_groupe[0]
st.caption(f"**{navigation.fil_d_ariane(page)}** — {navigation.description(page)}")

if page == "Prix":
    ui.graphique(viz.fig_prix(bt_full.df, bt_full.trades, dts["debut_test"], params.seuil_entree, ticker),
                    alt=f"Prix ajusté de {ticker} avec moyenne mobile, bandes de Bollinger et points d'entrée/sortie")
    ui.lecture("**Lecture** — La moyenne mobile est la moyenne des prix des "
               f"{params.fenetre} dernières barres (jour inclus). Les bandes sont à ±{params.seuil_entree} écarts-types. "
               "Un prix sous la bande basse signale un écart « extrême » ; ce n'est une opportunité que si le prix "
               "revient effectivement vers la moyenne, ce qui n'est pas garanti (tendance, rupture de régime).")

if page == "Z-score":
    ui.graphique(viz.fig_z(bt_full.df, params.seuil_entree, params.seuil_sortie, params.stop_z, dts["debut_test"],
                              params.mode), alt="Z-score du prix avec seuils d'entrée, de sortie et de stop")
    ui.lecture("**Lecture** — z = (prix − moyenne mobile) / écart-type mobile, sans unité. Entrée quand z franchit "
               "le seuil vers l'extérieur, sortie quand |z| redevient ≤ seuil de sortie. z est vide pendant "
               "l'échauffement (fenêtre incomplète) et quand l'écart-type est nul.")

if page == "Positions":
    ui.graphique(viz.fig_positions(bt_full.df, dts["debut_test"]), alt="Exposition détenue au cours du temps")
    ui.lecture("**Lecture** — Exposition réellement tenue, décalée d'une barre par rapport au signal "
               f"({params.decalage} barre). 1 = 100 % du capital investi long ; 0 = hors marché.")

if page == "Capital":
    cap_r = ev["reglage"].df
    cap_t = ev["test"].df
    if cap_r.empty or cap_t.empty:
        st.warning("Capital indisponible : série trop courte.")
    else:
        ret_chaine = pd.concat([cap_r["ret_net"], cap_t["ret_net"]])   # Réglage puis Test, comme la courbe de capital raccordée
        t_cap, t_mois, t_sharpe = st.tabs(["Courbe", "Rendements mensuels", "Sharpe glissant"])
        with t_cap:
            ui.graphique(viz.fig_capital(cap_r, cap_t, ref_r.get("capital"), ref_t.get("capital"), params.capital,
                                            dts["debut_test"]), alt="Courbe de capital nette de la stratégie, Réglage puis Test")
            ui.lecture("**Lecture** — Valeur du portefeuille après frais et slippage, partant du capital initial. "
                       "La partie Test est un backtest distinct (position initiale nulle) raccordé à la fin du Réglage "
                       "pour la lisibilité. Pointillés : achat-conservation avec un seul coût d'entrée. "
                       "Seule la partie Test (hors échantillon) est une évaluation non biaisée par le choix des paramètres.")
        with t_mois:
            per_m = st.segmented_control("Période", ["Test", "Réglage", "Tout"], default="Test", key="mens_periode", required=True)
            ret_m = {"Test": cap_t["ret_net"], "Réglage": cap_r["ret_net"], "Tout": ret_chaine}[per_m]
            rend_m, jours_m = analyse.rendements_mensuels(ret_m)
            if rend_m.empty:
                st.info("Aucun rendement mensuel sur cette période.")
            else:
                ui.graphique(viz.fig_mensuel(rend_m, jours_m), alt="Carte de chaleur des rendements nets mensuels de la stratégie, une ligne par année")
                ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_mensuel(rend_m, jours_m, analyse.MOIS))
            ui.lecture("**Lecture** — Chaque case est le rendement net composé du mois civil. Vert clair : mois positif, rouge clair : mois négatif, "
                       "gris : rendement nul (la stratégie n'était pas en position). Le total de l'année est entre parenthèses, à gauche. "
                       "Le premier et le dernier mois de la période peuvent être incomplets (survolez une case pour voir le nombre de barres).")
        with t_sharpe:
            s_sh = analyse.sharpe_glissant(ret_chaine, params.taux_sans_risque)
            if s_sh.dropna().empty:
                st.info("Période trop courte : il faut au moins une année (252 barres) de rendements.")
            else:
                ui.graphique(viz.fig_sharpe_glissant(s_sh, dts["debut_test"], metriques_sharpe_total(ret_chaine, params)),
                             alt="Sharpe annualisé calculé sur une fenêtre glissante d'un an, Réglage puis Test")
                ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_sharpe_glissant(s_sh, metriques_sharpe_total(ret_chaine, params)))
            ui.lecture("**Lecture** — Le Sharpe est recalculé à chaque barre sur les 252 dernières barres : il montre si la performance ajustée du risque "
                       "est stable ou concentrée sur quelques périodes. Comme la stratégie est souvent hors marché, la fenêtre contient peu de transactions : "
                       "ces variations sont très bruitées.")

if page == "Drawdown":
    if not ev["reglage"].df.empty and not ev["test"].df.empty:
        ui.graphique(viz.fig_drawdown(ev["reglage"].df, ev["test"].df, dts["debut_test"]),
                        alt="Drawdown de la courbe de capital nette, Réglage et Test")
        per_dd = st.segmented_control("Période", ["Test", "Réglage"], default="Test", key="dd_periode", required=True)
        tab_dd = analyse.pires_drawdowns((ev["test"] if per_dd == "Test" else ev["reglage"]).df["capital"], 5)
        st.markdown(f"**Les cinq pires épisodes de perte ({per_dd})**")
        if tab_dd.empty:
            st.info("Aucune perte depuis un plus haut sur cette période.")
        else:
            aff_dd = tab_dd.copy()
            for c in ("Plus haut", "Creux"):
                aff_dd[c] = aff_dd[c].dt.strftime("%Y-%m-%d")
            aff_dd["Reprise"] = aff_dd["Reprise"].map(lambda d: "non regagné" if pd.isna(d) else d.strftime("%Y-%m-%d"))
            ui.tableau(aff_dd, alt=f"Cinq pires épisodes de perte de la courbe de capital, période {per_dd}",
                       formats={"Profondeur": pct, "Baisse (jours)": fmt.entier, "Reprise (jours)": fmt.entier, "Durée totale (jours)": fmt.entier},
                       signe=["Profondeur"], hauteur=min(36 * (len(aff_dd) + 1) + 3, 240))
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_drawdowns(tab_dd, per_dd))
    ui.lecture("**Lecture** — Baisse en % depuis le plus haut précédent de la courbe de capital NETTE. "
               "Le minimum de la courbe est la perte maximale cumulée (maximum drawdown). Chaque période repart de son propre plus haut. "
               "Un épisode va d'un plus haut jusqu'au retour à ce niveau ; durées en jours de bourse.")
    st.subheader("Les pires jours du marché")
    st.caption("Les 10 jours où l'actif a le plus baissé sur la période choisie ci-dessus, et l'exposition que la stratégie détenait ces jours-là (position effective, après décalage).")
    bt_dd = ev["test"] if per_dd == "Test" else ev["reglage"]
    tab_pj = stress.pires_jours(bt_dd)
    if tab_pj.empty:
        st.info("Période trop courte pour repérer les pires jours.")
    else:
        ui.graphique(viz.fig_pires_jours(tab_pj), alt=f"Dix pires jours de l'actif et rendement net de la stratégie, période {per_dd}")
        aff_pj = tab_pj.copy()
        aff_pj["Date"] = aff_pj["Date"].dt.strftime("%Y-%m-%d")
        ui.tableau(aff_pj, alt=f"Dix pires jours de l'actif, période {per_dd}", pastilles=[], hauteur=min(36 * (len(aff_pj) + 1) + 3, 400),
                   formats={"Rendement de l'actif": lambda x: pct(x, 2), "Exposition": lambda x: fmt.nombre(x, 2), "Rendement net de la stratégie": lambda x: pct(x, 2)},
                   signe=["Rendement de l'actif", "Rendement net de la stratégie"])
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_pires_jours(tab_pj, stress.synthese(tab_pj), per_dd))

if page == "Transactions":
    tr = bt_full.trades
    t_graph, t_distrib, t_tab = st.tabs(["Graphique", "Distribution", "Données détaillées et zoom"])
    with t_graph:
        ui.graphique(viz.fig_trades(tr), alt="Résultat net par transaction clôturée")
    with t_distrib:
        if (0 if tr.empty else int((tr["statut"] == "clôturée").sum())) < 5:
            st.info("Moins de 5 transactions clôturées : une répartition n'a pas de sens.")
        else:
            ui.graphique(viz.fig_histogramme_trades(tr), alt="Histogramme du rendement net des transactions clôturées")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_distribution(tr))
    with t_tab:
        if tr.empty:
            st.info("Aucune transaction sur la période avec ces hypothèses.")
        else:
            aff = tr.rename(columns={"sens": "Sens", "date_entree": "Entrée", "date_sortie": "Sortie",
                                     "prix_entree": "Prix réf. entrée", "prix_sortie": "Prix réf. sortie", "jours": "Jours",
                                     "rendement_brut": "Rendement brut", "rendement_net": "Rendement net",
                                     "resultat_net": "Résultat net (USD)", "raison_sortie": "Raison de sortie", "statut": "Statut"})
            jour = lambda d: d.strftime("%Y-%m-%d")  # noqa: E731
            st.caption("Cliquez une ligne pour zoomer sur cette transaction (prix, bandes, z-score, entrée et sortie).")
            evt = ui.tableau(aff, alt="Tableau des transactions : cliquer une ligne affiche le zoom correspondant",
                             formats={"Entrée": jour, "Sortie": jour, "Prix réf. entrée": num, "Prix réf. sortie": num,
                                      "Rendement brut": pct, "Rendement net": pct, "Résultat net (USD)": num},
                             signe=["Rendement brut", "Rendement net", "Résultat net (USD)"], pastilles=["Statut"],
                             colonnes={"Jours": st.column_config.ProgressColumn("Jours en position", format="%d",
                                                                                min_value=0, max_value=int(tr["jours"].max()))},
                             selection="tr_table")
            lignes_sel = evt.selection.rows if evt is not None else []
            i_sel = int(lignes_sel[0]) if lignes_sel else len(tr) - 1
            i_sel = min(max(i_sel, 0), len(tr) - 1)
            tr_sel = tr.iloc[i_sel]
            fen_tr = analyse.fenetre_transaction(bt_full.df, tr_sel)
            st.markdown(f"**Transaction {i_sel + 1} sur {len(tr)}**" + ("" if lignes_sel else " (la plus récente ; cliquez une ligne pour en choisir une autre)")
                        + f" · sortie : {tr_sel['raison_sortie']}")
            if fen_tr.empty:
                st.info("Cette transaction est hors de la période analysée.")
            else:
                ui.graphique(viz.fig_transaction(fen_tr, tr_sel, params), alt=f"Zoom sur la transaction {i_sel + 1} : prix, bandes de Bollinger, z-score, entrée et sortie")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_transactions(tr))
    ui.lecture("**Lecture** — Une transaction = suite de barres exposées dans le même sens. Le résultat inclut "
               "frais et slippage d'entrée et de sortie. Les prix sont des prix de référence d'exécution (clôture du "
               "signal), non des fills réels. Une transaction « ouverte » est valorisée au dernier prix.")

if page == "Réglage vs Test":
    MESURES = [("Jours", "jours", fmt.entier), ("Transactions", "nb_transactions", fmt.entier),
               ("Rendement net", "rendement_total", pct), ("Rendement brut", "rendement_brut_total", pct),
               ("Rendement annualisé", "rendement_annualise", pct), ("Volatilité annualisée", "volatilite_annualisee", pct),
               ("Sharpe", "sharpe", num), ("Perte maximale", "max_drawdown", pct), ("Taux de gain", "taux_gain", pct),
               ("Temps exposé", "exposition_temps", pct)]
    lignes = []
    for libelle, cle, f in MESURES:
        ligne = {"Mesure": libelle, "Réglage": f(m_r[cle]), "Test (hors échantillon)": f(m_t[cle])}
        for nom, rr in (("Réf. Réglage", ref_r), ("Réf. Test", ref_t)):   # achat-conservation : seulement 3 mesures définies
            ligne[nom] = f(rr[cle]) if cle in ("rendement_total", "sharpe", "max_drawdown") else "—"
        lignes.append(ligne)
    ui.tableau(pd.DataFrame(lignes), alt="Comparaison des métriques Réglage, Test et référence achat-conservation")
    ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_reglage_test(m_r, m_t, ref_r, ref_t))
    ui.lecture("**Lecture** — Le Test n'a servi ni à choisir ni à ajuster les paramètres. Un écart marqué entre Réglage "
               "et Test signale un risque de surajustement ou un changement de régime. Sharpe : (rendement moyen − "
               f"taux sans risque) / volatilité, annualisé sur {config.PERIODES_ANNEE} jours ; « n/d » = non calculable. "
               "« Réf. » = achat-conservation, avec un seul coût d'entrée.")
    with st.expander("Optimisation sur la période Réglage uniquement", icon=":material/tune:"):
        st.write("Critère fixé à l'avance : Sharpe net sur le Réglage (≥ 10 transactions). Le Test n'est jamais vu.")
        if st.button("Lancer la grille", key="opt"):
            res_opt = optimiser_sur_reglage(prix, params, GRILLE_DEFAUT)
            st.dataframe(res_opt, hide_index=True, width="stretch", alt="Résultats de la grille d'optimisation sur le Réglage")
            st.caption("Optimiser sur le Réglage puis regarder le Test une seule fois ; ré-optimiser après avoir vu "
                       "le Test le contaminerait.")

if page == "Scénarios":
    st.caption("Question posée : que change une hypothèse ? **A** est le jeu de la barre latérale ; **B** se règle ici. Même actif, même période, "
               "évaluation identique (Réglage puis Test). Les écarts sont **B − A**, en points de pourcentage pour les rendements et les pertes.")
    DB = {"scb_mode": DEFAUTS.mode, "scb_fenetre": DEFAUTS.fenetre, "scb_entree": DEFAUTS.seuil_entree, "scb_sortie": DEFAUTS.seuil_sortie,
          "scb_stop_z": DEFAUTS.stop_z, "scb_stop_perte": int(DEFAUTS.stop_perte_pct * 100), "scb_duree": DEFAUTS.duree_max,
          "scb_frais": DEFAUTS.frais_bps, "scb_slip": DEFAUTS.slippage_bps}

    def copier_a_dans_b():
        """Callback : B reprend les valeurs courantes de A (la barre latérale)."""
        for cle, val in zip(DB, (params.mode, params.fenetre, params.seuil_entree, params.seuil_sortie, params.stop_z,
                                 int(round(params.stop_perte_pct * 100)), params.duree_max, params.frais_bps, params.slippage_bps), strict=True):
            st.session_state[cle] = val

    st.button("Copier A dans B", icon=":material/content_copy:", on_click=copier_a_dans_b, key="btn_copie_ab",
              help="B reprend les 9 hypothèses de la barre latérale ; vous modifiez ensuite celles que vous voulez comparer.")
    cb = st.columns(3)
    b_mode = cb[0].segmented_control("Stratégie B", ["long_only", "long_short"], default=DB["scb_mode"], key="scb_mode",
                                     format_func=partage.libelle_mode, required=True)
    b_fen = cb[1].slider("Fenêtre B (jours)", 5, 120, DB["scb_fenetre"], key="scb_fenetre")
    b_ent = cb[2].slider("Seuil d'entrée B |z|", 0.5, 4.0, DB["scb_entree"], step=0.1, key="scb_entree")
    cb = st.columns(3)
    b_sor = cb[0].slider("Seuil de sortie B |z|", 0.0, 2.0, DB["scb_sortie"], step=0.1, key="scb_sortie")
    b_sz = cb[1].slider("Stop B sur |z| (0 = désactivé)", 0.0, 6.0, DB["scb_stop_z"], step=0.5, key="scb_stop_z")
    b_sp = cb[2].slider("Stop de perte B (%, 0 = désactivé)", 0, 30, DB["scb_stop_perte"], key="scb_stop_perte") / 100
    cb = st.columns(3)
    b_dur = cb[0].slider("Durée maximale B (jours)", 0, 120, DB["scb_duree"], key="scb_duree")
    b_fr = cb[1].number_input("Frais B (bps)", 0.0, 100.0, DB["scb_frais"], step=0.5, key="scb_frais")
    b_sl = cb[2].number_input("Slippage B (bps)", 0.0, 100.0, DB["scb_slip"], step=0.5, key="scb_slip")
    st.caption("Repris de A pour B : capital, levier, séparation Réglage / Test, décalage, exécution, taux sans risque et coût d'emprunt.")
    params_b = Params(**{**params.dict(), "mode": b_mode or DEFAUTS.mode, "fenetre": b_fen, "seuil_entree": b_ent, "seuil_sortie": b_sor,
                         "stop_z": b_sz, "stop_perte_pct": b_sp, "duree_max": b_dur, "frais_bps": b_fr, "slippage_bps": b_sl})
    try:
        params_b.valider()
    except AssertionError as e:
        st.error(f"Hypothèses de B incohérentes : {e}", icon=":material/error:")
    else:
        comp = _scenarios(prix, (cle_calc, tuple(sorted(params_b.dict().items()))), params_b)
        ecarts = analyse.ecarts_hypotheses(params, params_b)
        lg = {x["cle"]: x for x in comp["lignes"]}
        k = st.columns(4)
        def _delta(x, f):
            """Écart B − A pour une carte : rien quand il est nul (une flèche verte sur « +0,0 » serait trompeuse)."""
            return None if x != x or abs(x) < 1e-12 else f(x)

        ui.kpi(k[0], "Rendement net (Test)", pct(lg["rendement_total"]["b_test"]), delta=_delta(lg["rendement_total"]["ecart_test"], fmt.points), delta_description="B − A",
               contexte=f"A : {pct(lg['rendement_total']['a_test'])}", synthese=True)
        ui.kpi(k[1], "Sharpe (Test)", num(lg["sharpe"]["b_test"]), delta=_delta(lg["sharpe"]["ecart_test"], fmt.ecart), delta_description="B − A",
               contexte=f"A : {num(lg['sharpe']['a_test'])}", synthese=True)
        ui.kpi(k[2], "Perte maximale (Test)", pct(lg["max_drawdown"]["b_test"]), delta=_delta(lg["max_drawdown"]["ecart_test"], fmt.points), delta_description="B − A",
               contexte=f"A : {pct(lg['max_drawdown']['a_test'])}", synthese=True,
               aide="Un écart positif = perte moins profonde pour B.")
        ui.kpi(k[3], "Transactions (Test)", fmt.entier(lg["nb_transactions"]["b_test"]), contexte=f"A : {fmt.entier(lg['nb_transactions']['a_test'])}", synthese=True)

        def _f(nature, v):
            return {"pct": pct, "nombre": num, "entier": fmt.entier}[nature](v)

        def _e(nature, v):
            if v != v:
                return "n/d"
            if abs(v) < 1e-12:                      # écart nul : pas de signe « + » trompeur
                return {"pct": "0,0 pts", "nombre": "0,00", "entier": "0"}[nature]
            return {"pct": fmt.points, "nombre": fmt.ecart, "entier": lambda x: ("+" if x >= 0 else "−") + fmt.entier(abs(x))}[nature](v)

        lignes_sc = [{"Mesure": x["libelle"], "A (Réglage)": _f(x["nature"], x["a_reglage"]), "B (Réglage)": _f(x["nature"], x["b_reglage"]),
                      "Écart (Réglage)": _e(x["nature"], x["ecart_reglage"]), "A (Test)": _f(x["nature"], x["a_test"]),
                      "B (Test)": _f(x["nature"], x["b_test"]), "Écart (Test)": _e(x["nature"], x["ecart_test"])} for x in comp["lignes"]]
        ui.tableau(pd.DataFrame(lignes_sc), alt="Comparaison des scénarios A et B sur le Réglage et sur le Test, avec les écarts B moins A")
        courbes_ab = {"A": comp["ev_a"]["test"].df["capital"], "B": comp["ev_b"]["test"].df["capital"], "Achat-conservation": comp["ref_test"].get("capital")}
        ui.graphique(viz.fig_scenarios(courbes_ab, params.capital), alt="Capital net sur le Test pour le scénario A, le scénario B et l'achat-conservation")
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_scenarios(comp, ecarts))
    ui.lecture("**Lecture** — A et B passent par le même moteur, avec les mêmes dates de séparation : seuls les paramètres listés changent. "
               "Les écarts du Réglage et du Test sont donnés côte à côte pour que le Test ne serve pas seul à choisir. "
               "Chaque essai de B augmente la chance de trouver, par hasard, un réglage meilleur sur le Test.")

if page == "Significativité":
    st.caption("Question posée : le résultat du **Test** est-il distinguable de ce que donnerait du hasard ? Quatre outils, tous "
               "reproductibles (graine fixe) et calculés **sur le Test seulement**. Aucun ne prouve qu'une stratégie « marche ».")
    bt_test = ev["test"]
    cle_sig = (ticker, str(periode), tuple(sorted(params.dict().items())), str(prix.index[-1].date()), len(prix))
    t_hasard, t_incert, t_expo, t_wf, t_ordre = st.tabs(["Face au hasard", "Incertitude", "Exposition égale", "Walk-forward", "Ordre des transactions"])

    with t_hasard:
        n_tir = st.select_slider("Nombre de tirages", [500, 1000, 2000, 5000], value=1000, key="sig_tirages",
                                 help="Plus il y a de tirages, plus la distribution est précise ; la graine est fixe (0).")
        res_h = _hasard(bt_test, cle_sig, n_tir)
        if res_h is None:
            st.info("Aucune transaction sur le Test avec ces hypothèses : rien à comparer au hasard.")
        else:
            k = st.columns(4)
            ui.kpi(k[0], "Rendement net réel", pct(res_h.reel_rendement), contexte="Stratégie, Test", synthese=True)
            ui.kpi(k[1], "Médiane au hasard", pct(float(pd.Series(res_h.rendements).median())),
                   contexte=f"{fmt.entier(res_h.n_tirages)} tirages", synthese=True)
            ui.kpi(k[2], "Rang du réel", f"{fmt.nombre(res_h.percentile_rendement, 1)} %", contexte="Part des tirages battus",
                   aide="Pourcentage de tirages aléatoires dont le rendement net est strictement inférieur à celui de la stratégie.",
                   synthese=True)
            ui.kpi(k[3], "Valeur p", fmt.nombre(res_h.p_rendement, 3), contexte="Part des tirages au moins aussi bons",
                   aide="Probabilité, sous l'hypothèse « dates au hasard », d'obtenir un rendement au moins aussi bon. "
                        "Plancher : 1/(tirages + 1).", synthese=True)
            ui.graphique(viz.fig_hasard(res_h), alt="Distribution du rendement net de stratégies aux entrées aléatoires, "
                                                   "avec la stratégie réelle et la médiane")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_hasard(res_h))
        ui.lecture("**Lecture** — Les tirages reprennent le même nombre de transactions, les mêmes durées d'exposition, le même sens et "
                   "les mêmes coûts que la stratégie, mais à des dates choisies au hasard (sans chevauchement). La tendance de l'actif "
                   "profite donc autant aux tirages qu'au réel : seule la **date** d'entrée change.")

    with t_incert:
        bloc = st.slider("Longueur des blocs (jours)", 5, 60, 20, key="sig_bloc",
                         help="Hypothèse saisie. Les blocs gardent l'autocorrélation locale des rendements ; 20 jours ≈ un mois de bourse.")
        res_b = _bootstrap(bt_test, cle_sig, bloc)
        if res_b is None:
            st.info("Période de Test trop courte pour un bootstrap par blocs.")
        else:
            k = st.columns(2)
            ui.kpi(k[0], "Rendement net (90 %)", pct(res_b.rendement[1]),
                   contexte=f"De {pct(res_b.rendement[0])} à {pct(res_b.rendement[2])}", synthese=True)
            ui.kpi(k[1], "Sharpe (90 %)", num(res_b.sharpe[1]),
                   contexte=f"De {num(res_b.sharpe[0])} à {num(res_b.sharpe[2])}", synthese=True)
            ui.graphique(viz.fig_bootstrap(res_b), alt="Distribution du Sharpe rééchantillonné par blocs avec intervalle à 90 pour cent")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_bootstrap(res_b))
        ui.lecture("**Lecture** — On retire au hasard des blocs de jours du Test pour reconstituer d'autres historiques plausibles, puis on "
                   "recalcule rendement et Sharpe : la largeur de l'intervalle dit à quel point le chiffre observé dépend de la chance de "
                   "l'échantillon.")

    with t_expo:
        ref_exp = statistiques.reference_exposition_egale(bt_test)
        if not ref_exp:
            st.info("Période de Test trop courte.")
        else:
            tab_exp = pd.DataFrame([
                {"Stratégie": "Stratégie (réelle)", "Temps exposé (%)": m_t["exposition_temps"] * 100, "Rendement net": m_t["rendement_total"],
                 "Sharpe": m_t["sharpe"], "Perte maximale": m_t["max_drawdown"]},
                {"Stratégie": "Achat-conservation à exposition égale", "Temps exposé (%)": ref_exp["fraction"] * 100,
                 "Rendement net": ref_exp["rendement"], "Sharpe": ref_exp["sharpe"], "Perte maximale": ref_exp["max_drawdown"]},
                {"Stratégie": "Achat-conservation intégral", "Temps exposé (%)": 100.0, "Rendement net": ref_t["rendement_total"],
                 "Sharpe": ref_t["sharpe"], "Perte maximale": ref_t["max_drawdown"]}])
            ui.tableau(tab_exp, alt="Comparaison de la stratégie, de l'achat-conservation à exposition égale et de l'achat-conservation intégral",
                       formats={"Rendement net": pct, "Sharpe": num, "Perte maximale": pct},
                       signe=["Rendement net"],
                       colonnes={"Temps exposé (%)": st.column_config.ProgressColumn("Temps exposé", format="%.0f %%", min_value=0, max_value=100)})
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_exposition(m_t, ref_t, ref_exp))
        ui.lecture("**Lecture** — Comparer une stratégie exposée 12 % du temps à un achat-conservation exposé 100 % du temps mélange deux "
                   "effets : le choix des dates et la quantité de marché détenue. La ligne « exposition égale » isole le premier.")

    with t_wf:
        st.write("Réglage sur 5 ans (grille de 18 combinaisons, critère Sharpe net, ≥ 10 transactions), évaluation sur l'année suivante, "
                 "puis on avance d'un an. Calcul sur **toute la période analysée** (quelques secondes).")
        if st.button("Lancer le walk-forward", icon=":material/play_arrow:", key="btn_wf"):
            with st.spinner("Walk-forward en cours…"):
                tab_wf, synth_wf = statistiques.walk_forward(prix, params)
            st.session_state["wf"] = {"signature": cle_sig, "tab": tab_wf, "synth": synth_wf}
        wf = st.session_state.get("wf")
        if wf is None:
            st.info("Non exécuté dans cette session.", icon=":material/info:")
        elif not wf["synth"]:
            st.warning("Période trop courte : il faut au moins 6 ans de données (5 ans de réglage et 1 an de test).")
        else:
            if wf["signature"] != cle_sig:
                st.warning("Résultats **obsolètes** : l'actif, la période ou les hypothèses ont changé. Relancez le walk-forward.",
                           icon=":material/warning:")
            tw, sw = wf["tab"], wf["synth"]
            ui.graphique(viz.fig_wf_barres(tw), alt="Rendement net par fenêtre de test, réglage réoptimisé, fixe et achat-conservation")
            ui.graphique(viz.fig_wf_capital(sw, params.capital), alt="Capital chaîné hors échantillon, trois approches")
            aff = tw.rename(columns={"fenetre": "Fenêtre (jours)", "seuil_entree": "Seuil d'entrée", "seuil_sortie": "Seuil de sortie",
                                     "sharpe_train": "Sharpe (entraînement)", "transactions": "Transactions",
                                     "rendement_opt": "Rendement réoptimisé", "rendement_fixe": "Rendement fixe",
                                     "rendement_bh": "Achat-conservation", "drawdown_opt": "Perte maximale"}).drop(columns="repli")
            ui.tableau(aff, alt="Résultats du walk-forward par fenêtre",
                       formats={"Rendement réoptimisé": pct, "Rendement fixe": pct, "Achat-conservation": pct, "Perte maximale": pct,
                                "Sharpe (entraînement)": num,
                                "Seuil d'entrée": lambda x: num(x, 1), "Seuil de sortie": lambda x: num(x, 1)},
                       signe=["Rendement réoptimisé", "Rendement fixe", "Achat-conservation"])
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_walk_forward(sw, tw))
        ui.lecture("**Lecture** — Contrairement à la coupure unique 70/30, le walk-forward répète l'exercice « choisir sur le passé, "
                   "évaluer sur la suite » sur plusieurs périodes : il montre si un résultat hors échantillon est stable ou dû à une seule période.")

    with t_ordre:
        st.caption("Le rendement total ne dépend pas de l'ordre des transactions ; la **perte maximale** et la **série de pertes** en dépendent. "
                   f"On permute au hasard l'ordre des transactions clôturées du Test (graine fixe) ; il en faut au moins {sequences.MIN_TRANSACTIONS}.")
        n_ord = st.select_slider("Nombre de tirages", [500, 1000, 2000, 5000], value=2000, key="ord_tirages",
                                 help="Plus il y a de tirages, plus la distribution est précise ; la graine est fixe (0).")
        res_o = _ordre(bt_test, cle_sig, n_ord)
        if res_o is None:
            st.info(f"Moins de {sequences.MIN_TRANSACTIONS} transactions clôturées sur le Test : un réarrangement d'ordre n'aurait pas de sens.")
        else:
            k = st.columns(3)
            ui.kpi(k[0], "Perte maximale (ordre réel)", pct(res_o.perte_observee), contexte="À la clôture des transactions", synthese=True)
            ui.kpi(k[1], "Cas défavorable (5 %)", pct(res_o.perte_quantiles[0]), contexte="Ordre aléatoire", synthese=True)
            ui.kpi(k[2], "Pire série perdante", f"{res_o.serie_observee}", contexte=f"95 % des tirages : jusqu'à {res_o.serie_quantiles[1]:.0f}", synthese=True)
            ui.graphique(viz.fig_ordre(res_o), alt="Distribution de la perte maximale pour des ordres aléatoires des mêmes transactions")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_ordre(res_o))
        ui.lecture("**Lecture** — Le même historique de transactions aurait pu se dérouler dans un autre ordre, avec des pertes groupées. La distribution dit si la perte "
                   "maximale observée est typique ou favorable. Ce n'est pas une prévision : elle ne dit rien de transactions futures.")

if page == "Robustesse":
    st.caption("Question posée : le résultat tient-il quand on change un peu les réglages, les coûts, le moment d'exécution, la période ou l'actif ? "
               "Aucun outil ne choisit un paramètre : ils mesurent la **fragilité** du résultat.")
    cle_rob = (ticker, str(periode), tuple(sorted(params.dict().items())), str(prix.index[-1].date()), len(prix))
    t_sens, t_cout, t_exec, t_ann, t_univ, t_regle, t_filtre, t_sortie, t_coupure = st.tabs(["Sensibilité", "Coûts", "Exécution", "Sous-périodes", "Univers élargi", "Règles de signal", "Filtre de tendance", "Règles de sortie", "Coupure Réglage / Test"])

    with t_sens:
        carte = _carte(prix, cle_rob)
        stab = robustesse.stabilite_carte(carte, params)
        if carte.empty or not stab.get("n_fiables"):
            st.info("Aucune cellule de la grille n'a assez de transactions sur le Réglage.")
        else:
            k = st.columns(4)
            ui.kpi(k[0], "Cellules fiables", f"{stab['n_fiables']} / {stab['n_cellules']}", contexte="Au moins 10 transactions", synthese=True)
            ui.kpi(k[1], "Sharpe positif", pct(stab["part_positive"], 0), contexte=f"Médiane {num(stab['mediane'])}", synthese=True,
                   aide="Part des cellules fiables dont le Sharpe net sur le Réglage est strictement positif.")
            ui.kpi(k[2], "Meilleur Sharpe", num(stab["maximum"]), contexte=f"Pire : {num(stab['minimum'])}", synthese=True)
            b = stab.get("base")
            ui.kpi(k[3], "Réglage courant", (f"{b['rang']}ᵉ / {stab['n_fiables']}" if b and b["fiable"] else "non classé"),
                   contexte=f"Fenêtre {params.fenetre}, seuil {num(params.seuil_entree, 1)}", synthese=True,
                   aide="Rang du réglage courant parmi les cellules fiables, selon le Sharpe sur le Réglage.")
            ui.graphique(viz.fig_sensibilite(carte, params.fenetre, params.seuil_entree),
                         alt="Carte de chaleur du Sharpe sur le Réglage selon la fenêtre glissante et le seuil d'entrée")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_sensibilite(stab, params))
        ui.lecture("**Lecture** — Chaque case est un backtest complet sur le **Réglage** avec une fenêtre et un seuil d'entrée différents, les autres "
                   "hypothèses restant celles de la barre latérale. Dans chaque case : le Sharpe, puis le nombre de transactions entre parenthèses. Cadre noir : réglage courant. Case vide : moins de 10 transactions. "
                   "Une zone de cases voisines de même couleur est un plateau ; une case isolée est suspecte.")

    with t_cout:
        bt_test = ev["test"]
        courbe = robustesse.courbe_cout(bt_test)
        cout_courant = params.frais_bps + params.slippage_bps
        eq0 = robustesse.cout_equilibre(bt_test, 0.0)
        eqbh = robustesse.cout_equilibre(bt_test, ref_t["rendement_total"])
        tour = robustesse.turnover_annuel(bt_test)
        if courbe.empty:
            st.info("Période de Test trop courte.")
        else:
            def _bps(eq):
                return {"ok": f"{fmt.nombre(eq.get('bps', 0), 0)} bps", "jamais": "jamais", "au_dela": f"> {fmt.nombre(eq.get('bps', 0), 0)} bps"}.get(eq.get("etat"), "n/d")
            k = st.columns(4)
            ui.kpi(k[0], "Coût courant", f"{num(cout_courant, 1)} bps", contexte="Frais + slippage par unité échangée", synthese=True)
            ui.kpi(k[1], "Rendement nul à", _bps(eq0), contexte="Coût d'équilibre", synthese=True,
                   aide="Coût total par unité échangée qui annule le rendement net sur le Test. « jamais » = même à coût nul le rendement n'est pas positif.")
            ui.kpi(k[2], "Équilibre vs réf.", _bps(eqbh), contexte="Coût égalant l'achat-conservation", synthese=True,
                   aide="Coût qui ramène le rendement net au niveau de l'achat-conservation. « jamais » = inférieur même à coût nul.")
            ui.kpi(k[3], "Rotation annuelle", f"{num(tour, 1)} unités", contexte="Exposition échangée par an", synthese=True)
            ui.graphique(viz.fig_cout(courbe, cout_courant, eq0.get("bps") if eq0.get("etat") == "ok" else None, ref_t["rendement_total"]),
                         alt="Rendement net de la stratégie sur le Test selon le coût de transaction")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_cout(eq0, eqbh, cout_courant, tour, m_t["rendement_total"]))
        ui.lecture("**Lecture** — La courbe recalcule le rendement net du Test pour d'autres coûts, avec exactement les mêmes positions : seul le prix "
                   "payé à chaque échange change. Plus le coût d'équilibre est loin du coût courant, plus le résultat est robuste aux frais.")
        st.subheader("Un coût qui monte avec la volatilité")
        st.caption("Le coût réel d'un ordre monte quand le marché s'agite. Scénarios : coût = frais + slippage de base + **facteur × volatilité quotidienne** connue la veille. "
                   "Les positions sont inchangées ; le facteur est une **valeur de scénario**, jamais mesurée.")
        tab_cv = couts.comparer_facteurs(bt_test, prix)
        if tab_cv.empty:
            st.info("Période de Test trop courte.")
        else:
            ui.graphique(viz.fig_cout_variable(tab_cv), alt="Rendement net du Test selon le facteur de volatilité du coût d'exécution")
            ui.tableau(tab_cv, alt="Réglage du coût variable : coût moyen, rendement net, Sharpe et perte maximale", pastilles=[],
                       formats={"Facteur de volatilité": lambda x: fmt.nombre(x, 2), "Coût moyen (bps)": lambda x: fmt.nombre(x, 1),
                                "Rendement net": pct, "Sharpe": num, "Perte maximale": pct}, signe=["Rendement net"])
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_cout_variable(tab_cv, couts.volatilite_aux_echanges(bt_test, prix)))
        st.subheader("Long/short : et le coût d'emprunt du short ?")
        st.caption("Scénarios : la stratégie long/short sur le Test, pour plusieurs taux d'emprunt annuels. Ces taux sont des **valeurs de scénario**, "
                   "jamais mesurées. Indépendant du mode choisi dans la barre latérale.")
        emp = _emprunt(prix, cle_rob)
        if emp.empty:
            st.info("Période trop courte.")
        else:
            ui.tableau(emp, alt="Effet du coût d'emprunt du short sur la stratégie long/short, période Test",
                       formats={"Rendement net": pct, "Sharpe": num, "Perte maximale": pct, "Transactions": fmt.entier, "dont short": fmt.entier,
                                "Coût d'emprunt payé (USD)": num, "Coût d'emprunt (% par an)": lambda x: num(x, 1)},
                       signe=["Rendement net"])
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_emprunt(emp))

    with t_exec:
        ouv, meta_ouv = data.lire_ouvertures(ticker)
        if ouv is None:
            st.info("Les prix d'ouverture de cet actif ne sont pas encore en cache. Ils s'ajoutent au cache des prix sans le modifier "
                    "(un téléchargement public sur Yahoo Finance).", icon=":material/info:")
            if st.button("Collecter les prix d'ouverture", icon=":material/download:", key="btn_ouv"):
                with st.spinner(f"Téléchargement des ouvertures de {ticker}…"):
                    r_ouv = data.collecter_ouvertures(ticker, str(debut_tel))
                if r_ouv["statut"] == data.A_JOUR:
                    st.rerun()
                st.error(f"Échec : {r_ouv['erreur']}", icon=":material/error:")
        exec_tab = robustesse.comparer_executions(prix, ouv, params)
        ui.tableau(exec_tab, alt="Résultats selon le moment d'exécution, Réglage et Test",
                   formats={"Rendement net": pct, "Sharpe": num, "Perte maximale": pct, "Transactions": fmt.entier,
                            "Résultat moyen par transaction (USD)": num},
                   signe=["Rendement net"])
        if ouv is not None:
            ui.graphique(viz.fig_executions(exec_tab), alt="Rendement net du Réglage et du Test selon le moment d'exécution")
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_executions(exec_tab))
        if ouv is not None:
            nj = robustesse.ecart_nuit_jour(prix, ouv, bt_full)
            st.caption(f"Repère : l'actif gagne en moyenne {pct(nj['nuit_moyenne'], 3)} la nuit (clôture → ouverture) et {pct(nj['jour_moyen'], 3)} le jour "
                       f"(ouverture → clôture) ; la nuit précédant les {fmt.entier(nj['n_entrees'])} entrées : {pct(nj['nuit_entrees'], 3)}. "
                       f"Ouvertures ajustées = Adj Close × (Open / Close du jour), récupérées le {(meta_ouv.get('recuperation_utc') or 'inconnu')[:10]}.")
        ui.lecture("**Lecture** — Base : le signal calculé à la clôture est exécuté à cette même clôture (optimiste, car on ne peut pas toujours agir au prix qui "
                   "a produit le signal). Ouverture : exécuté à l'ouverture suivante ; la nuit entre les deux est subie par la position tenue. "
                   "2 barres : exécuté à la clôture suivante. Mêmes hypothèses et mêmes dates de séparation dans les trois cas.")

    with t_ann:
        ann = robustesse.par_annee(bt_full, dts["debut_test"])
        if ann.empty:
            st.info("Aucune année exploitable.")
        else:
            ui.graphique(viz.fig_annees(ann), alt="Rendement net par année civile de la stratégie et de l'achat-conservation")
            aff = ann.assign(**{"Temps exposé (%)": ann["Temps exposé"] * 100}).drop(columns="Temps exposé")
            ui.tableau(aff, alt="Performance année par année", pastilles=[], hauteur=min(36 * (len(aff) + 1) + 3, 840),
                       formats={"Stratégie": pct, "Achat-conservation": pct, "Écart": fmt.points, "Taux de gain": lambda x: pct(x, 0)},
                       signe=["Stratégie", "Achat-conservation", "Écart"],
                       colonnes={"Temps exposé (%)": st.column_config.ProgressColumn("Temps exposé", format="%.0f %%", min_value=0, max_value=100)})
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_annees(ann))
        ui.lecture("**Lecture** — Rendement net de la stratégie sur chaque année civile, avec les réglages de la barre latérale (non réoptimisés). "
                   "Colonnes ombrées du graphique : 2008, 2020 et 2022. « Période » indique si l'année appartient au Réglage, au Test ou aux deux. "
                   "Années partielles aux extrémités de la série : voir la colonne Jours.")

    with t_univ:
        libelles = {**config.UNIVERS, **config.UNIVERS_ETENDU}
        series = {t: s_t for t in libelles for s_t, _ in [data.lire_cache(t)] if s_t is not None}
        manquants = [t for t in libelles if t not in series]
        st.caption(f"{len(series)} actifs sur {len(libelles)} sont en cache. Mêmes hypothèses que la barre latérale, Test propre à chaque actif "
                   "(70 % / 30 % de son historique), toutes les séries coupées à la dernière date commune.")
        if manquants:
            st.info(f"Actifs absents du cache : {', '.join(manquants)}. Le téléchargement d'un actif prend quelques secondes.", icon=":material/info:")
            if st.button(f"Télécharger les {len(manquants)} actifs manquants", icon=":material/download:", key="btn_univ"):
                with st.spinner("Téléchargement en cours…"):
                    for t in manquants:
                        data.mettre_a_jour(t, str(debut_tel))
                st.rerun()
        if len(series) >= 2:
            fin_commune = min(s_t.index[-1] for s_t in series.values())
            series = {t: s_t[s_t.index <= fin_commune] for t, s_t in series.items()}
            n_tir = st.select_slider("Nombre de tirages (valeurs p)", [500, 1000, 2000], value=1000, key="rob_tirages",
                                     help="Plus il y a de tirages, plus la valeur p est précise ; la graine est fixe (0).")
            tab_u, syn_u = _panorama(series, libelles, (tuple((t, str(s_t.index[-1].date()), len(s_t)) for t, s_t in series.items()),
                                                         tuple(sorted(params.dict().items()))), n_tir)
            if tab_u.empty:
                st.info("Historique trop court pour séparer Réglage et Test.")
            else:
                k = st.columns(4)
                ui.kpi(k[0], "Actifs testés", fmt.entier(syn_u["n_testes"]), contexte=f"Série coupée au {fin_commune.date()}", synthese=True)
                ui.kpi(k[1], "Valeur p < 5 %", fmt.entier(syn_u["n_p_05"]), contexte=f"Attendu au hasard : {num(syn_u['attendu_hasard'], 1)}", synthese=True,
                       aide="Nombre d'actifs dont la valeur p est sous 5 %. Si la stratégie n'apportait rien, environ 5 % des actifs franchiraient ce seuil.")
                ui.kpi(k[2], "Après Bonferroni", fmt.entier(syn_u["n_bonferroni"]), contexte=f"Seuil {num(syn_u['seuil_bonferroni'], 4)}", synthese=True,
                       aide="Actifs dont la valeur p est sous 5 % divisé par le nombre d'actifs testés.")
                ui.kpi(k[3], "Bat l'achat-conservation", fmt.entier(syn_u["n_gagne_bh"]), contexte=f"Sur {fmt.entier(syn_u['n_actifs'])} actifs", synthese=True)
                ui.graphique(viz.fig_panorama(tab_u, syn_u["seuil_bonferroni"]), alt="Valeur p face au hasard de chaque actif, avec seuils de 5 pour cent et de Bonferroni")
                verdict = lambda p_: ("n/d" if p_ != p_ else "distinguable (corrigé)" if p_ < syn_u["seuil_bonferroni"]  # noqa: E731
                                      else "distinguable (non corrigé)" if p_ < 0.05 else "non distinguable")
                aff = tab_u.assign(**{"Lecture": tab_u["Valeur p"].map(verdict)}).drop(columns=["Perte maximale", "Début du Test"])
                autres = tab_u[tab_u["Début du Test"] != tab_u["Début du Test"].mode().iloc[0]]
                if len(autres):
                    st.caption("Historique plus court, donc Test plus tardif : " + ", ".join(f"{r['Actif']} (Test dès le {r['Début du Test']})" for _, r in autres.iterrows()) + ".")
                ui.tableau(aff, alt="Résultats de la stratégie sur l'univers élargi, période Test",
                           formats={"Rendement net": pct, "Achat-conservation": pct, "Sharpe": num, "Perte maximale": pct,
                                    "Transactions": fmt.entier, "Valeur p": lambda x: num(x, 4)},
                           signe=["Rendement net"],
                           colonnes={"Temps exposé (%)": st.column_config.ProgressColumn("Temps exposé", format="%.0f %%", min_value=0, max_value=100)})
                ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_panorama(syn_u))
        ui.lecture("**Lecture** — Quand on teste beaucoup d'actifs, certains franchissent le seuil de 5 % par simple chance. La correction de Bonferroni "
                   "relève l'exigence en proportion du nombre d'actifs. Les secteurs d'un même marché sont corrélés : les résultats ne sont pas indépendants.")

    with t_regle:
        st.caption("Même stratégie, mêmes seuils, mêmes stops, mêmes coûts : seule la **mesure de l'écart** change. Le z-score est comparé à « acheter la baisse » "
                   f"(rendement sur {regles.BAISSE_JOURS} jours) et à un z robuste fondé sur la médiane.")
        for libelle, description in regles.REGLES.values():
            st.markdown(f"- **{libelle}** : {description}")
        tab_r = _regles(prix, cle_rob)
        ui.graphique(viz.fig_regles(tab_r), alt="Rendement net du Réglage et du Test pour trois règles de signal")
        ui.tableau(tab_r, alt="Réglage et Test pour trois règles de signal", pastilles=[], hauteur=min(36 * (len(tab_r) + 1) + 3, 400),
                   formats={"Rendement net": pct, "Sharpe": lambda x: fmt.nombre(x, 2), "Perte maximale": pct, "Taux de gain": lambda x: pct(x, 0),
                            "Temps exposé": lambda x: pct(x, 0), "Valeur p (hasard)": lambda x: fmt.nombre(x, 3)},
                   signe=["Rendement net"])
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_regles(tab_r))
        ui.lecture("**Lecture** — Si une règle plus simple fait presque aussi bien, la complexité du z-score n'apporte pas grand-chose ; si elle fait nettement moins bien, "
                   "l'écart à la moyenne porte une information que le simple recul récent n'a pas. Avec 500 tirages, la plus petite valeur p possible est environ 0,002 ; "
                   "une valeur p ne prouve pas qu'une règle « marche ».")

    with t_filtre:
        st.caption("Même stratégie, mêmes seuils, mêmes stops, mêmes coûts : seules les **entrées autorisées** changent. Un long n'est ouvert que si le prix de clôture "
                   "est au-dessus de sa moyenne mobile (un short, en mode long/short, que s'il est en dessous). Les positions déjà ouvertes suivent leurs règles de sortie habituelles.")
        tab_f = _filtres(prix, cle_rob)
        ui.graphique(viz.fig_filtres(tab_f), alt="Rendement net du Réglage et du Test sans filtre et avec trois filtres de tendance")
        ui.tableau(tab_f, alt="Réglage et Test sans filtre et avec trois filtres de tendance", pastilles=[], hauteur=min(36 * (len(tab_f) + 1) + 3, 400),
                   formats={"Rendement net": pct, "Sharpe": lambda x: fmt.nombre(x, 2), "Perte maximale": pct, "Taux de gain": lambda x: pct(x, 0),
                            "Temps exposé": lambda x: pct(x, 0), "Valeur p (hasard)": lambda x: fmt.nombre(x, 3)},
                   signe=["Rendement net"])
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_filtres(tab_f))
        ui.lecture("**Lecture** — Le filtre cherche à éviter d'acheter une baisse qui s'installe. Mais en retirant des entrées, il réduit aussi le nombre de transactions, "
                   "donc la fiabilité de la comparaison. Les trois fenêtres sont fixées d'avance : le Test n'a servi à en choisir aucune.")

    with t_sortie:
        st.caption("Mêmes entrées, mêmes coûts : chaque variante ne modifie **qu'un réglage de sortie** (durée maximale, stop de perte, stop sur z) par rapport à la barre latérale. "
                   "Les valeurs testées sont fixées d'avance.")
        tab_s = _sorties(prix, cle_rob)
        ui.graphique(viz.fig_sorties(tab_s), alt="Rendement net du Réglage et du Test pour sept variantes de règles de sortie")
        ui.tableau(tab_s, alt="Réglage et Test pour sept variantes de règles de sortie", pastilles=[], hauteur=min(36 * (len(tab_s) + 1) + 3, 400),
                   formats={"Rendement net": pct, "Sharpe": lambda x: fmt.nombre(x, 2), "Perte maximale": pct, "Taux de gain": lambda x: pct(x, 0),
                            "Sorties par retour à la moyenne": lambda x: pct(x, 0), "Valeur p (hasard)": lambda x: fmt.nombre(x, 3)},
                   signe=["Rendement net"])
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_sorties(tab_s))
        ui.lecture("**Lecture** — Un garde-fou qui ne se déclenche jamais ne change aucun chiffre : l'échantillon n'en dit alors rien. Les stops servent surtout les cas rares "
                   "(krach, tendance qui s'installe) ; l'absence d'effet sur le Test ne prouve pas qu'on peut s'en passer.")

    with t_coupure:
        st.caption("Mêmes réglages partout : seule la **date de coupure** change, donc la période appelée « Test ». Les parts de Réglage (50, 60, 70 et 80 %) sont fixées d'avance. "
                   "Les Tests se chevauchent : ce n'est pas de la confirmation indépendante.")
        tab_c = _coupures(prix, cle_rob)
        ui.graphique(viz.fig_coupures(tab_c), alt="Rendement net du Test et achat-conservation pour quatre dates de coupure")
        ui.tableau(tab_c, alt="Test pour quatre dates de coupure", pastilles=[], hauteur=min(36 * (len(tab_c) + 1) + 3, 300),
                   formats={"Part Réglage": lambda x: pct(x, 0), "Début du Test": lambda d: d.strftime("%d/%m/%Y"), "Rendement net": pct, "Achat-conservation": pct,
                            "Sharpe": lambda x: fmt.nombre(x, 2), "Perte maximale": pct, "Valeur p (hasard)": lambda x: fmt.nombre(x, 3)},
                   signe=["Rendement net"])
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_coupures(tab_c))
        ui.lecture("**Lecture** — Si le résultat ne se maintient que pour une coupure, c'est la date choisie qui parle plus que la stratégie. Un résultat qui garde le même signe "
                   "quelle que soit la coupure est plus rassurant, sans être une preuve : toutes les coupures utilisent les mêmes données.")

if page == "Diagnostic":
    st.caption("Question posée : la série de prix revient-elle vraiment vers sa moyenne, et la stratégie en tire-t-elle parti ? "
               "Les mesures ci-dessous **décrivent** le passé ; elles ne choisissent aucun paramètre.")
    series_u = {t: s for t in config.UNIVERS if (s := data.lire_cache(t)[0]) is not None}
    cle_diag = (tuple(sorted(params.dict().items())), tuple((t, str(s.index[-1].date()), len(s)) for t, s in series_u.items()))
    t_ret, t_taille, t_paire = st.tabs(["Retour à la moyenne", "Taille de position", "Paires"])

    with t_ret:
        if not series_u:
            st.info("Aucun actif en cache : cliquez sur « Mettre à jour les données ».")
        else:
            with st.spinner("Calcul des diagnostics (200 mélanges de rendements par série)…"):
                diag = _diag(series_u, cle_diag, 200)
            if diag.empty:
                st.info("Historique trop court pour les diagnostics.")
            else:
                hors = diag[diag["Période"].isin(["Réglage", "Test"])]
                n_h = len(hors)
                n_adf = int((hors["Stationnaire (ADF 5 %)"] == True).sum())  # noqa: E712
                n_hurst = int(((hors["Hurst"] < hors["Hurst bas"]) | (hors["Hurst"] > hors["Hurst haut"])).sum())
                dv_med = hors["Demi-vie (jours)"].median()
                n_sig = int((hors["t signal"].abs() >= 2).sum())
                k = st.columns(4)
                ui.kpi(k[0], "ADF : retour établi", f"{n_adf} / {n_h}", contexte="Racine unitaire rejetée à 5 %", synthese=True,
                       aide="Nombre de séries (actif × période Réglage ou Test) pour lesquelles le test de Dickey-Fuller augmenté rejette la marche aléatoire.")
                ui.kpi(k[1], "Hurst hors bruit", f"{n_hurst} / {n_h}", contexte="Hors de l'intervalle d'une marche aléatoire", synthese=True,
                       aide="Exposant de Hurst en dehors de l'intervalle à 95 % obtenu en mélangeant les rendements de la même série.")
                ui.kpi(k[2], "Demi-vie médiane", (f"{num(dv_med, 0)} jours" if dv_med == dv_med else "n/d"), contexte=f"Détention maximale : {params.duree_max} jours", synthese=True,
                       aide="Médiane des demi-vies d'Ornstein-Uhlenbeck définies (série ramenée vers sa moyenne).")
                ui.kpi(k[3], "Signal distinct de zéro", f"{n_sig} / {n_h}", contexte="|t| ≥ 2 à 10 jours", synthese=True,
                       aide="Séries pour lesquelles le rendement moyen 10 jours après un franchissement du seuil diffère d'un jour quelconque (|t| ≥ 2, épisodes espacés).")
                ui.graphique(viz.fig_hurst(diag[diag["Période"].isin(["Réglage", "Test"])]),
                             alt="Exposant de Hurst de chaque actif sur le Réglage et sur le Test, avec l'intervalle d'une marche aléatoire")
                aff = diag.copy()
                aff["Stationnaire (ADF 5 %)"] = aff["Stationnaire (ADF 5 %)"].map({True: "oui", False: "non"}).fillna("n/d")
                aff["Demi-vie (jours)"] = aff["Demi-vie (jours)"].map(lambda x: "aucune" if x != x else num(x, 0))   # texte : une cellule vide s'afficherait « None »
                aff = aff.drop(columns=["φ", "Début", "Fin", "n signaux", "Hurst bas", "Hurst haut"])
                ui.tableau(aff, alt="Hurst, test ADF, demi-vie, rendement après signal et résultat de la stratégie, par actif et par période",
                           formats={"Jours": fmt.entier, "Hurst": num, "ADF": num, "ADF seuil 5 %": num,
                                    "Excès à 10 j après signal": lambda x: pct(x, 2), "t signal": lambda x: num(x, 1),
                                    "Rendement net stratégie": pct, "Achat-conservation": pct},
                           signe=["Rendement net stratégie", "Achat-conservation"], hauteur=420)
                st.caption("« aucune » dans la demi-vie : la série n'est pas ramenée vers sa moyenne dans cet échantillon (φ ≥ 1). "
                           "Le rendement net de la stratégie n'est pas calculé sur « Toute la période » (elle n'a pas de découpage Réglage / Test).")
                ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_diagnostic(diag, params))
        ui.lecture("**Lecture** — **Hurst** : 0,5 = marche aléatoire, sous 0,5 les mouvements tendent à se compenser. **ADF** : si la statistique est plus négative que "
                   "le seuil, la série est ramenée vers une moyenne ; sinon le test ne tranche pas. **Demi-vie** : jours nécessaires pour que l'écart à la "
                   "moyenne se réduise de moitié. Une demi-vie de plusieurs centaines de jours est sans rapport avec une fenêtre de 20 jours.")
        st.subheader("Que fait le prix après un signal ?")
        st.caption("Rendement moyen h jours après un franchissement du seuil d'entrée, moins le rendement moyen de tous les jours. Aucune règle de sortie, aucun coût : le signal seul.")
        if series_u:
            c1, c2 = st.columns(2)
            actif_ev = c1.selectbox("Actif", list(series_u), index=list(series_u).index(ticker) if ticker in series_u else 0, key="diag_actif")
            per_ev = c2.radio("Période", ["Réglage", "Test"], index=1, horizontal=True, key="diag_periode")
            s_ev = series_u[actif_ev]
            d_ev = diagnostic.dates_separation(s_ev.index, params.part_reglage)
            a_ev, b_ev = ((d_ev["debut_reglage"], d_ev["fin_reglage"]) if per_ev == "Réglage" else (d_ev["debut_test"], d_ev["fin_test"]))
            ev = diagnostic.etude_evenements(s_ev, params, a_ev, b_ev)
            ui.graphique(viz.fig_evenements(ev, f"{actif_ev} ({per_ev})"), alt=f"Excès de rendement de {actif_ev} après un franchissement du seuil, selon l'horizon")
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_evenements(ev, actif_ev, per_ev))

    with t_taille:
        st.caption(f"Même signal, même actif ({ticker}), seule la **taille** de chaque transaction change : 100 % du capital (taille fixe) ou cible de volatilité "
                   f"(taille = cible ÷ volatilité sur {config.VOL_FENETRE} jours à l'entrée, plafonnée à {num(params.levier, 1)}x, puis conservée jusqu'à la sortie).")
        tail, courbes = _tailles(prix, cle_diag)
        if tail.empty:
            st.info("Période trop courte.")
        else:
            fixe = tail[(tail["Cible (%)"] == 0) & (tail["Période"] == "Test")].iloc[0]
            k = st.columns(4)
            ui.kpi(k[0], "Taille fixe (Test)", pct(fixe["Rendement net"]), contexte=f"Sharpe {num(fixe['Sharpe'])} · perte max. {pct(fixe['Perte maximale'])}", synthese=True)
            c15 = tail[(tail["Cible (%)"] == 15) & (tail["Période"] == "Test")]
            c10 = tail[(tail["Cible (%)"] == 10) & (tail["Période"] == "Test")]
            for col, c, nom in ((k[1], c15, "Cible 15 %"), (k[2], c10, "Cible 10 %")):
                if len(c):
                    c = c.iloc[0]
                    ui.kpi(col, f"{nom} (Test)", pct(c["Rendement net"]), contexte=f"Sharpe {num(c['Sharpe'])} · perte max. {pct(c['Perte maximale'])}", synthese=True)
            ui.kpi(k[3], "Volatilité (Test)", pct(fixe["Volatilité"]), contexte=f"Taille fixe ; cible 10 % : {pct(c10['Volatilité'].iloc[0]) if len(c10) else 'n/d'}", synthese=True,
                   aide="Volatilité annualisée des rendements nets quotidiens de la stratégie (pas de l'actif).")
            ui.graphique(viz.fig_tailles(courbes, params.capital), alt=f"Capital net de {ticker} sur le Test selon la taille de position")
            ui.tableau(tail.drop(columns=["Cible (%)"]), alt="Résultats selon la taille de position, Réglage et Test",
                       formats={"Rendement net": pct, "Volatilité": pct, "Sharpe": num, "Perte maximale": pct, "Transactions": fmt.entier,
                                "Taille moyenne en position": num, "Taille minimale": num}, signe=["Rendement net"])
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_tailles(tail, ticker))
        ui.lecture("**Lecture** — La cible de volatilité réduit la taille quand le marché est agité : le risque est mieux réparti dans le temps, mais le signal reste le même. "
                   "Le rendement baisse avec la taille ; seule la comparaison du Sharpe et de la perte maximale dit si le risque a été mieux rémunéré. "
                   "La cible n'est pas une hypothèse de la barre latérale : elle n'intervient pas dans les autres pages.")

    with t_paire:
        st.caption("Extension à **deux** actifs : on suit l'écart s = log A − β·log B (β estimé par régression sur le **Réglage** seulement). "
                   "La stratégie de retour à la moyenne s'applique à cet écart, en long/short. Elle complète la stratégie sur un actif, elle ne la remplace pas.")
        if len(series_u) < 2:
            st.info("Il faut au moins deux actifs en cache.")
        else:
            noms_u = list(series_u)
            c1, c2 = st.columns(2)
            a_nom = c1.selectbox("Actif A (jambe achetée quand l'écart est bas)", noms_u, index=noms_u.index("QQQ") if "QQQ" in noms_u else 0, key="paire_a")
            b_nom = c2.selectbox("Actif B (jambe vendue)", noms_u, index=noms_u.index("SPY") if "SPY" in noms_u else 1, key="paire_b")
            if a_nom == b_nom:
                st.info("Choisissez deux actifs différents.")
            else:
                pr, tab_p, hasard_p = _paire(series_u[a_nom], series_u[b_nom], (a_nom, b_nom, cle_diag))
                bal = _paires(series_u, cle_diag)
                if pr is None:
                    st.info("Historique commun trop court pour cette paire.")
                else:
                    eg, oos = pr["eg_reglage"], pr["adf_test"]
                    k = st.columns(4)
                    ui.kpi(k[0], "Pente (Réglage)", num(pr["beta"], 2), contexte=f"β ; réestimé sur le Test : {num(pr['beta_test'], 2)}", synthese=True,
                           aide="Pente de la régression de log A sur log B, estimée sur le Réglage ; sert ensuite sur le Test sans être réestimée.")
                    ui.kpi(k[1], "Engle-Granger (Réglage)", num(eg["stat"], 2), contexte=f"Seuil 5 % : {num(eg['cv'], 2)} · {'cointégrée' if eg['rejet'] else 'non établie'}", synthese=True)
                    ui.kpi(k[2], "ADF de l'écart (Test)", num(oos["stat"], 2), contexte=f"Seuil 5 % : {num(oos['cv'], 2)} · {'stationnaire' if oos['rejet'] else 'non établi'}", synthese=True)
                    ui.kpi(k[3], "Demi-vie (Test)", (f"{num(pr['demi_vie_test']['jours'], 0)} jours" if pr["demi_vie_test"]["definie"] else "non définie"),
                           contexte=f"Réglage : {num(pr['demi_vie_reglage']['jours'], 0) + ' jours' if pr['demi_vie_reglage']['definie'] else 'non définie'}", synthese=True)
                    ui.graphique(viz.fig_ecart_paire(pr["spread"], pr["dates"]["debut_test"], f"{a_nom} / {b_nom}"),
                                 alt=f"Écart de prix entre {a_nom} et {b_nom} centré sur sa moyenne du Réglage")
                    st.markdown("**Résultat de la stratégie sur l'écart (Test, long/short)**")
                    ui.tableau(tab_p, alt="Résultat de la stratégie sur l'écart de la paire, Test, selon le coût d'emprunt de la jambe vendue",
                               formats={"Rendement net": pct, "Sharpe": num, "Perte maximale": pct, "Transactions": fmt.entier,
                                        "Temps exposé (%)": lambda x: num(x, 0), "Coût d'emprunt (% par an)": lambda x: num(x, 1)}, signe=["Rendement net"])
                    if not bal.empty:
                        st.markdown("**Toutes les paires de l'univers**")
                        aff = bal.copy()
                        for c in ("Cointégrée (Réglage)", "Tient hors échantillon"):
                            aff[c] = aff[c].map({True: "oui", False: "non"}).fillna("n/d")
                        ui.tableau(aff, alt="Cointégration de toutes les paires de l'univers sur le Réglage, puis stationnarité de l'écart sur le Test",
                                   formats={"β (Réglage)": num, "β (Test)": num, "EG Réglage": num, "EG seuil 5 %": num, "ADF Test": num, "ADF seuil 5 %": num,
                                            "Demi-vie Réglage (j)": lambda x: num(x, 0), "Demi-vie Test (j)": lambda x: num(x, 0)})
                    ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_paires(f"{a_nom} / {b_nom}", pr, bal, tab_p, hasard_p))
        ui.lecture("**Lecture** — Deux actifs très corrélés peuvent s'éloigner durablement : la **cointégration** demande que leur écart revienne, elle est testée sur le "
                   "Réglage puis vérifiée sur le Test avec le même β. Plusieurs paires sont testées : à 5 %, on en attend environ une sur vingt « cointégrée » par hasard.")

@st.cache_data(show_spinner=False, max_entries=8)
def _portefeuille(_series, cle):
    return portefeuille.construire(_series, params)


if page == "Comparaison actifs":
    t_cote, t_port = st.tabs(["Actifs côte à côte", "Portefeuille"])
    with t_cote:
        rows = []
        for t in config.UNIVERS:
            s_t, _ = data.lire_cache(t)
            if s_t is None:
                continue
            try:
                e = evaluer_reglage_test(s_t, params)
                rows.append({"Actif": t, "Rendement net": e["m_test"]["rendement_total"], "Sharpe": e["m_test"]["sharpe"],
                             "Perte maximale": e["m_test"]["max_drawdown"], "Transactions": e["m_test"]["nb_transactions"],
                             "Temps exposé (%)": e["m_test"]["exposition_temps"] * 100, "Dernière barre (cache)": str(s_t.index[-1].date())})
            except ValueError:
                pass
        if rows:
            ui.tableau(pd.DataFrame(rows), alt="Comparaison des actifs en cache sur la période Test",
                       formats={"Rendement net": pct, "Sharpe": num, "Perte maximale": pct, "Transactions": fmt.entier},
                       signe=["Rendement net"],
                       colonnes={"Temps exposé (%)": st.column_config.ProgressColumn("Temps exposé", format="%.0f %%",
                                                                                     min_value=0, max_value=100)})
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_comparaison(rows))
        ui.lecture("Métriques de la période **Test**, calculées sur la totalité des données en cache de chaque actif "
                   "(pas sur le filtre de dates). Actifs absents du tableau : pas encore téléchargés.")

    with t_port:
        st.caption("La stratégie tourne sur chaque actif du cache **séparément** (mêmes hypothèses), puis on les combine à parts égales avec rééquilibrage quotidien, "
                   "sur la période Test commune à tous les actifs. Comparé au même mélange en achat-conservation.")
        series_p = {t: s_t for t in config.UNIVERS for s_t, _ in [data.lire_cache(t)] if s_t is not None}
        res_p = _portefeuille(series_p, (tuple((t, str(s_t.index[-1].date()), len(s_t)) for t, s_t in series_p.items()), tuple(sorted(params.dict().items())))) \
            if len(series_p) >= 2 else None
        if res_p is None:
            st.info("Il faut au moins deux actifs en cache et un historique assez long pour construire le portefeuille.")
        else:
            ui.graphique(viz.fig_portefeuille(res_p["capital"]), alt="Capital du portefeuille équipondéré, stratégie et achat-conservation")
            ui.tableau(res_p["tableau"], alt="Mesures du portefeuille et de chaque actif sur le Test commun", pastilles=[],
                       formats={"Rendement net": pct, "Rendement annualisé": pct, "Volatilité": pct, "Sharpe": num, "Perte maximale": pct},
                       signe=["Rendement net"])
            corr = res_p["correlation"].round(2).reset_index().rename(columns={"index": "Actif"})
            ui.tableau(corr, alt="Corrélation des rendements de la stratégie entre actifs", pastilles=[],
                       formats={c: (lambda x: fmt.nombre(x, 2)) for c in res_p["actifs"]})
            ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_portefeuille(res_p))
        ui.lecture("**Lecture** — La corrélation est celle des **rendements de la stratégie** (souvent nuls : un actif hors position ne rapporte rien), pas celle des prix. "
                   "Un portefeuille moins volatil n'est pas pour autant meilleur : comparez le Sharpe et la perte maximale à ceux de la référence.")

if page == "Traçabilité":
    trace = data.lire_trace()
    if trace.empty:
        st.info("Aucun téléchargement consigné pour l'instant.")
    else:
        ui.tableau(trace, alt="Journal des téléchargements", pastilles=["statut"])
    ui.puces_lecture("Ce que montre le journal", lecture.lecture_trace(trace))
    ui.lecture("Chaque tentative est consignée : actif, période demandée, fréquence, lignes, dernière barre, devise, "
               "horodatages UTC, statut (a_jour / cache / secours / aucune) et erreur éventuelle.")

if page == "Hypothèses":
    tab_hyp = pd.DataFrame(config.tableau_parametres(params))
    ui.tableau(tab_hyp, alt="Tableau des hypothèses", pastilles=["Statut"])
    ui.puces_lecture("À retenir", lecture.lecture_hypotheses(tab_hyp))
    ui.lecture("Toutes ces valeurs sont des hypothèses saisies (sauf mention contraire) et non des données de marché.")


if page == "Régimes":
    st.caption("Analyse **conditionnelle** : la stratégie est-elle meilleure ou pire selon le contexte de marché ? "
               "Les seuils ci-dessous sont des hypothèses saisies, non justifiées statistiquement.")
    cr = st.columns(3)
    fen_vol = cr[0].slider("Fenêtre de volatilité (jours)", 5, 60, 20, key="reg_vol")
    fen_tend = cr[1].slider("Fenêtre de tendance (jours)", 20, 250, 100, key="reg_ft")
    seuil_tend = cr[2].slider("Seuil de tendance (écart à la moyenne, %)", 1, 15, 5, key="reg_st") / 100
    reg = regimes.classer_regimes(prix, fen_vol, fen_tend, seuil_tend)
    perf = regimes.performance_par_regime(bt_full, reg)
    if perf.empty:
        st.info("Aucun régime exploitable : série trop courte pour remplir les fenêtres.")
    else:
        ui.graphique(viz.fig_regimes(perf), alt="Rendement net cumulé de la stratégie par régime de marché")
        aff = perf.assign(**{"Temps exposé (%)": perf["jours_exposes"] / perf["jours"] * 100,
                             "Échantillon": perf["fiable"].map(lecture.statut_echantillon)}
                          ).drop(columns="fiable").rename(columns={
            "regime": "Régime", "jours": "Jours", "jours_exposes": "Jours exposés", "rendement_net_cumule": "Rendement net cumulé",
            "rendement_net_moyen_jour_expose": "Rendement moyen par jour exposé"})
        ui.tableau(aff, alt="Performance par régime de marché",
                   formats={"Rendement net cumulé": pct, "Rendement moyen par jour exposé": lambda x: pct(x, 3)},
                   signe=["Rendement net cumulé", "Rendement moyen par jour exposé"], pastilles=["Échantillon"],
                   colonnes={"Temps exposé (%)": st.column_config.ProgressColumn("Temps exposé", format="%.0f %%",
                                                                                 min_value=0, max_value=100)})
        trr = regimes.transactions_par_regime(bt_full, reg, prix)
        if not trr.empty:
            trr = trr.assign(taux_gain=trr["taux_gain"] * 100).rename(columns={
                "regime": "Régime à l'entrée", "transactions": "Transactions", "taux_gain": "Taux de gain (%)",
                "resultat_net_total": "Résultat net total (USD)"})
            ui.tableau(trr, alt="Transactions par régime à l'entrée", formats={"Résultat net total (USD)": num},
                       signe=["Résultat net total (USD)"],
                       colonnes={"Taux de gain (%)": st.column_config.ProgressColumn("Taux de gain", format="%.0f %%",
                                                                                    min_value=0, max_value=100)})
        ui.puces_lecture("Ce que montrent les chiffres", lecture.lecture_regimes(perf))
        if not perf["fiable"].all():
            st.warning("Certains régimes ont moins de 30 jours exposés (barres grises) : leurs chiffres sont trop "
                       "fragiles pour conclure. Un régime peu fréquent ou peu exposé ne prouve rien.")
    ui.lecture("**Lecture** — Volatilité haute/basse : écart-type des rendements comparé à sa médiane calculée uniquement "
               "sur le passé. Tendance : le prix s'écarte de plus du seuil de sa moyenne mobile ; sinon « range ». "
               "Le régime observé à la clôture de t−1 est associé au rendement de t (pas de fuite temporelle). "
               "Le retour à la moyenne est attendu en « range » ; en « tendance » il peut échouer. Sur une seule "
               "série et peu de transactions, ces écarts peuvent être dus au hasard.")

if page == "Contrôles":
    st.caption("Contrôles de cohérence sur les **données chargées et les hypothèses courantes**. Ils ne tournent qu'à la "
               "demande ; avant de cliquer, rien n'est vérifié.")
    signature = (ticker, str(periode), tuple(sorted(params.dict().items())), res.statut, m.get("derniere_barre"))
    if st.button("Exécuter les contrôles de cohérence", icon=":material/rule:", key="btn_ctrl"):
        with st.spinner("Contrôles en cours…"):
            st.session_state["ctrl"] = {"signature": signature, "liste": controles.executer(prix, bt_full, ev, params, m)}
    ctrl = st.session_state.get("ctrl")
    if ctrl is None:
        st.info("Non exécuté dans cette session.", icon=":material/info:")
    else:
        if ctrl["signature"] != signature:
            st.warning("Résultats **obsolètes** : l'actif, la période ou les hypothèses ont changé depuis l'exécution. "
                       "Relancez les contrôles.", icon=":material/warning:")
        liste = ctrl["liste"]
        n_ko = sum(c.statut == controles.ECHEC for c in liste)
        n_ok = sum(c.statut == controles.OK for c in liste)
        n_na = sum(c.statut == controles.NA for c in liste)
        (st.error if n_ko else st.success)(f"{n_ok} contrôle(s) OK, {n_ko} en échec, {n_na} non applicable(s).")
        ui.tableau(controles.tableau(liste), alt="Résultats des contrôles de cohérence", pastilles=["Statut"])
    st.divider()
    st.subheader("Suite de tests pytest")
    st.caption("Lance réellement `python -m pytest -q` dans un sous-processus (données synthétiques, réseau simulé). "
               "Compter quelques secondes.")
    if not controles.suite_disponible():
        st.info("La suite de tests n'est pas installée dans cet environnement (image Docker d'exécution : application seule). "
                "Elle s'exécute depuis le dépôt : `python -m pytest`.", icon=":material/info:")
    elif st.button("Lancer la suite pytest", icon=":material/play_arrow:", key="btn_pytest"):
        with st.spinner("pytest en cours…"):
            st.session_state["pytest"] = controles.lancer_pytest()
    pt = st.session_state.get("pytest")
    if pt is None:
        st.info("Suite pytest non exécutée dans cette session.", icon=":material/info:")
    else:
        if pt["code"] == 0:
            st.success("Suite réussie.")
        else:
            st.error(f"Échec ou interruption (code {pt['code']}).")
        st.code(pt["sortie"][-3000:], language="text")

if page == "Aide et sources":
    t_guide, t_quiz = st.tabs(["Guide, glossaire et limites", "Quiz de révision"])
    with t_guide:
        st.button("Revoir l'introduction guidée", icon=":material/school:", on_click=rejouer_onboarding, key="btn_onb_replay")
        st.subheader("Comment lire l'application")
        st.table(pd.DataFrame(aide.GUIDE, columns=["Élément", "Rôle"]).set_index("Élément"))
        st.subheader("Glossaire")
        q = st.text_input("Filtrer les termes", placeholder="ex. drawdown, Sharpe, cache…", key="gloss_q").strip().lower()
        trouves = [g for g in aide.GLOSSAIRE if q in g[0].lower() or q in g[1].lower()]
        if not trouves:
            st.caption("Aucun terme ne correspond.")
        for terme, definition, formule in trouves:
            with st.expander(terme, expanded=bool(q) and len(trouves) <= 3):
                st.write(definition)
                if formule:
                    st.latex(formule)
        st.subheader("Limites")
        for lim in aide.LIMITES:
            st.markdown(f"- {lim}")
        st.subheader("Sources")
        st.markdown(aide.texte_sources())
        st.caption(f"Version {__version__} · licence MIT · projet éducatif, pas un conseil en investissement.")

    with t_quiz:
        questions = quiz.charger()
        if not questions:
            st.info("Le fichier REVISION.md est introuvable : le quiz lit ses questions et ses réponses dans ce fichier.", icon=":material/info:")
        else:
            by_id = {q_.id: q_ for q_ in questions}
            st.session_state.setdefault("quiz_graine", 0)
            st.session_state.setdefault("quiz_pos", 0)
            st.session_state.setdefault("quiz_montre", False)
            st.session_state.setdefault("quiz_suivi", {})
            theme = st.selectbox("Thème", ["Tous les thèmes"] + quiz.themes(questions), key="quiz_theme", on_change=quiz_recommencer, args=(False,),
                                 help="Les questions viennent de REVISION.md : §6 (questions du jury, thèmes A à I) et §8 (questions éclair).")
            theme_f = None if theme == "Tous les thèmes" else theme
            ordre_q = quiz.ordre(questions, theme_f, st.session_state["quiz_graine"])
            pos = st.session_state["quiz_pos"]
            bil = quiz.bilan(st.session_state["quiz_suivi"], questions, theme_f)
            st.progress(min(pos, len(ordre_q)) / max(len(ordre_q), 1), text=f"Question {min(pos + 1, len(ordre_q))} sur {len(ordre_q)} · "
                                                                           f"{bil['sues']} sue(s), {bil['a_revoir']} à revoir")
            if pos >= len(ordre_q):
                st.success(f"Série terminée : {bil['sues']} question(s) sues, {bil['a_revoir']} à revoir, sur {len(ordre_q)}.", icon=":material/check_circle:")
                if bil["ids_a_revoir"]:
                    with st.expander("Questions à revoir"):
                        for i_ in bil["ids_a_revoir"]:
                            st.markdown(f"- {by_id[i_].question}")
                st.button("Recommencer dans un nouvel ordre", icon=":material/refresh:", type="primary", on_click=quiz_recommencer, args=(True,), key="quiz_restart")
            else:
                cq = by_id[ordre_q[pos]]
                with st.container(border=True):
                    st.caption(cq.theme)
                    st.markdown(f"### {cq.question}")
                    if st.session_state["quiz_montre"]:
                        st.markdown(cq.reponse)
                if not st.session_state["quiz_montre"]:
                    with st.container(horizontal=True):
                        st.button("Voir la réponse", icon=":material/visibility:", type="primary", on_click=quiz_montrer, key="quiz_show")
                        st.button("Passer", on_click=quiz_repondre, args=(cq.id, None), key="quiz_skip")
                else:
                    st.caption("Disiez-vous la même chose, avec vos mots ? Soyez honnête : ce suivi reste dans cette session.")
                    with st.container(horizontal=True):
                        st.button("Je savais", icon=":material/check:", type="primary", on_click=quiz_repondre, args=(cq.id, True), key="quiz_ok")
                        st.button("À revoir", icon=":material/replay:", on_click=quiz_repondre, args=(cq.id, False), key="quiz_ko")
            st.caption("Les réponses reprennent REVISION.md, donc ses chiffres : ceux de la collecte du 2026-12-05 avec les hypothèses par défaut. "
                       "Si vous changez les hypothèses ou les données, ces chiffres ne bougent pas.")

# --------------------------------------------------------------------- précédent / suivant (ordre de lecture logique)
precedente, suivante = navigation.voisins(page)
st.divider()
with st.container(horizontal=True):
    if precedente:
        st.button(f"← {precedente}", on_click=aller_page, args=(precedente,), key="nav_prec")
    if suivante:
        st.button(f"{suivante} →", on_click=aller_page, args=(suivante,), type="primary", key="nav_suiv")

# --------------------------------------------------------------------- partage et exports (barre latérale, en bas)
def _base_url() -> str:
    """Adresse de l'application sans paramètres ; adresse locale par défaut si le navigateur ne la fournit pas."""
    try:
        return (st.context.url or "").split("?")[0] or "http://localhost:8501"
    except Exception:  # noqa: BLE001 - hors serveur (tests) : pas d'adresse
        return "http://localhost:8501"


def _fiche_octets() -> bytes:
    """Fiche PDF d'une page, générée seulement au clic (fonction appelée par le bouton de téléchargement)."""
    return fiche.fiche_pdf(ticker, config.UNIVERS[ticker], params, dts, m_r, m_t, ref_r, ref_t, ev["reglage"].df["capital"], ev["test"].df["capital"],
                           lecture.lecture_reglage_test(m_r, m_t, ref_r, ref_t), str(prix.index[-1].date()),
                           "données de secours Stooq, prix non ajustés des dividendes" if res.source == data.SOURCE_STOOQ
                           else "données à jour" if res.statut == data.A_JOUR else "données issues du cache, non rafraîchies", str(pd.Timestamp.today().date()))


with slot_export:
    with st.expander("Partager et exporter", icon=":material/ios_share:"):
        st.caption("Lien du scénario : actif, hypothèses modifiées et page ouverte. Le coller dans un navigateur restaure l'état, à condition que les données de l'actif soient en cache.")
        st.code(partage.lien(_base_url(), params, ticker, groupe=groupe, page=page), language=None, wrap_lines=True)
        st.download_button("Transactions (CSV)", partage.csv_transactions(bt_full.trades), file_name=f"transactions_{ticker}.csv", mime="text/csv",
                           icon=":material/table:", on_click="ignore", width="stretch", key="dl_transactions", disabled=bt_full.trades.empty,
                           help="Séparateur « ; », virgule décimale, rendements en fractions (0,05 = 5 %).")
        st.download_button("Métriques (CSV)", partage.csv_octets(partage.tableau_metriques(m_r, m_t, ref_r, ref_t)), file_name=f"metriques_{ticker}.csv",
                           mime="text/csv", icon=":material/table:", on_click="ignore", width="stretch", key="dl_metriques")
        st.download_button("Hypothèses (CSV)", partage.csv_hypotheses(pd.DataFrame(config.tableau_parametres(params))), file_name=f"hypotheses_{ticker}.csv",
                           mime="text/csv", icon=":material/table:", on_click="ignore", width="stretch", key="dl_hypotheses")
        st.download_button("Fiche d'une page (PDF)", _fiche_octets, file_name=f"fiche_{ticker}.pdf", mime="application/pdf", icon=":material/picture_as_pdf:",
                           on_click="ignore", width="stretch", key="dl_fiche", help="Question, méthode, résultat, limites. Générée au clic.")
