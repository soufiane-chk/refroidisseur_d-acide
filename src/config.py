# -*- coding: utf-8 -*-

"""
CONFIGURATION PARTAGÉE DU PIPELINE
====================================
Les 5 variables SCADA surveillées et les hyperparamètres Isolation Forest
utilisés à travers tout le pipeline (02, 03, 05, 07) sont centralisés ici
pour qu'un renommage de colonne ou un changement de réglage ne casse pas
silencieusement un script en aval sans qu'on s'en aperçoive.
"""

# Variables utilisées pour la détection d'anomalies et le score de santé.
# Une vraie panne se manifeste souvent sur plusieurs capteurs à la fois,
# donc le modèle regarde ces 5 variables ensemble plutôt qu'une seule.
FEATURES = [
    "delta_t_propre",                  # efficacité thermique (TI1100 - TI1300)
    "debit_1",                         # capteur de débit (FI3412_B)
    "temp_eau_refroidissement",        # eau de refroidissement (TI5303-4X_B)
    "debit_2",                         # 2e capteur de débit (FI1300_B)
    "niveau_reservoir_ou_pression",    # niveau de réservoir (023_B)
]

# Hyperparamètres Isolation Forest retenus (justifiés dans 05_analyse_sensibilite.py)
N_ESTIMATORS = 200
CONTAMINATION = 0.03
RANDOM_STATE = 42
