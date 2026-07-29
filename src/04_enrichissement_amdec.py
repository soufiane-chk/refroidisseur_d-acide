# -*- coding: utf-8 -*-

"""
ÉTAPE 4 — ENRICHISSEMENT AMDEC
================================
Pour chaque anomalie détectée par Isolation Forest, ce script :
1. Identifie quelle variable dévie le plus (comme dans le dashboard)
2. La relie au mode de défaillance AMDEC le plus probable
3. Attache la criticité réelle (F x G x N), l'action corrective, et le
   niveau d'urgence -- des informations qui viennent du document AMDEC
   fourni par l'encadrant, pas de règles inventées.
4. Calcule un score de criticité pondérée : contrairement au score
   d'Isolation Forest (purement statistique), celui-ci reflète le
   risque métier réel tel qu'évalué par l'équipe maintenance.

Entrée  : outputs/data_avec_anomalies.xlsx
Sortie  : outputs/data_anomalies_amdec.xlsx
          outputs/repartition_anomalies_amdec.png
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from amdec_knowledge import (
    MAPPING_VARIABLE_AMDEC, meilleure_correspondance_amdec,
    niveau_urgence, MODES_NON_COUVERTS_PAR_CAPTEURS, AMDEC_PAR_ID,
)

FICHIER_ENTREE = "outputs/data_avec_anomalies.xlsx"
FICHIER_SORTIE = "outputs/data_anomalies_amdec.xlsx"

FEATURES = list(MAPPING_VARIABLE_AMDEC.keys())

os.makedirs("outputs", exist_ok=True)


def charger(chemin):
    print(f"[1/5] Chargement de {chemin}...")
    df = pd.read_excel(chemin)
    df["TIME"] = pd.to_datetime(df["TIME"])
    print(f"      -> {len(df)} lignes")
    return df


def calculer_reference_normale(df):
    normal = df[df["anomalie"] == 0]
    moyennes = {c: normal[c].mean() for c in FEATURES}
    ecarts_types = {c: normal[c].std() for c in FEATURES}
    return moyennes, ecarts_types


def variable_la_plus_deviante(ligne, moyennes, ecarts_types):
    meilleur_z, meilleure_col = 0, FEATURES[0]
    for col in FEATURES:
        if ecarts_types[col] == 0 or pd.isna(ligne[col]):
            continue
        z = abs((ligne[col] - moyennes[col]) / ecarts_types[col])
        if z > meilleur_z:
            meilleur_z, meilleure_col = z, col
    return meilleure_col, meilleur_z


def enrichir_avec_amdec(df, moyennes, ecarts_types):
    print("[2/5] Association de chaque anomalie à un mode de défaillance AMDEC...")

    colonnes_amdec = {
        "variable_deviante": [], "z_score_deviation": [],
        "mode_defaillance_probable": [], "sous_equipement_amdec": [],
        "cause_probable": [], "effet_potentiel": [], "criticite_amdec": [],
        "urgence_amdec": [], "action_corrective_amdec": [],
    }

    for _, ligne in df.iterrows():
        if ligne["anomalie"] != 1:
            for k in colonnes_amdec:
                colonnes_amdec[k].append(None)
            continue

        var, z = variable_la_plus_deviante(ligne, moyennes, ecarts_types)
        correspondance = meilleure_correspondance_amdec(var)

        colonnes_amdec["variable_deviante"].append(var)
        colonnes_amdec["z_score_deviation"].append(round(z, 2))
        if correspondance:
            colonnes_amdec["mode_defaillance_probable"].append(correspondance["mode_defaillance"])
            colonnes_amdec["sous_equipement_amdec"].append(correspondance["sous_equipement"])
            colonnes_amdec["cause_probable"].append(correspondance["cause"])
            colonnes_amdec["effet_potentiel"].append(correspondance["effet"])
            colonnes_amdec["criticite_amdec"].append(correspondance["C"])
            colonnes_amdec["urgence_amdec"].append(niveau_urgence(correspondance["C"]))
            colonnes_amdec["action_corrective_amdec"].append(correspondance["action_corrective"])
        else:
            for k in ["mode_defaillance_probable", "sous_equipement_amdec", "cause_probable",
                      "effet_potentiel", "urgence_amdec", "action_corrective_amdec"]:
                colonnes_amdec[k].append("Non couvert par l'AMDEC")
            colonnes_amdec["criticite_amdec"].append(0)

    for k, v in colonnes_amdec.items():
        df[k] = v

    n_avec_amdec = df["mode_defaillance_probable"].notna().sum()
    print(f"      -> {n_avec_amdec} anomalie(s) enrichie(s) avec une correspondance AMDEC")
    return df


def resume_par_mode_defaillance(df):
    print("[3/5] Résumé par mode de défaillance...")
    anomalies = df[df["anomalie"] == 1]
    resume = (
        anomalies.groupby(["sous_equipement_amdec", "mode_defaillance_probable", "criticite_amdec"])
        .size().reset_index(name="nb_occurrences")
        .sort_values("criticite_amdec", ascending=False)
    )
    print(resume.to_string(index=False))

    print()
    print("      Rappel -- mode(s) NON couvert(s) par les 5 capteurs surveillés :")
    for mode_id in MODES_NON_COUVERTS_PAR_CAPTEURS:
        entree = AMDEC_PAR_ID.get(mode_id)
        if entree is None:
            raise KeyError(
                f"'{mode_id}' est listé dans MODES_NON_COUVERTS_PAR_CAPTEURS mais "
                "absent de AMDEC_TABLE -- vérifie amdec_knowledge.py."
            )
        print(f"        - {entree['sous_equipement']} / {entree['mode_defaillance']} "
              f"(criticité {entree['C']}) -> nécessite une inspection périodique, "
              f"non détectable par les données actuelles")
    return resume


def tracer_repartition(resume, chemin_sortie):
    print(f"[4/5] Génération du graphique -> {chemin_sortie}")
    resume_tri = resume.sort_values("nb_occurrences")
    labels = resume_tri["sous_equipement_amdec"] + " — " + resume_tri["mode_defaillance_probable"]

    couleurs = ["#C0392B" if c >= 100 else "#D68910" if c >= 50 else "#1E8449"
                for c in resume_tri["criticite_amdec"]]

    plt.figure(figsize=(11, 5))
    plt.barh(labels, resume_tri["nb_occurrences"], color=couleurs)
    plt.xlabel("Nombre d'anomalies associées")
    plt.title("Répartition des anomalies détectées par mode de défaillance AMDEC\n"
              "(rouge = criticité haute, orange = moyenne, vert = basse)")
    plt.tight_layout()
    plt.savefig(chemin_sortie, dpi=120)
    plt.close()


def sauvegarder(df, chemin):
    print(f"[5/5] Sauvegarde -> {chemin}")
    df.to_excel(chemin, index=False)


if __name__ == "__main__":
    df = charger(FICHIER_ENTREE)
    moyennes, ecarts_types = calculer_reference_normale(df)
    df = enrichir_avec_amdec(df, moyennes, ecarts_types)
    resume = resume_par_mode_defaillance(df)
    tracer_repartition(resume, "outputs/repartition_anomalies_amdec.png")
    sauvegarder(df, FICHIER_SORTIE)

    print()
    print("=" * 50)
    print("ENRICHISSEMENT AMDEC TERMINÉ")
    print("=" * 50)
    print(f"Données   : {FICHIER_SORTIE}")
    print(f"Graphique : outputs/repartition_anomalies_amdec.png")
