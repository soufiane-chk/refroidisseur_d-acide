# -*- coding: utf-8 -*-

"""
BASE DE CONNAISSANCE AMDEC — Refroidisseur d'acide de séchage (E7301)
=======================================================================
Ce module encode l'AMDEC réelle fournie par l'encadrant de stage
(fichier "4-AMDEC_-_REFROIDISSEUR_DE_SECHAGE_PSIII.xlsx") sous forme
de données structurées exploitables par le code.

Il fait aussi le lien entre les 5 variables SCADA surveillées par le
modèle Isolation Forest et les modes de défaillance identifiés dans
l'AMDEC -- ce lien est un choix d'ingénierie justifié ci-dessous, pas
une corrélation statistique automatique.

Criticité C = Fréquence (F) x Gravité (G) x Non-détection (N)
Grilles de cotation (issues du fichier AMDEC, feuilles GRV/OCC/DET) :
  - F (Occurrence)     : 1 (rare) à 10 (quasi certain)
  - G (Gravité)        : 1 (sans effet) à 10 (dangereux sans alarme)
  - N (Non-détection)  : 1 (détection quasi certaine) à 10 (indétectable)
"""

# ---------------------------------------------------------------------
# TABLE AMDEC (transcription fidèle du document fourni)
# ---------------------------------------------------------------------
AMDEC_TABLE = [
    {
        "id": "faisceau_fuite_bouchage",
        "sous_equipement": "Faisceau tubulaire",
        "fonction": "Assurer l'échange thermique entre l'acide et l'eau",
        "mode_defaillance": "Fuite / Bouchage",
        "cause": "Usure, corrosion, perte d'épaisseur",
        "effet": "Arrêt de la ligne",
        "detection_habituelle": "Visuel / Mesure d'épaisseur",
        "F": 3, "G": 7, "N": 5, "C": 105,
        "action_corrective": "Mesure des épaisseurs (courants de Foucault)",
    },
    {
        "id": "porte_visite_fuite",
        "sous_equipement": "Porte de visite",
        "fonction": "Accès pour inspection",
        "mode_defaillance": "Fuite",
        "cause": "Usure, corrosion, perte d'épaisseur",
        "effet": "Arrêt de la ligne",
        "detection_habituelle": "Visuel",
        "F": 3, "G": 6, "N": 5, "C": 90,
        "action_corrective": "Changement joint à chaque révision",
    },
    {
        "id": "calandre_fuite",
        "sous_equipement": "Calandre",
        "fonction": "Circulation de l'acide sulfurique",
        "mode_defaillance": "Fuite",
        "cause": "Usure, corrosion, perte d'épaisseur",
        "effet": "Arrêt de la machine",
        "detection_habituelle": "Visuel",
        "F": 3, "G": 6, "N": 5, "C": 90,
        "action_corrective": "Changement joint à chaque révision",
    },
    {
        "id": "plaque_sacrificielle",
        "sous_equipement": "Plaque sacrificielle",
        "fonction": "Anode sacrificielle pour protéger le métal de base",
        "mode_defaillance": "Dysfonctionnement",
        "cause": "Corrosion et perte d'épaisseur",
        "effet": "Perte de protection contre la corrosion",
        "detection_habituelle": "Visuel",
        "F": 2, "G": 8, "N": 7, "C": 112,
        "action_corrective": "Changement systématique",
    },
    {
        "id": "vanne_acide_bouchage",
        "sous_equipement": "Vanne d'acide",
        "fonction": "Isolement et vidange d'acide dans la calandre",
        "mode_defaillance": "Bouchage",
        "cause": "Dépôts / encrassement",
        "effet": "Réduction de la cadence",
        "detection_habituelle": "Alarme",
        "F": 3, "G": 6, "N": 5, "C": 90,
        "action_corrective": "Changement systématique",
    },
    {
        "id": "vanne_acide_fuite",
        "sous_equipement": "Vanne d'acide",
        "fonction": "Isolement et vidange d'acide dans la calandre",
        "mode_defaillance": "Fuite",
        "cause": "Usure, fatigue",
        "effet": "Arrêt de la ligne",
        "detection_habituelle": "Visuel",
        "F": 2, "G": 8, "N": 7, "C": 112,
        "action_corrective": "Changement systématique",
    },
    {
        "id": "vanne_acide_dysfonctionnement",
        "sous_equipement": "Vanne d'acide",
        "fonction": "Isolement et vidange d'acide dans la calandre",
        "mode_defaillance": "Dysfonctionnement",
        "cause": "Usure et fatigue",
        "effet": "Réduction de la cadence",
        "detection_habituelle": "Alarme",
        "F": 2, "G": 3, "N": 7, "C": 42,
        "action_corrective": "Contrôle de son état à chaque révision",
    },
    {
        "id": "vanne_em_bouchage",
        "sous_equipement": "Vanne d'eau de mer",
        "fonction": "Isolement et vidange de l'eau de mer",
        "mode_defaillance": "Bouchage",
        "cause": "Coincement",
        "effet": "Réduction de la cadence",
        "detection_habituelle": "Alarme",
        "F": 2, "G": 3, "N": 7, "C": 42,
        "action_corrective": "Changement systématique",
    },
    {
        "id": "vanne_em_fuite",
        "sous_equipement": "Vanne d'eau de mer",
        "fonction": "Isolement et vidange de l'eau de mer",
        "mode_defaillance": "Fuite",
        "cause": "Usure et fatigue",
        "effet": "Arrêt de la ligne",
        "detection_habituelle": "Visuel",
        "F": 2, "G": 3, "N": 7, "C": 42,
        "action_corrective": "Changement systématique",
    },
    {
        "id": "vanne_em_dysfonctionnement",
        "sous_equipement": "Vanne d'eau de mer",
        "fonction": "Isolement et vidange de l'eau de mer",
        "mode_defaillance": "Dysfonctionnement",
        "cause": "Perte d'étanchéité",
        "effet": "Fuite mineure",
        "detection_habituelle": "Visuel",
        "F": 3, "G": 1, "N": 3, "C": 9,
        "action_corrective": "Contrôle de son état à chaque révision",
    },
]

