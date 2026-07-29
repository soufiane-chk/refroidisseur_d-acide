# -*- coding: utf-8 -*-

"""
Panneau d'alertes et de recommandations -- basé sur l'AMDEC réelle
fournie par l'encadrant de stage (voir components/amdec_knowledge.py),
pas sur des règles inventées.
"""

import streamlit as st
from .amdec_knowledge import (
    MAPPING_VARIABLE_AMDEC, meilleure_correspondance_amdec, niveau_urgence,
)

FEATURES = list(MAPPING_VARIABLE_AMDEC.keys())


def variable_la_plus_deviante(ligne, features, moyennes, ecarts_types):
    """Retourne la variable SCADA dont le z-score est le plus élevé pour
    cette ligne -- calcul réel, pas une estimation."""
    meilleur_z, meilleure_col = 0, features[0]
    for col in features:
        if ecarts_types[col] == 0 or ecarts_types[col] != ecarts_types[col]:
            continue
        z = abs((ligne[col] - moyennes[col]) / ecarts_types[col])
        if z > meilleur_z:
            meilleur_z, meilleure_col = z, col
    return meilleure_col


def afficher_panneau_alertes(df_anomalies, features, moyennes, ecarts_types, n_max=8):
    if len(df_anomalies) == 0:
        st.success("✅ Aucune anomalie récente sur la période sélectionnée.")
        return

    for _, ligne in df_anomalies.sort_values("TIME", ascending=False).head(n_max).iterrows():
        col_deviante = variable_la_plus_deviante(ligne, features, moyennes, ecarts_types)
        correspondance = meilleure_correspondance_amdec(col_deviante)

        if correspondance is None:
            action = "Vérifier manuellement -- aucune correspondance AMDEC directe"
            urgence, criticite, sous_equipement = "À évaluer", 0, "Non identifié"
        else:
            action = correspondance["action_corrective"]
            criticite = correspondance["C"]
            urgence = niveau_urgence(criticite)
            sous_equipement = correspondance["sous_equipement"]

        gravite_if = ligne.get("score_anomalie_brut", 0)
        if urgence == "Haute":
            classe, icone = "alerte-rouge", "🔴"
        elif urgence == "Moyenne":
            classe, icone = "alerte-orange", "🟠"
        else:
            classe, icone = "alerte-vert", "🟡"

        st.markdown(f"""
        <div class="alerte-ligne {classe}">
            <div style="display:flex; justify-content:space-between;">
                <b>{icone} {sous_equipement} — {action}</b>
                <span style="color:#8B95A5; font-size:0.78rem;">{ligne['TIME']}</span>
            </div>
            <div style="font-size:0.8rem; color:#8B95A5; margin-top:0.2rem;">
                Variable en cause : <b>{col_deviante}</b> ·
                Criticité AMDEC : <b>{criticite}</b> ·
                Urgence : <b>{urgence}</b> ·
                Score d'isolement : {gravite_if:.3f}
            </div>
        </div>
        """, unsafe_allow_html=True)
