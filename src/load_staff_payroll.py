import random
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
from faker import Faker

fake = Faker("en_IN")
random.seed(99)

DB_PATH = "careflow_warehouse.db"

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

ROLE_CONFIG = [
    # (role_category, title, count_per_dept, min_salary, max_salary)
    ("Doctor", "Senior Consultant", 1, 220000, 380000),
    ("Doctor", "Specialist Doctor", 2, 130000, 210000),
    ("Nurse", "Head Nurse", 1, 55000, 75000),
    ("Nurse", "Staff Nurse", 4, 30000, 48000),
    ("Technician", "Lab / Imaging Tech", 2, 28000, 46000),
    ("Admin & Support", "Ward Coordinator / Billing Clerk", 2, 22000, 36000),
]

SHIFTS = ["Morning", "Evening", "Night"]
STATUSES = ["ACTIVE", "ACTIVE", "ACTIVE", "ACTIVE", "ON_LEAVE"]


def main():
    staff_rows = []
    payroll_rows = []
    emp_counter = 1001
    base_hire = datetime(2019, 1, 1)

    for dept in DEPARTMENTS:
        for category, title, count, min_sal, max_sal in ROLE_CONFIG:
            for _ in range(count):
                emp_id = f"EMP-{emp_counter}"
                emp_counter += 1

                raw_name = fake.name()
                full_name = f"Dr. {raw_name}" if category == "Doctor" else raw_name
                base_salary = round(random.uniform(min_sal, max_sal), -2)
                bonus = round(base_salary * random.uniform(0.05, 0.15), -2) if category == "Doctor" else round(base_salary * random.uniform(0.0, 0.08), -2)
                allowances = round(random.uniform(4000, 15000), -2)
                total_monthly_pay = base_salary + bonus + allowances
                hire_date = (base_hire + timedelta(days=random.randint(0, 2500))).strftime("%Y-%m-%d")

                staff_rows.append({
                    "emp_id": emp_id,
                    "full_name": full_name,
                    "category": category,
                    "designation": title,
                    "department": dept,
                    "shift": random.choice(SHIFTS),
                    "experience_yrs": random.randint(2, 22) if category == "Doctor" else random.randint(1, 14),
                    "hire_date": hire_date,
                    "status": random.choice(STATUSES),
                })

                payroll_rows.append({
                    "emp_id": emp_id,
                    "pay_month": "2026-12",
                    "department": dept,
                    "category": category,
                    "base_salary": base_salary,
                    "allowances": allowances,
                    "bonus": bonus,
                    "total_monthly_pay": total_monthly_pay,
                    "annual_cost_est": total_monthly_pay * 12,
                })

    staff_df = pd.DataFrame(staff_rows)
    payroll_df = pd.DataFrame(payroll_rows)

    conn = sqlite3.connect(DB_PATH)
    staff_df.to_sql("dim_staff", conn, if_exists="replace", index=False)
    payroll_df.to_sql("fact_payroll", conn, if_exists="replace", index=False)
    conn.close()

    total_monthly = payroll_df["total_monthly_pay"].sum()
    print(f"Loaded {len(staff_df)} hospital staff & doctors into dim_staff.")
    print(f"Total Monthly Payroll: Rs. {total_monthly:,.2f} (Est. Annual: Rs. {total_monthly * 12:,.2f})")


if __name__ == "__main__":
    main()
