import random
import sqlite3
from datetime import datetime
import pandas as pd

random.seed(123)
DB_PATH = "careflow_warehouse.db"

DEPARTMENTS = [
    ("Cardiology", 45, 12),
    ("Orthopedics", 40, 6),
    ("Neurology", 35, 10),
    ("General Medicine", 80, 8),
    ("Oncology", 30, 6),
    ("Pediatrics", 40, 8),
    ("Nephrology", 25, 6),
    ("Gastroenterology", 30, 4),
    ("Pulmonology", 28, 8),
    ("Emergency Care", 32, 14),
]

now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
rows = []
for dept, total_beds, icu_beds in DEPARTMENTS:
    occ_rate = random.uniform(0.68, 0.94)
    occupied = int(round(total_beds * occ_rate))
    icu_occ = int(round(icu_beds * random.uniform(0.65, 0.98)))
    rows.append({
        "department": dept,
        "total_beds": total_beds,
        "occupied_beds": occupied,
        "available_beds": total_beds - occupied,
        "occupancy_pct": round((occupied / total_beds) * 100, 1),
        "icu_total": icu_beds,
        "icu_occupied": icu_occ,
        "icu_occupancy_pct": round((icu_occ / icu_beds) * 100, 1),
        "updated_at": now,
    })

df = pd.DataFrame(rows)
conn = sqlite3.connect(DB_PATH)
df.to_sql("dim_ward_capacity", conn, if_exists="replace", index=False)
conn.close()
print(f"Loaded {len(df)} departments into dim_ward_capacity | Total Beds: {df['total_beds'].sum()} | Avg Occupancy: {df['occupancy_pct'].mean():.1f}%")
