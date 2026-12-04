"""Figures Plotly (étape 5). Aucune logique de calcul ici : uniquement de la mise en forme."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

BLEU, ORANGE, VERT, ROUGE, GRIS = "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#7f7f7f"


def _base(titre: str, yaxis: str, hauteur: int = 380) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(title=titre, height=hauteur, margin=dict(l=10, r=10, t=50, b=10), hovermode="x unified", separators=", ",
                      yaxis_title=yaxis, xaxis_title="Date (jour de bourse)",
                      legend=dict(orientation="h", y=-0.2))
    return fig


def _sep(fig: go.Figure, debut_test) -> None:
    """Trait vertical Réglage | Test."""
    if debut_test is not None:
        fig.add_vline(x=pd.Timestamp(debut_test), line_dash="dash", line_color=GRIS,
                      annotation_text="Réglage | Test", annotation_position="top left")


def fig_prix(df, trades, debut_test, k, ticker) -> go.Figure:
    fig = _base(f"{ticker} — prix ajusté, moyenne mobile et bandes de Bollinger (±{k} σ)", "Prix ajusté (USD)", 460)
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_haute"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_basse"], fill="tonexty", fillcolor="rgba(31,119,180,0.12)",
                             line=dict(width=0), name=f"Bande ±{k} σ"))
    fig.add_trace(go.Scatter(x=df.index, y=df["moyenne"], name="Moyenne mobile", line=dict(color=ORANGE, width=1.5)))
    fig.add_trace(go.Scatter(x=df.index, y=df["prix"], name="Prix ajusté", line=dict(color=BLEU, width=1.4)))
    _marqueurs(fig, df, trades)
    _sep(fig, debut_test)
    return fig


def _marqueurs(fig, df, trades) -> None:
    if trades is None or trades.empty:
        return
    e = trades[trades["date_entree"].isin(df.index)]
    fig.add_trace(go.Scatter(x=e["date_entree"], y=df.loc[e["date_entree"], "prix"], mode="markers",
                             name="Entrée (1re barre exposée)",
                             marker=dict(symbol="triangle-up", size=9, color=VERT)))
    s = trades[trades["date_sortie"].notna() & trades["date_sortie"].isin(df.index)]
    fig.add_trace(go.Scatter(x=s["date_sortie"], y=df.loc[s["date_sortie"], "prix"], mode="markers",
                             name="Sortie (1re barre flat)", marker=dict(symbol="x", size=8, color=ROUGE)))


def fig_z(df, entree, sortie, stop_z, debut_test, mode) -> go.Figure:
    fig = _base("Z-score du prix (écarts-types par rapport à la moyenne mobile)", "z (σ)")
    fig.add_trace(go.Scatter(x=df.index, y=df["z"], name="z-score", line=dict(color=BLEU, width=1.2)))
    for niveau, nom, coul in [(-entree, "entrée long", VERT), (sortie, "sortie", GRIS), (-sortie, None, GRIS)]:
        fig.add_hline(y=niveau, line_dash="dot", line_color=coul, annotation_text=nom)
    if mode == "long_short":
        fig.add_hline(y=entree, line_dash="dot", line_color=ROUGE, annotation_text="entrée short")
    if stop_z > 0:
        fig.add_hline(y=-stop_z, line_dash="dash", line_color=ROUGE, annotation_text="stop")
    _sep(fig, debut_test)
    return fig


def fig_positions(df, debut_test) -> go.Figure:
    fig = _base("Exposition détenue (multiple du capital ; + long, − short)", "Exposition (× capital)", 300)
    fig.add_trace(go.Scatter(x=df.index, y=df["exposition"], fill="tozeroy", line=dict(color=VERT, shape="hv"),
                             name="Exposition"))
    _sep(fig, debut_test)
    return fig


def fig_capital(df_reglage, df_test, ref_reglage, ref_test, capital, debut_test) -> go.Figure:
    """Courbe nette chaînée : le Test repart de la valeur finale du Réglage (position initiale nulle)."""
    fig = _base("Courbe de capital NETTE (frais et slippage déduits)", "Capital (USD)", 420)
    fin_reglage = df_reglage["capital"].iloc[-1]
    fig.add_trace(go.Scatter(x=df_reglage.index, y=df_reglage["capital"], name="Stratégie — Réglage", line=dict(color=BLEU)))
    fig.add_trace(go.Scatter(x=df_test.index, y=df_test["capital"] / capital * fin_reglage,
                             name="Stratégie — Test (hors échantillon)", line=dict(color=ORANGE)))
    if ref_reglage is not None:
        fig.add_trace(go.Scatter(x=ref_reglage.index, y=ref_reglage, name="Achat-conservation (réf.)",
                                 line=dict(color=GRIS, dash="dot")))
    if ref_test is not None:
        fin_ref = ref_reglage.iloc[-1] if ref_reglage is not None else capital
        fig.add_trace(go.Scatter(x=ref_test.index, y=ref_test / capital * fin_ref, showlegend=False,
                                 line=dict(color=GRIS, dash="dot")))
    _sep(fig, debut_test)
    return fig


def fig_drawdown(df_reglage, df_test, debut_test) -> go.Figure:
    fig = _base("Drawdown de la courbe de capital nette (perte depuis le plus haut précédent)", "Drawdown (%)", 300)
    for d, nom, c in [(df_reglage, "Réglage", BLEU), (df_test, "Test", ORANGE)]:
        fig.add_trace(go.Scatter(x=d.index, y=d["drawdown"] * 100, fill="tozeroy", name=nom, line=dict(color=c)))
    _sep(fig, debut_test)
    return fig


def fig_trades(trades) -> go.Figure:
    fig = _base("Résultat net par transaction clôturée (USD)", "Résultat net (USD)", 320)
    t = trades[trades["statut"] == "clôturée"] if not trades.empty else trades
    if not t.empty:
        fig.add_trace(go.Bar(x=t["date_entree"], y=t["resultat_net"],
                             marker_color=[VERT if v > 0 else ROUGE for v in t["resultat_net"]], name="Résultat net"))
    fig.update_layout(showlegend=False)
    return fig


def fig_regimes(perf) -> go.Figure:
    """Rendement net cumulé par régime (barres grises si moins de 30 jours exposés : statistique fragile)."""
    fig = _base("Rendement net cumulé par régime (régime observé à la clôture précédente)", "Rendement net cumulé (%)", 360)
    fig.update_layout(xaxis_title="Régime : volatilité / tendance", hovermode="closest")
    if not perf.empty:
        couleurs = [(VERT if x > 0 else ROUGE) if f else GRIS for x, f in zip(perf["rendement_net_cumule"], perf["fiable"])]
        fig.add_trace(go.Bar(x=perf["regime"], y=perf["rendement_net_cumule"] * 100, marker_color=couleurs,
                             text=[f"{j} j · {e} exposés" for j, e in zip(perf["jours"], perf["jours_exposes"])],
                             textposition="outside", name="Rendement net cumulé"))
    fig.update_layout(showlegend=False)
    return fig
