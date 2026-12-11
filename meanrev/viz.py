"""Figures Plotly (étape 5). Aucune logique de calcul ici : uniquement de la mise en forme."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

# Palette monochrome (encre / ardoise) ; le vert et le rouge, sourds, ne servent qu'au sens gain/perte et entrée/sortie.
ENCRE, ARDOISE, CLAIR, VERT, ROUGE, GRIS = "#111111", "#64748B", "#7C8794", "#2F6F4F", "#A63D2F", "#4A4A4A"
BORDURE = "#E5E5E5"
POLICE_TITRE = "'Instrument Serif', Georgia, 'Times New Roman', serif"
POLICE = "Inter, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"

# Thème Plotly du projet : fond transparent (la page est blanc cassé), grille pointillée très claire, axe x sans grille,
# info-bulle blanche sur noir. À appliquer avec `theme=None` côté Streamlit, sinon le thème de Streamlit l'écrase.
TEMPLATE = go.layout.Template(layout=dict(
    font=dict(family=POLICE, color=ENCRE, size=13),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=[ENCRE, ARDOISE, CLAIR, VERT, ROUGE],
    xaxis=dict(showgrid=False, zeroline=False, automargin=True, linecolor=BORDURE, ticks="outside", tickcolor=BORDURE,
               tickfont=dict(color=GRIS, size=13), title=dict(font=dict(color=GRIS, size=13))),
    yaxis=dict(showgrid=True, automargin=True, gridcolor=BORDURE, griddash="dot", gridwidth=1, zeroline=False, showline=False,
               tickfont=dict(color=GRIS, size=13), title=dict(font=dict(color=GRIS, size=13))),
    title=dict(font=dict(family=POLICE_TITRE, size=22, color=ENCRE), x=0, xanchor="left"),
    legend=dict(font=dict(color=GRIS, size=13), bgcolor="rgba(0,0,0,0)"),
    hoverlabel=dict(bgcolor=ENCRE, bordercolor=ENCRE, font=dict(color="#FFFFFF", family=POLICE, size=12)),
))


def _base(titre: str, yaxis: str, hauteur: int = 380) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(template=TEMPLATE, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", title=titre, height=hauteur, margin=dict(l=10, r=10, t=50, b=10),
                      hovermode="x unified", separators=", ", yaxis_title=yaxis, xaxis_title="Date (jour de bourse)",
                      legend=dict(orientation="h", y=-0.2))
    return fig


def _sep(fig: go.Figure, debut_test: Any) -> None:
    """Trait vertical Réglage | Test."""
    if debut_test is not None:
        fig.add_vline(x=pd.Timestamp(debut_test), line_dash="dash", line_color=GRIS,
                      annotation_text="Réglage | Test", annotation_position="top left",
                      annotation_font_color=GRIS)


def fig_prix(df: Any, trades: Any, debut_test: Any, k: Any, ticker: Any) -> go.Figure:
    fig = _base(f"{ticker} — prix ajusté, moyenne mobile et bandes de Bollinger (±{k} σ)", "Prix ajusté (USD)", 460)
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_haute"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_basse"], fill="tonexty", fillcolor="rgba(100,116,139,0.14)",
                             line=dict(width=0), name=f"Bande ±{k} σ"))
    fig.add_trace(go.Scatter(x=df.index, y=df["moyenne"], name="Moyenne mobile", line=dict(color=ARDOISE, width=1.6)))
    fig.add_trace(go.Scatter(x=df.index, y=df["prix"], name="Prix ajusté", line=dict(color=ENCRE, width=1.4)))
    _marqueurs(fig, df, trades)
    _sep(fig, debut_test)
    return fig


def _marqueurs(fig: Any, df: Any, trades: Any) -> None:
    if trades is None or trades.empty:
        return
    e = trades[trades["date_entree"].isin(df.index)]
    fig.add_trace(go.Scatter(x=e["date_entree"], y=df.loc[e["date_entree"], "prix"], mode="markers",
                             name="Entrée (1re barre exposée)",
                             marker=dict(symbol="triangle-up", size=9, color=VERT)))
    s = trades[trades["date_sortie"].notna() & trades["date_sortie"].isin(df.index)]
    fig.add_trace(go.Scatter(x=s["date_sortie"], y=df.loc[s["date_sortie"], "prix"], mode="markers",
                             name="Sortie (1re barre flat)", marker=dict(symbol="x", size=8, color=ROUGE)))


def fig_z(df: Any, entree: Any, sortie: Any, stop_z: Any, debut_test: Any, mode: Any) -> go.Figure:
    fig = _base("Z-score du prix (écarts-types par rapport à la moyenne mobile)", "z (σ)")
    fig.add_trace(go.Scatter(x=df.index, y=df["z"], name="z-score", line=dict(color=ENCRE, width=1.2)))
    for niveau, nom, coul in [(-entree, "entrée long", VERT), (sortie, "sortie", GRIS), (-sortie, None, GRIS)]:
        fig.add_hline(y=niveau, line_dash="dot", line_color=coul, annotation_text=nom)
    if mode == "long_short":
        fig.add_hline(y=entree, line_dash="dot", line_color=ROUGE, annotation_text="entrée short")
    if stop_z > 0:
        fig.add_hline(y=-stop_z, line_dash="dash", line_color=ROUGE, annotation_text="stop")
    _sep(fig, debut_test)
    return fig


def fig_positions(df: Any, debut_test: Any) -> go.Figure:
    fig = _base("Exposition détenue (multiple du capital ; + long, − short)", "Exposition (× capital)", 300)
    fig.add_trace(go.Scatter(x=df.index, y=df["exposition"], fill="tozeroy", line=dict(color=VERT, shape="hv"),
                             name="Exposition"))
    _sep(fig, debut_test)
    return fig


def fig_capital(df_reglage: Any, df_test: Any, ref_reglage: Any, ref_test: Any, capital: Any, debut_test: Any) -> go.Figure:
    """Courbe nette chaînée : le Test repart de la valeur finale du Réglage (position initiale nulle)."""
    fig = _base("Courbe de capital NETTE (frais et slippage déduits)", "Capital (USD)", 420)
    fin_reglage = df_reglage["capital"].iloc[-1]
    fig.add_trace(go.Scatter(x=df_reglage.index, y=df_reglage["capital"], name="Stratégie — Réglage", line=dict(color=ARDOISE)))
    fig.add_trace(go.Scatter(x=df_test.index, y=df_test["capital"] / capital * fin_reglage,
                             name="Stratégie — Test (hors échantillon)", line=dict(color=ENCRE)))
    if ref_reglage is not None:
        fig.add_trace(go.Scatter(x=ref_reglage.index, y=ref_reglage, name="Achat-conservation (réf.)",
                                 line=dict(color=CLAIR, dash="dot")))
    if ref_test is not None:
        fin_ref = ref_reglage.iloc[-1] if ref_reglage is not None else capital
        fig.add_trace(go.Scatter(x=ref_test.index, y=ref_test / capital * fin_ref, showlegend=False,
                                 line=dict(color=CLAIR, dash="dot")))
    _sep(fig, debut_test)
    return fig


def fig_drawdown(df_reglage: Any, df_test: Any, debut_test: Any) -> go.Figure:
    fig = _base("Drawdown de la courbe de capital nette (perte depuis le plus haut précédent)", "Drawdown (%)", 300)
    for d, nom, c, fond in [(df_reglage, "Réglage", ARDOISE, "rgba(100,116,139,0.18)"), (df_test, "Test", ENCRE, "rgba(17,17,17,0.14)")]:
        fig.add_trace(go.Scatter(x=d.index, y=d["drawdown"] * 100, fill="tozeroy", fillcolor=fond, name=nom, line=dict(color=c, width=1.2)))
    _sep(fig, debut_test)
    return fig


def fig_trades(trades: Any) -> go.Figure:
    fig = _base("Résultat net par transaction clôturée (USD)", "Résultat net (USD)", 320)
    t = trades[trades["statut"] == "clôturée"] if not trades.empty else trades
    if not t.empty:
        fig.add_trace(go.Bar(x=t["date_entree"], y=t["resultat_net"],
                             marker_color=[VERT if v > 0 else ROUGE for v in t["resultat_net"]], name="Résultat net"))
    fig.update_layout(showlegend=False)
    return fig


def fig_regimes(perf: Any) -> go.Figure:
    """Rendement net cumulé par régime (barres grises si moins de 30 jours exposés : statistique fragile)."""
    fig = _base("Rendement net cumulé par régime (régime observé à la clôture précédente)", "Rendement net cumulé (%)", 360)
    fig.update_layout(xaxis_title="Régime : volatilité / tendance", hovermode="closest")
    if not perf.empty:
        couleurs = [(VERT if x > 0 else ROUGE) if f else GRIS for x, f in zip(perf["rendement_net_cumule"], perf["fiable"], strict=True)]
        fig.add_trace(go.Bar(x=perf["regime"], y=perf["rendement_net_cumule"] * 100, marker_color=couleurs,
                             text=[f"{j} j · {e} exposés" for j, e in zip(perf["jours"], perf["jours_exposes"], strict=True)],
                             textposition="outside", name="Rendement net cumulé"))
    fig.update_layout(showlegend=False)
    return fig


def fig_hasard(res: Any) -> go.Figure:
    """Distribution du rendement net des entrées au hasard, avec la stratégie réelle (trait plein) et la médiane (pointillés)."""
    fig = _base("Rendement net : entrées au hasard (même nombre, mêmes durées, mêmes coûts)", "Nombre de tirages", 360)
    fig.update_layout(xaxis_title="Rendement net total sur le Test (%)", hovermode="closest", showlegend=False, bargap=0.04)
    x = res.rendements * 100
    fig.add_trace(go.Histogram(x=x, nbinsx=40, marker_color=CLAIR, name="Tirages au hasard",
                               hovertemplate="%{x:.1f} % : %{y} tirages<extra></extra>"))
    fig.add_vline(x=res.reel_rendement * 100, line_color=ENCRE, line_width=2,
                  annotation_text="Stratégie réelle", annotation_position="top", annotation_font_color=ENCRE)
    fig.add_vline(x=float(np.median(x)), line_color=GRIS, line_dash="dot",
                  annotation_text="Médiane au hasard", annotation_position="top left", annotation_font_color=GRIS)
    return fig


def fig_bootstrap(res: Any) -> go.Figure:
    """Distribution du Sharpe rééchantillonné, avec l'intervalle à 90 % (pointillés) et le zéro (rouge)."""
    fig = _base("Sharpe rééchantillonné par blocs (incertitude d'échantillonnage)", "Nombre de tirages", 340)
    fig.update_layout(xaxis_title="Sharpe annualisé", hovermode="closest", showlegend=False, bargap=0.04)
    fig.add_trace(go.Histogram(x=res.sharpes[~np.isnan(res.sharpes)], nbinsx=40, marker_color=ARDOISE,
                               hovertemplate="Sharpe %{x:.2f} : %{y} tirages<extra></extra>"))
    lo, med, hi = res.sharpe
    for v, nom in ((lo, "5 %"), (hi, "95 %")):
        fig.add_vline(x=v, line_color=ENCRE, line_dash="dot", annotation_text=nom, annotation_font_color=GRIS)
    fig.add_vline(x=0, line_color=ROUGE, line_dash="dash")
    return fig


