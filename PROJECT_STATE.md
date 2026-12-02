# PROJECT_STATE.md — Urban Mobility Data Platform

## Current status
- Phase: 1 (Data exploration and architecture; T2 remains in progress)
- Recently completed: B2 Bronze ingestion (T8-T11)
- Next action: finish the T2 weather-source comparison and timestamp alignment decision; then continue with T12

## Open decisions
- Main warehouse: PostgreSQL (default) vs Databricks SQL. Decide at T16 (day 8).
- Whether Databricks can reach Divvy files directly (restricted outbound internet). Test in T12.
- Split of work between Spark Gold and dbt marts. Propose in T4.

## Plan
| Day | Phase | Task | Status |
|---|---|---|---|
| 1 | 1 | T1 Divvy exploration (3 months) | APPROVED |
| 1 | 1 | T2 Weather + Chicago open data exploration | IN PROGRESS |
| 2 | 1 | T3 Data dictionary + volume estimate | |
| 2 | 1 | T4 Architecture diagram + decisions doc + repo structure | |
| 3 | 2 | T5 Python env, project skeleton, .env | |
| 3 | 2 | T6 Docker Compose: Postgres + MinIO | DONE |
| 3 | 2 | T7 Service connectivity test script | DONE |
| 4 | 3 | T8 Divvy downloader (idempotent) | DONE |
| 4 | 3 | T9 Weather ingestion | DONE |
| 5 | 3 | T10 Chicago open data ingestion | DONE |
| 5 | 3 | T11 Bronze to MinIO + logging + rerun test | DONE |
| 6 | 4 | T12 Databricks Free Edition setup + load Bronze | |
| 6 | 4 | T13 Silver: PySpark cleaning | |
| 7 | 4 | T14 Weather join + validation rules | |
| 7 | 4 | T15 Gold aggregates | |
| 8 | 5 | T16 Grain + star schema design | |
| 8 | 5 | T17 DDL + load warehouse | |
| 9 | 6 | T18 dbt init + staging models | |
| 9 | 6 | T19 Dimensions + fact | |
| 10 | 6 | T20 Marts + dbt tests + docs | |
| 11 | 7 | T21 Airflow in Docker + first DAG | |
| 11 | 7 | T22 Full DAG: retries, backfill, dbt step | |
| 12 | 8 | T23 Kafka producer (replay of historical trips) | |
| 12 | 8 | T24 Consumer, dedup, batch vs stream comparison | |
| 13 | 9 | T25 pytest suite | |
| 13 | 9 | T26 GitHub Actions CI + ruff | |
| 14 | 10 | T27 Scheduled run (GitHub Actions) + free hosted Postgres | |
| 15 | 11 | T28 Power BI, 5 pages | |

## Cut order if behind schedule
1. Snowflake  2. Terraform  3. Kafka depth  4. Optional Chicago dataset

## Completed tasks
- T1 (approved with minor cleanups, see Known issues)
- T6-T11: local Postgres/MinIO services, connectivity check, and idempotent Bronze ingestion

## Bronze ingestion results
- 25 MinIO objects: 12 monthly Divvy CSVs, 12 monthly weather JSON responses, and the Chicago community-areas JSON.
- Weather covers November 2025 through October 2026: 8,760 hourly rows in `America/Chicago`; September 2026 has 720 rows and October has 744.
- The Chicago dataset contains 77 unique community areas.
- Re-running the September/October 2026 command skipped all five objects, with the Bronze object count unchanged at 5.
- The January 2026 S3 archive contains a CSV named `202501-divvy-tripdata.csv`; its trip dates validate as January 2026, with 23 December 31 boundary records. The unchanged bytes are stored under the expected `202601` key.

## Approved components
- notebooks/01_divvy_exploration.ipynb (exploration only)

## Implemented (pending user review)
- `docker-compose.yml`: Postgres and MinIO with health checks, named volumes, `.env` credentials, and Bronze bucket initialization.
- `ingestion/`: idempotent Divvy, Open-Meteo, and Chicago Socrata ingestion.

## Technical decisions (backed by T1 evidence)
- Medallion layers: Bronze = original files untouched, read with dtype=str. Silver = typed, cleaned Parquet. Gold = aggregates.
- ride_id: 16-char hex in 2023 and Sep 2026, but 13-19 digit numbers in Oct 2026. Never infer types in Bronze.
- Station IDs changed scheme (mixed legacy IDs in 2023, CHI + 5 digits in 2026), so a cross-year station dimension needs a stable key beyond station_id.
- About 15% (Sep 2023) and 21% (Sep 2026) of trips have no start station; these rows have 1-2 decimal coordinates.
- Timestamps: seconds precision in 2023, milliseconds in 2026, no timezone in either. Parse with an explicit format in Silver.
- 51 trips that started on Aug 31 are in the Sep 2026 file, so dedupe on ride_id, never on filename or month.
- Volume: about 1 GB/year raw CSV (assumes Sept = 14% of the year, to be verified). Parquet/CSV ratio 0.25 measured on an all-string frame (upper bound).
- Spark is not justified by data volume (about 1 GB/year). We use it deliberately for learning and CV relevance, via Databricks Free Edition.
- Kafka = simulated replay, clearly labeled as simulation.

## Verify in Silver
- ~25 h duration cap (hypothesis), 50 negative durations in Sep 2023 (quarantine, do not silently swap), sub-minute trips, bounding box source, null-end-coordinate rows (all classic bikes, median 25 h), station-name checks (depot rows like Hubbard test station), August overlap.

## Known issues
- T1 notebook: rename `is_lost_timeout` to `is_over_24h`; fix 36.58 MB vs 36.59 MB and +15.63% vs +15.64% typos.
- Commit messages must describe the change (previous ones were just "t1").

## Known bugs
(none)