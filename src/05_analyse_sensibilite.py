# -*- coding: utf-8 -*-

"""
ÉTAPE 5 — ANALYSE DE SENSIBILITÉ
==================================
Ce script teste l'impact des hyperparamètres du modèle Isolation Forest
sur les résultats de détection d'anomalies, pour justifier les choix
effectués dans le pipeline principal.

Paramètres testés :
1. contamination (0.01, 0.02, 0.03, 0.05, 0.07, 0.10)
2. n_estimators (50, 100, 200, 300, 500)

Entrée  : outputs/data_propre.xlsx
Sorties : outputs/sensibilite_contamination.png
          outputs/sensibilite_estimateurs.png
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from config import FEATURES, N_ESTIMATORS, CONTAMINATION, RANDOM_STATE

FICHIER_ENTREE = "outputs/data_propre.xlsx"

VALEURS_CONTAMINATION = [0.01, 0.02, 0.03, 0.05, 0.07, 0.10]
VALEURS_ESTIMATEURS = [50, 100, 200, 300, 500]

os.makedirs("outputs", exist_ok=True)


def charger(chemin):
    print(f"[1/4] Chargement de {chemin}...")
    df = pd.read_excel(chemin)
    df["TIME"] = pd.to_datetime(df["TIME"])
    return df


def preparer(df):
    df_model = df[~df["periode_arret_connu"]].dropna(subset=FEATURES).copy()
    scaler = StandardScaler()
    return scaler.fit_transform(df_model[FEATURES])


def sensibilite_contamination(X):
    print("[2/4] Test de sensibilité — contamination...")
    resultats = []

    for c in VALEURS_CONTAMINATION:
        model = IsolationForest(n_estimators=N_ESTIMATORS, contamination=c, random_state=RANDOM_STATE)
        preds = model.fit_predict(X)
        n_anomalies = (preds == -1).sum()
        pct = n_anomalies / len(X) * 100
        resultats.append({"contamination": c, "n_anomalies": n_anomalies, "pct": pct})
        print(f"      -> contamination={c:.2f} : {n_anomalies} anomalies ({pct:.1f}%)")

    # Graphique
    fig, ax1 = plt.subplots(figsize=(10, 5))
    contaminations = [r["contamination"] for r in resultats]
    n_anomalies = [r["n_anomalies"] for r in resultats]

    ax1.bar(range(len(contaminations)), n_anomalies, color="#3B82F6", alpha=0.7)
    ax1.set_xlabel("Paramètre contamination")
    ax1.set_ylabel("Nombre d'anomalies détectées")
    ax1.set_xticks(range(len(contaminations)))
    ax1.set_xticklabels([f"{c:.0%}" for c in contaminations])

    # Ligne au niveau de la valeur retenue (0.03)
    idx_retenu = contaminations.index(CONTAMINATION)
    ax1.axvline(idx_retenu, color="#EF4444", linestyle="--", linewidth=2,
                label="Valeur retenue (3%)")
    ax1.legend()

    plt.title("Impact du paramètre contamination sur le nombre d'anomalies détectées")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("outputs/sensibilite_contamination.png", dpi=120)
    plt.close()

    return resultats


def sensibilite_estimateurs(X):
    print("[3/4] Test de sensibilité — n_estimators...")
    resultats = []

    for n in VALEURS_ESTIMATEURS:
        model = IsolationForest(n_estimators=n, contamination=CONTAMINATION, random_state=RANDOM_STATE)
        preds = model.fit_predict(X)
        n_anomalies = (preds == -1).sum()
        scores = model.decision_function(X)
        score_moyen = scores.mean()
        resultats.append({
            "n_estimators": n, "n_anomalies": n_anomalies,
            "score_moyen": score_moyen,
        })
        print(f"      -> n_estimators={n} : {n_anomalies} anomalies, "
              f"score moyen={score_moyen:.4f}")

    # Graphique
    fig, ax1 = plt.subplots(figsize=(10, 5))
    estimateurs = [r["n_estimators"] for r in resultats]
    n_anomalies = [r["n_anomalies"] for r in resultats]

    ax1.bar(range(len(estimateurs)), n_anomalies, color="#8B5CF6", alpha=0.7)
    ax1.set_xlabel("Nombre d'estimateurs (n_estimators)")
    ax1.set_ylabel("Nombre d'anomalies détectées")
    ax1.set_xticks(range(len(estimateurs)))
    ax1.set_xticklabels(estimateurs)

    # Valeur retenue
    idx_retenu = estimateurs.index(N_ESTIMATORS)
    ax1.axvline(idx_retenu, color="#EF4444", linestyle="--", linewidth=2,
                label="Valeur retenue (200)")
    ax1.legend()

    plt.title("Impact du nombre d'estimateurs sur la stabilité de la détection")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("outputs/sensibilite_estimateurs.png", dpi=120)
    plt.close()

    return resultats


def synthese(res_contam, res_estim):
    print("[4/4] Synthèse...")

    # Vérifier la stabilité des n_estimators
    anom_counts = [r["n_anomalies"] for r in res_estim]
    ecart_relatif = (max(anom_counts) - min(anom_counts)) / max(anom_counts) * 100
    print(f"      -> Variation entre n_estimators : {ecart_relatif:.1f}%")
    if ecart_relatif < 10:
        print("         Le modèle est stable : n_estimators=200 est suffisant.")
    else:
        print("         Variation significative : envisager d'augmenter n_estimators.")

    # Impact de la contamination
    contam_003 = next(r for r in res_contam if r["contamination"] == CONTAMINATION)
    contam_005 = next(r for r in res_contam if r["contamination"] == 0.05)
    print(f"      -> Avec contamination=3% : {contam_003['n_anomalies']} anomalies")
    print(f"      -> Avec contamination=5% : {contam_005['n_anomalies']} anomalies")
    print("         Le choix de 3% est conservateur (peu de faux positifs),")
    print("         adapté à un contexte industriel où les fausses alarmes")
    print("         réduisent la confiance des opérateurs.")


if __name__ == "__main__":
    df = charger(FICHIER_ENTREE)
    X = preparer(df)
    res_contam = sensibilite_contamination(X)
    res_estim = sensibilite_estimateurs(X)
    synthese(res_contam, res_estim)

    print()
    print("=" * 50)
    print("ANALYSE DE SENSIBILITÉ TERMINÉE")
    print("=" * 50)
    print("Graphiques : outputs/sensibilite_contamination.png")
    print("             outputs/sensibilite_estimateurs.png")
