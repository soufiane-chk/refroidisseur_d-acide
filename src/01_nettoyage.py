# -*- coding: utf-8 -*-

"""
ÉTAPE 1 — NETTOYAGE DES DONNÉES
================================
Ce script prend le fichier Excel brut (export SCADA) et produit un
fichier propre et lisible, prêt pour l'analyse.

Entrée  : data/data_brute.xlsx
Sortie  : outputs/data_propre.xlsx

Ce qu'il fait, dans l'ordre :
1. Charge les données brutes
2. Renomme les colonnes avec des noms compréhensibles (grâce à la légende)
3. Remplace les codes qualité SCADA (Bad/Configure/I-O Timeout) par des NaN
4. Supprime les timestamps dupliqués
5. Calcule le Delta T (écart de température = efficacité thermique)
6. Neutralise les valeurs de Delta T physiquement impossibles (négatives)
7. Repère la période d'arrêt connue (à confirmer/ajuster avec le tuteur)
8. Sauvegarde le résultat
"""

import os
import pandas as pd

FICHIER_SOURCE = "data/data_brute.xlsx"  
FICHIER_SORTIE = "outputs/data_propre.xlsx"

os.makedirs("outputs", exist_ok=True)

LEGENDE_TAGS = {
    "S_MC_SULF_023_B": "niveau_reservoir_ou_pression",
    "S_MC_SULF_PHI5306X-3_B": "ph_produit",
    "S_MC_SULF_AI3302_B": "concentration_acide_1_pct",
    "S_MC_SULF_FI3412_B": "debit_1",
    "S_MC_SULF_AI3301_B": "concentration_acide_2_pct",
    "S_MC_SULF_TI1100_B": "temp_acide_chaud_entrant",
    "S_MC_SULF_AI1100_B": "circuit_eau_refroidissement",
    "S_MC_SULF_TI5303-4X_B": "temp_eau_refroidissement",
    "S_MC_SULF_TI1105_B": "temp_sortie_acide",
    "S_MC_SULF_FI1300_B": "debit_2",
    "S_MC_SULF_AI1200_B": "purete_concentration_acide",
    "S_MC_SULF_TI1300_B": "temp_acide_refroidi",
}

CODES_QUALITE_INVALIDES = ["Bad", "Configure", "I/O Timeout"]
COLONNES_AVEC_CODES_QUALITE = [
    "ph_produit",
    "concentration_acide_1_pct",
    "concentration_acide_2_pct",
    "temp_eau_refroidissement",
    "debit_2",
]
SEUIL_DEBIT_ARRET = 50


def charger_donnees(chemin):
    print(f"[1/8] Chargement de {chemin}...")
    apercu = pd.read_excel(chemin, sheet_name=0, header=None, nrows=6)

    if str(apercu.iloc[0, 0]).strip().lower() == "start time":
        print("      -> format détecté : export historian (en-têtes multi-lignes)")
        df = _charger_format_historian(chemin)
    else:
        print("      -> format détecté : fichier simple")
        df = pd.read_excel(chemin)

    print(f"      -> {len(df)} lignes, {df.shape[1]} colonnes")
    return df


def _charger_format_historian(chemin):
    raw = pd.read_excel(chemin, sheet_name=-1, header=None)

    noms_colonnes = raw.iloc[4].tolist()
    noms_colonnes[0] = "a_supprimer"
    noms_colonnes[1] = "TIME"

    df = raw.iloc[5:].copy()
    df.columns = noms_colonnes
    df = df.drop(columns=["a_supprimer"])
    df["TIME"] = pd.to_datetime(df["TIME"], errors="coerce")
    df = df.dropna(subset=["TIME"]).reset_index(drop=True)

    for col in df.columns:
        if col != "TIME":
            converti = pd.to_numeric(df[col], errors="coerce")
            if converti.notna().sum() >= df[col].notna().sum() * 0.5:
                df[col] = converti
    if "Delta_T" in df.columns:
        df = df.drop(columns=["Delta_T"])

    return df


