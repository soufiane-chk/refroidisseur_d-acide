# -*- coding: utf-8 -*-

"""
ÉTAPE 7 — EXPORT DES DONNÉES POUR LE FRONTEND REACT
=====================================================
Ce script agrège les résultats du pipeline (anomalies, RUL, comparaison,
AMDEC) en un seul fichier JSON compact, consommé par le dashboard React
(dossier frontend/).

Format colonnaire (arrays parallèles) pour minimiser la taille. La série
temporelle est exportée à sa résolution native (horaire, sans trous) : les
graphiques ré-échantillonnent eux-mêmes côté client pour rester fluides,
et la page "Données" affiche ainsi un rythme régulier (une ligne par
heure) au lieu de sauts irréguliers.

Entrées : outputs/data_avec_anomalies.xlsx
          outputs/rul_resultats.xlsx
          outputs/data_comparaison_modeles.xlsx
          outputs/data_anomalies_amdec.xlsx
Sortie  : outputs/dashboard_data.json
          frontend/src/dashboard_data.json (copie pour le build Vite)
"""

import os
import sys
import json
import shutil

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from amdec_knowledge import (
    AMDEC_TABLE, MODES_NON_COUVERTS_PAR_CAPTEURS, niveau_urgence,
    meilleure_correspondance_amdec,
)
from config import FEATURES

SORTIE = "outputs/dashboard_data.json"
COPIE_FRONTEND = "frontend/src/dashboard_data.json"

os.makedirs("outputs", exist_ok=True)

# Code court par variable, utilisé côté frontend (clés des séries + libellés capteur)
CODE_COURT = {
    "delta_t_propre": "dt", "debit_1": "d1", "debit_2": "d2",
    "temp_eau_refroidissement": "te", "niveau_reservoir_ou_pression": "nv",
}


def _round(v, n=1):
    return None if pd.isna(v) else round(float(v), n)