def fig_wf_barres(tab: Any) -> go.Figure:
    """Rendement par fenêtre de test : réglages réoptimisés, réglages fixes et achat-conservation."""
    fig = _base("Walk-forward : rendement net de chaque fenêtre de test (hors échantillon)", "Rendement net (%)", 380)
    fig.update_layout(xaxis_title="Début de la fenêtre de test", barmode="group", hovermode="x unified")
    x = [t.split(" → ")[0] for t in tab["Test"]]
    for col, nom, c in (("rendement_opt", "Réglage réoptimisé", ENCRE), ("rendement_fixe", "Réglage fixe", ARDOISE),
                        ("rendement_bh", "Achat-conservation", CLAIR)):
        fig.add_trace(go.Bar(x=x, y=tab[col] * 100, name=nom, marker_color=c))
    return fig


def fig_wf_capital(synth: Any, capital: Any) -> go.Figure:
    """Capital chaîné sur l'ensemble des fenêtres de test (base 1)."""
    fig = _base("Walk-forward : capital chaîné hors échantillon (base 1)", "Capital relatif", 360)
    fig.add_trace(go.Scatter(x=synth["opt"]["serie"].index, y=synth["opt"]["serie"].to_numpy(), name="Réglage réoptimisé",
                             line=dict(color=ENCRE, width=1.6)))
    fig.add_trace(go.Scatter(x=synth["fixe"]["serie"].index, y=synth["fixe"]["serie"].to_numpy(), name="Réglage fixe",
                             line=dict(color=ARDOISE, width=1.4)))
    bh = synth["bh"].get("capital")
    if bh is not None:
        fig.add_trace(go.Scatter(x=bh.index, y=(bh / capital).to_numpy(), name="Achat-conservation",
                                 line=dict(color=CLAIR, dash="dot", width=1.4)))
    return fig