def renommer_colonnes(df):
    print("[2/8] Renommage des colonnes avec la légende des tags...")
    df = df.rename(columns=LEGENDE_TAGS)
    return df


def nettoyer_codes_qualite(df):
    print("[3/8] Nettoyage des codes qualité SCADA...")
    for col in COLONNES_AVEC_CODES_QUALITE:
        if col not in df.columns:
            continue
        n_invalides = df[col].isin(CODES_QUALITE_INVALIDES).sum()
        df[col] = df[col].replace(CODES_QUALITE_INVALIDES, pd.NA)
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if n_invalides > 0:
            print(f"      -> {col} : {n_invalides} valeur(s) invalide(s) -> NaN")
    return df


def supprimer_doublons(df):
    print("[4/8] Suppression des timestamps dupliqués...")
    n_avant = len(df)
    df = df.drop_duplicates(subset="TIME", keep="first")
    df = df.sort_values("TIME").reset_index(drop=True)
    n_supprimes = n_avant - len(df)
    print(f"      -> {n_supprimes} ligne(s) en double supprimée(s)")
    return df


def calculer_delta_t(df):
    print("[5/8] Calcul du Delta T (efficacité thermique)...")
    df["delta_t"] = df["temp_acide_chaud_entrant"] - df["temp_acide_refroidi"]
    print(f"      -> delta_t créée (moyenne brute : {df['delta_t'].mean():.1f} °C)")
    return df


def nettoyer_delta_t(df):
    print("[6/8] Neutralisation des valeurs de Delta T impossibles...")
    n_negatifs = (df["delta_t"] < 0).sum()
    df["delta_t"] = df["delta_t"].where(df["delta_t"] >= 0)
    df["delta_t_propre"] = df["delta_t"].interpolate(method="linear", limit=3)
    print(f"      -> {n_negatifs} valeur(s) négative(s) neutralisée(s) (NaN, pas 0)")
    return df


def marquer_periode_arret(df):
    print("[7/8] Détection automatique des périodes d'arrêt (débit quasi nul)...")
    df["periode_arret_connu"] = df["debit_1"] < SEUIL_DEBIT_ARRET
    n_arret = df["periode_arret_connu"].sum()
    print(f"      -> {n_arret} heure(s) détectée(s) comme arrêt "
          f"(débit < {SEUIL_DEBIT_ARRET})")

    # Identification des blocs distincts d'arrêt, pour information
    bloc = (df["periode_arret_connu"] != df["periode_arret_connu"].shift()).cumsum()
    blocs_arret = (
        df[df["periode_arret_connu"]]
        .groupby(bloc)
        .agg(debut=("TIME", "min"), fin=("TIME", "max"), duree_h=("TIME", "count"))
    )
    print(f"      -> {len(blocs_arret)} période(s) d'arrêt distincte(s) détectée(s) :")
    for _, ligne in blocs_arret.iterrows():
        print(f"         - {ligne['debut']} -> {ligne['fin']} ({ligne['duree_h']}h)")
    return df


def sauvegarder(df, chemin):
    print(f"[8/8] Sauvegarde vers {chemin}...")
    df.to_excel(chemin, index=False)
    print(f"      -> Terminé : {len(df)} lignes, {df.shape[1]} colonnes")


if __name__ == "__main__":
    df = charger_donnees(FICHIER_SOURCE)
    df = renommer_colonnes(df)
    df = nettoyer_codes_qualite(df)
    df = supprimer_doublons(df)
    df = calculer_delta_t(df)
    df = nettoyer_delta_t(df)
    df = marquer_periode_arret(df)
    sauvegarder(df, FICHIER_SORTIE)

    print()
    print("=" * 50)
    print("NETTOYAGE TERMINÉ")
    print("=" * 50)
    print(f"Fichier prêt pour l'EDA : {FICHIER_SORTIE}")
