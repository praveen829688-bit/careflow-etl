"""
Prints the latest ETL reconciliation report and department analytics summary.
"""

import sqlite3
import pandas as pd

DB_PATH = "careflow_warehouse.db"


def main():
    conn = sqlite3.connect(DB_PATH)

    print("\n=== LATEST ETL RUN AUDIT & RECONCILIATION ===")
    runs = pd.read_sql(
        """
        SELECT run_id, rows_read, rows_deduplicated, rows_loaded, rows_rejected,
               raw_valid_sum, warehouse_sum, variance, status
        FROM etl_run_logs
        ORDER BY start_time DESC
        LIMIT 3
        """,
        conn,
    )
    print(runs.to_string(index=False))

    print("\n=== DEPARTMENT PERFORMANCE SUMMARY ===")
    dept = pd.read_sql(
        """
        SELECT
            f.department,
            d.specialty_group,
            COUNT(f.claim_id) AS encounters,
            ROUND(AVG(f.length_of_stay_days), 1) AS avg_los_days,
            ROUND(SUM(f.bill_amount), 2) AS total_valid_billing
        FROM fact_billing f
        LEFT JOIN dim_department d ON f.department = d.department_name
        GROUP BY f.department, d.specialty_group
        ORDER BY total_valid_billing DESC
        """,
        conn,
    )
    print(dept.to_string(index=False))

    print("\n=== SAMPLE REJECTED RECORDS (TOP 5) ===")
    rejected = pd.read_sql(
        "SELECT claim_id, patient_id, bill_amount, rejection_reason FROM etl_rejected_records ORDER BY record_id DESC LIMIT 5",
        conn,
    )
    print(rejected.to_string(index=False))
    conn.close()


if __name__ == "__main__":
    main()
