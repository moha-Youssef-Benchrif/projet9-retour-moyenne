"""Application Streamlit — Projet 9 : trading par retour à la moyenne (projet éducatif)."""
import pandas as pd
import streamlit as st

from meanrev import aide, config, controles, data, fmt, navigation, onboarding, regimes, viz
from meanrev.config import Params
from meanrev.engine import backtest
from meanrev.metrics import (GRILLE_DEFAUT, evaluer_reglage_test, metriques, optimiser_sur_reglage,
                             reference_achat_conserve)

st.set_page_config(page_title="Retour à la moyenne", page_icon=":material/show_chart:", layout="wide")
st.title("Projet 9 — Trading par retour à la moyenne")
st.caption("Projet éducatif d'analyse historique. Ce n'est pas un conseil en investissement : "
           "une performance passée ne garantit pas les performances futures.")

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
for _cle, _val in CLES_DEFAUTS.items():
    st.session_state.setdefault(_cle, _val)   # widgets pilotés par l'état : le bouton de réinitialisation agit dessus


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
                etat = "à jour" if res.statut == data.A_JOUR else "issues du cache local (non rafraîchies)"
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
            c[0].metric("Rendement net (Test)", fmt.pct(mt["rendement_total"]))
            c[1].metric("Perte maximale (Test)", fmt.pct(mt["max_drawdown"]))
            c[2].metric("Transactions (Test)", fmt.entier(mt["nb_transactions"]))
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
    ticker = st.selectbox("Actif", list(config.UNIVERS), format_func=lambda t: f"{t} — {config.UNIVERS[t]}", key="ticker")
    debut_tel = st.date_input("Début du téléchargement", pd.Timestamp(config.DEBUT_DEFAUT), key="debut_tel",
                              help="Date de début demandée à Yahoo Finance lors de la mise à jour.")
    maj = st.button("Mettre à jour les données", icon=":material/refresh:", type="primary", width="stretch", key="btn_maj")
    maj = maj or st.session_state.pop("relancer", False)

    st.header("Hypothèses modifiables")
    st.button("Rétablir les valeurs par défaut", icon=":material/restart_alt:", on_click=reinitialiser_hypotheses,
              width="stretch", key="btn_reset",
              help="Remet les 14 hypothèses à leurs valeurs initiales. Les données téléchargées ne changent pas.")
    with st.expander("Signal : entrée, sortie et stop", expanded=True):
        mode = st.segmented_control("Stratégie", ["long_only", "long_short"], key="hyp_mode",
                                    format_func=lambda m: "Long seulement" if m == "long_only" else "Long/short",
                                    help="Long seulement : on n'achète que lorsque le prix est bas. Long/short : on peut aussi vendre à découvert lorsque le prix est haut (coût d'emprunt non modélisé).")
        fenetre = st.slider("Fenêtre glissante (jours)", 5, 120, key="hyp_fenetre",
                            help="Nombre de jours utilisés pour la moyenne et l'écart-type. Plus petit : plus réactif, mais plus bruité.")
        seuil_entree = st.slider("Seuil d'entrée |z|", 0.5, 4.0, step=0.1, key="hyp_entree",
                                 help="De combien d'écarts-types le prix doit s'éloigner de sa moyenne pour qu'on entre en position.")
        seuil_sortie = st.slider("Seuil de sortie |z|", 0.0, 2.0, step=0.1, key="hyp_sortie",
                                 help="On sort quand l'écart redevient inférieur à ce seuil. 0 = retour exact à la moyenne.")
        stop_z = st.slider("Stop sur |z| (0 = désactivé)", 0.0, 6.0, step=0.5, key="hyp_stop_z",
                           help="Coupe la position si l'écart continue de s'aggraver jusqu'à ce niveau (protège contre une tendance). Doit dépasser le seuil d'entrée.")
        stop_perte = st.slider("Stop de perte depuis l'entrée (%, 0 = désactivé)", 0, 30, key="hyp_stop_perte",
                               help="Coupe la position si la perte depuis l'entrée atteint ce pourcentage.") / 100
        duree_max = st.slider("Durée maximale (jours, 0 = désactivé)", 0, 120, key="hyp_duree",
                              help="Sortie forcée après ce nombre de jours, même sans retour à la moyenne.")
    with st.expander("Coûts, capital et exécution"):
        frais = st.number_input("Frais (bps par unité échangée)", 0.0, 100.0, step=0.5, key="hyp_frais",
                                help="Frais de courtage par unité échangée, en points de base (1 bp = 0,01 %).")
        slip = st.number_input("Slippage (bps par unité échangée)", 0.0, 100.0, step=0.5, key="hyp_slip",
                               help="Écart entre le prix visé et le prix obtenu, en points de base.")
        capital = st.number_input("Capital initial (USD)", 100.0, 10_000_000.0, step=1000.0, key="hyp_capital",
                                  help="Capital de départ. N'affecte pas les rendements en pourcentage.")
        levier = st.slider("Levier / exposition max.", 1.0, 3.0, step=0.5, key="hyp_levier",
                           help="Le coût de financement du levier n'est PAS modélisé.")
        decalage = st.segmented_control("Décalage d'exécution", [1, 2], key="hyp_decalage",
                                        format_func=lambda x: f"{x} barre" + ("" if x == 1 else "s (sensibilité)"),
                                        help="1 barre : le signal de la clôture t agit dès t+1 (cas standard, optimiste). 2 barres : plus prudent.")
    with st.expander("Validation et mesure"):
        part = st.slider("Part Réglage (le reste = Test)", 0.5, 0.9, step=0.05, key="hyp_part",
                         help="Part de l'historique réservée au Réglage ; le reste forme le Test, hors échantillon.")
        rf = st.number_input("Taux sans risque annuel (Sharpe)", 0.0, 0.2, step=0.005, format="%.3f", key="hyp_rf",
                             help="Utilisé uniquement pour le ratio de Sharpe.")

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

