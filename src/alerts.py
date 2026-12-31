import logging
import os
import sqlite3
from datetime import datetime

DB_PATH = "careflow_warehouse.db"
LOG_DIR = "logs"
ALERT_LOG_PATH = os.path.join(LOG_DIR, "alerts.log")
REJECTION_THRESHOLD_PCT = 5.0

os.makedirs(LOG_DIR, exist_ok=True)


def init_alerts_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS etl_alerts (
            alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            severity TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def evaluate_and_log_alerts(
    conn: sqlite3.Connection,
    run_id: str,
    rows_read: int,
    rows_rejected: int,
    variance: float,
) -> list[dict]:
    init_alerts_table(conn)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    alerts = []

    if variance != 0:
        alerts.append({
            "severity": "CRITICAL",
            "alert_type": "RECONCILIATION_MISMATCH",
            "message": f"Run {run_id}: Billing variance detected (Rs. {variance:,.2f}). Raw valid sum does not match warehouse sum.",
        })

    rej_rate = (rows_rejected / rows_read * 100) if rows_read > 0 else 0.0
    if rej_rate > REJECTION_THRESHOLD_PCT:
        alerts.append({
            "severity": "WARNING",
            "alert_type": "HIGH_REJECTION_RATE",
            "message": f"Run {run_id}: Rejection rate is {rej_rate:.1f}% ({rows_rejected}/{rows_read} rows), exceeding the {REJECTION_THRESHOLD_PCT:.1f}% threshold.",
        })

    if alerts:
        with open(ALERT_LOG_PATH, "a", encoding="utf-8") as f:
            for a in alerts:
                f.write(f"{now} | {a['severity']} | {a['alert_type']} | {a['message']}\n")
                conn.execute(
                    """
                    INSERT INTO etl_alerts (run_id, severity, alert_type, message, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (run_id, a["severity"], a["alert_type"], a["message"], now),
                )
        conn.commit()
    return alerts


if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    init_alerts_table(conn)
    row = conn.execute(
        "SELECT run_id, rows_read, rows_rejected, variance FROM etl_run_logs ORDER BY start_time DESC LIMIT 1"
    ).fetchone()
    if row:
        triggered = evaluate_and_log_alerts(conn, row[0], row[1], row[2], row[3])
        if triggered:
            for t in triggered:
                print(f"[{t['severity']}] {t['message']}")
        else:
            print("All checks passed. Zero alerts triggered.")
    else:
        print("No ETL runs found yet.")
    conn.close()
