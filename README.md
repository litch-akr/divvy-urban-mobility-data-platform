# Urban Mobility Data Platform

This project collects Chicago Divvy trip data, Open-Meteo weather, and Chicago
community-area reference data. Original source files are stored unchanged in
the `bronze` bucket in MinIO. PostgreSQL is available for local development.

## Local setup

Activate the project's Conda environment and install the dependencies:

```powershell
conda activate urban-mobility-data-platform
python -m pip install -r requirements.txt
```

On first setup, copy `.env.example` to `.env` and set local credentials there.
Do not overwrite an existing `.env` or commit it.

Start Postgres and MinIO, then check connectivity:

```powershell
docker compose up -d --build
docker compose ps
python scripts/check_services.py
```

Compose persists service data in named volumes and creates the MinIO `bronze`
bucket. The check script runs `SELECT 1` against Postgres and lists MinIO
buckets.

## Bronze ingestion

Ingest the initial validation months:

```powershell
python -m ingestion.run_ingestion --months 202609 202610
```

Load November 2025 through October 2026:

```powershell
python -m ingestion.run_ingestion --months 202511 202512 202601 202602 202603 202604 202605 202606 202607 202608 202609 202610
```

Existing objects are skipped before source downloads. Pass `--force` to
download and replace them. The CLI logs each source/month result and object
size.

Bronze keys are deterministic:

```text
divvy/year=YYYY/month=MM/YYYYMM-divvy-tripdata.csv
weather/open-meteo/year=YYYY/month=MM/hourly.json
chicago/community_areas/community_areas.json
```

Weather responses use hourly temperature, precipitation, wind speed, and
snowfall for Chicago with `timezone=America/Chicago`. Ingestion validates
monthly row counts and the 77 Chicago community areas before uploading raw
response bytes.

The public S3 object for January 2026 currently contains a CSV named
`202501-divvy-tripdata.csv`; its trip dates validate as January 2026 (with
December 31 boundary records). Ingestion validates that mismatch and uploads
the unchanged CSV bytes under the expected `202601` Bronze key.

## Traduction française

Ce projet collecte les trajets Divvy de Chicago, les données météo d'Open-Meteo
et les données de référence des secteurs communautaires de Chicago. Les fichiers
sources originaux sont stockés sans modification dans le compartiment `bronze`
de MinIO. PostgreSQL est disponible pour le développement local.

### Installation locale

Activez l'environnement Conda du projet et installez les dépendances :

```powershell
conda activate urban-mobility-data-platform
python -m pip install -r requirements.txt
```

Lors de la première installation, copiez `.env.example` vers `.env` et
configurez-y les identifiants locaux. N'écrasez pas un fichier `.env` existant
et ne le commitez pas.

Démarrez PostgreSQL et MinIO, puis vérifiez leur connectivité :

```powershell
docker compose up -d --build
docker compose ps
python scripts/check_services.py
```

Compose conserve les données dans des volumes nommés et crée le compartiment
MinIO `bronze`. Le script de vérification exécute `SELECT 1` sur PostgreSQL et
affiche la liste des compartiments MinIO.

### Ingestion dans Bronze

Ingérez d'abord les deux mois de validation :

```powershell
python -m ingestion.run_ingestion --months 202609 202610
```

Chargez ensuite la période de novembre 2025 à octobre 2026 :

```powershell
python -m ingestion.run_ingestion --months 202511 202512 202601 202602 202603 202604 202605 202606 202607 202608 202609 202610
```

Avant tout téléchargement, les objets déjà présents sont ignorés. Utilisez
`--force` pour télécharger et remplacer les objets. La commande journalise le
résultat et la taille de chaque source et de chaque mois.

Les clés Bronze sont déterministes :

```text
divvy/year=YYYY/month=MM/YYYYMM-divvy-tripdata.csv
weather/open-meteo/year=YYYY/month=MM/hourly.json
chicago/community_areas/community_areas.json
```

Les réponses météo contiennent les données horaires de température, de
précipitations, de vitesse du vent et de neige pour Chicago, avec
`timezone=America/Chicago`. Avant l'envoi, l'ingestion vérifie le nombre de
lignes horaires mensuelles et la présence des 77 secteurs communautaires de
Chicago.

L'objet S3 public de janvier 2026 contient actuellement un fichier CSV nommé
`202501-divvy-tripdata.csv`, mais ses dates de trajet correspondent bien à
janvier 2026 (avec quelques trajets de bordure datés du 31 décembre).
L'ingestion vérifie cette incohérence de nom et stocke les octets CSV inchangés
sous la clé Bronze attendue `202601`.