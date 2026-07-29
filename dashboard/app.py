# -*- coding: utf-8 -*-

"""
DASHBOARD IA — MAINTENANCE PRÉDICTIVE DU REFROIDISSEUR SULFURIQUE
OCP Safi — Direction des Systèmes d'Information

Lancer avec :  python -m streamlit run dashboard/app.py

Prérequis (à exécuter avant, dans l'ordre) :
    python src/01_nettoyage.py
    python src/02_eda_et_anomalies.py
    python src/03_comparaison_modeles.py
    python src/04_enrichissement_amdec.py
"""

import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import streamlit as st

from components import styles as S
from components.cards import carte_kpi, jauge, badge_statut
from components.charts import (
    serie_temporelle_principale, graphique_anomalies,
    contribution_variables, distribution, repartition_statut, graphique_rul,
)
from components.alerts import FEATURES, afficher_panneau_alertes, variable_la_plus_deviante
from components.amdec_knowledge import (
    AMDEC_TABLE, MODES_NON_COUVERTS_PAR_CAPTEURS,
    meilleure_correspondance_amdec, niveau_urgence
)

# ------------------------------------------------------------------
# CONFIGURATION PAGE + STYLE
# ------------------------------------------------------------------
st.set_page_config(
    page_title="OCP Safi — IA Maintenance Prédictive",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(S.css(), unsafe_allow_html=True)

# ------------------------------------------------------------------
# CHARGEMENT DES DONNÉES
# ------------------------------------------------------------------
@st.cache_data
def charger_donnees():
    df = pd.read_excel("outputs/data_avec_anomalies.xlsx")
    df["TIME"] = pd.to_datetime(df["TIME"])
    # Filtrer entre 01/01/2024 et 28/02/2025 (borne haute EXCLUSIVE sur le jour
    # suivant : "<= 2025-02-28" serait interprété comme 2025-02-28 00:00:00 et
    # tronquerait silencieusement les dernières heures de données de ce jour-là)
    borne_haute = pd.Timestamp("2025-02-28") + pd.Timedelta(days=1)
    df = df[(df["TIME"] >= pd.to_datetime("2024-01-01")) & (df["TIME"] < borne_haute)]
    return df

@st.cache_data
def charger_comparaison():
    try:
        df = pd.read_excel("outputs/data_comparaison_modeles.xlsx")
        df["TIME"] = pd.to_datetime(df["TIME"])
        return df
    except FileNotFoundError:
        return None

@st.cache_data
def charger_amdec():
    try:
        df = pd.read_excel("outputs/data_anomalies_amdec.xlsx")
        df["TIME"] = pd.to_datetime(df["TIME"])
        return df
    except FileNotFoundError:
        return None

@st.cache_data
def charger_rul():
    try:
        return pd.read_excel("outputs/rul_resultats.xlsx")
    except FileNotFoundError:
        return None

# Chargement initial
try:
    df = charger_donnees()
except FileNotFoundError:
    st.error(
        "Fichier `outputs/data_avec_anomalies.xlsx` introuvable. "
        "Exécute d'abord `python src/01_nettoyage.py` puis "
        "`python src/02_eda_et_anomalies.py`."
    )
    st.stop()

df_comp = charger_comparaison()
df_amdec = charger_amdec()
df_rul = charger_rul()

# ------------------------------------------------------------------
# INITIALISATION DE LA SESSION STATE
# ------------------------------------------------------------------
if "page" not in st.session_state:
    st.session_state.page = "Vue d'ensemble"
if "current_index" not in st.session_state:
    st.session_state.current_index = 0
if "mode_simulation" not in st.session_state:
    st.session_state.mode_simulation = False
if "intervalle" not in st.session_state:
    st.session_state.intervalle = 3
if "seuil_alerte_bas" not in st.session_state:
    st.session_state.seuil_alerte_bas = 40
if "seuil_alerte_haut" not in st.session_state:
    st.session_state.seuil_alerte_haut = 70

# ------------------------------------------------------------------
# SIDEBAR MODERNE
# ------------------------------------------------------------------
with st.sidebar:
    # Header
    st.markdown("""
    <div class="sidebar-header">
        <div class="sidebar-header-logo-wrapper">
            <div class="sidebar-header-logo">
                <span style="font-size:28px;">🏭</span>
            </div>
            <div>
                <div class="sidebar-header-title">OCP Safi</div>
                <div class="sidebar-header-subtitle">Maintenance Prédictive IA</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Navigation
    st.markdown('<div class="sidebar-section-title">Navigation</div>', unsafe_allow_html=True)
    pages_nav = [
        ("🏠", "Vue d'ensemble"),
        ("🚨", "Anomalies & Alertes"),
        ("🔧", "AMDEC & Criticité"),
        ("📈", "Comparaison de modèles"),
        ("📉", "Dégradation & RUL"),
        ("📄", "Données brutes"),
    ]
    for icon, page_name in pages_nav:
        is_active = st.session_state.page == page_name
        if st.button(f"{icon} {page_name}", key=f"nav_{page_name}", use_container_width=True):
            st.session_state.page = page_name
            st.rerun()
        if is_active:
            st.markdown(f"""
            <style>
                [data-testid="stButton"]:has(> button[kind="secondary"][key="nav_{page_name}"]) {{
                    margin-bottom: 4px;
                }}
                [data-testid="stButton"] > button[kind="secondary"][key="nav_{page_name}"] {{
                    background: {S.OCP_VERT_DEGRADE} !important;
                    color: #ffffff !important;
                    border: 1px solid rgba(255,255,255,0.15) !important;
                    box-shadow: 0 8px 24px rgba(0,135,81,0.25) !important;
                    padding: 14px 22px !important;
                }}
                [data-testid="stButton"] > button[kind="secondary"][key="nav_{page_name}"]::before {{
                    opacity: 1 !important;
                    height: 100% !important;
                }}
                [data-testid="stButton"] > button[kind="secondary"][key="nav_{page_name}"]:hover {{
                    background: {S.OCP_VERT_DEGRADE_HOVER} !important;
                    transform: translateY(-2px) translateX(6px) !important;
                    box-shadow: 0 12px 30px rgba(0,135,81,0.3) !important;
                }}
            </style>
            """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Contrôles Simulation
    st.markdown('<div class="sidebar-section-title">⚡ Simulation Temps Réel</div>', unsafe_allow_html=True)
    st.session_state.mode_simulation = st.toggle("Activer la simulation", value=st.session_state.mode_simulation)
    if st.session_state.mode_simulation:
        st.session_state.intervalle = st.slider("Intervalle (secondes)", 1, 10, value=st.session_state.intervalle)

    # Curseur pour avancer manuellement
    st.markdown('<div class="sidebar-section-title">📍 Position dans le temps</div>', unsafe_allow_html=True)
    st.session_state.current_index = st.slider(
        "Index dans les données",
        0,
        len(df)-1,
        value=st.session_state.current_index,
        label_visibility="collapsed"
    )

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # Paramètres Alertes
    st.markdown('<div class="sidebar-section-title">⚙️ Paramètres Alertes</div>', unsafe_allow_html=True)
    st.session_state.seuil_alerte_bas, st.session_state.seuil_alerte_haut = st.slider(
        "Seuils score de santé",
        0, 100,
        value=(st.session_state.seuil_alerte_bas, st.session_state.seuil_alerte_haut)
    )

    st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # État système
    st.markdown('<div class="sidebar-section-title">📊 État Système</div>', unsafe_allow_html=True)
    current_data = df.iloc[st.session_state.current_index]
    score_sante = current_data["score_sante"]
    badge_html = badge_statut(score_sante, (st.session_state.seuil_alerte_bas, st.session_state.seuil_alerte_haut))
    sidebar_html = f'<div class="carte" style="margin:0 12px 12px 12px; padding:16px 18px;"><div style="font-size:11px; color:#94a3b8; text-transform:uppercase; letter-spacing:0.6px; font-weight:800; margin-bottom:6px;">Dernière donnée</div><div style="font-weight:800; font-size:16px;">{current_data["TIME"].strftime("%d/%m/%Y %H:%M")}</div><div style="margin-top:16px;"><div style="font-size:11px; color:#94a3b8; text-transform:uppercase; letter-spacing:0.6px; font-weight:800; margin-bottom:6px;">Score de santé</div><div style="display:flex; align-items:center; gap:8px; margin-bottom:10px;"><span style="font-weight:900; font-size:34px; color:#0f172a;">{score_sante:.0f}</span><span style="font-size:16px; color:#94a3b8; font-weight:600;">/100</span></div>{badge_html}</div></div>'
    st.markdown(sidebar_html, unsafe_allow_html=True)


# ------------------------------------------------------------------
# DONNÉES FILTRÉES JUSQU'À L'INDEX COURANT
# ------------------------------------------------------------------
df_f = df.iloc[:st.session_state.current_index+1].copy()
df_f_valide = df_f.dropna(subset=["delta_t_propre"])
derniere = df_f_valide.iloc[-1] if len(df_f_valide) > 0 else df_f.iloc[-1]

normal_ref = df_f[df_f["anomalie"] == 0]
if len(normal_ref) > 0:
    moyennes = {c: normal_ref[c].mean() for c in FEATURES}
    ecarts_types = {c: normal_ref[c].std() for c in FEATURES}
else:
    moyennes = {c: 0 for c in FEATURES}
    ecarts_types = {c: 1 for c in FEATURES}

# ------------------------------------------------------------------
# EN-TÊTE
# ------------------------------------------------------------------
maintenant = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
st.markdown(f"""
<div class="entete-app">
    <h1>🤖 Dashboard IA — Maintenance Prédictive</h1>
    <div class="sous-titre">Surveillance du refroidisseur sulfurique - OCP Safi</div>
    <div class="entete-meta">
        <div class="entete-meta-item">🏭 Site : <b>OCP Safi</b></div>
        <div class="entete-meta-item">⚙️ Équipement : <b>Refroidisseur sulfurique</b></div>
        <div class="entete-meta-item">📅 Heure système : <b>{maintenant}</b></div>
        <div class="entete-meta-item">📊 Données jusqu'à : <b>{derniere["TIME"].strftime('%d/%m/%Y %H:%M')}</b></div>
    </div>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# ALERTE EN-TÊTE SI ANOMALIE
# ------------------------------------------------------------------
if derniere["anomalie"] == 1:
    col_deviante = variable_la_plus_deviante(derniere, FEATURES, moyennes, ecarts_types)
    correspondance = meilleure_correspondance_amdec(col_deviante)
    criticite = correspondance["C"] if correspondance else 0
    urgence = niveau_urgence(criticite) if correspondance else "À évaluer"
    
    if urgence == "Haute":
        st.error(f"🚨 ANOMALIE DÉTECTÉE ! Urgence {urgence} — Criticité {criticite}")
    elif urgence == "Moyenne":
        st.warning(f"⚠️ Anomalie détectée — Urgence {urgence} — Criticité {criticite}")
    else:
        st.info(f"ℹ️ Anomalie détectée — Urgence {urgence}")

# ------------------------------------------------------------------
# KPI PRINCIPAUX
# ------------------------------------------------------------------
score_actuel = derniere["score_sante"]
proba_anomalie = min(100, max(0, -derniere.get("score_anomalie_brut", 0) * 200))

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    carte_kpi("🌡️", "Température entrée", f"{derniere['temp_acide_chaud_entrant']:.1f}",
               "°C", S.OCP_OR)
with c2:
    carte_kpi("❄️", "Température sortie", f"{derniere['temp_acide_refroidi']:.1f}",
               "°C", S.OCP_VERT)
with c3:
    carte_kpi("💧", "Débit (FI3412)", f"{derniere['debit_1']:.0f}", "m³/h", "#0284c7")
with c4:
    carte_kpi("⚠️", "Indice d'anomalie", f"{proba_anomalie:.0f}", "%", S.ORANGE,
               sous_texte="Indice dérivé du score d'isolement")
with c5:
    carte_kpi("🩺", "Score de santé", f"{score_actuel:.0f}", "/100",
               S.OCP_VERT if score_actuel >= st.session_state.seuil_alerte_haut else 
               (S.OCP_OR if score_actuel >= st.session_state.seuil_alerte_bas else S.ROUGE))

st.markdown("<br>", unsafe_allow_html=True)

# ------------------------------------------------------------------
# GRAPH DIRECT DES DONNÉES DU REFROIDISSEUR (SOPHISTIQUÉ)
# ------------------------------------------------------------------
st.markdown("#### 🔧 Données du Refroidisseur (Direct)")
fig_refroidisseur = serie_temporelle_principale(df_f)

# Afficher le graphe dans un carte
st.markdown("<div class='carte' style='padding: 1rem;'>", unsafe_allow_html=True)
st.plotly_chart(fig_refroidisseur, use_container_width=True, key="refroidisseur_direct")
st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ------------------------------------------------------------------
# RECOMMANDATIONS MAINTENANCE SI ANOMALIE
# ------------------------------------------------------------------
if derniere["anomalie"] == 1:
    st.markdown("#### 🔧 Recommandations Maintenance")
    col_deviante = variable_la_plus_deviante(derniere, FEATURES, moyennes, ecarts_types)
    correspondance = meilleure_correspondance_amdec(col_deviante)
    
    if correspondance:
        action = correspondance["action_corrective"]
        urgence = niveau_urgence(correspondance["C"])
        criticite = correspondance["C"]
        sous_equipement = correspondance["sous_equipement"]
        mode_defaillance = correspondance["mode_defaillance"]
        # Proposer une date (7 jours si urgence haute, 14 si moyenne, 30 si basse)
        if urgence == "Haute":
            jours_maintenance = 7
        elif urgence == "Moyenne":
            jours_maintenance = 14
        else:
            jours_maintenance = 30
        date_maintenance = (derniere["TIME"] + timedelta(days=jours_maintenance)).strftime('%d/%m/%Y')
        alerte_classe = 'rouge' if urgence == 'Haute' else 'orange' if urgence == 'Moyenne' else 'jaune'
        rec_html = f'''<div class="alerte-ligne alerte-{alerte_classe}"><div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.5rem;"><div><div style="font-weight:800; font-size:1.05rem;">{action}</div><div style="font-size:0.85rem; color:#475569; margin-top:0.25rem;">Sous-équipement: <b>{sous_equipement}</b> &bull; Mode de défaillance: <b>{mode_defaillance}</b></div></div><span class="badge badge-{alerte_classe}">Urgence {urgence}</span></div><div style="font-size:0.85rem;"><span style="color:#475569;">Criticité:</span> <b>{criticite}</b> &bull;<span style="color:#475569;">Date recommandée:</span> <b>{date_maintenance}</b> &bull;<span style="color:#475569;">Variable concernée:</span> <b>{col_deviante}</b></div></div>'''
        st.markdown(rec_html, unsafe_allow_html=True)
    else:
        st.info("Aucune correspondance AMDEC trouvée — vérification manuelle recommandée")

# ------------------------------------------------------------------
# PAGES CONTENU
# ------------------------------------------------------------------
page = st.session_state.page

if page == "Vue d'ensemble":
    col_g, col_d = st.columns([2.2, 1])
    with col_g:
        st.markdown("##### Évolution de l'efficacité thermique")
        st.plotly_chart(serie_temporelle_principale(df_f, True), use_container_width=True, key="efficacite_thermique")
    with col_d:
        st.markdown("##### Score de santé — jauge")
        st.plotly_chart(jauge(score_actuel, "Score actuel", 
                              (st.session_state.seuil_alerte_bas, st.session_state.seuil_alerte_haut),
                              S.VERT if score_actuel >= st.session_state.seuil_alerte_haut else S.ORANGE),
                       use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("##### Répartition du statut")
        n_normal = int((df_f["score_sante"] >= st.session_state.seuil_alerte_haut).sum())
        n_surveiller = int(((df_f["score_sante"] >= st.session_state.seuil_alerte_bas) & 
                           (df_f["score_sante"] < st.session_state.seuil_alerte_haut)).sum())
        n_attention = int((df_f["score_sante"] < st.session_state.seuil_alerte_bas).sum())
        st.plotly_chart(repartition_statut(n_normal, n_surveiller, n_attention), use_container_width=True)
    with col_b:
        st.markdown("##### Distribution du Delta T")
        st.plotly_chart(distribution(df_f, "delta_t_propre"), use_container_width=True)

elif page == "Anomalies & Alertes":
    tab1, tab2, tab3 = st.tabs(["📈 Anomalies détectées", "🚨 Panneau d'alertes", "💡 Recommandations"])

    with tab1:
        st.plotly_chart(graphique_anomalies(df_f), use_container_width=True)
        st.markdown("##### Contribution des variables aux anomalies")
        st.caption(
            "Calcul réel (écart-type moyen par variable lors des anomalies)."
        )
        if len(df_f[df_f["anomalie"] == 1]) > 0:
            st.plotly_chart(contribution_variables(df_f, FEATURES), use_container_width=True)

    with tab2:
        st.markdown("##### Alertes récentes")
        afficher_panneau_alertes(df_f[df_f["anomalie"] == 1], FEATURES, moyennes, ecarts_types)

    with tab3:
        st.markdown("##### Recommandations de maintenance")
        anomalies_recentes = df_f[df_f["anomalie"] == 1].sort_values("TIME", ascending=False).head(20)
        if len(anomalies_recentes) == 0:
            st.success("Aucune recommandation — aucune anomalie récente.")
        else:
            comptage = {}
            for _, ligne in anomalies_recentes.iterrows():
                col = variable_la_plus_deviante(ligne, FEATURES, moyennes, ecarts_types)
                comptage[col] = comptage.get(col, 0) + 1
            for col, n in sorted(comptage.items(), key=lambda x: -x[1]):
                correspondance = meilleure_correspondance_amdec(col)
                if correspondance:
                    action = correspondance["action_corrective"]
                    urgence = niveau_urgence(correspondance["C"])
                    criticite = correspondance["C"]
                    sous_equipement = correspondance["sous_equipement"]
                else:
                    action = "Vérifier manuellement"
                    urgence = "À évaluer"
                    criticite = 0
                    sous_equipement = "Non identifié"
                st.markdown(f"""
                <div class="carte" style="margin-bottom:0.7rem;">
                    <b>🔧 {action}</b><br>
                    <span style="font-size:0.82rem;">
                    Sous-équipement: {sous_equipement} &bull; Urgence: {urgence} &bull; Criticité: {criticite} &bull;
                    Occurrences récentes: {n}
                    </span>
                </div>
                """, unsafe_allow_html=True)



elif page == "AMDEC & Criticité":
    st.markdown("##### Base de connaissance AMDEC — Refroidisseur d'acide de séchage (E7301)")
    st.caption(
        "Source: document AMDEC fourni par l'encadrant de stage. Cette page relie les "
        "anomalies détectées par le modèle aux modes de défaillance réels identifiés par "
        "l'équipe maintenance."
    )

    tableau_amdec = pd.DataFrame(AMDEC_TABLE)[
        ["sous_equipement", "mode_defaillance", "cause", "effet",
         "detection_habituelle", "F", "G", "N", "C", "action_corrective"]
    ].sort_values("C", ascending=False)
    st.dataframe(
        tableau_amdec.rename(columns={
            "sous_equipement": "Sous-équipement", "mode_defaillance": "Mode de défaillance",
            "cause": "Cause", "effet": "Effet", "detection_habituelle": "Détection habituelle",
            "C": "Criticité", "action_corrective": "Action corrective",
        }),
        use_container_width=True, hide_index=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    if df_amdec is not None:
        df_amdec_f = df_amdec[df_amdec["TIME"] <= derniere["TIME"]].copy()
        if len(df_amdec_f) > 0:
            st.markdown("##### Anomalies détectées, reliées à leur mode de défaillance probable")
            anomalies_amdec = df_amdec_f[df_amdec_f["anomalie"] == 1]
            if len(anomalies_amdec) > 0:
                resume = (
                    anomalies_amdec.groupby(["sous_equipement_amdec", "mode_defaillance_probable", "criticite_amdec"])
                    .size().reset_index(name="Occurrences")
                    .sort_values("criticite_amdec", ascending=False)
                )
                st.dataframe(
                    resume.rename(columns={
                        "sous_equipement_amdec": "Sous-équipement", "mode_defaillance_probable": "Mode de défaillance",
                        "criticite_amdec": "Criticité",
                    }),
                    use_container_width=True, hide_index=True,
                )

    st.info(
        "💡 **Valeur ajoutée du projet:** la détection habituelle de ces modes de "
        "défaillance est **visuelle et périodique** (inspection mensuelle à annuelle). "
        "Ce système propose une détection **continue et automatique**."
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### ⚠️ Limite assumée")
    for mode_id in MODES_NON_COUVERTS_PAR_CAPTEURS:
        entree = next(e for e in AMDEC_TABLE if e["id"] == mode_id)
        st.markdown(f"""
        <div class="alerte-ligne alerte-orange">
            <b>{entree['sous_equipement']} — {entree['mode_defaillance']}</b>
            (criticité {entree['C']})<br>
            <span style="font-size:0.82rem;">
            Aucun des 5 capteurs surveillés ne permet de détecter ce mode de défaillance
            automatiquement. Reste dépendant de l'inspection périodique.
            </span>
        </div>
        """, unsafe_allow_html=True)

elif page == "Comparaison de modèles":
    st.markdown("##### Isolation Forest vs seuils statistiques simples")
    if df_comp is None:
        st.warning("Lance d'abord `python src/03_comparaison_modeles.py`.")
    else:
        df_comp_f = df_comp[df_comp["TIME"] <= derniere["TIME"]].copy()
        n_if = int(df_comp_f["anomalie_IF"].sum())
        n_seuils = int(df_comp_f["anomalie_seuils"].sum())
        n_deux = int(((df_comp_f["anomalie_IF"] == 1) & (df_comp_f["anomalie_seuils"] == 1)).sum())
        c1, c2, c3 = st.columns(3)
        with c1: carte_kpi("🌲", "Isolation Forest", n_if, "anomalies", S.BLEU)
        with c2: carte_kpi("📏", "Seuils simples", n_seuils, "anomalies", S.ORANGE)
        with c3: carte_kpi("🤝", "Accord", f"{100*n_deux/max(n_if,1):.0f}", "%", S.VERT)

        st.markdown("<br>", unsafe_allow_html=True)
        st.caption(
            "Note méthodologique: sans historique de pannes réel labellisé, une "
            "matrice de confusion, une courbe ROC/AUC ou une accuracy ne peuvent "
            "pas être calculées honnêtement. Cette comparaison entre deux méthodes "
            "sert de validation croisée à la place."
        )

elif page == "Dégradation & RUL":
    st.markdown("##### 📉 Dégradation du refroidisseur — Durée de Vie Utile (RUL)")
    st.markdown(f"""
    <div style="padding:1rem; background: #f0fdf4; border-left: 4px solid {S.VERT}; border-radius: 8px; margin-bottom:1rem;">
        <b style="color:#065f46;">Qu'est-ce que c'est ?</b><br>
        - Le <b>Delta T</b> (ΔT) est la différence de température entre l'acide entrant et sortant du refroidisseur. Plus ce ΔT diminue, moins le refroidisseur est efficace.<br>
        - Le <b>RUL</b> (Remaining Useful Life) est une estimation du nombre de jours restant avant que le refroidisseur ne nécessite une maintenance (lorsque le ΔT tombe en dessous de 30°C).<br>
        - Ce modèle utilise une régression linéaire pour suivre la tendance de dégradation dans le temps.
    </div>
    """, unsafe_allow_html=True)

    if df_rul is None:
        st.warning("Lance d'abord `python src/06_degradation_rul.py` pour générer les résultats.")
    else:
        x = df_rul["jours_depuis_debut"].values
        y = df_rul["delta_t_moyen"].values
        pente, ordonnee = np.polyfit(x, y, 1)
        taux_mensuel = pente * 30.44
        ss_res = np.sum((y - (pente * x + ordonnee)) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            carte_kpi("📉", "Tendance", f"{taux_mensuel:.2f}", "°C/mois",
                      S.ROUGE if taux_mensuel < 0 else S.VERT,
                      sous_texte="Valeur négative = dégradation")
        with col2:
            carte_kpi("📐", "R² (fiabilité tendance)", f"{r2:.3f}", "", S.BLEU,
                      sous_texte="Plus proche de 1 = plus fiable")
        with col3:
            delta_t_actuel = y[-1] if len(y) > 0 else 0
            carte_kpi("🌡️", "Delta T actuel", f"{delta_t_actuel:.1f}", "°C", S.ORANGE,
                      sous_texte="Efficacité du refroidisseur")
        with col4:
            seuil = 30.0
            if pente < 0:
                jours_c = (seuil - ordonnee) / pente
                jours_actuel = x[-1]
                rul = max(0, jours_c - jours_actuel)
                carte_kpi("⏱️", "RUL estimé", f"{rul:.0f}", "jours",
                          S.ROUGE if rul < 90 else S.ORANGE if rul < 180 else S.VERT,
                          sous_texte="Jours avant maint. nécessaire")
            else:
                carte_kpi("⏱️", "RUL estimé", "∞", "", S.VERT,
                          sous_texte="Pas de dégradation détectée")

        st.markdown("<br>", unsafe_allow_html=True)

        df_rul_dt = df_rul.copy()
        df_rul_dt["date"] = pd.to_datetime(df_rul_dt["date"])
        fig = graphique_rul(df_rul_dt, taux_mensuel, seuil)
        st.plotly_chart(fig, use_container_width=True, key="rul_graph")

        st.info(
            "💡 **Important :** cette estimation suppose une dégradation continue. En réalité, une maintenance ou nettoyage peut restaurer l'efficacité du refroidisseur !"
        )

else:  # Données brutes
    st.markdown("##### Aperçu des données nettoyées")
    st.dataframe(df_f.tail(200), use_container_width=True, height=500)

# ------------------------------------------------------------------
# PIED DE PAGE
# ------------------------------------------------------------------
st.markdown(f"""
<div class="footer-custom">
    Stage OCP Safi — Direction des Systèmes d'Information · Projet IA de maintenance prédictive<br>
    Modèle: Isolation Forest (non supervisé, 5 variables) · Généré le {maintenant}
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# BOUCLE DE SIMULATION
# ------------------------------------------------------------------
if st.session_state.mode_simulation:
    time.sleep(st.session_state.intervalle)
    if st.session_state.current_index < len(df) - 1:
        st.session_state.current_index += 1
    else:
        st.session_state.current_index = 0  # Recommencer depuis le début
    st.rerun()