# ---------------------------------------------------------------------------------------------------- phase 2 : robustesse
def fig_sensibilite(carte: Any, fenetre_base: Any=None, seuil_base: Any=None) -> go.Figure:
    """Carte de chaleur du Sharpe (Réglage) selon la fenêtre et le seuil d'entrée ; cases grisées si trop peu de transactions."""
    fens = sorted(carte["fenetre"].unique())
    ses = sorted(carte["seuil_entree"].unique())
    z = np.full((len(fens), len(ses)), np.nan)
    txt = [["" for _ in ses] for _ in fens]
    for _, r in carte.iterrows():
        i, j = fens.index(r["fenetre"]), ses.index(r["seuil_entree"])
        if r["fiable"]:
            z[i, j] = r["sharpe"]
        sh = "n/d" if np.isnan(r["sharpe"]) else f"{r['sharpe']:.2f}".replace(".", ",").replace("-", "−")
        txt[i][j] = f"<b>{sh}</b> ({int(r['transactions'])})"
    fig = _base("Sharpe sur le Réglage selon la fenêtre et le seuil d'entrée", "Fenêtre glissante (jours)", 420)
    fig.update_layout(xaxis_title="Seuil d'entrée |z|", hovermode="closest", showlegend=False)
    bornes = float(np.nanmax(np.abs(z))) if np.isfinite(z).any() else 1.0
    fig.add_trace(go.Heatmap(z=z, x=[f"{s:g}".replace(".", ",") for s in ses], y=[str(f) for f in fens], text=txt, texttemplate="%{text}", textfont=dict(size=12, color=ENCRE),
                             colorscale=[[0, ROUGE], [0.5, "#F4F4F0"], [1, VERT]], zmin=-bornes, zmax=bornes, zmid=0, xgap=3, ygap=3,
                             colorbar=dict(title=dict(text="Sharpe"), thickness=12), hoverongaps=False,
                             hovertemplate="Fenêtre %{y} j, seuil %{x}<br>Sharpe %{z:.2f}<extra></extra>"))
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category", autorange="reversed")
    if fenetre_base in fens and seuil_base in ses:
        j, i = ses.index(seuil_base), fens.index(fenetre_base)
        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5, line=dict(color=ENCRE, width=3), xref="x", yref="y")
    return fig