# --------------------------------------------------------------------- données
if maj:
    with st.spinner(f"Téléchargement de {ticker} sur Yahoo Finance…"):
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
if res.statut == data.A_JOUR:
    st.success(f"Données à jour : téléchargées avec succès à {m.get('recuperation_utc')} (UTC).", icon=":material/check_circle:")
elif res.erreur:   # un téléchargement a échoué : on explique, on garde le détail technique à part, on propose de réessayer
    st.warning(f"Données issues du CACHE (non rafraîchies). {res.erreur_clair or res.erreur}", icon=":material/warning:")
    with st.expander("Détail technique de l'erreur"):
        st.code(res.erreur, language="text")
    st.button("Réessayer le téléchargement", icon=":material/refresh:", on_click=demander_relance, key="btn_retry")
else:              # simple lecture du cache, aucune tentative de mise à jour dans cette session
    st.warning("Données issues du CACHE (non rafraîchies) : aucune mise à jour n'a été demandée dans cette session. "
               "Cliquez sur « Mettre à jour les données ».", icon=":material/warning:")
# deux rangées de trois : avec six colonnes, les horodatages étaient tronqués (« 2026-12… ») sur écran moyen.
# Sur écran très étroit (≈ 700 px) un horodatage complet ne tient plus sur une ligne : on autorise le retour à la ligne
# plutôt que la troncature « … », qui cacherait l'heure.
st.html("<style>[data-testid='stMetricValue'], [data-testid='stMetricValue'] * "
        "{ white-space: normal !important; overflow: visible !important; text-overflow: clip !important; "
        "overflow-wrap: anywhere; line-height: 1.2; }</style>")
c = st.columns(3)
c[0].metric("Série de prix", config.SERIE_PRIX, help="Prix ajusté dividendes + splits (auto_adjust=False, colonne Adj Close).")
c[1].metric("Devise", m.get("devise") or "non disponible")
c[2].metric("Nombre de barres", fmt.entier(len(res.prix)))
c = st.columns(3)
c[0].metric("Dernière barre", str(res.prix.index[-1].date()),
            help="Horodatage de la dernière barre QUOTIDIENNE (jour de bourse). Ce n'est pas une cotation temps réel.")
c[1].metric("Récupération (UTC)", (m.get("recuperation_utc") or "inconnue")[:19].replace("T", " "))
c[2].metric("Dernière cotation (UTC)", (m.get("derniere_cotation_utc") or "heure de cotation non disponible")[:19].replace("T", " "),
            help=f"Fuseau de la bourse : {m.get('fuseau_bourse') or 'non disponible'}. Fournie par Yahoo, pas déduite.")
