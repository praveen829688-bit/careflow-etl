"""
CareFlow ETL: Production-style Healthcare Operations & Billing Pipeline.

Pipeline Architecture (Medallion):
- Bronze: Read raw CSV exports from data/raw/ with schema checks
- Silver: Incremental watermark filtering, vectorized cleaning, deduplication,
          PII masking, Parquet staging, quarantine bad rows
- Gold:   Idempotent UPSERT into SQLite Star Schema + watermark update +
          run audit logging + financial reconciliation + automated alerts
"""

import hashlib
import logging
import os
import sqlite3
import sys
import uuid
from datetime import datetime
import pandas as pd

# Allow importing sibling modules (src/alerts.py) whether run from root or src/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alerts import evaluate_and_log_alerts

# Paths
RAW_PATIENTS_PATH = os.path.join("data", "raw", "patients.csv")
RAW_BILLING_PATH = os.path.join("data", "raw", "billing_claims.csv")
STAGING_PATIENTS_PATH = os.path.join("data", "staging", "patients_clean.parquet")
STAGING_BILLING_PATH = os.path.join("data", "staging", "billing_clean.parquet")
REJECTED_BILLING_PATH = os.path.join("data", "rejected", "rejected_billing.csv")
SCHEMA_SQL_PATH = os.path.join("sql", "schema.sql")
DB_PATH = "careflow_warehouse.db"
LOG_DIR = "logs"

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(os.path.join("data", "staging"), exist_ok=True)
os.makedirs(os.path.join("data", "rejected"), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(LOG_DIR, "etl_pipeline.log")),
    ],
)
logger = logging.getLogger("CareFlowETL")

DEPT_MAP = {
    "cardio": "Cardiology",
    "cardiology": "Cardiology",
    "ortho": "Orthopedics",
    "orthopedics": "Orthopedics",
    "neuro": "Neurology",
    "neurology": "Neurology",
    "gen med": "General Medicine",
    "general medicine": "General Medicine",
    "onco": "Oncology",
    "oncology": "Oncology",
    "pedia": "Pediatrics",
    "pediatrics": "Pediatrics",
    "nephro": "Nephrology",
    "nephrology": "Nephrology",
    "gastro": "Gastroenterology",
    "gastroenterology": "Gastroenterology",
    "pulmo": "Pulmonology",
    "pulmonology": "Pulmonology",
    "emergency": "Emergency Care",
    "er": "Emergency Care",
    "emergency care": "Emergency Care",
}

SPECIALTY_GROUPS = [
    ("Cardiology", "Heart & Vascular"),
    ("Orthopedics", "Bone & Joint"),
    ("Neurology", "Brain & Spine"),
    ("General Medicine", "Internal Medicine"),
    ("Oncology", "Cancer Care"),
    ("Pediatrics", "Child Health"),
    ("Nephrology", "Kidney Care"),
    ("Gastroenterology", "Digestive Care"),
    ("Pulmonology", "Respiratory Care"),
    ("Emergency Care", "Trauma & ER"),
]


def mask_name(name: str) -> str:
    if pd.isna(name):
        return "UNKNOWN"
    return " ".join(part[0] + "***" for part in str(name).split())


def hash_phone(phone: str) -> str:
    if pd.isna(phone):
        return "UNKNOWN"
    return hashlib.sha256(str(phone).encode("utf-8")).hexdigest()[:12]


def standardize_department(dept: str) -> str:
    if pd.isna(dept):
        return "General Medicine"
    return DEPT_MAP.get(str(dept).strip().lower(), "General Medicine")


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="%Y-%m-%d", errors="coerce").fillna(
        pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")
    )


def validate_required_columns(df: pd.DataFrame, required: list, source_name: str) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"[{source_name}] Missing required columns: {missing}")


