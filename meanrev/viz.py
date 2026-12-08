"""Figures Plotly (étape 5). Aucune logique de calcul ici : uniquement de la mise en forme."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

# Palette monochrome (encre / ardoise) ; le vert et le rouge, sourds, ne servent qu'au sens gain/perte et entrée/sortie.
ENCRE, ARDOISE, CLAIR, VERT, ROUGE, GRIS = "#111111", "#64748B", "#A3ADBA", "#2F6F4F", "#A63D2F", "#4A4A4A"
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


def _sep(fig: go.Figure, debut_test) -> None:
    """Trait vertical Réglage | Test."""
    if debut_test is not None:
        fig.add_vline(x=pd.Timestamp(debut_test), line_dash="dash", line_color=GRIS,
                      annotation_text="Réglage | Test", annotation_position="top left",
                      annotation_font_color=GRIS)


def fig_prix(df, trades, debut_test, k, ticker) -> go.Figure:
    fig = _base(f"{ticker} — prix ajusté, moyenne mobile et bandes de Bollinger (±{k} σ)", "Prix ajusté (USD)", 460)
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_haute"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=df.index, y=df["bande_basse"], fill="tonexty", fillcolor="rgba(100,116,139,0.14)",
                             line=dict(width=0), name=f"Bande ±{k} σ"))
    fig.add_trace(go.Scatter(x=df.index, y=df["moyenne"], name="Moyenne mobile", line=dict(color=ARDOISE, width=1.6)))
    fig.add_trace(go.Scatter(x=df.index, y=df["prix"], name="Prix ajusté", line=dict(color=ENCRE, width=1.4)))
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
    fig.add_trace(go.Scatter(x=df.index, y=df["z"], name="z-score", line=dict(color=ENCRE, width=1.2)))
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


def fig_drawdown(df_reglage, df_test, debut_test) -> go.Figure:
    fig = _base("Drawdown de la courbe de capital nette (perte depuis le plus haut précédent)", "Drawdown (%)", 300)
    for d, nom, c, fond in [(df_reglage, "Réglage", ARDOISE, "rgba(100,116,139,0.18)"), (df_test, "Test", ENCRE, "rgba(17,17,17,0.14)")]:
        fig.add_trace(go.Scatter(x=d.index, y=d["drawdown"] * 100, fill="tozeroy", fillcolor=fond, name=nom, line=dict(color=c, width=1.2)))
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


def fig_hasard(res) -> go.Figure:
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


def fig_bootstrap(res) -> go.Figure:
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


def fig_wf_barres(tab) -> go.Figure:
    """Rendement par fenêtre de test : réglages réoptimisés, réglages fixes et achat-conservation."""
    fig = _base("Walk-forward : rendement net de chaque fenêtre de test (hors échantillon)", "Rendement net (%)", 380)
    fig.update_layout(xaxis_title="Début de la fenêtre de test", barmode="group", hovermode="x unified")
    x = [t.split(" → ")[0] for t in tab["Test"]]
    for col, nom, c in (("rendement_opt", "Réglage réoptimisé", ENCRE), ("rendement_fixe", "Réglage fixe", ARDOISE),
                        ("rendement_bh", "Achat-conservation", CLAIR)):
        fig.add_trace(go.Bar(x=x, y=tab[col] * 100, name=nom, marker_color=c))
    return fig


def fig_wf_capital(synth, capital) -> go.Figure:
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
