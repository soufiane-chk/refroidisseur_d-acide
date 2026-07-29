# -*- coding: utf-8 -*-

"""
ÉTAPE 3 — COMPARAISON DE MODÈLES & VALIDATION TEMPORELLE
==========================================================
Ce script compare deux approches de détection d'anomalies sur les mêmes
données, pour savoir si Isolation Forest apporte vraiment quelque chose
par rapport à une méthode plus simple.

MÉTHODE A — Isolation Forest (déjà utilisée dans 02_eda_et_anomalies.py)
    Un algorithme de machine learning qui apprend la forme "normale" des
    5 variables combinées et isole ce qui s'en écarte.

MÉTHODE B — Seuils statistiques simples (règle : ±3 écarts-types)
    Pour chaque variable, on calcule sa moyenne et son écart-type en
    fonctionnement normal. Un point est anormal si AU MOINS UNE des 5
    variables s'écarte de plus de 3 écarts-types de sa moyenne.
    C'est la méthode la plus simple et la plus interprétable qui existe.

VALIDATION TEMPORELLE
    On vérifie que le modèle généralise en l'entraînant sur la première
    moitié des données et en prédisant sur la seconde moitié.

Entrée  : outputs/data_propre.xlsx
Sorties : outputs/comparaison_modeles.png
          outputs/validation_temporelle.png
          outputs/data_comparaison_modeles.xlsx
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from config import FEATURES, N_ESTIMATORS, CONTAMINATION, RANDOM_STATE

FICHIER_ENTREE = "outputs/data_propre.xlsx"
FICHIER_SORTIE = "outputs/data_comparaison_modeles.xlsx"

SEUIL_ECART_TYPE = 3  # nombre d'écarts-types au-delà duquel c'est "anormal"

os.makedirs("outputs", exist_ok=True)


def charger(chemin):
    print(f"[1/5] Chargement de {chemin}...")
    df = pd.read_excel(chemin)
    df["TIME"] = pd.to_datetime(df["TIME"])
    print(f"      -> {len(df)} lignes")
    return df


def preparer_donnees_modele(df):
    df_model = df[~df["periode_arret_connu"]].dropna(subset=FEATURES).copy()
    return df_model


def methode_isolation_forest(df, df_model):
    print("[2/5] Méthode A — Isolation Forest...")
    scaler = StandardScaler()
    X = scaler.fit_transform(df_model[FEATURES])

    model = IsolationForest(n_estimators=N_ESTIMATORS, contamination=CONTAMINATION, random_state=RANDOM_STATE)
    df_model["anomalie_IF"] = model.fit_predict(X)
    df_model["anomalie_IF"] = (df_model["anomalie_IF"] == -1).astype(int)

    n = df_model["anomalie_IF"].sum()
    print(f"      -> {n} anomalie(s) détectée(s)")
    return df_model


def methode_seuils_simples(df_model):
    print("[3/5] Méthode B — Seuils statistiques simples (±3 écarts-types)...")

    anomalie_par_variable = pd.DataFrame(index=df_model.index)
    for col in FEATURES:
        moyenne = df_model[col].mean()
        ecart_type = df_model[col].std()
        if ecart_type == 0 or pd.isna(ecart_type):
            anomalie_par_variable[col] = False
            continue
        z_score = (df_model[col] - moyenne) / ecart_type
        anomalie_par_variable[col] = z_score.abs() > SEUIL_ECART_TYPE

    # Anormal si AU MOINS UNE variable dépasse le seuil
    df_model["anomalie_seuils"] = anomalie_par_variable.any(axis=1).astype(int)

    n = df_model["anomalie_seuils"].sum()
    print(f"      -> {n} anomalie(s) détectée(s)")

    # Détail : quelle(s) variable(s) ont déclenché le plus d'anomalies
    print("      -> Détail par variable :")
    for col in FEATURES:
        n_col = anomalie_par_variable[col].sum()
        print(f"         - {col} : {n_col} dépassement(s)")

    return df_model


def comparer_les_deux_methodes(df_model):
    print("[4/5] Comparaison des deux méthodes...")

    n_if = df_model["anomalie_IF"].sum()
    n_seuils = df_model["anomalie_seuils"].sum()
    n_les_deux = ((df_model["anomalie_IF"] == 1) & (df_model["anomalie_seuils"] == 1)).sum()
    n_if_seulement = ((df_model["anomalie_IF"] == 1) & (df_model["anomalie_seuils"] == 0)).sum()
    n_seuils_seulement = ((df_model["anomalie_IF"] == 0) & (df_model["anomalie_seuils"] == 1)).sum()

    print(f"      -> Isolation Forest seul       : {n_if} anomalies")
    print(f"      -> Seuils simples seul         : {n_seuils} anomalies")
    print(f"      -> Détectées par LES DEUX      : {n_les_deux}")
    print(f"      -> Détectées SEULEMENT par IF  : {n_if_seulement}")
    print(f"      -> Détectées SEULEMENT par seuils : {n_seuils_seulement}")

    taux_accord = n_les_deux / max(n_if, n_seuils, 1) * 100
    print(f"      -> Taux d'accord entre les deux méthodes : {taux_accord:.0f}%")

    return {
        "n_if": n_if, "n_seuils": n_seuils, "n_les_deux": n_les_deux,
        "n_if_seulement": n_if_seulement, "n_seuils_seulement": n_seuils_seulement,
    }


def tracer_comparaison(df_model, chemin_sortie):
    print(f"[5/5] Génération du graphique comparatif -> {chemin_sortie}")

    plt.figure(figsize=(15, 6))
    plt.plot(df_model["TIME"], df_model["delta_t_propre"], color="lightsteelblue",
              linewidth=0.7, label="Efficacité thermique", zorder=1)

    seuils_seulement = df_model[
        (df_model["anomalie_seuils"] == 1) & (df_model["anomalie_IF"] == 0)
    ]
    if_seulement = df_model[
        (df_model["anomalie_IF"] == 1) & (df_model["anomalie_seuils"] == 0)
    ]
    les_deux = df_model[
        (df_model["anomalie_IF"] == 1) & (df_model["anomalie_seuils"] == 1)
    ]

    plt.scatter(seuils_seulement["TIME"], seuils_seulement["delta_t_propre"],
                color="orange", s=20, label="Seuils simples uniquement", zorder=3)
    plt.scatter(if_seulement["TIME"], if_seulement["delta_t_propre"],
                color="purple", s=20, label="Isolation Forest uniquement", zorder=3)
    plt.scatter(les_deux["TIME"], les_deux["delta_t_propre"],
                color="red", s=25, label="Détecté par les deux", zorder=4)

    plt.title("Comparaison Isolation Forest vs Seuils statistiques simples")
    plt.xlabel("Date")
    plt.ylabel("Delta T (°C)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(chemin_sortie, dpi=120)
    plt.close()


def validation_temporelle(df):
    """Vérifie que le modèle Isolation Forest généralise : on entraîne
    sur la première moitié des données et on prédit sur la seconde."""
    print("[6/7] Validation temporelle (train/test split chronologique)...")

    df_model = df[~df["periode_arret_connu"]].dropna(subset=FEATURES).copy()
    df_model = df_model.sort_values("TIME").reset_index(drop=True)

    point_coupe = len(df_model) // 2
    df_train = df_model.iloc[:point_coupe].copy()
    df_test = df_model.iloc[point_coupe:].copy()
    date_coupe = df_test["TIME"].iloc[0]

    print(f"      -> Entraînement : {len(df_train)} points (avant {date_coupe.strftime('%d/%m/%Y')})")
    print(f"      -> Test         : {len(df_test)} points (après {date_coupe.strftime('%d/%m/%Y')})")

    scaler = StandardScaler()
    X_train = scaler.fit_transform(df_train[FEATURES])
    X_test = scaler.transform(df_test[FEATURES])

    model = IsolationForest(n_estimators=N_ESTIMATORS, contamination=CONTAMINATION, random_state=RANDOM_STATE)
    model.fit(X_train)

    df_train["anomalie_val"] = (model.predict(X_train) == -1).astype(int)
    df_test["anomalie_val"] = (model.predict(X_test) == -1).astype(int)

    n_train_anom = df_train["anomalie_val"].sum()
    n_test_anom = df_test["anomalie_val"].sum()
    pct_train = n_train_anom / len(df_train) * 100
    pct_test = n_test_anom / len(df_test) * 100

    print(f"      -> Anomalies train : {n_train_anom} ({pct_train:.1f}%)")
    print(f"      -> Anomalies test  : {n_test_anom} ({pct_test:.1f}%)")
    print(f"      -> Ratio test/train : {pct_test/max(pct_train,0.01):.2f} "
          f"(proche de 1.0 = bonne généralisation)")

    # Graphique de validation temporelle
    plt.figure(figsize=(15, 6))

    plt.plot(df_train["TIME"], df_train["delta_t_propre"],
             color="lightsteelblue", linewidth=0.7, label="Train", zorder=1)
    plt.plot(df_test["TIME"], df_test["delta_t_propre"],
             color="#93c5fd", linewidth=0.7, label="Test", zorder=1)

    anom_train = df_train[df_train["anomalie_val"] == 1]
    anom_test = df_test[df_test["anomalie_val"] == 1]
    plt.scatter(anom_train["TIME"], anom_train["delta_t_propre"],
                color="orange", s=15, label=f"Anomalies train ({n_train_anom})", zorder=3)
    plt.scatter(anom_test["TIME"], anom_test["delta_t_propre"],
                color="red", s=15, label=f"Anomalies test ({n_test_anom})", zorder=3)

    plt.axvline(date_coupe, color="gray", linestyle="--", linewidth=1.5,
                label=f"Coupure ({date_coupe.strftime('%d/%m/%Y')})")

    plt.title("Validation temporelle — Modèle entraîné sur la 1ère moitié, testé sur la 2nde")
    plt.xlabel("Date")
    plt.ylabel("Delta T (°C)")
    plt.legend(fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("outputs/validation_temporelle.png", dpi=120)
    plt.close()

    return {"n_train": len(df_train), "n_test": len(df_test),
            "pct_train": pct_train, "pct_test": pct_test}


if __name__ == "__main__":
    df = charger(FICHIER_ENTREE)
    df_model = preparer_donnees_modele(df)
    df_model = methode_isolation_forest(df, df_model)
    df_model = methode_seuils_simples(df_model)
    resultats = comparer_les_deux_methodes(df_model)
    tracer_comparaison(df_model, "outputs/comparaison_modeles.png")

    # Validation temporelle
    resultats_val = validation_temporelle(df)

    df_model.to_excel(FICHIER_SORTIE, index=False)

    print()
    print("=" * 50)
    print("COMPARAISON & VALIDATION TERMINÉES")
    print("=" * 50)
    print(f"Graphique comparaison : outputs/comparaison_modeles.png")
    print(f"Graphique validation  : outputs/validation_temporelle.png")
    print(f"Données               : {FICHIER_SORTIE}")
    print()
    print("Interprétation comparaison :")
    if resultats["n_les_deux"] / max(resultats["n_if"], 1) > 0.7:
        print("  Les deux méthodes sont largement d'accord. Dans ce cas, la")
        print("  méthode simple (seuils) suffit probablement : plus facile")
        print("  à expliquer et à justifier auprès des exploitants.")
    else:
        print("  Les deux méthodes divergent pas mal. Isolation Forest capte")
        print("  des anomalies plus subtiles (combinaisons de variables) que")
        print("  les seuils simples ne voient pas — ça justifie son usage,")
        print("  mais il faut valider ces anomalies supplémentaires avec le")
        print("  métier pour confirmer qu'elles sont pertinentes.")
    print()
    print("Interprétation validation temporelle :")
    ratio = resultats_val["pct_test"] / max(resultats_val["pct_train"], 0.01)
    if 0.5 <= ratio <= 2.0:
        print(f"  Le ratio test/train ({ratio:.2f}) est proche de 1.0 : le modèle")
        print("  généralise bien aux données futures qu'il n'a jamais vues.")
    else:
        print(f"  Le ratio test/train ({ratio:.2f}) est éloigné de 1.0 : le modèle")
        print("  pourrait avoir un biais temporel (à investiguer).")