def fig_cout(courbe: Any, cout_courant: Any, eq_zero: Any=None, ref_bh: Any=None) -> go.Figure:
    """Rendement net selon le coût total par unité échangée ; repères : coût courant, rendement nul, achat-conservation."""
    fig = _base("Rendement net selon les coûts de transaction", "Rendement net (%)", 380)
    fig.update_layout(xaxis_title="Coût total par unité échangée : frais + slippage (points de base)", hovermode="x unified")
    fig.add_trace(go.Scatter(x=courbe["cout_bps"], y=courbe["rendement"] * 100, mode="lines+markers", name="Stratégie (Test)",
                             line=dict(color=ENCRE, width=2), marker=dict(size=6),
                             hovertemplate="%{x:.0f} bps : %{y:.1f} %<extra></extra>"))
    fig.add_hline(y=0, line_color=GRIS, line_width=1)
    if ref_bh is not None and ref_bh == ref_bh:
        fig.add_hline(y=ref_bh * 100, line_dash="dot", line_color=ARDOISE, annotation_text="Achat-conservation", annotation_font_color=GRIS)
    fig.add_vline(x=cout_courant, line_dash="dash", line_color=GRIS, annotation_text="Hypothèse courante", annotation_position="top",
                  annotation_font_color=GRIS)
    if eq_zero is not None:
        fig.add_vline(x=eq_zero, line_color=ROUGE, line_dash="dot", annotation_text="Rendement nul", annotation_position="bottom right",
                      annotation_font_color=ROUGE)
    return fig


def fig_executions(tab: Any) -> go.Figure:
    """Rendement net par convention d'exécution, Réglage et Test."""
    fig = _base("Rendement net selon le moment d'exécution", "Rendement net (%)", 360)
    fig.update_layout(xaxis_title="Convention d'exécution", barmode="group", hovermode="x unified")
    for periode, c in (("Réglage", ARDOISE), ("Test", ENCRE)):
        t = tab[tab["Période"] == periode]
        fig.add_trace(go.Bar(x=t["Exécution"], y=t["Rendement net"] * 100, name=periode, marker_color=c,
                             hovertemplate="%{y:.1f} %<extra>" + periode + "</extra>"))
    return fig


def fig_annees(tab: Any) -> go.Figure:
    """Rendement par année civile : stratégie et achat-conservation. Les années de crise du plan (2008, 2020, 2022) sont ombrées."""
    fig = _base("Rendement net par année civile", "Rendement (%)", 380)
    fig.update_layout(xaxis_title="Année", barmode="group", hovermode="x unified")
    x = [str(a) for a in tab["Année"]]
    fig.update_xaxes(type="category")   # sans cela, « 2008 » serait lu comme un nombre et les barres s'écraseraient
    fig.add_trace(go.Bar(x=x, y=tab["Stratégie"] * 100, name="Stratégie (nette)", marker_color=ENCRE))
    fig.add_trace(go.Bar(x=x, y=tab["Achat-conservation"] * 100, name="Achat-conservation", marker_color=CLAIR))
    for an in (2008, 2020, 2022):
        if str(an) in x:
            i = x.index(str(an))
            fig.add_vrect(x0=i - 0.5, x1=i + 0.5, fillcolor="rgba(100,116,139,0.10)", line_width=0, layer="below")
    return fig


def fig_panorama(tab: Any, seuil_bonferroni: Any) -> go.Figure:
    """Valeur p « face au hasard » de chaque actif (échelle logarithmique), avec le seuil de 5 % et celui de Bonferroni."""
    t = tab.dropna(subset=["Valeur p"]).sort_values("Valeur p")
    fig = _base("Valeur p face au hasard, actif par actif (Test)", "Valeur p (échelle logarithmique)", 380)
    fig.update_layout(xaxis_title="Actif (du plus au moins distinguable du hasard)", hovermode="closest", showlegend=False)
    couleurs = [VERT if v < seuil_bonferroni else (ARDOISE if v < 0.05 else CLAIR) for v in t["Valeur p"]]
    fig.add_trace(go.Scatter(x=t["Actif"], y=t["Valeur p"], mode="markers", marker=dict(size=11, color=couleurs, line=dict(color=ENCRE, width=1)),
                             hovertemplate="%{x} : p = %{y:.4f}<extra></extra>"))
    # Sur un axe logarithmique, les annotations de add_hline sont mal placées : on les pose à la main (coordonnée y = log10).
    for y, nom, c, dash, pos in ((0.05, "5 %", GRIS, "dash", "top"), (seuil_bonferroni, "Seuil corrigé (Bonferroni)", VERT, "dot", "bottom")):
        fig.add_hline(y=y, line_dash=dash, line_color=c)
        fig.add_annotation(x=1, xref="paper", xanchor="right", y=float(np.log10(y)), yref="y", yanchor=pos, text=nom, showarrow=False,
                           font=dict(color=c, size=12))
    fig.update_yaxes(type="log", tickvals=[0.001, 0.01, 0.1, 1], ticktext=["0,001", "0,01", "0,1", "1"], range=[-3.3, 0.1])
    return fig


