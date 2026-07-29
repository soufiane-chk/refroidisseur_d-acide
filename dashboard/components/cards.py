# -*- coding: utf-8 -*-

"""
Composants : cartes KPI, jauges circulaires, barres de progression.
"""

import streamlit as st
import plotly.graph_objects as go
from . import styles as S


def carte_kpi(icone, label, valeur, unite="", couleur=S.BLEU, sous_texte=None,
               pourcentage_barre=None):
    barre_html = ""
    if pourcentage_barre is not None:
        pct = max(0, min(100, pourcentage_barre))
        barre_html = f'<div class="barre-fond"><div class="barre-remplissage" style="width:{pct}%; background:{couleur};"></div></div>'
    sous_html = f'<div class="kpi-label" style="margin-top:0.3rem;">{sous_texte}</div>' if sous_texte else ""

    html_content = f'<div class="carte"><div class="kpi-icone">{icone}</div><div class="kpi-label">{label}</div><div class="kpi-valeur">{valeur} <span class="kpi-unite">{unite}</span></div>{barre_html}{sous_html}</div>'
    st.markdown(html_content, unsafe_allow_html=True)


def jauge(valeur, titre, seuils=(40, 70), couleur_barre=S.BLEU, hauteur=230):
    bas, haut = seuils
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=valeur,
        title={"text": titre, "font": {"size": 13, "color": S.TEXTE_MUTED}},
        number={"font": {"size": 30, "color": S.TEXTE_PRIMAIRE}},
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor=S.TEXTE_MUTED, tickfont=dict(color=S.TEXTE_MUTED, size=9)),
            bar=dict(color=couleur_barre, thickness=0.28),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            steps=[
                dict(range=[0, bas], color="rgba(239,68,68,0.18)"),
                dict(range=[bas, haut], color="rgba(245,158,11,0.18)"),
                dict(range=[haut, 100], color="rgba(16,185,129,0.18)"),
            ],
        ),
    ))
    fig.update_layout(
        height=hauteur, margin=dict(l=20, r=20, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)", font=dict(color=S.TEXTE_PRIMAIRE),
    )
    return fig


def badge_statut(score, seuils=(40, 70)):
    bas, haut = seuils
    if score >= haut:
        return '<span class="badge badge-vert">🟢 Fonctionnement normal</span>'
    elif score >= bas:
        return '<span class="badge badge-orange">🟠 À surveiller</span>'
    else:
        return '<span class="badge badge-rouge">🔴 Attention requise</span>'
