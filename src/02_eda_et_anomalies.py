# -*- coding: utf-8 -*-

"""
ÉTAPE 2 — ANALYSE EXPLORATOIRE ET DÉTECTION D'ANOMALIES
=========================================================
Ce script prend le fichier propre (produit par 01_nettoyage.py) et :
1. Trace l'évolution du Delta T avec sa tendance (encrassement)
2. Calcule un score de santé simple du refroidisseur
3. Détecte les anomalies avec Isolation Forest
4. Sauvegarde les graphiques et le résultat dans outputs/

Entrée  : outputs/data_propre.xlsx
Sorties : outputs/graphique_delta_t.png
          outputs/graphique_anomalies.png
          outputs/data_avec_anomalies.xlsx
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from config import FEATURES as FEATURES_ANOMALIES, N_ESTIMATORS, CONTAMINATION, RANDOM_STATE

FICHIER_ENTREE = "outputs/data_propre.xlsx"
FICHIER_SORTIE = "outputs/data_avec_anomalies.xlsx"

FENETRE_TENDANCE_HEURES = 168  # 7 jours

os.makedirs("outputs", exist_ok=True)


def charger(chemin):
    print(f"[1/6] Chargement de {chemin}...")
    df = pd.read_excel(chemin)
    df["TIME"] = pd.to_datetime(df["TIME"])
    print(f"      -> {len(df)} lignes")
    return df


def calculer_tendance(df):
    print("[2/6] Calcul de la tendance (moyenne glissante 7 jours, hors arrêt)...")
    df["delta_t_pour_tendance"] = df["delta_t_propre"].where(
        ~df["periode_arret_connu"]
    )
    df["tendance_encrassement"] = (
        df["delta_t_pour_tendance"]
        .rolling(window=FENETRE_TENDANCE_HEURES, min_periods=1)
        .mean()
    )
    return df


def tracer_delta_t(df, chemin_sortie):
    print(f"[3/6] Génération du graphique Delta T -> {chemin_sortie}")
    plt.figure(figsize=(15, 6))
    plt.plot(df["TIME"], df["delta_t_propre"], color="steelblue", linewidth=0.8,
              label="Efficacité thermique (données nettoyées)")
    plt.plot(df["TIME"], df["tendance_encrassement"], color="firebrick", linewidth=2,
              label="Tendance (hors période d'arrêt)")

    debut_arret = df.loc[df["periode_arret_connu"], "TIME"].min()
    fin_arret = df.loc[df["periode_arret_connu"], "TIME"].max()
    if pd.notna(debut_arret):
        plt.axvspan(debut_arret, fin_arret, color="gray", alpha=0.2,
                    label="Arrêt de production connu")

    plt.title("Évolution de l'efficacité thermique du refroidisseur sulfurique")
    plt.xlabel("Date")
    plt.ylabel("Delta T (°C)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(chemin_sortie, dpi=120)
    plt.close()


def calculer_score_sante(df):
    print("[4/6] Calcul du score de santé multivarié (0-100, 5 variables)...")
    ref = df[~df["periode_arret_connu"]]

    z_scores_abs = pd.DataFrame(index=df.index)
    for col in FEATURES_ANOMALIES:
        moyenne = ref[col].mean()
        ecart_type = ref[col].std()
        if ecart_type == 0 or pd.isna(ecart_type):
            z_scores_abs[col] = 0
        else:
            z_scores_abs[col] = ((df[col] - moyenne) / ecart_type).abs()
        print(f"      -> {col} : moyenne={moyenne:.2f}, σ={ecart_type:.2f}")

    z_moyen = z_scores_abs.mean(axis=1)
    df["score_sante"] = (100 - z_moyen * 20).clip(lower=0, upper=100)

    print(f"      -> Score de santé multivarié calculé "
          f"(médiane : {df['score_sante'].median():.0f}/100)")
    return df


def detecter_anomalies(df):
    print("[5/6] Détection d'anomalies avec Isolation Forest (5 variables)...")
    print(f"      -> Variables utilisées : {', '.join(FEATURES_ANOMALIES)}")
    df_model = df[~df["periode_arret_connu"]].dropna(subset=FEATURES_ANOMALIES).copy()
    print(f"      -> {len(df_model)} lignes valides (sans NaN, hors arrêt) sur {len(df)}")

    scaler = StandardScaler()
    X_standardise = scaler.fit_transform(df_model[FEATURES_ANOMALIES])

    model = IsolationForest(n_estimators=N_ESTIMATORS, contamination=CONTAMINATION, random_state=RANDOM_STATE)
    df_model["anomalie"] = model.fit_predict(X_standardise)
    df_model["anomalie"] = (df_model["anomalie"] == -1).astype(int)
    df_model["score_anomalie_brut"] = model.decision_function(X_standardise)

    df = df.merge(
        df_model[["TIME", "anomalie", "score_anomalie_brut"]], on="TIME", how="left"
    )
    n_anomalies = int(df["anomalie"].sum())
    print(f"      -> {n_anomalies} anomalie(s) détectée(s) sur {len(df_model)} points valides")
    plt.figure(figsize=(15, 6))
    plt.plot(df["TIME"], df["delta_t_propre"], color="steelblue", linewidth=0.8,
              label="Efficacité thermique")
    anomalies = df[df["anomalie"] == 1]
    plt.scatter(anomalies["TIME"], anomalies["delta_t_propre"], color="red", s=15,
                zorder=5, label="Anomalie détectée (multi-variables)")
    plt.title("Anomalies détectées — Delta T, débits, eau de refroidissement, niveau")
    plt.xlabel("Date")
    plt.ylabel("Delta T (°C)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("outputs/graphique_anomalies.png", dpi=120)
    plt.close()

    return df


def sauvegarder(df, chemin):
    print(f"[6/6] Sauvegarde -> {chemin}")
    df.to_excel(chemin, index=False)


if __name__ == "__main__":
    df = charger(FICHIER_ENTREE)
    df = calculer_tendance(df)
    tracer_delta_t(df, "outputs/graphique_delta_t.png")
    df = calculer_score_sante(df)
    df = detecter_anomalies(df)
    sauvegarder(df, FICHIER_SORTIE)

    print()
    print("=" * 50)
    print("ANALYSE TERMINÉE")
    print("=" * 50)
    print("Graphiques : outputs/graphique_delta_t.png")
    print("             outputs/graphique_anomalies.png")
    print(f"Données    : {FICHIER_SORTIE}")