def construire_export():
    df = pd.read_excel("outputs/data_avec_anomalies.xlsx")
    df["TIME"] = pd.to_datetime(df["TIME"])
    # Borne haute EXCLUSIVE sur le jour suivant : "<= 2025-02-28" serait
    # interprété comme "2025-02-28 00:00:00" et tronquerait silencieusement
    # les dernières heures de données de ce jour-là.
    borne_haute = pd.Timestamp("2025-02-28") + pd.Timedelta(days=1)
    df = df[(df["TIME"] >= "2024-01-01") & (df["TIME"] < borne_haute)].reset_index(drop=True)
    t0 = df["TIME"].min()

    # Résolution native (horaire) : pas de sous-échantillonnage ici, pour que
    # la page "Données" (et le rythme de lecture 30 min / 1 h) reflète le
    # vrai cadencement des mesures. Les graphiques ré-échantillonnent déjà
    # eux-mêmes côté client (cf. `chartData` dans App.jsx) donc ça ne coûte
    # rien en fluidité d'affichage.
    sub = df.copy()

    # Diagnostic capteur précis par anomalie (variable la plus déviante + son
    # écart-type + le mode de défaillance AMDEC réel associé) : déjà calculé,
    # ligne par ligne, par 04_enrichissement_amdec.py -- on le rattache ici
    # plutôt que de le réestimer côté frontend.
    amdec_e = pd.read_excel("outputs/data_anomalies_amdec.xlsx")
    amdec_e["TIME"] = pd.to_datetime(amdec_e["TIME"])
    sub = sub.merge(
        amdec_e[["TIME", "variable_deviante", "z_score_deviation"]], on="TIME", how="left"
    )

    def col(name, n=1):
        return [_round(v, n) for v in sub[name]]

    series = {
        "h": [int((t - t0).total_seconds() // 3600) for t in sub["TIME"]],
        "dt": col("delta_t_propre"), "tr": col("tendance_encrassement"),
        "sc": col("score_sante", 0),
        "an": [int(v) if not pd.isna(v) else 0 for v in sub["anomalie"]],
        "d1": col("debit_1", 0), "d2": col("debit_2", 0), "ti": col("temp_acide_chaud_entrant"),
        "to": col("temp_acide_refroidi"), "te": col("temp_eau_refroidissement"),
        "nv": col("niveau_reservoir_ou_pression"), "sa": col("score_anomalie_brut", 3),
        "ar": [int(bool(v)) for v in sub["periode_arret_connu"]],
        # Capteur en cause pour ce point (code court, cf. CODE_COURT) + son écart
        # en écarts-types par rapport à la normale -- null si pas une anomalie.
        "vd": [CODE_COURT.get(v) for v in sub["variable_deviante"]],
        "vz": col("z_score_deviation", 2),
    }

    # Dégradation / RUL -- la régression elle-même est déjà calculée par
    # 06_degradation_rul.py ; on relit son résumé plutôt que de la refaire
    # ici (deux implémentations indépendantes du même calcul finiraient
    # par diverger).
    rul = pd.read_excel("outputs/rul_resultats.xlsx")
    rul["date"] = pd.to_datetime(rul["date"])
    daily = {
        "d": [d.strftime("%m-%d") for d in rul["date"]],
        "dt": [_round(v) for v in rul["delta_t_moyen"]],
        "tr": [_round(v) for v in rul["tendance_lineaire"]],
    }

    resume_rul = pd.read_excel("outputs/rul_resume.xlsx").iloc[0]
    rul_jours = resume_rul["rul_jours"]
    date_critique = resume_rul["date_critique_estimee"]

    # Comparaison de modèles
    comp = pd.read_excel("outputs/data_comparaison_modeles.xlsx")
    n_if = int(comp["anomalie_IF"].sum())
    n_seuils = int(comp["anomalie_seuils"].sum())
    n_both = int(((comp["anomalie_IF"] == 1) & (comp["anomalie_seuils"] == 1)).sum())

    # AMDEC (amdec_e déjà chargé plus haut pour le diagnostic capteur par point)
    anom = amdec_e[amdec_e["anomalie"] == 1]
    resume = (anom.groupby(["sous_equipement_amdec", "mode_defaillance_probable", "criticite_amdec"])
              .size().reset_index(name="n").sort_values("criticite_amdec", ascending=False))
    amdec_resume = [{"se": a, "mode": b, "crit": int(c), "n": int(n)}
                    for a, b, c, n in zip(resume["sous_equipement_amdec"],
                                          resume["mode_defaillance_probable"],
                                          resume["criticite_amdec"], resume["n"])]
    amdec_table = [{"se": e["sous_equipement"], "mode": e["mode_defaillance"], "cause": e["cause"],
                    "effet": e["effet"], "det": e["detection_habituelle"], "F": e["F"], "G": e["G"],
                    "N": e["N"], "C": e["C"], "action": e["action_corrective"],
                    "urg": niveau_urgence(e["C"])} for e in AMDEC_TABLE]

    normal = df[df["anomalie"] == 0]
    anomdf = df[df["anomalie"] == 1]
    contrib = {}
    for c in FEATURES:
        m, s = normal[c].mean(), normal[c].std()
        contrib[c] = _round(((anomdf[c] - m) / s).abs().mean(), 2) if s and not pd.isna(s) else 0

    # Correspondance AMDEC réelle par capteur (sous-équipement, mode de
    # défaillance, criticité...) -- calculée une seule fois ici avec la
    # vraie logique métier (meilleure_correspondance_amdec), pour que le
    # frontend n'ait pas à la redevine/dupliquer de son côté.
    var_amdec = {}
    for var, code in CODE_COURT.items():
        corr = meilleure_correspondance_amdec(var)
        if corr:
            var_amdec[code] = {
                "se": corr["sous_equipement"], "mode": corr["mode_defaillance"],
                "action": corr["action_corrective"], "C": corr["C"],
                "urg": niveau_urgence(corr["C"]),
            }

    stats = {
        "total": int(len(df)), "n_anomalies": int(df["anomalie"].sum()),
        "n_arrets": int(df["periode_arret_connu"].sum()),
        "dt_mean": _round(normal["delta_t_propre"].mean()),
        "dt_std": _round(normal["delta_t_propre"].std()),
        "t0": t0.strftime("%Y-%m-%dT%H:%M"),
        "date_debut": df["TIME"].min().strftime("%d/%m/%Y"),
        "date_fin": df["TIME"].max().strftime("%d/%m/%Y"),
        "rul_taux_mensuel": _round(resume_rul["taux_mensuel_degC"], 2),
        "rul_r2": _round(resume_rul["r2"], 3),
        "rul_jours": _round(rul_jours, 0) if pd.notna(rul_jours) else None,
        "rul_date_critique": date_critique if pd.notna(date_critique) else None,
        "dt_actuel": _round(resume_rul["delta_t_actuel_degC"]),
        "comp_if": n_if, "comp_seuils": n_seuils, "comp_both": n_both,
        "contrib": contrib,
    }

    return {"stats": stats, "series": series, "daily": daily,
            "amdec_table": amdec_table, "amdec_resume": amdec_resume,
            "modes_non_couverts": MODES_NON_COUVERTS_PAR_CAPTEURS,
            "var_amdec": var_amdec}


if __name__ == "__main__":
    print("[1/2] Construction de l'export JSON...")
    out = construire_export()
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))

    with open(SORTIE, "w", encoding="utf-8") as f:
        f.write(payload)
    print(f"      -> {SORTIE} ({len(payload)/1024:.0f} Ko, "
          f"{len(out['series']['h'])} points)")

    print("[2/2] Copie vers le frontend...")
    os.makedirs(os.path.dirname(COPIE_FRONTEND), exist_ok=True)
    shutil.copy(SORTIE, COPIE_FRONTEND)
    print(f"      -> {COPIE_FRONTEND}")

    print("\nExport terminé. Lance le frontend avec : cd frontend && npm install && npm run dev")
