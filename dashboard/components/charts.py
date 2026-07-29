# -*- coding: utf-8 -*-

"""
Composants graphiques : séries temporelles, heatmap de corrélation,
distributions, contribution des variables (remplace SHAP -- ici c'est un
calcul réel basé sur l'écart-type, pas une valeur inventée).
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from . import styles as S


MISE_EN_PAGE_SOMBRE = dict(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color=S.TEXTE_PRIMAIRE, size=11, family="Plus Jakarta Sans"),
    xaxis=dict(gridcolor="rgba(0, 135, 81, 0.08)", zerolinecolor="rgba(0, 135, 81, 0.08)",
               tickfont=dict(color=S.TEXTE_MUTED, size=9)),
    yaxis=dict(gridcolor="rgba(0, 135, 81, 0.08)", zerolinecolor="rgba(0, 135, 81, 0.08)",
               tickfont=dict(color=S.TEXTE_MUTED, size=9)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                bgcolor="rgba(0,0,0,0)", font=dict(color=S.TEXTE_MUTED)),
    margin=dict(l=10, r=10, t=10, b=10),
)


def serie_temporelle_principale(df, afficher_arrets=True, hauteur=380):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["TIME"], y=df["delta_t_propre"], mode="lines",
        name="Delta T (nettoyé)", line=dict(color=S.OCP_VERT, width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=df["TIME"], y=df["tendance_encrassement"], mode="lines",
        name="Tendance (7 jours)", line=dict(color=S.OCP_OR, width=3),
    ))
    if afficher_arrets and "periode_arret_connu" in df.columns:
        blocs = df[df["periode_arret_connu"]]
        if len(blocs) > 0:
            bloc_id = (blocs["periode_arret_connu"] != blocs["periode_arret_connu"].shift()).cumsum()
            for _, grp in blocs.groupby(bloc_id):
                fig.add_vrect(x0=grp["TIME"].min(), x1=grp["TIME"].max(),
                              fillcolor="rgba(11, 34, 22, 0.05)", line_width=0)
    fig.update_layout(height=hauteur, hovermode="x unified", **MISE_EN_PAGE_SOMBRE)
    return fig


def graphique_anomalies(df, hauteur=380):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["TIME"], y=df["delta_t_propre"], mode="lines",
        name="Delta T", line=dict(color=S.OCP_VERT, width=1.2),
    ))
    anomalies = df[df["anomalie"] == 1]
    fig.add_trace(go.Scatter(
        x=anomalies["TIME"], y=anomalies["delta_t_propre"], mode="markers",
        name="Anomalie détectée",
        marker=dict(color=S.ROUGE, size=7, line=dict(color="white", width=0.5)),
    ))
    fig.update_layout(height=hauteur, hovermode="x unified", **MISE_EN_PAGE_SOMBRE)
    return fig


def contribution_variables(df, features, hauteur=340):
    """
    Remplace SHAP : pour chaque anomalie détectée, on calcule de combien
    d'écarts-types chaque variable s'écarte de sa moyenne normale, puis
    on moyenne ça sur toutes les anomalies. C'est un calcul réel basé sur
    tes données (pas une estimation inventée), qui donne une idée de
    quelles variables "expliquent" le plus les anomalies détectées.
    """
    normal = df[df["anomalie"] == 0]
    anomal = df[df["anomalie"] == 1]

    contributions = {}
    for col in features:
        moyenne = normal[col].mean()
        ecart_type = normal[col].std()
        if ecart_type == 0 or pd.isna(ecart_type):
            contributions[col] = 0
            continue
        z_moyen = ((anomal[col] - moyenne) / ecart_type).abs().mean()
        contributions[col] = z_moyen if pd.notna(z_moyen) else 0

    contrib_df = pd.DataFrame({
        "variable": list(contributions.keys()),
        "contribution": list(contributions.values()),
    }).sort_values("contribution", ascending=True)

    fig = go.Figure(go.Bar(
        x=contrib_df["contribution"], y=contrib_df["variable"], orientation="h",
        marker=dict(
            color=S.OCP_VERT,
            line=dict(color=S.TEXTE_PRIMAIRE, width=0.5)
        ),
    ))
    fig.update_layout(
        height=hauteur, xaxis_title="Écart-type moyen lors des anomalies",
        **MISE_EN_PAGE_SOMBRE,
    )
    return fig


def distribution(df, colonne, hauteur=300):
    fig = px.histogram(df.dropna(subset=[colonne]), x=colonne, nbins=40,
                        color_discrete_sequence=[S.OCP_VERT])
    fig.update_layout(height=hauteur, **MISE_EN_PAGE_SOMBRE)
    return fig


def graphique_rul(df_rul, taux_mensuel, seuil=30.0, hauteur=450):
    """Delta T quotidien + tendance linéaire de dégradation + seuil critique."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_rul["date"], y=df_rul["delta_t_moyen"],
        mode="markers", name="Delta T quotidien",
        marker=dict(color=S.BLEU, size=4, opacity=0.5),
    ))
    fig.add_trace(go.Scatter(
        x=df_rul["date"], y=df_rul["tendance_lineaire"],
        mode="lines", name=f"Tendance ({taux_mensuel:.2f} °C/mois)",
        line=dict(color=S.ROUGE, width=2.5),
    ))
    fig.add_hline(y=seuil, line_dash="dash", line_color=S.ORANGE,
                  annotation_text=f"Seuil critique ({seuil}°C)")
    fig.update_layout(
        title="Évolution du Delta T et tendance de dégradation",
        height=hauteur, hovermode="x unified", **MISE_EN_PAGE_SOMBRE,
    )
    return fig


def repartition_statut(n_normal, n_surveiller, n_attention, hauteur=300):
    fig = go.Figure(data=[go.Pie(
        labels=["Normal", "À surveiller", "Attention"],
        values=[n_normal, n_surveiller, n_attention],
        marker=dict(colors=[S.VERT, S.ORANGE, S.ROUGE]),
        hole=0.6, textfont=dict(color="white"),
    )])
    fig.update_layout(height=hauteur, showlegend=True, **MISE_EN_PAGE_SOMBRE)
    return fig

