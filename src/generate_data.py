"""
Generates realistic synthetic Indian hospital patient and billing CSVs
with deliberate data quality issues (duplicates, missing IDs, bad dates,
negative bill amounts, and inconsistent department casing).
"""

import os
import random
from datetime import datetime, timedelta
import pandas as pd
from faker import Faker

fake = Faker("en_IN")
random.seed(42)

RAW_DIR = os.path.join("data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

DEPARTMENTS = [
    "Cardiology",
    "Orthopedics",
    "Neurology",
    "General Medicine",
    "Oncology",
    "Pediatrics",
    "Nephrology",
    "Gastroenterology",
    "Pulmonology",
    "Emergency Care",
]

MESSY_DEPT_VARIANTS = {
    "Cardiology": ["cardio", "CARDIOLOGY", "Cardiology"],
    "Orthopedics": ["ortho", "orthopedics", "Orthopedics"],
    "Neurology": ["neuro", "Neurology", "NEUROLOGY"],
    "General Medicine": ["gen med", "General Medicine", "general medicine"],
    "Oncology": ["onco", "Oncology"],
    "Pediatrics": ["pedia", "PEDIATRICS", "Pediatrics"],
    "Nephrology": ["nephro", "Nephrology"],
    "Gastroenterology": ["gastro", "Gastroenterology"],
    "Pulmonology": ["pulmo", "Pulmonology"],
    "Emergency Care": ["emergency", "ER", "Emergency Care"],
}

STATUSES = ["PAID", "PAID", "PAID", "PENDING", "INSURANCE_REVIEW"]
AGE_GROUPS = ["0-18", "19-30", "31-45", "46-60", "60+"]
CITIES = [
    "Bengaluru",
    "Mysuru",
    "Hosur",
    "Tumakuru",
    "Mangaluru",
    "Hubballi",
    "Chennai",
    "Hyderabad",
]


def generate_patients(n_patients: int = 500) -> pd.DataFrame:
    rows = []
    for i in range(1, n_patients + 1):
        rows.append({
            "patient_id": f"P-{1000 + i}",
            "full_name": fake.name(),
            "phone": fake.msisdn()[:10],
            "age_group": random.choice(AGE_GROUPS),
            "city": random.choice(CITIES),
        })
    return pd.DataFrame(rows)


def generate_billing(patients_df: pd.DataFrame, n_claims: int = 2500) -> pd.DataFrame:
    patient_ids = patients_df["patient_id"].tolist()
    base_date = datetime(2026, 7, 1)
    rows = []

    for i in range(1, n_claims + 1):
        pid = random.choice(patient_ids)
        dept = random.choice(DEPARTMENTS)
        admit = base_date + timedelta(days=random.randint(0, 175))
        los = random.randint(1, 14)
        discharge = admit + timedelta(days=los)
        bill_amount = round(random.uniform(5000, 245000), 2)

        # Introduce deliberate noise for ETL testing
        dept_val = random.choice(MESSY_DEPT_VARIANTS[dept]) if random.random() < 0.25 else dept
        admit_str = admit.strftime("%d/%m/%Y") if random.random() < 0.2 else admit.strftime("%Y-%m-%d")
        discharge_str = discharge.strftime("%Y-%m-%d")

        # Bad rows (roughly 6% of records)
        noise_roll = random.random()
        if noise_roll < 0.02:
            pid = None  # Missing patient_id
        elif noise_roll < 0.04:
            bill_amount = -abs(bill_amount)  # Negative billing amount
        elif noise_roll < 0.06:
            discharge_str = (admit - timedelta(days=2)).strftime("%Y-%m-%d")  # Discharge before admission

        rows.append({
            "claim_id": f"CLM-{5000 + i}",
            "patient_id": pid,
            "department": dept_val,
            "admission_date": admit_str,
            "discharge_date": discharge_str,
            "bill_amount": bill_amount,
            "payment_status": random.choice(STATUSES),
        })

    df = pd.DataFrame(rows)

    # Inject ~3% duplicate claims
    dupes = df.sample(frac=0.03, random_state=42)
    df = pd.concat([df, dupes], ignore_index=True)
    return df


if __name__ == "__main__":
    patients = generate_patients(500)
    billing = generate_billing(patients, 2500)

    patients_path = os.path.join(RAW_DIR, "patients.csv")
    billing_path = os.path.join(RAW_DIR, "billing_claims.csv")

    patients.to_csv(patients_path, index=False)
    billing.to_csv(billing_path, index=False)

    print(f"Generated {len(patients)} patients -> {patients_path}")
    print(f"Generated {len(billing)} billing claims (including noise & duplicates) -> {billing_path}")