def init_warehouse(conn: sqlite3.Connection) -> None:
    with open(SCHEMA_SQL_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pipeline_watermarks (
            pipeline_name TEXT PRIMARY KEY,
            last_processed_date TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.executemany(
        "INSERT OR REPLACE INTO dim_department (department_name, specialty_group) VALUES (?, ?)",
        SPECIALTY_GROUPS,
    )
    conn.commit()


def get_watermark(conn: sqlite3.Connection, pipeline_name: str = "billing_claims") -> str | None:
    row = conn.execute(
        "SELECT last_processed_date FROM pipeline_watermarks WHERE pipeline_name = ?",
        (pipeline_name,),
    ).fetchone()
    return row[0] if row else None


def update_watermark(conn: sqlite3.Connection, new_date: str, updated_at: str, pipeline_name: str = "billing_claims") -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO pipeline_watermarks (pipeline_name, last_processed_date, updated_at)
        VALUES (?, ?, ?)
        """,
        (pipeline_name, new_date, updated_at),
    )
    conn.commit()


def validate_and_split_billing(billing_df: pd.DataFrame, run_id: str, timestamp: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = billing_df.copy()
    df["department"] = df["department"].astype("string").str.strip().str.lower().map(DEPT_MAP).fillna("General Medicine")
    df["admission_dt"] = parse_mixed_dates(df["admission_date"])
    df["discharge_dt"] = parse_mixed_dates(df["discharge_date"])
    df["bill_amount"] = pd.to_numeric(df["bill_amount"], errors="coerce")

    missing_pid = df["patient_id"].isna()
    bad_amount = df["bill_amount"].isna() | (df["bill_amount"] <= 0)
    bad_dates = df["admission_dt"].isna() | df["discharge_dt"].isna() | (df["discharge_dt"] < df["admission_dt"])

    rejected_mask = missing_pid | bad_amount | bad_dates
    valid_df = df[~rejected_mask].copy()
    rejected_df = df[rejected_mask].copy()

    if not rejected_df.empty:
        rejected_df["rejection_reason"] = ""
        rejected_df.loc[bad_dates[rejected_mask], "rejection_reason"] = "Discharge date before admission date"
        rejected_df.loc[bad_amount[rejected_mask], "rejection_reason"] = "Invalid negative or null bill_amount"
        rejected_df.loc[missing_pid[rejected_mask], "rejection_reason"] = "Missing patient_id"
        rejected_df["run_id"] = run_id
        rejected_df["rejected_at"] = timestamp

    valid_df["length_of_stay_days"] = (valid_df["discharge_dt"] - valid_df["admission_dt"]).dt.days
    valid_df["admission_date"] = valid_df["admission_dt"].dt.strftime("%Y-%m-%d")
    valid_df["discharge_date"] = valid_df["discharge_dt"].dt.strftime("%Y-%m-%d")
    valid_df["loaded_at"] = timestamp

    valid_cols = [
        "claim_id", "patient_id", "department", "admission_date",
        "discharge_date", "bill_amount", "payment_status",
        "length_of_stay_days", "loaded_at",
    ]
    rej_cols = ["run_id", "claim_id", "patient_id", "department", "bill_amount", "rejection_reason", "rejected_at"]
    return valid_df[valid_cols], (rejected_df[rej_cols] if not rejected_df.empty else pd.DataFrame(columns=rej_cols))


def run_pipeline(full_refresh: bool = False) -> None:
    run_id = str(uuid.uuid4())[:8]
    start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logger.info(f"Starting CareFlow ETL Run ID: {run_id} (full_refresh={full_refresh})")

    conn = sqlite3.connect(DB_PATH)
    init_warehouse(conn)
    last_wm = None if full_refresh else get_watermark(conn)
    logger.info(f"[WATERMARK] Last processed admission_date: {last_wm or 'NONE (initial load)'}")

    # BRONZE
    patients_raw = pd.read_csv(RAW_PATIENTS_PATH)
    billing_raw = pd.read_csv(RAW_BILLING_PATH)

    validate_required_columns(patients_raw, ["patient_id", "full_name", "phone", "age_group", "city"], "patients.csv")
    validate_required_columns(
        billing_raw,
        ["claim_id", "patient_id", "department", "admission_date", "discharge_date", "bill_amount", "payment_status"],
        "billing_claims.csv",
    )

    # Incremental filter by admission_date >= last_watermark (safe against late-arriving edits via UPSERT)
    if last_wm:
        parsed_adm = parse_mixed_dates(billing_raw["admission_date"])
        wm_dt = pd.to_datetime(last_wm)
        billing_raw = billing_raw[parsed_adm >= wm_dt].copy()

    rows_read = len(billing_raw)
    logger.info(f"[BRONZE] Loaded {len(patients_raw)} patients | {rows_read} billing rows in scope")

    # SILVER: Patients
    patients_silver = patients_raw.drop_duplicates(subset=["patient_id"], keep="last").copy()
    patients_silver["masked_name"] = patients_silver["full_name"].apply(mask_name)
    patients_silver["phone_hash"] = patients_silver["phone"].apply(hash_phone)
    patients_silver["updated_at"] = start_time
    patients_silver = patients_silver[["patient_id", "masked_name", "phone_hash", "age_group", "city", "updated_at"]]

    # SILVER: Billing
    billing_deduped = billing_raw.drop_duplicates(subset=["claim_id"], keep="first").copy()
    dupes_removed = rows_read - len(billing_deduped)
    billing_silver, rejected_export = validate_and_split_billing(billing_deduped, run_id, start_time)

    # Save Parquet staging & rejected CSV
    patients_silver.to_parquet(STAGING_PATIENTS_PATH, index=False)
    billing_silver.to_parquet(STAGING_BILLING_PATH, index=False)
    rejected_export.to_csv(REJECTED_BILLING_PATH, index=False)

    logger.info(f"[SILVER] Deduplicated: {dupes_removed} | Valid: {len(billing_silver)} | Quarantined: {len(rejected_export)}")

    # GOLD: Idempotent UPSERT
    conn.executemany(
        """
        INSERT OR REPLACE INTO dim_patient
            (patient_id, masked_name, phone_hash, age_group, city, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        patients_silver.itertuples(index=False, name=None),
    )
    if not billing_silver.empty:
        conn.executemany(
            """
            INSERT OR REPLACE INTO fact_billing
                (claim_id, patient_id, department, admission_date, discharge_date,
                 bill_amount, payment_status, length_of_stay_days, loaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            billing_silver.itertuples(index=False, name=None),
        )
        new_wm = billing_silver["admission_date"].max()
        update_watermark(conn, new_wm, start_time)
        logger.info(f"[WATERMARK] Updated last_processed_date -> {new_wm}")

    if not rejected_export.empty:
        conn.executemany(
            """
            INSERT INTO etl_rejected_records
                (run_id, claim_id, patient_id, department, bill_amount, rejection_reason, rejected_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rejected_export.itertuples(index=False, name=None),
        )

    # Reconciliation
    raw_valid_sum = round(float(billing_silver["bill_amount"].sum()), 2) if not billing_silver.empty else 0.0
    wh_sum_query = "SELECT ROUND(SUM(bill_amount), 2) AS total FROM fact_billing WHERE loaded_at = ?"
    wh_val = pd.read_sql(wh_sum_query, conn, params=(start_time,))["total"].iloc[0]
    warehouse_sum = float(wh_val) if wh_val is not None else 0.0
    variance = round(raw_valid_sum - warehouse_sum, 2)
    status = "SUCCESS" if variance == 0 else "RECONCILIATION_MISMATCH"

    end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO etl_run_logs
            (run_id, start_time, end_time, rows_read, rows_deduplicated, rows_loaded,
             rows_rejected, raw_valid_sum, warehouse_sum, variance, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id, start_time, end_time, rows_read, dupes_removed,
            len(billing_silver), len(rejected_export), raw_valid_sum,
            warehouse_sum, variance, status,
        ),
    )
    conn.commit()

    # Automated Data Quality & Reconciliation Alerts
    alerts = evaluate_and_log_alerts(conn, run_id, rows_read, len(rejected_export), variance)
    if alerts:
        for a in alerts:
            logger.warning(f"[ALERT - {a['severity']}] {a['message']}")
    conn.close()

    logger.info(
        f"[GOLD] Run {run_id} finished | Status: {status} | "
        f"Raw Valid: Rs. {raw_valid_sum:,.2f} | Warehouse: Rs. {warehouse_sum:,.2f} | Variance: Rs. {variance:,.2f}"
    )


if __name__ == "__main__":
    full_flag = "--full" in sys.argv
    run_pipeline(full_refresh=full_flag)
