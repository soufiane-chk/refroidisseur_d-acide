# -*- coding: utf-8 -*-

"""
Feuille de style CSS injectée dans Streamlit pour obtenir un thème clair
ultra-premium aux couleurs du Groupe OCP, très professionnel.
"""

# Palette OCP Officielle & Support
BG_MAIN = "#f4f7f6"
BG_CARD = "#ffffff"
BG_CARD_HOVER = "#fafdfb"
BORDER = "#e2ece7"
TEXTE_PRIMAIRE = "#0b2216"   # Vert très sombre, presque noir, pour excellente lisibilité
TEXTE_MUTED = "#4a6054"      # Vert grisâtre moyen
TEXTE_TRES_PETIT = "#7c9285"

# Couleurs d'accent de l'identité OCP
OCP_VERT = "#008751"         # Vert OCP identitaire
OCP_VERT_FONCE = "#006039"
OCP_VERT_CLAIR = "#e6f4ea"
OCP_OR = "#d29f13"           # Or/Jaune OCP identitaire

# Dégradé identitaire OCP, réutilisé pour le logo sidebar et le lien de nav actif
OCP_VERT_DEGRADE = f"linear-gradient(135deg, {OCP_VERT} 0%, {OCP_VERT_FONCE} 100%)"
OCP_VERT_DEGRADE_HOVER = f"linear-gradient(135deg, {OCP_VERT_FONCE} 0%, #004b2c 100%)"

# Alertes & Variables
BLEU = "#1d4ed8"
VERT = "#10b981"
VERT_CLAIR = "#d1fae5"
ORANGE = "#f59e0b"
ORANGE_CLAIR = "#fef3c7"
ROUGE = "#ef4444"
ROUGE_CLAIR = "#fee2e2"


