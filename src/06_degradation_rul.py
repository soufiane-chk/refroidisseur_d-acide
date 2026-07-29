# -*- coding: utf-8 -*-

"""
ÉTAPE 6 — MODÈLE DE DÉGRADATION (RUL SIMPLIFIÉ)
==================================================
Ce script modélise la dégradation progressive du refroidisseur en
analysant la tendance du Delta T au fil du temps (hors périodes d'arrêt).

Il estime :
1. Le taux de dégradation (°C/mois) par régression linéaire
2. La date estimée à laquelle le Delta T passera sous un seuil critique
3. La durée de vie utile restante (RUL = Remaining Useful Life)

ATTENTION : cette estimation est basée sur l'hypothèse que la tendance
actuelle se poursuivra de manière linéaire. En réalité, la dégradation
peut s'accélérer, ralentir, ou être corrigée par une maintenance. Ce
n'est PAS une prédiction certaine, c'est un INDICATEUR D'AIDE À LA
DÉCISION — à utiliser en complément de l'avis des exploitants.

Entrée  : outputs/data_propre.xlsx
Sorties : outputs/degradation_rul.png
          outputs/rul_resultats.xlsx
"""

import os

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import timedelta

FICHIER_ENTREE = "outputs/data_propre.xlsx"

# Seuil critique du Delta T en dessous duquel le refroidissement est
# jugé insuffisant — à valider/ajuster avec le tuteur.
# Valeur par défaut : 30°C (choix conservateur basé sur l'observation
# que le Delta T normal se situe entre 40-60°C selon les données)
SEUIL_CRITIQUE_DELTA_T = 30.0

# Résolution temporelle pour la régression (moyenne quotidienne pour
# lisser le bruit horaire)
RESOLUTION = "1D"

os.makedirs("outputs", exist_ok=True)


def charger(chemin):
    print(f"[1/5] Chargement de {chemin}...")
    df = pd.read_excel(chemin)
    df["TIME"] = pd.to_datetime(df["TIME"])
    print(f"      -> {len(df)} lignes")
    return df


def preparer_serie_quotidienne(df):
    print("[2/5] Préparation de la série quotidienne (hors arrêts)...")
    # On ne garde que les périodes de fonctionnement normal
    df_actif = df[~df["periode_arret_connu"]].copy()
    df_actif = df_actif.dropna(subset=["delta_t_propre"])

    # Moyenne quotidienne pour lisser le bruit
    df_actif = df_actif.set_index("TIME")
    serie = df_actif["delta_t_propre"].resample(RESOLUTION).mean().dropna()
    serie = serie.reset_index()
    serie.columns = ["date", "delta_t_moyen"]

    # Ajouter un index numérique (jours depuis le début) pour la régression
    serie["jours_depuis_debut"] = (serie["date"] - serie["date"].iloc[0]).dt.total_seconds() / 86400

    print(f"      -> {len(serie)} points quotidiens (après exclusion des arrêts)")
    print(f"      -> Période : {serie['date'].iloc[0].strftime('%d/%m/%Y')} "
          f"-> {serie['date'].iloc[-1].strftime('%d/%m/%Y')}")
    return serie


def regression_lineaire(serie):
    print("[3/5] Régression linéaire sur la tendance du Delta T...")

    x = serie["jours_depuis_debut"].values
    y = serie["delta_t_moyen"].values

    # Régression linéaire simple (np.polyfit degré 1)
    pente, ordonnee = np.polyfit(x, y, 1)
    y_pred = pente * x + ordonnee

    # R² pour évaluer la qualité de l'ajustement
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

    # Taux de dégradation en °C/mois
    taux_mensuel = pente * 30.44  # jours moyens par mois

    print(f"      -> Pente : {pente:.4f} °C/jour ({taux_mensuel:.2f} °C/mois)")
    print(f"      -> Ordonnée à l'origine : {ordonnee:.2f} °C")
    print(f"      -> R² : {r2:.4f}")

    if pente < 0:
        print("      -> Tendance DÉCROISSANTE : le Delta T diminue au fil du temps")
        print("         = le refroidisseur perd en efficacité (encrassement probable)")
    else:
        print("      -> Tendance CROISSANTE ou stable : pas de dégradation progressive")

    return pente, ordonnee, r2, taux_mensuel


def estimer_rul(serie, pente, ordonnee):
    print(f"[4/5] Estimation du RUL (seuil critique = {SEUIL_CRITIQUE_DELTA_T}°C)...")

    date_debut = serie["date"].iloc[0]
    date_fin = serie["date"].iloc[-1]
    delta_t_actuel = serie["delta_t_moyen"].iloc[-1]

    if pente >= 0:
        print("      -> Pas de dégradation progressive détectée")
        print("         Le Delta T ne tend pas vers le seuil critique")
        rul_jours = None
        date_critique = None
    else:
        # Résoudre : pente * x + ordonnee = SEUIL_CRITIQUE_DELTA_T
        jours_critique = (SEUIL_CRITIQUE_DELTA_T - ordonnee) / pente
        jours_depuis_debut_actuel = (date_fin - date_debut).total_seconds() / 86400
        rul_jours = jours_critique - jours_depuis_debut_actuel

        if rul_jours <= 0:
            print("      -> Le seuil critique est DÉJÀ atteint selon la tendance")
            date_critique = date_fin
            rul_jours = 0
        else:
            date_critique = date_fin + timedelta(days=rul_jours)
            print(f"      -> Delta T actuel (dernier jour) : {delta_t_actuel:.1f}°C")
            print(f"      -> Date critique estimée : {date_critique.strftime('%d/%m/%Y')}")
            print(f"      -> RUL estimé : {rul_jours:.0f} jours ({rul_jours/30.44:.1f} mois)")

    return rul_jours, date_critique


