# CareFlow ETL — Healthcare Operations & Billing Data Pipeline

An end-to-end **Medallion Architecture (`Bronze → Silver → Gold`)** data pipeline built in Python and SQL to ingest, clean, mask, validate, and reconcile hospital encounter and billing records.

## Features
- **Synthetic Messy Data Generator (`src/generate_data.py`):** Simulates hospital exports with duplicates, inconsistent department casing, mixed date formats, missing `patient_id` values, negative bills, and invalid discharge dates.
- **PII Masking & Privacy:** Masks patient names and SHA-256 hashes phone numbers before staging and warehouse loading.
- **Vectorized Data Quality Checks:** Uses Pandas boolean masks instead of slow row-by-row loops to validate records and quarantine bad rows into `data/rejected/` and `etl_rejected_records`.
- **Parquet Staging (Silver Layer):** Writes compressed, schema-preserving `.parquet` files using `pyarrow`.
- **Idempotent Star Schema Loading (Gold Layer):** Uses `INSERT OR REPLACE` (`UPSERT`) into SQLite (`dim_patient`, `dim_department`, `fact_billing`) so re-runs never create duplicates.
- **Audit Logging & Financial Reconciliation:** Logs every run in `etl_run_logs` and checks that raw valid billing totals match warehouse totals (variance = `0.00`).
- **Lightweight Dashboard (`dashboard/app.py`):** Optional Streamlit dashboard for live monitoring.

## Project Structure
```text
careflow-etl/
├── .vscode/
│   └── settings.json
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/          # Bronze: raw CSV exports
│   ├── staging/      # Silver: clean Parquet files
│   └── rejected/     # Quarantined bad rows
├── logs/             # Pipeline execution logs
├── sql/
│   ├── schema.sql
│   └── analytics_queries.sql
├── src/
│   ├── generate_data.py
│   ├── etl_pipeline.py
│   └── reconciliation.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Quick Start (Windows / VS Code)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. Generate synthetic messy hospital data
python src/generate_data.py

# 2. Run the ETL pipeline
python src/etl_pipeline.py

# 3. View reconciliation & analytics report
python src/reconciliation.py

# 4. (Optional) Launch the Streamlit dashboard
streamlit run dashboard/app.py
```

## Production Upgrade Path
In a cloud production environment, local raw/staging files map to **AWS S3 / GCS**, SQLite swaps to **PostgreSQL / Redshift / BigQuery**, orchestration runs on **Apache Airflow**, and transformations scale with **PySpark / dbt**.