if res.nettoyage:
    st.caption(fmt.resume_nettoyage(res.nettoyage))

# filtre de dates (période analysée)
prix_all = res.prix
a, b = prix_all.index[0].date(), prix_all.index[-1].date()
periode = st.sidebar.slider("Période analysée", a, b, (a, b), key="periode")
prix = prix_all[(prix_all.index >= pd.Timestamp(periode[0])) & (prix_all.index <= pd.Timestamp(periode[1]))]
if len(prix) < max(100, params.fenetre * 5):
    st.warning("Période trop courte pour séparer Réglage et Test de façon utile. Élargissez la période.")
    st.stop()

# --------------------------------------------------------------------- calculs
ev = evaluer_reglage_test(prix, params)
dts, m_r, m_t = ev["dates"], ev["m_reglage"], ev["m_test"]
bt_full = backtest(prix, params)
ref_r = reference_achat_conserve(prix, params, dts["debut_reglage"], dts["fin_reglage"])
ref_t = reference_achat_conserve(prix, params, dts["debut_test"], dts["fin_test"])
st.info(f"**Séparation chronologique** — Réglage : {dts['debut_reglage'].date()} → {dts['fin_reglage'].date()} · "
        f"Test (hors échantillon) : {dts['debut_test'].date()} → {dts['fin_test'].date()}", icon=":material/call_split:")
for w in bt_full.avertissements:
    st.caption(f":material/warning: {w}")
with slot_onb:
    afficher_onboarding(res, {"m_test": m_t, "ref_test": ref_t}, ticker, params)


pct = fmt.pct       # formats français : « 72,5 % », « 1 234,50 », « n/d » si inconnu
num = fmt.nombre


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
    st.plotly_chart(viz.fig_prix(bt_full.df, bt_full.trades, dts["debut_test"], params.seuil_entree, ticker),
                    alt=f"Prix ajusté de {ticker} avec moyenne mobile, bandes de Bollinger et points d'entrée/sortie")
    st.caption("**Lecture** — La moyenne mobile est la moyenne des prix des "
               f"{params.fenetre} dernières barres (jour inclus). Les bandes sont à ±{params.seuil_entree} écarts-types. "
               "Un prix sous la bande basse signale un écart « extrême » ; ce n'est une opportunité que si le prix "
               "revient effectivement vers la moyenne, ce qui n'est pas garanti (tendance, rupture de régime).")

if page == "Z-score":
    st.plotly_chart(viz.fig_z(bt_full.df, params.seuil_entree, params.seuil_sortie, params.stop_z, dts["debut_test"],
                              params.mode), alt="Z-score du prix avec seuils d'entrée, de sortie et de stop")
    st.caption("**Lecture** — z = (prix − moyenne mobile) / écart-type mobile, sans unité. Entrée quand z franchit "
               "le seuil vers l'extérieur, sortie quand |z| redevient ≤ seuil de sortie. z est vide pendant "
               "l'échauffement (fenêtre incomplète) et quand l'écart-type est nul.")

if page == "Positions":
    st.plotly_chart(viz.fig_positions(bt_full.df, dts["debut_test"]), alt="Exposition détenue au cours du temps")
    st.caption("**Lecture** — Exposition réellement tenue, décalée d'une barre par rapport au signal "
               f"({params.decalage} barre). 1 = 100 % du capital investi long ; 0 = hors marché.")

if page == "Capital":
    cap_r = ev["reglage"].df
    cap_t = ev["test"].df
    if cap_r.empty or cap_t.empty:
        st.warning("Capital indisponible : série trop courte.")
    else:
        st.plotly_chart(viz.fig_capital(cap_r, cap_t, ref_r.get("capital"), ref_t.get("capital"), params.capital,
                                        dts["debut_test"]), alt="Courbe de capital nette de la stratégie, Réglage puis Test")
        st.caption("**Lecture** — Valeur du portefeuille après frais et slippage, partant du capital initial. "
                   "La partie Test est un backtest distinct (position initiale nulle) raccordé à la fin du Réglage "
                   "pour la lisibilité. Pointillés : achat-conservation avec un seul coût d'entrée. "
                   "Seule la partie Test (hors échantillon) est une évaluation non biaisée par le choix des paramètres.")