def css():
    return f"""
<style>
/* Importer des polices premium et modernes */
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');

/* --------------------------
   GLOBAL RESET & OVERRIDES
   -------------------------- */
* {{
    box-sizing: border-box;
}}

.stApp {{
    background: linear-gradient(135deg, #eaf2ee 0%, #f4f7f6 50%, #ffffff 100%);
    color: {TEXTE_PRIMAIRE};
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
}}

h1, h2, h3, h4, h5, h6 {{
    font-family: 'Outfit', sans-serif !important;
    font-weight: 700 !important;
    color: {TEXTE_PRIMAIRE} !important;
}}

/* Hide default Streamlit elements */
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
[data-testid="stSidebarNav"] {{ display: none !important; }}

/* Custom scrollbar */
::-webkit-scrollbar {{
    width: 8px;
    height: 8px;
}}
::-webkit-scrollbar-track {{
    background: rgba(0,0,0,0.02);
}}
::-webkit-scrollbar-thumb {{
    background: rgba(0, 135, 81, 0.15);
    border-radius: 4px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: rgba(0, 135, 81, 0.3);
}}

/* --------------------------
   SIDEBAR STYLING - MODERNE & FLUIDE
   -------------------------- */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 50%, #f1f5f9 100%) !important;
    border-right: 1px solid rgba(0,0,0,0.05) !important;
    padding-top: 0 !important;
    box-shadow: 0 0 40px rgba(15,23,42,0.04) !important;
}}

[data-testid="stSidebarContent"] {{
    padding: 0 !important;
}}

.sidebar-header {{
    background: linear-gradient(135deg, #ffffff 0%, #f0fdf4 100%);
    padding: 32px 24px;
    border-bottom: 1px solid rgba(0,0,0,0.04);
    box-shadow: 0 4px 20px rgba(0,0,0,0.02);
}}

.sidebar-header-logo-wrapper {{
    display: flex;
    align-items: center;
    gap: 16px;
}}

.sidebar-header-logo {{
    width: 64px;
    height: 64px;
    background: {OCP_VERT_DEGRADE};
    border-radius: 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 10px 24px rgba(0,135,81,0.2);
    border: 2px solid rgba(255,255,255,0.3);
    transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}}

.sidebar-header-logo:hover {{
    transform: scale(1.08) rotate(5deg);
    box-shadow: 0 14px 30px rgba(0,135,81,0.28);
}}

.sidebar-header-title {{
    color: #0f172a;
    font-family: 'Outfit', sans-serif;
    font-size: 22px;
    font-weight: 900;
    line-height: 1.1;
    margin: 0;
    letter-spacing: -0.3px;
}}

.sidebar-header-subtitle {{
    color: #008751;
    font-size: 12px;
    margin-top: 6px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1.2px;
}}

.sidebar-section-title {{
    font-size: 11px;
    font-weight: 900;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 1.6px;
    padding: 28px 24px 12px 24px;
}}

.sidebar-divider {{
    height: 1px;
    background: linear-gradient(90deg, transparent 0%, #e2e8f0 50%, transparent 100%);
    margin: 20px 24px;
}}

/* --------------------------
   STYLING DES BOUTONS DE NAVIGATION DANS LA SIDEBAR - MODERNES
   -------------------------- */
[data-testid="stSidebar"] [data-testid="stButton"] > button {{
    background-color: transparent !important;
    color: #475569 !important;
    border: 1px solid transparent !important;
    margin: 4px 20px !important;
    width: calc(100% - 40px) !important;
    text-align: left !important;
    padding: 14px 22px !important;
    border-radius: 16px !important;
    font-weight: 700 !important;
    font-size: 15px !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 12px !important;
    position: relative !important;
    overflow: hidden !important;
}}

[data-testid="stSidebar"] [data-testid="stButton"] > button::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    width: 4px;
    height: 100%;
    background: linear-gradient(180deg, #008751, #d29f13);
    opacity: 0;
    transition: opacity 0.3s ease;
    border-radius: 0 4px 4px 0;
}}

[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {{
    background-color: rgba(0,135,81,0.04) !important;
    color: #008751 !important;
    transform: translateX(6px) !important;
}}

[data-testid="stSidebar"] [data-testid="stButton"] > button:hover::before {{
    opacity: 1;
}}

/* --------------------------
   CARDS
   -------------------------- */
.carte {{
    background: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 20px;
    padding: 24px;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 18px rgba(11,34,22,0.02);
    position: relative;
    overflow: hidden;
}}

.carte::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 4px;
    background: transparent;
    transition: all 0.3s ease;
}}

.carte:hover {{
    background: {BG_CARD_HOVER};
    border-color: rgba(0, 135, 81, 0.2);
    box-shadow: 0 12px 28px rgba(11,34,22,0.06);
    transform: translateY(-4px);
}}

.carte:hover::before {{
    background: linear-gradient(90deg, {OCP_VERT} 0%, {OCP_OR} 100%);
}}

.kpi-icone {{
    font-size: 28px;
    margin-bottom: 6px;
}}

.kpi-label {{
    font-size: 11px;
    color: {TEXTE_MUTED};
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin: 8px 0 4px 0;
    font-weight: 800;
}}

.kpi-valeur {{
    font-size: 32px;
    font-weight: 800;
    font-family: 'Outfit', sans-serif;
    color: {TEXTE_PRIMAIRE};
    line-height: 1.1;
    display: flex;
    align-items: baseline;
}}

.kpi-unite {{
    font-size: 15px;
    color: {TEXTE_MUTED};
    font-weight: 600;
    margin-left: 6px;
}}

.barre-fond {{
    background: #e2ece7;
    border-radius: 10px;
    height: 8px;
    margin-top: 14px;
    overflow: hidden;
}}

.barre-remplissage {{
    height: 100%;
    border-radius: 10px;
    transition: width 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}}

/* --------------------------
   BADGES
   -------------------------- */
.badge {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 16px;
    border-radius: 50px;
    font-size: 12px;
    font-weight: 700;
    box-shadow: 0 2px 6px rgba(0,0,0,0.02);
}}

.badge-vert {{
    background: {VERT_CLAIR};
    color: {VERT};
    border: 1.5px solid #bdecb6;
}}

.badge-orange {{
    background: {ORANGE_CLAIR};
    color: {ORANGE};
    border: 1.5px solid #fde68a;
}}

.badge-rouge {{
    background: {ROUGE_CLAIR};
    color: {ROUGE};
    border: 1.5px solid #fecaca;
}}

.badge-jaune {{
    background: #fef9c3;
    color: #b58900;
    border: 1.5px solid #fef08a;
}}

/* --------------------------
   ALERTS
   -------------------------- */
.alerte-ligne {{
    border-left: 5px solid;
    border-radius: 18px;
    padding: 20px 24px;
    margin-bottom: 16px;
    background: #ffffff;
    box-shadow: 0 6px 16px rgba(11,34,22,0.03);
    border: 1px solid {BORDER};
    transition: all 0.25s ease;
}}

.alerte-ligne:hover {{
    transform: translateX(4px);
    box-shadow: 0 8px 20px rgba(11,34,22,0.06);
}}

.alerte-rouge {{
    border-left-color: {ROUGE};
    background: linear-gradient(90deg, rgba(239,68,68,0.02) 0%, #ffffff 100%);
    border-top: 1px solid rgba(239,68,68,0.1);
    border-bottom: 1px solid rgba(239,68,68,0.1);
    border-right: 1px solid rgba(239,68,68,0.1);
}}

.alerte-orange {{
    border-left-color: {ORANGE};
    background: linear-gradient(90deg, rgba(245,158,11,0.02) 0%, #ffffff 100%);
    border-top: 1px solid rgba(245,158,11,0.1);
    border-bottom: 1px solid rgba(245,158,11,0.1);
    border-right: 1px solid rgba(245,158,11,0.1);
}}

.alerte-vert {{
    border-left-color: {VERT};
    background: linear-gradient(90deg, rgba(16,185,129,0.02) 0%, #ffffff 100%);
    border-top: 1px solid rgba(16,185,129,0.1);
    border-bottom: 1px solid rgba(16,185,129,0.1);
    border-right: 1px solid rgba(16,185,129,0.1);
}}

.alerte-jaune {{
    border-left-color: {OCP_OR};
    background: linear-gradient(90deg, rgba(210,159,19,0.02) 0%, #ffffff 100%);
    border-top: 1px solid rgba(210,159,19,0.1);
    border-bottom: 1px solid rgba(210,159,19,0.1);
    border-right: 1px solid rgba(210,159,19,0.1);
}}

/* --------------------------
   HEADER
   -------------------------- */
.entete-app {{
    background: linear-gradient(135deg, {OCP_VERT} 0%, #092e1e 100%);
    border-radius: 24px;
    padding: 32px 40px;
    margin-bottom: 30px;
    position: relative;
    overflow: hidden;
    box-shadow: 0 10px 30px rgba(9,46,30,0.15);
    border: 1px solid rgba(255,255,255,0.05);
}}

.entete-app::before {{
    content: "";
    position: absolute;
    top: -50%;
    right: -10%;
    width: 450px;
    height: 450px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(210,159,19,0.18) 0%, transparent 60%);
    z-order: 1;
}}

.entete-app h1 {{
    font-size: 32px !important;
    font-weight: 900 !important;
    margin: 0 !important;
    letter-spacing: -0.5px;
    color: #ffffff !important;
    text-shadow: 0 2px 4px rgba(0,0,0,0.15);
}}

.entete-app .sous-titre {{
    color: rgba(255,255,255,0.75);
    font-size: 15px;
    margin-top: 10px;
    font-weight: 500;
    letter-spacing: 0.2px;
}}

.entete-meta {{
    display: flex;
    gap: 24px;
    margin-top: 24px;
    flex-wrap: wrap;
    position: relative;
    z-index: 2;
}}

.entete-meta-item {{
    font-size: 13px;
    color: rgba(255, 255, 255, 0.65);
    background: rgba(255, 255, 255, 0.06);
    padding: 6px 14px;
    border-radius: 50px;
    display: flex;
    align-items: center;
    gap: 8px;
    border: 1px solid rgba(255, 255, 255, 0.08);
}}

.entete-meta-item b {{
    color: #ffffff;
    font-weight: 700;
}}

/* --------------------------
   MACHINE SCHEMA
   -------------------------- */
.machine-schema {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 24px;
    gap: 16px;
    background: #ffffff;
    border: 1px solid {BORDER};
    border-radius: 24px;
}}

.machine-noeud {{
    text-align: center;
    flex: 1;
    background: #fcfdfe;
    border: 1px solid #e9f2ee;
    padding: 16px;
    border-radius: 16px;
    box-shadow: 0 4px 10px rgba(0,0,0,0.01);
}}

.machine-noeud .valeur {{
    font-size: 24px;
    font-weight: 800;
    font-family: 'Outfit', sans-serif;
}}

.machine-noeud .label {{
    font-size: 11px;
    color: {TEXTE_MUTED};
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-top: 10px;
    font-weight: 700;
}}

.machine-fleche {{
    flex: 0.4;
    text-align: center;
    color: #a7c5b4;
    font-size: 24px;
    font-weight: 900;
}}

/* --------------------------
   TABS
   -------------------------- */
.stTabs [data-baseweb="tab-list"] {{
    gap: 10px;
    background: transparent;
    padding: 4px;
    border-bottom: 2px solid {BORDER};
}}

.stTabs [data-baseweb="tab"] {{
    background: transparent;
    border-radius: 12px 12px 0 0;
    color: {TEXTE_MUTED};
    border: 1px solid transparent;
    padding: 12px 24px !important;
    font-weight: 600;
    font-size: 14px;
    transition: all 0.2s ease;
}}

.stTabs [data-baseweb="tab"]:hover {{
    color: {OCP_VERT} !important;
    background: rgba(0, 135, 81, 0.02);
}}

.stTabs [aria-selected="true"] {{
    color: {OCP_VERT} !important;
    background: #ffffff !important;
    border: 1.5px solid {BORDER} !important;
    border-bottom: 2px solid #ffffff !important;
    font-weight: 700 !important;
    box-shadow: 0 -4px 10px rgba(11,34,22,0.02);
}}

/* --------------------------
   FOOTER
   -------------------------- */
.footer-custom {{
    margin-top: 60px;
    padding: 30px;
    border-top: 1px solid {BORDER};
    color: {TEXTE_TRES_PETIT};
    font-size: 12px;
    text-align: center;
    letter-spacing: 0.3px;
}}

/* --------------------------
   SLIDER & INPUT STYLING
   -------------------------- */
[data-testid="stSlider"] > div {{
    padding: 0 4px;
}}

[data-testid="stSlider"] [data-baseweb="slider"] {{
    padding: 12px 0;
}}

/* Custom styling for standard buttons outside sidebar */
[data-testid="stButton"] > button {{
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 10px 20px !important;
    transition: all 0.25s ease !important;
    border: 1.5px solid {BORDER} !important;
    background: #ffffff !important;
    color: {TEXTE_PRIMAIRE} !important;
}}

[data-testid="stButton"] > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 14px rgba(11,34,22,0.06) !important;
    border-color: rgba(0, 135, 81, 0.3) !important;
    color: {OCP_VERT} !important;
}}

/* Checkbox styling */
[data-testid="stCheckbox"] label {{
    font-weight: 600;
    font-size: 14px;
    color: {TEXTE_PRIMAIRE};
}}
</style>
"""