# ---------------------------------------------------------------------------------------------------- phase 3 : diagnostic
def fig_hurst(tab: Any) -> go.Figure:
    """Exposant de Hurst par actif et par période, avec l'intervalle à 95 % obtenu sur des rendements mélangés (marche aléatoire)."""
    fig = _base("Exposant de Hurst, actif par actif", "Exposant de Hurst", 380)
    fig.update_layout(xaxis_title="Actif", hovermode="closest")
    fig.update_xaxes(type="category")
    for periode, couleur, decalage in (("Réglage", ARDOISE, -0.12), ("Test", ENCRE, 0.12)):
        t = tab[tab["Période"] == periode]
        if t.empty:
            continue
        x = [list(tab["Actif"].unique()).index(a) + decalage for a in t["Actif"]]
        fig.add_trace(go.Scatter(
            x=x, y=t["Hurst"], mode="markers", name=periode, marker=dict(size=10, color=couleur),
            error_y=dict(type="data", symmetric=False, array=(t["Hurst haut"] - t["Hurst"]).to_numpy(), arrayminus=(t["Hurst"] - t["Hurst bas"]).to_numpy(),
                         color=couleur, thickness=1.4, width=5),
            customdata=np.column_stack([t["Actif"], t["Hurst bas"], t["Hurst haut"]]),
            hovertemplate="%{customdata[0]} : H = %{y:.3f}<br>marche aléatoire : %{customdata[1]:.3f} à %{customdata[2]:.3f}<extra></extra>"))
    actifs = list(tab["Actif"].unique())
    fig.update_xaxes(type="linear", tickvals=list(range(len(actifs))), ticktext=actifs)
    fig.add_hline(y=0.5, line_dash="dash", line_color=GRIS, annotation_text="0,5 : marche aléatoire", annotation_position="top left", annotation_font_color=GRIS)
    return fig


def fig_evenements(ev: Any, titre_actif: str) -> go.Figure:
    """Excès de rendement (par rapport à tous les jours) selon le nombre de jours écoulés après un franchissement du seuil, des deux côtés."""
    fig = _base(f"{titre_actif} — rendement après un franchissement du seuil, par rapport à un jour quelconque", "Excès de rendement (%)", 380)
    fig.update_layout(xaxis_title="Jours écoulés après le franchissement", hovermode="x unified")
    for col, nom, c in (("Excès après z ≤ −seuil", "Après z ≤ −seuil (le prix a chuté)", VERT), ("Excès après z ≥ +seuil", "Après z ≥ +seuil (le prix a flambé)", ROUGE)):
        if col in ev.columns:
            fig.add_trace(go.Scatter(x=ev["Horizon (jours)"], y=ev[col] * 100, mode="lines+markers", name=nom, line=dict(color=c, width=2),
                                     marker=dict(size=7), hovertemplate="%{x} j : %{y:.2f} %<extra></extra>"))
    fig.add_hline(y=0, line_color=GRIS, line_width=1)
    return fig


def fig_tailles(courbes: dict, capital: float) -> go.Figure:
    """Courbes de capital nettes du Test : taille fixe et cibles de volatilité (même signal, seule la taille change)."""
    fig = _base("Capital net sur le Test selon la taille de position", "Capital (USD)", 400)
    nuances = [ENCRE, ARDOISE, CLAIR, VERT, ROUGE]
    for i, (nom, s) in enumerate(courbes.items()):
        fig.add_trace(go.Scatter(x=s.index, y=s, name=nom, line=dict(color=nuances[i % len(nuances)], width=2.2 if nom == "fixe" else 1.6)))
    fig.add_hline(y=capital, line_color=GRIS, line_width=1)
    return fig


def fig_ecart_paire(spread: Any, debut_test: Any, nom: str) -> go.Figure:
    """Écart log A − β·log B (β estimé sur le Réglage), centré sur sa moyenne du Réglage."""
    fig = _base(f"Écart {nom} (log A − β·log B)", "Écart centré (points de log)", 380)
    centre = spread[spread.index < pd.Timestamp(debut_test)].mean()
    fig.add_trace(go.Scatter(x=spread.index, y=spread - centre, name="Écart", line=dict(color=ENCRE, width=1.4)))
    fig.add_hline(y=0, line_color=GRIS, line_width=1)
    _sep(fig, debut_test)
    return fig