AMDEC_PAR_ID = {e["id"]: e for e in AMDEC_TABLE}

# ---------------------------------------------------------------------
# LIEN VARIABLE SCADA <-> MODE(S) DE DÉFAILLANCE AMDEC
# ---------------------------------------------------------------------
# Justification technique de chaque lien (à assumer/discuter dans le
# rapport -- ce sont des hypothèses d'ingénierie raisonnables, pas des
# certitudes validées par un historique de pannes) :
#
# - delta_t_propre (efficacité thermique) : une fuite ou un bouchage du
#   faisceau tubulaire dégrade directement l'échange thermique -> chute
#   du Delta T. C'est le lien le plus direct de toute l'AMDEC.
# - debit_1, debit_2 : un bouchage (faisceau ou vanne d'acide) réduit
#   mécaniquement le débit mesuré en aval.
# - niveau_reservoir_ou_pression : une fuite sur la calandre ou la vanne
#   d'acide modifie le niveau/la pression du circuit.
# - temp_eau_refroidissement : une anomalie sur le circuit eau de mer
#   (vanne E/M bouchée ou fuyarde) se traduit par un comportement
#   anormal de la température de l'eau de refroidissement.
#
# La plaque sacrificielle n'a PAS de capteur associé : c'est une
# dégradation lente (corrosion électrochimique) qui n'a pas de
# signature détectable dans les 5 variables SCADA disponibles. Elle ne
# peut être suivie que par l'inspection périodique (limite assumée,
# à mentionner explicitement dans le rapport).
MAPPING_VARIABLE_AMDEC = {
    "delta_t_propre": ["faisceau_fuite_bouchage"],
    "debit_1": ["faisceau_fuite_bouchage", "vanne_acide_bouchage"],
    "debit_2": ["faisceau_fuite_bouchage", "vanne_acide_bouchage"],
    "niveau_reservoir_ou_pression": ["calandre_fuite", "vanne_acide_fuite"],
    "temp_eau_refroidissement": ["vanne_em_bouchage", "vanne_em_fuite"],
}

# Dérivé automatiquement (plutôt que maintenu à la main) : tout mode de
# défaillance de la table AMDEC qui n'est relié à aucune variable SCADA
# dans MAPPING_VARIABLE_AMDEC ci-dessus est, par définition, un angle mort
# de la surveillance automatique -- dépendant de l'inspection périodique.
MODES_NON_COUVERTS_PAR_CAPTEURS = [
    e["id"] for e in AMDEC_TABLE
    if e["id"] not in {mode_id for modes in MAPPING_VARIABLE_AMDEC.values() for mode_id in modes}
]

# Garde-fou : les variables du mapping AMDEC doivent rester les 5 variables
# surveillées par le modèle (config.FEATURES). Si elles divergent, un
# renommage de colonne quelque part a cassé le lien AMDEC en silence.
from config import FEATURES as _FEATURES  # noqa: E402
assert set(MAPPING_VARIABLE_AMDEC.keys()) == set(_FEATURES), (
    "MAPPING_VARIABLE_AMDEC (amdec_knowledge.py) n'est plus synchronisé avec "
    "FEATURES (config.py) -- vérifie qu'aucune variable n'a été renommée."
)


def meilleure_correspondance_amdec(variable):
    """Retourne l'entrée AMDEC la plus critique (C max) associée à une
    variable SCADA donnée. Retourne None si aucun lien n'est défini."""
    ids = MAPPING_VARIABLE_AMDEC.get(variable, [])
    if not ids:
        return None
    entrees = [AMDEC_PAR_ID[i] for i in ids]
    return max(entrees, key=lambda e: e["C"])


def niveau_urgence(criticite):
    if criticite >= 100:
        return "Haute"
    elif criticite >= 50:
        return "Moyenne"
    return "Basse"
