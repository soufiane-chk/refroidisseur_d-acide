# Maintenance prédictive du refroidisseur sulfurique — OCP Safi

Détection d'anomalies **en temps réel** sur un refroidisseur d'acide
sulfurique (échangeur E7301, ligne séchage PSIII), à partir d'un export
SCADA. Modèle non supervisé (Isolation Forest, 5 variables), relié à
l'AMDEC réelle de l'équipement.

Pipeline : **Cadrage → Collecte → Nettoyage → Modélisation → Dashboard → Décision**

## Structure

```
projet_refroidisseur/
├── data/
│   └── data_brute.xlsx              # export SCADA brut
├── src/
│   ├── config.py                    # variables surveillées + hyperparamètres (source unique)
│   ├── 01_nettoyage.py              # nettoyage + Delta T + arrêts
│   ├── 02_eda_et_anomalies.py       # score de santé + Isolation Forest
│   ├── 03_comparaison_modeles.py    # IF vs seuils + validation temporelle
│   ├── 04_enrichissement_amdec.py   # liaison anomalies <-> AMDEC
│   ├── 05_analyse_sensibilite.py    # sensibilité des hyperparamètres
│   ├── 06_degradation_rul.py        # tendance de dégradation (RUL)
│   ├── 07_export_frontend.py        # export JSON pour le frontend React
│   └── amdec_knowledge.py           # base de connaissance AMDEC
├── outputs/                          # généré par les scripts
│   └── dashboard_data.json          # données consommées par le frontend
├── dashboard/                        # dashboard Streamlit (option Python)
│   ├── app.py
│   └── components/
├── frontend/                         # dashboard React/Vite (interface principale)
│   ├── src/App.jsx
│   └── package.json
├── requirements.txt
└── README.md
```

## Installation (une seule fois)

```bash
pip install -r requirements.txt
```

## Utilisation, étape par étape

Exécuter les scripts dans l'ordre, à la racine du projet :

```bash
python src/01_nettoyage.py            # -> outputs/data_propre.xlsx
python src/02_eda_et_anomalies.py     # -> outputs/data_avec_anomalies.xlsx
python src/03_comparaison_modeles.py  # -> validation croisée + temporelle
python src/04_enrichissement_amdec.py # -> outputs/data_anomalies_amdec.xlsx
python src/05_analyse_sensibilite.py  # -> graphiques de sensibilité
python src/06_degradation_rul.py      # -> outputs/rul_resultats.xlsx
python src/07_export_frontend.py      # -> outputs/dashboard_data.json (+ frontend)
```

## Lancer le dashboard

### Option A — Frontend React (recommandé)

Interface de supervision moderne (synoptique animé, mode replay temps
réel, KPI, AMDEC, RUL).

```bash
cd frontend
npm install
npm run dev
```

> Si vous modifiez les données, relancez `python src/07_export_frontend.py`
> pour régénérer `frontend/src/dashboard_data.json`, puis rafraîchissez.

### Option B — Dashboard Streamlit

```bash
streamlit run dashboard/app.py
```

## Ce que fait le pipeline

- Renommage des tags SCADA en noms clairs (légende de l'encadrant)
- Nettoyage des codes qualité (`Bad`, `Configure`, `I/O Timeout`) → NaN
- Suppression des timestamps dupliqués
- Calcul du **Delta T** (efficacité thermique = TI1100 − TI1300)
- Neutralisation des Delta T physiquement impossibles (négatifs → NaN)
- Détection automatique des périodes d'arrêt (débit quasi nul), exclues
  du calcul de tendance et de la détection d'anomalies
- Score de santé multivarié (0–100) sur les 5 variables
- Détection d'anomalies **Isolation Forest** sur 5 variables :
  Delta T, débit 1 (FI3412), eau de refroidissement (TI5303-4X),
  débit 2 (FI1300), niveau réservoir / pression (023)
- Liaison de chaque anomalie au mode de défaillance AMDEC réel
  (criticité F×G×N, action corrective, urgence)

## Contrainte méthodologique importante

Il n'existe **aucun historique de pannes labellisé**. Le modèle est donc
non supervisé. En conséquence, **aucune** matrice de confusion, courbe
ROC/AUC, accuracy, precision ou recall n'est produite — ce seraient des
chiffres inventés. La validation repose sur la concordance entre deux
méthodes indépendantes (Isolation Forest vs seuils ±3σ) et la cohérence
temporelle (train/test chronologique).

## Pistes pour la suite

- Confirmer les dates exactes des arrêts avec le registre d'incidents
- Remplacer le RUL linéaire par un vrai modèle de survie si un historique
  de pannes devient disponible
- Ajouter la concentration/pH au modèle multivarié
- Logique de recommandation de maintenance groupée