# ---------------------------------------------------------------------------------------------------- phase 4 : explorer les résultats
def _fr(x: float, decimales: int = 1) -> str:
    """Nombre au format français pour les textes de cellule (virgule, vraie marque moins)."""
    return f"{x:.{decimales}f}".replace(".", ",").replace("-", "−")


def fig_transaction(fen: Any, trade: Any, p: Any) -> go.Figure:
    """Zoom sur une transaction : prix, moyenne et bandes (haut), z-score avec seuils (bas), période exposée ombrée."""
    from plotly.subplots import make_subplots
    entree = pd.Timestamp(trade["date_entree"])
    sortie = trade["date_sortie"]
    fin = pd.Timestamp(sortie) if pd.notna(sortie) else fen.index[-1]
    sens = "long" if trade["sens"] == "long" else "short"
    net = trade["rendement_net"]
    titre = (f"Transaction {sens} du {entree.date()} au " + (f"{pd.Timestamp(sortie).date()}" if pd.notna(sortie) else "…(ouverte)")
             + f" : {_fr(net * 100)} % net, {int(trade['jours'])} jours")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.06)
    fig.update_layout(template=TEMPLATE, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", title=titre, height=600,
                      margin=dict(l=10, r=10, t=50, b=10), hovermode="x unified", separators=", ", legend=dict(orientation="h", y=-0.16, yanchor="top"))
    fig.add_trace(go.Scatter(x=fen.index, y=fen["bande_haute"], line=dict(width=0), showlegend=False, hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=fen.index, y=fen["bande_basse"], fill="tonexty", fillcolor="rgba(100,116,139,0.14)", line=dict(width=0),
                             name=f"Bande ±{_fr(p.seuil_entree)} σ"), row=1, col=1)
    fig.add_trace(go.Scatter(x=fen.index, y=fen["moyenne"], name="Moyenne mobile", line=dict(color=ARDOISE, width=1.6)), row=1, col=1)
    fig.add_trace(go.Scatter(x=fen.index, y=fen["prix"], name="Prix ajusté", line=dict(color=ENCRE, width=1.6)), row=1, col=1)
    fig.add_trace(go.Scatter(x=fen.index, y=fen["z"], name="z-score", line=dict(color=ENCRE, width=1.4)), row=2, col=1)
    marques = [(entree, "Entrée (1re barre exposée)", "triangle-up", VERT)]
    if pd.notna(sortie):
        marques.append((pd.Timestamp(sortie), "Sortie (1re barre flat)", "x", ROUGE))
    for date, nom, symbole, couleur in marques:
        if date in fen.index:
            fig.add_trace(go.Scatter(x=[date], y=[fen.loc[date, "prix"]], mode="markers", name=nom,
                                     marker=dict(symbol=symbole, size=12, color=couleur, line=dict(width=1, color=ENCRE))), row=1, col=1)
    fig.add_vrect(x0=entree, x1=fin, fillcolor="rgba(47,111,79,0.10)" if sens == "long" else "rgba(166,61,47,0.10)", line_width=0, layer="below")
    for niveau, c in [(-p.seuil_entree, VERT), (p.seuil_sortie, GRIS), (-p.seuil_sortie, GRIS)] + ([(p.seuil_entree, ROUGE)] if p.mode == "long_short" else []):
        fig.add_hline(y=niveau, line_dash="dot", line_color=c, row=2, col=1)
    if p.stop_z > 0:
        fig.add_hline(y=-p.stop_z, line_dash="dash", line_color=ROUGE, row=2, col=1)
    fig.update_yaxes(title_text="Prix ajusté (USD)", row=1, col=1)
    fig.update_yaxes(title_text="z (σ)", row=2, col=1)
    return fig


def fig_mensuel(rend: Any, jours: Any) -> go.Figure:
    """Carte de chaleur des rendements nets mensuels (années en lignes, mois en colonnes). Le total de l'année est dans l'étiquette de ligne."""
    from .analyse import MOIS
    mois = list(range(1, 13))
    z = rend[mois].to_numpy(dtype=float) * 100
    n = jours[mois].to_numpy(dtype=float)
    txt = [["" if np.isnan(v) else _fr(v) for v in ligne] for ligne in z]
    annees = [f"{a}  ({_fr(rend.loc[a, 'Année'] * 100)} %)" for a in rend.index]
    fig = _base("Rendement net par mois (%)", "Année (total de l'année)", max(260, 38 * len(rend) + 120))
    fig.update_layout(xaxis_title="Mois", hovermode="closest", showlegend=False)
    bornes = float(np.nanmax(np.abs(z))) if np.isfinite(z).any() else 1.0
    fig.add_trace(go.Heatmap(z=z, x=MOIS, y=annees, text=txt, texttemplate="%{text}", textfont=dict(size=12, color=ENCRE), customdata=n,
                             colorscale=[[0, "#E8A89F"], [0.5, "#F4F4F0"], [1, "#9CCBB1"]], zmin=-bornes, zmax=bornes, zmid=0, xgap=3, ygap=3,
                             colorbar=dict(title=dict(text="%"), thickness=12), hoverongaps=False,
                             hovertemplate="%{y}<br>%{x} : %{z:.2f} %<br>%{customdata:.0f} barres<extra></extra>"))
    fig.update_xaxes(type="category", side="top")
    fig.update_yaxes(type="category", autorange="reversed")
    return fig