if page == "Drawdown":
    if not ev["reglage"].df.empty and not ev["test"].df.empty:
        st.plotly_chart(viz.fig_drawdown(ev["reglage"].df, ev["test"].df, dts["debut_test"]),
                        alt="Drawdown de la courbe de capital nette, Réglage et Test")
    st.caption("**Lecture** — Baisse en % depuis le plus haut précédent de la courbe de capital NETTE. "
               "Le minimum de la courbe est la perte maximale cumulée (maximum drawdown). Chaque période repart de son propre plus haut.")

if page == "Transactions":
    tr = bt_full.trades
    st.plotly_chart(viz.fig_trades(tr), alt="Résultat net par transaction clôturée")
    if tr.empty:
        st.info("Aucune transaction sur la période avec ces hypothèses.")
    else:
        aff = tr.copy()
        aff["rendement_brut"] = aff["rendement_brut"].map(pct)
        aff["rendement_net"] = aff["rendement_net"].map(pct)
        st.dataframe(aff, hide_index=True, alt="Tableau des transactions",
                     column_config={"resultat_net": st.column_config.NumberColumn("résultat net (USD)", format="%.2f"),
                                    "prix_entree": st.column_config.NumberColumn("prix réf. entrée", format="%.2f"),
                                    "prix_sortie": st.column_config.NumberColumn("prix réf. sortie", format="%.2f")})
    st.caption("**Lecture** — Une transaction = suite de barres exposées dans le même sens. Le résultat inclut "
               "frais et slippage d'entrée et de sortie. Les prix sont des prix de référence d'exécution (clôture du "
               "signal), non des fills réels. Une transaction « ouverte » est valorisée au dernier prix.")

if page == "Réglage vs Test":
    lignes = []
    for nom, mm in [("Réglage", m_r), ("Test", m_t)]:
        lignes.append({"Période": nom, "Jours": mm["jours"], "Transactions": mm["nb_transactions"],
                       "Rendement net": pct(mm["rendement_total"]), "Rendement brut": pct(mm["rendement_brut_total"]),
                       "Annualisé": pct(mm["rendement_annualise"]), "Volatilité ann.": pct(mm["volatilite_annualisee"]),
                       "Sharpe": num(mm["sharpe"]), "Max drawdown": pct(mm["max_drawdown"]),
                       "Taux de gain": pct(mm["taux_gain"]), "Temps exposé": pct(mm["exposition_temps"])})
    for nom, rr in [("Réf. achat-conservation — Réglage", ref_r), ("Réf. achat-conservation — Test", ref_t)]:
        lignes.append({"Période": nom, "Rendement net": pct(rr["rendement_total"]), "Sharpe": num(rr["sharpe"]),
                       "Max drawdown": pct(rr["max_drawdown"])})
    st.dataframe(pd.DataFrame(lignes), hide_index=True, alt="Comparaison des métriques Réglage, Test et référence")
    if m_t["nb_transactions"] < 30:
        st.warning(f"Seulement {m_t['nb_transactions']} transaction(s) en Test : trop peu pour conclure "
                   "statistiquement. Les écarts Réglage/Test peuvent être dus au hasard.")
    st.caption("**Lecture** — Le Test n'a servi ni à choisir ni à ajuster les paramètres. Un écart marqué entre Réglage "
               "et Test signale un risque de surajustement ou un changement de régime. Sharpe : (rendement moyen − "
               f"taux sans risque) / volatilité, annualisé sur {config.PERIODES_ANNEE} jours ; « n/d » = non calculable.")
    with st.expander("Optimisation sur la période Réglage uniquement"):
        st.write("Critère fixé à l'avance : Sharpe net sur le Réglage (≥ 10 transactions). Le Test n'est jamais vu.")
        if st.button("Lancer la grille", key="opt"):
            res_opt = optimiser_sur_reglage(prix, params, GRILLE_DEFAUT)
            st.dataframe(res_opt, hide_index=True, alt="Résultats de la grille d'optimisation sur le Réglage")
            st.caption("Optimiser sur le Réglage puis regarder le Test une seule fois ; ré-optimiser après avoir vu "
                       "le Test le contaminerait.")

