# energy-pipeline

![tests](https://github.com/Allan-Diny/TP-processus-data-DINY/actions/workflows/tests.yml/badge.svg)

Ce projet nettoie la consommation électrique de la région Provence-Alpes-Côte d'Azur et la météo de Marseille, puis les assemble dans une table horaire unique, prête pour l'analyse.

# Participants
 - Allan DINY ( M2 SID )

# Réponses aux questions 
Les réponses aux questions se trouvent dans le fichier : [TP2_reponses.txt](TP2_reponses.txt). 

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