def fig_sharpe_glissant(s: Any, debut_test: Any, valeur_periode: float | None = None, fenetre: int = 252) -> go.Figure:
    """Sharpe annualisé sur une fenêtre glissante ; trait de référence = Sharpe de la période entière si fourni."""
    fig = _base(f"Sharpe glissant sur {fenetre} jours de bourse", "Sharpe annualisé", 340)
    fig.add_trace(go.Scatter(x=s.index, y=s, name="Sharpe glissant", line=dict(color=ENCRE, width=1.5)))
    fig.add_hline(y=0, line_color=GRIS, line_width=1)
    if valeur_periode is not None and valeur_periode == valeur_periode:
        fig.add_trace(go.Scatter(x=[s.index[0], s.index[-1]], y=[valeur_periode, valeur_periode], mode="lines", name=f"Sharpe de la période : {_fr(valeur_periode, 2)}",
                                 line=dict(color=ARDOISE, dash="dot", width=1.6), hoverinfo="skip"))
    _sep(fig, debut_test)
    return fig


def fig_histogramme_trades(tr: Any) -> go.Figure:
    """Répartition du rendement net des transactions clôturées (barres vertes ≥ 0, rouges < 0)."""
    fig = _base("Répartition du rendement net par transaction clôturée", "Nombre de transactions", 320)
    fig.update_layout(xaxis_title="Rendement net de la transaction (%)", hovermode="closest", showlegend=False)
    t = tr[tr["statut"] == "clôturée"] if not tr.empty else tr
    if t.empty:
        return fig
    x = t["rendement_net"].to_numpy(dtype=float) * 100
    nb = int(np.clip(np.ceil(np.sqrt(len(x))) + 1, 5, 20))
    largeur = max((x.max() - x.min()) / nb, 1e-9)
    bords = np.arange(np.floor(x.min() / largeur) * largeur, x.max() + largeur, largeur)   # 0 est un bord de classe
    compte, bords = np.histogram(x, bins=bords)
    centres = (bords[:-1] + bords[1:]) / 2
    fig.add_trace(go.Bar(x=centres, y=compte, width=np.diff(bords) * 0.92, marker_color=[VERT if c >= 0 else ROUGE for c in centres],
                         customdata=np.column_stack([bords[:-1], bords[1:]]),
                         hovertemplate="De %{customdata[0]:.2f} % à %{customdata[1]:.2f} %<br>%{y} transaction(s)<extra></extra>"))
    fig.add_vline(x=0, line_color=GRIS, line_width=1)
    fig.add_vline(x=float(np.median(x)), line_dash="dot", line_color=ARDOISE, annotation_text=f"Médiane : {_fr(float(np.median(x)))} %",
                  annotation_position="top", annotation_font_color=GRIS)
    return fig


def fig_scenarios(courbes: dict, capital: float) -> go.Figure:
    """Capital net du Test pour le scénario A, le scénario B et l'achat-conservation (même capital de départ)."""
    fig = _base("Capital net sur le Test : scénario A, scénario B et achat-conservation", "Capital (USD)", 380)
    style = {"A": dict(color=ENCRE, width=2.2), "B": dict(color=VERT, width=2.0, dash="dash"), "Achat-conservation": dict(color=CLAIR, width=1.6, dash="dot")}
    for nom, s in courbes.items():
        if s is not None and len(s):
            fig.add_trace(go.Scatter(x=s.index, y=s, name=nom, line=style.get(nom, dict(color=ARDOISE))))
    fig.add_hline(y=capital, line_color=GRIS, line_width=1)
    return fig


def fig_regles(tab: Any) -> go.Figure:
    """Rendement net par règle de signal, Réglage et Test (mêmes hypothèses, seule la mesure de l'écart change)."""
    fig = _base("Rendement net selon la règle de signal", "Rendement net (%)", 360)
    fig.update_layout(xaxis_title="Règle de signal", barmode="group", hovermode="x unified")
    for periode, c in (("Réglage", ARDOISE), ("Test", ENCRE)):
        t = tab[tab["Période"] == periode]
        fig.add_trace(go.Bar(x=t["Règle"], y=t["Rendement net"] * 100, name=periode, marker_color=c,
                             hovertemplate="%{y:.1f} %<extra>" + periode + "</extra>"))
    return fig


def fig_filtres(tab: Any) -> go.Figure:
    """Rendement net par filtre de tendance sur les entrées, Réglage et Test (mêmes hypothèses, seules les entrées autorisées changent)."""
    fig = _base("Rendement net selon le filtre de tendance", "Rendement net (%)", 360)
    fig.update_layout(xaxis_title="Filtre sur les entrées", barmode="group", hovermode="x unified")
    for periode, c in (("Réglage", ARDOISE), ("Test", ENCRE)):
        t = tab[tab["Période"] == periode]
        fig.add_trace(go.Bar(x=t["Filtre"], y=t["Rendement net"] * 100, name=periode, marker_color=c,
                             hovertemplate="%{y:.1f} %<extra>" + periode + "</extra>"))
    return fig