if page == "Comparaison actifs":
    rows = []
    for t in config.UNIVERS:
        s_t, _ = data.lire_cache(t)
        if s_t is None:
            continue
        try:
            e = evaluer_reglage_test(s_t, params)
            rows.append({"Actif": t, "Test — rendement net": pct(e["m_test"]["rendement_total"]),
                         "Test — Sharpe": num(e["m_test"]["sharpe"]), "Test — max DD": pct(e["m_test"]["max_drawdown"]),
                         "Test — transactions": e["m_test"]["nb_transactions"],
                         "Dernière barre (cache)": str(s_t.index[-1].date())})
        except ValueError:
            pass
    st.dataframe(pd.DataFrame(rows), hide_index=True, alt="Comparaison des actifs en cache sur la période Test")
    st.caption("Calculé sur la totalité des données en cache de chaque actif (pas sur le filtre de dates). "
               "Actifs absents du tableau : pas encore téléchargés.")

if page == "Traçabilité":
    st.dataframe(data.lire_trace(), hide_index=True, alt="Journal des téléchargements")
    st.caption("Chaque tentative est consignée : actif, période demandée, fréquence, lignes, dernière barre, devise, "
               "horodatages UTC, statut (a_jour / cache / aucune) et erreur éventuelle.")

if page == "Hypothèses":
    st.dataframe(pd.DataFrame(config.tableau_parametres(params)), hide_index=True, alt="Tableau des hypothèses")
    st.caption("Toutes ces valeurs sont des hypothèses saisies (sauf mention contraire) et non des données de marché.")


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
        st.plotly_chart(viz.fig_regimes(perf), alt="Rendement net cumulé de la stratégie par régime de marché")
        aff = perf.copy()
        aff["rendement_net_cumule"] = aff["rendement_net_cumule"].map(pct)
        aff["rendement_net_moyen_jour_expose"] = aff["rendement_net_moyen_jour_expose"].map(pct)
        aff["fiable"] = aff["fiable"].map({True: "oui", False: f"non (< {regimes.MIN_EXPOSES_FIABLE} jours exposés)"})
        st.dataframe(aff.rename(columns={"regime": "Régime", "jours": "Jours", "jours_exposes": "Jours exposés",
                                         "rendement_net_cumule": "Rendement net cumulé",
                                         "rendement_net_moyen_jour_expose": "Rendement moyen par jour exposé",
                                         "fiable": "Échantillon suffisant"}),
                     hide_index=True, alt="Performance par régime de marché")
        trr = regimes.transactions_par_regime(bt_full, reg, prix)
        if not trr.empty:
            trr["taux_gain"] = trr["taux_gain"].map(pct)
            st.dataframe(trr.rename(columns={"regime": "Régime à l'entrée", "transactions": "Transactions",
                                             "taux_gain": "Taux de gain", "resultat_net_total": "Résultat net total (USD)"}),
                         hide_index=True, alt="Transactions par régime à l'entrée",
                         column_config={"Résultat net total (USD)": st.column_config.NumberColumn(format="%.2f")})
        if not perf["fiable"].all():
            st.warning("Certains régimes ont moins de 30 jours exposés (barres grises) : leurs chiffres sont trop "
                       "fragiles pour conclure. Un régime peu fréquent ou peu exposé ne prouve rien.")
    st.caption("**Lecture** — Volatilité haute/basse : écart-type des rendements comparé à sa médiane calculée uniquement "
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
        st.dataframe(controles.tableau(liste), hide_index=True, alt="Résultats des contrôles de cohérence")
    st.divider()
    st.subheader("Suite de tests pytest")
    st.caption("Lance réellement `python -m pytest -q` dans un sous-processus (données synthétiques, réseau simulé). "
               "Compter quelques secondes.")
    if st.button("Lancer la suite pytest", icon=":material/play_arrow:", key="btn_pytest"):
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

# --------------------------------------------------------------------- précédent / suivant (ordre de lecture logique)
precedente, suivante = navigation.voisins(page)
st.divider()
with st.container(horizontal=True):
    if precedente:
        st.button(f"← {precedente}", on_click=aller_page, args=(precedente,), key="nav_prec")
    if suivante:
        st.button(f"{suivante} →", on_click=aller_page, args=(suivante,), type="primary", key="nav_suiv")
