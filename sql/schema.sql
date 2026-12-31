-- CareFlow ETL: Star Schema & Audit Tables (SQLite / PostgreSQL compatible concepts)

CREATE TABLE IF NOT EXISTS dim_patient (
    patient_id TEXT PRIMARY KEY,
    masked_name TEXT NOT NULL,
    phone_hash TEXT NOT NULL,
    age_group TEXT,
    city TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS dim_department (
    department_name TEXT PRIMARY KEY,
    specialty_group TEXT
);

CREATE TABLE IF NOT EXISTS fact_billing (
    claim_id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    department TEXT NOT NULL,
    admission_date TEXT NOT NULL,
    discharge_date TEXT NOT NULL,
    bill_amount REAL NOT NULL,
    payment_status TEXT NOT NULL,
    length_of_stay_days INTEGER NOT NULL,
    loaded_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES dim_patient(patient_id),
    FOREIGN KEY (department) REFERENCES dim_department(department_name)
);

CREATE TABLE IF NOT EXISTS etl_rejected_records (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    claim_id TEXT,
    patient_id TEXT,
    department TEXT,
    bill_amount REAL,
    rejection_reason TEXT NOT NULL,
    rejected_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS etl_run_logs (
    run_id TEXT PRIMARY KEY,
    start_time TEXT NOT NULL,
    end_time TEXT,
    rows_read INTEGER,
    rows_deduplicated INTEGER,
    rows_loaded INTEGER,
    rows_rejected INTEGER,
    raw_valid_sum REAL,
    warehouse_sum REAL,
    variance REAL,
    status TEXT NOT NULL
);