def fig_sorties(tab: Any) -> go.Figure:
    """Rendement net par variante de règle de sortie, Réglage et Test (entrées et coûts identiques)."""
    fig = _base("Rendement net selon la règle de sortie", "Rendement net (%)", 380)
    fig.update_layout(xaxis_title="Variante de sortie", barmode="group", hovermode="x unified")
    for periode, c in (("Réglage", ARDOISE), ("Test", ENCRE)):
        t = tab[tab["Période"] == periode]
        fig.add_trace(go.Bar(x=t["Variante"], y=t["Rendement net"] * 100, name=periode, marker_color=c,
                             hovertemplate="%{y:.1f} %<extra>" + periode + "</extra>"))
    return fig


def fig_coupures(tab: Any) -> go.Figure:
    """Rendement net du Test pour plusieurs dates de coupure, stratégie et achat-conservation sur la MÊME période."""
    fig = _base("Rendement net du Test selon la date de coupure", "Rendement net (%)", 360)
    fig.update_layout(xaxis_title="Part de l'historique réservée au Réglage", barmode="group", hovermode="x unified")
    x = [f"{p * 100:.0f} %" for p in tab["Part Réglage"]]
    fig.update_xaxes(type="category")
    for col, c in (("Rendement net", ENCRE), ("Achat-conservation", ARDOISE)):
        fig.add_trace(go.Bar(x=x, y=tab[col] * 100, name="Stratégie" if col == "Rendement net" else col, marker_color=c,
                             hovertemplate="%{y:.1f} %<extra></extra>"))
    return fig


def fig_ordre(res: Any) -> go.Figure:
    """Perte maximale (à la clôture des transactions) pour des ordres aléatoires des mêmes transactions ; la perte observée est en trait plein."""
    fig = _base("Perte maximale si les mêmes transactions arrivaient dans un autre ordre", "Nombre de tirages", 340)
    fig.update_layout(xaxis_title="Perte maximale à la clôture des transactions (%)", hovermode="closest", showlegend=False, bargap=0.04)
    fig.add_trace(go.Histogram(x=res.pertes * 100, nbinsx=40, marker_color=ARDOISE, hovertemplate="%{x:.1f} % : %{y} tirages<extra></extra>"))
    fig.add_vline(x=res.perte_observee * 100, line_color=ENCRE, annotation_text="ordre réel", annotation_font_color=GRIS)
    return fig


def fig_pires_jours(tab: Any) -> go.Figure:
    """Les pires jours de l'actif : rendement de l'actif et rendement net de la stratégie le même jour."""
    fig = _base("Les pires jours de l'actif et ce que faisait la stratégie", "Rendement du jour (%)", 360)
    fig.update_layout(xaxis_title="Jour (du plus mauvais au moins mauvais)", barmode="group", hovermode="x unified")
    x = [d.strftime("%d/%m/%Y") for d in tab["Date"]]
    fig.update_xaxes(type="category")
    for col, nom, c in (("Rendement de l'actif", "Actif", ARDOISE), ("Rendement net de la stratégie", "Stratégie (nette)", ENCRE)):
        fig.add_trace(go.Bar(x=x, y=tab[col] * 100, name=nom, marker_color=c, hovertemplate="%{y:.2f} %<extra>" + nom + "</extra>"))
    return fig


def fig_portefeuille(capital: Any) -> go.Figure:
    """Capital du portefeuille équipondéré (stratégie et achat-conservation) sur la période Test commune."""
    fig = _base("Portefeuille équipondéré : stratégie et achat-conservation", "Capital (USD)", 380)
    fig.update_layout(hovermode="x unified")
    for col, c, dash in (("Portefeuille de la stratégie", ENCRE, "solid"), ("Portefeuille achat-conservation", ARDOISE, "dot")):
        fig.add_trace(go.Scatter(x=capital.index, y=capital[col], name=col, mode="lines", line=dict(color=c, width=2, dash=dash)))
    return fig


def fig_cout_variable(tab: Any) -> go.Figure:
    """Rendement net du Test selon le facteur de volatilité du coût d'exécution (le facteur 0 est le modèle de base)."""
    fig = _base("Rendement net quand le coût dépend de la volatilité", "Rendement net (%)", 340)
    fig.update_layout(xaxis_title="Facteur de volatilité (coût supplémentaire = facteur × volatilité quotidienne)", hovermode="x unified")
    x = [f"{f:g}".replace(".", ",") for f in tab["Facteur de volatilité"]]
    fig.update_xaxes(type="category")
    fig.add_trace(go.Bar(x=x, y=tab["Rendement net"] * 100, marker_color=ENCRE,
                         customdata=tab["Coût moyen (bps)"], hovertemplate="%{y:.1f} % — coût moyen %{customdata:.1f} bps<extra></extra>"))
    return fig
