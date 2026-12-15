# energy-pipeline

![tests](https://github.com/Allan-Diny/TP-processus-data-DINY/actions/workflows/tests.yml/badge.svg)

Ce projet nettoie la consommation électrique de la région Provence-Alpes-Côte d'Azur et la météo de Marseille, puis les assemble dans une table horaire unique, prête pour l'analyse.

# Réponses aux questions

Les réponses aux questions de chaque TP se trouvent dans le dossier `reponses_questions/` :

- TP1 : [TP1_Reponses.txt](reponses_questions/TP1_Reponses.txt)
- TP2 : [TP2_reponses.txt](reponses_questions/TP2_reponses.txt)
- TP3 : [TP3_reponses.txt](reponses_questions/TP3_reponses.txt)
- TP4 : [TP4_reponses.txt](reponses_questions/TP4_reponses.txt)
- TP5 : [TP5_reponses.txt](reponses_questions/TP5_reponses.txt)
- TP6 : [TP6_reponses.txt](reponses_questions/TP6_reponses.txt)

# Données 
Les deux fichiers sources sont dans **data/frozen/**.
- *consumption_paca.csv*, consommation et production d'électricité en PACA, toutes les 15 ou 30 minutes depuis novembre 2024.
- *weather_marseille.csv*, température, vitesse du vent et humidité à Marseille, toutes les heures.

# Installation
Python 3.11 ou plus récent est nécessaire.

Récupérer le projet : 
`git clone https://github.com/Allan-Diny/TP-processus-data-DINY.git`<br>
`cd TP1`.

Avec uv <br>
`uv sync`<br>
Avec conda<br>
`conda activate mlops
pip install -e . --group dev`

# Pipeline

Le pipeline récupère les données, les vérifie, les transforme, les vérifie à nouveau, puis enregistre la table horaire :

```
ingest -> validate -> transform -> validate -> save
```

| Étape | Rôle | Fichier |
|---|---|---|
| ingest | Récupère les données brutes depuis les API (ODRÉ, Open-Meteo) ou depuis la copie figée | `ingest.py` |
| validate | Vérifie la consommation brute avec un schéma pandera | `validate.py` |
| transform | Nettoie la consommation et la météo, puis les assemble en table horaire | `transform.py` |
| validate | Vérifie la table horaire finale (timestamps UTC, uniques, triés, valeurs dans les bonnes plages) | `validate.py` |
| save | Enregistre la table dans `data/processed/energy_hourly.parquet` | `pipeline.py` |

Si une validation échoue, le pipeline s'arrête avec le code 1 et n'enregistre rien.

## Lancer le pipeline

À partir de la copie figée (sans internet) :
```bash
uv run python -m energy_pipeline.pipeline --source frozen
```

À partir des API en ligne (10 derniers jours par défaut) :
```bash
uv run python -m energy_pipeline.pipeline --source api --days 10
```

Avec conda, retirer `uv run` devant les commandes.

Le pipeline peut être relancé sans risque autant de fois que nécessaire : il est idempotent, les heures déjà présentes sont remplacées par les nouvelles valeurs, sans créer de doublons.

# Tests
`uv run pytest # Test automatique`



# Application

Une application web Streamlit présente les résultats du projet dans 4 onglets :

| Onglet | Contenu |
|---|---|
| Indicators | Les indicateurs clés (pic, énergie, thermosensibilité, part renouvelable, ratio week-end) et deux graphiques |
| High-demand day | La probabilité qu'un jour soit de forte demande, avec un seuil de décision réglable, et des prédictions en lot à partir d'un CSV |
| Types of day | Les deux types de journée trouvés par k-means (Winter day, Summer day) |
| Monitoring | La fraîcheur et la complétude des données |

Lancer l'application :
```bash
uv run streamlit run app/streamlit_app.py
```
Puis ouvrir http://localhost:8501 dans le navigateur. Avec conda : `streamlit run app/streamlit_app.py`.

L'application lit uniquement des fichiers du dépôt : la table `data/processed/energy_hourly.parquet` et les modèles exportés dans `models/`. Elle fonctionne donc sur une copie propre du dépôt, sans `mlflow.db`.

Après un nouvel entraînement, mettre à jour les modèles de l'application :
```bash
uv run python -m energy_pipeline.export_models
```
puis commiter le dossier `models/`.

Après un refresh des données : `git pull`, puis relancer l'application.

# Automatisation

Deux workflows GitHub Actions tournent automatiquement. Leurs fichiers sont dans `.github/workflows/`, à la racine du dépôt.

| Workflow | Quand | Ce qu'il fait |
|---|---|---|
| `tests` (`tests.yml`) | À chaque push, sur toutes les branches, et à chaque pull request | Installe le projet avec `uv sync --locked`, puis lance `ruff check`, `ruff format --check` et `pytest` |
| `refresh data` (`refresh.yml`) | Tous les jours à 05:17 UTC (06:17 à Paris en hiver, 07:17 en été), ou à la main avec le bouton **Run workflow** | Lance le pipeline sur les 10 derniers jours (`--source api --days 10`) et commite `data/processed/energy_hourly.parquet` s'il a changé |

Les commits de mise à jour des données sont faits par `github-actions`, avec le message `Refresh data AAAA-MM-JJ`. S'il n'y a pas de nouvelles données, le workflow affiche `No new data.` et ne fait aucun commit.

Les modifications du code passent par une branche et une pull request. Elles ne sont fusionnées dans `main` que si le workflow `tests` est vert.

**Où voir les résultats :**
- le badge en haut de ce README indique si les tests passent sur `main` ;
- l'onglet **Actions** du dépôt liste toutes les exécutions, avec le journal de chaque étape ;
- l'historique des commits montre les mises à jour des données faites par `github-actions` ;
- en cas d'échec, par exemple une validation refusée ou une API indisponible, l'exécution passe au rouge, rien n'est enregistré et GitHub envoie un e-mail.

Les clés d'API éventuelles ne sont jamais écrites dans le code : elles sont dans un fichier `.env` en local (ignoré par Git) et dans les secrets du dépôt sur GitHub.

Après une exécution planifiée, lancer `git pull` avant de travailler, pour récupérer la table mise à jour.

# Colonne de la sortie
| Colonne | Signification | Unité |
|---|---|---|
| `timestamp` | Début de l'heure, en temps universel (UTC) | date et heure |
| `consumption_mw` | Consommation électrique moyenne en PACA sur l'heure | MW |
| `solar_mw` | Production solaire moyenne sur l'heure | MW |
| `wind_mw` | Production éolienne moyenne sur l'heure | MW |
| `hydro_mw` | Production hydraulique moyenne sur l'heure | MW |
| `thermal_mw` | Production thermique moyenne sur l'heure | MW |
| `temperature_c` | Température de l'air à 2 m à Marseille | °C |
| `wind_kmh` | Vitesse du vent à 10 m à Marseille | km/h |
| `humidity_pct` | Humidité relative de l'air à 2 m à Marseille | % |

Toutes les heures sont en UTC : chaque jour compte 24 heures, sans trou ni doublon aux changements d'heure.