def tracer_degradation(serie, pente, ordonnee, rul_jours, date_critique):
    print("[5/5] Génération du graphique de dégradation...")

    fig, ax = plt.subplots(figsize=(15, 7))

    # Données réelles
    ax.scatter(serie["date"], serie["delta_t_moyen"],
               color="#3B82F6", s=8, alpha=0.5, label="Delta T quotidien moyen", zorder=2)

    # Droite de régression
    x_reg = serie["jours_depuis_debut"].values
    y_reg = pente * x_reg + ordonnee
    ax.plot(serie["date"], y_reg, color="#EF4444", linewidth=2.5,
            label=f"Tendance linéaire ({pente*30.44:.2f} °C/mois)", zorder=3)

    # Seuil critique
    ax.axhline(SEUIL_CRITIQUE_DELTA_T, color="#F59E0B", linewidth=2, linestyle="--",
               label=f"Seuil critique ({SEUIL_CRITIQUE_DELTA_T}°C)", zorder=1)

    # Extrapolation si dégradation détectée
    if date_critique is not None and rul_jours is not None and rul_jours > 0:
        date_fin = serie["date"].iloc[-1]
        dates_extrapol = pd.date_range(date_fin, date_critique, freq="1D")
        jours_extrapol = [(d - serie["date"].iloc[0]).total_seconds() / 86400
                          for d in dates_extrapol]
        y_extrapol = [pente * j + ordonnee for j in jours_extrapol]

        ax.plot(dates_extrapol, y_extrapol, color="#EF4444", linewidth=2,
                linestyle=":", alpha=0.6, label="Extrapolation", zorder=3)

        # Marquer la date critique
        ax.axvline(date_critique, color="#EF4444", linewidth=1.5, linestyle="-.",
                   alpha=0.5)
        ax.annotate(f"  RUL ≈ {rul_jours:.0f}j\n  ({date_critique.strftime('%d/%m/%Y')})",
                    xy=(date_critique, SEUIL_CRITIQUE_DELTA_T),
                    fontsize=10, fontweight="bold", color="#EF4444",
                    xytext=(10, 30), textcoords="offset points",
                    arrowprops=dict(arrowstyle="->", color="#EF4444"))

    ax.set_title("Modèle de dégradation progressive — Estimation de la durée de vie utile (RUL)",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Delta T moyen quotidien (°C)")
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    plt.savefig("outputs/degradation_rul.png", dpi=120)
    plt.close()


def sauvegarder_resultats(serie, pente, ordonnee, r2, taux_mensuel,
                           rul_jours, date_critique):
    delta_t_actuel = float(serie["delta_t_moyen"].iloc[-1])
    resultats = {
        "pente_jour": pente,
        "taux_mensuel_degC": taux_mensuel,
        "r2": r2,
        "seuil_critique_degC": SEUIL_CRITIQUE_DELTA_T,
        "delta_t_actuel_degC": round(delta_t_actuel, 1),
        "rul_jours": rul_jours if rul_jours is not None else "N/A (pas de dégradation)",
        "date_critique_estimee": (date_critique.strftime('%d/%m/%Y')
                                  if date_critique else "N/A"),
    }

    # Sauvegarder la série quotidienne + la droite de régression
    serie_out = serie.copy()
    serie_out["tendance_lineaire"] = pente * serie["jours_depuis_debut"] + ordonnee
    serie_out.to_excel("outputs/rul_resultats.xlsx", index=False)

    # Sauvegarder le résumé scalaire (RUL, date critique...) : jusqu'ici ce
    # dict n'était qu'imprimé dans la console et jamais persisté, si bien que
    # 07_export_frontend.py n'avait aucun moyen de récupérer rul_jours /
    # date_critique_estimee pour les exposer au dashboard.
    pd.DataFrame([{
        **resultats,
        "rul_jours": rul_jours,  # valeur numérique (ou None), pour rester exploitable en aval
        "date_critique_estimee": date_critique.strftime('%Y-%m-%d') if date_critique else None,
    }]).to_excel("outputs/rul_resume.xlsx", index=False)

    return resultats


if __name__ == "__main__":
    df = charger(FICHIER_ENTREE)
    serie = preparer_serie_quotidienne(df)
    pente, ordonnee, r2, taux_mensuel = regression_lineaire(serie)
    rul_jours, date_critique = estimer_rul(serie, pente, ordonnee)
    tracer_degradation(serie, pente, ordonnee, rul_jours, date_critique)
    resultats = sauvegarder_resultats(serie, pente, ordonnee, r2, taux_mensuel,
                                      rul_jours, date_critique)

    print()
    print("=" * 50)
    print("MODÈLE DE DÉGRADATION TERMINÉ")
    print("=" * 50)
    print(f"Graphique : outputs/degradation_rul.png")
    print(f"Données   : outputs/rul_resultats.xlsx")
    print()
    print("Résumé :")
    for k, v in resultats.items():
        print(f"  {k} : {v}")
    print()
    print("AVERTISSEMENT : cette estimation suppose une dégradation")
    print("linéaire continue. En réalité, une maintenance corrective")
    print("ou un nettoyage peut restaurer l'efficacité du refroidisseur.")
    print("Utiliser comme indicateur d'aide à la décision, pas comme")
    print("prédiction certaine.")
