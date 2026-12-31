-- 1. Department Performance Summary (Volume, ALOS, Valid Billing)
SELECT
    f.department,
    d.specialty_group,
    COUNT(f.claim_id) AS total_encounters,
    ROUND(AVG(f.length_of_stay_days), 1) AS avg_length_of_stay_days,
    SUM(f.bill_amount) AS total_valid_billing,
    SUM(CASE WHEN f.payment_status = 'PENDING' THEN f.bill_amount ELSE 0 END) AS pending_receivables
FROM fact_billing f
LEFT JOIN dim_department d ON f.department = d.department_name
GROUP BY f.department, d.specialty_group
ORDER BY total_valid_billing DESC;

-- 2. 30-Day Patient Readmission Check (using Window Functions)
WITH ordered_visits AS (
    SELECT
        patient_id,
        claim_id,
        department,
        admission_date,
        LAG(discharge_date) OVER (PARTITION BY patient_id ORDER BY admission_date) AS prev_discharge_date
    FROM fact_billing
)
SELECT
    patient_id,
    claim_id,
    department,
    admission_date,
    prev_discharge_date,
    CAST(julianday(admission_date) - julianday(prev_discharge_date) AS INTEGER) AS days_since_last_discharge
FROM ordered_visits
WHERE prev_discharge_date IS NOT NULL
  AND (julianday(admission_date) - julianday(prev_discharge_date)) <= 30;

-- 3. Latest Pipeline Run Audit & Reconciliation Status
SELECT
    run_id,
    start_time,
    rows_read,
    rows_deduplicated,
    rows_loaded,
    rows_rejected,
    raw_valid_sum,
    warehouse_sum,
    variance,
    status
FROM etl_run_logs
ORDER BY start_time DESC
LIMIT 5;
