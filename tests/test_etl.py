import os
import sys
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from etl_pipeline import hash_phone, mask_name, standardize_department, validate_and_split_billing


def test_mask_name():
    assert mask_name("Praveen Kumar") == "P*** K***"
    assert mask_name(None) == "UNKNOWN"


def test_hash_phone_is_deterministic_and_masked():
    h1 = hash_phone("9876543210")
    h2 = hash_phone("9876543210")
    assert h1 == h2
    assert len(h1) == 12
    assert "9876" not in h1


def test_standardize_department():
    assert standardize_department("cardio") == "Cardiology"
    assert standardize_department("  ER ") == "Emergency Care"
    assert standardize_department("ortho") == "Orthopedics"
    assert standardize_department(None) == "General Medicine"


def test_rejects_negative_bill_amount():
    sample = pd.DataFrame([
        {
            "claim_id": "CLM-1",
            "patient_id": "P-1001",
            "department": "cardio",
            "admission_date": "2026-10-01",
            "discharge_date": "2026-10-05",
            "bill_amount": 50000.0,
            "payment_status": "PAID",
        },
        {
            "claim_id": "CLM-2",
            "patient_id": "P-1002",
            "department": "ortho",
            "admission_date": "2026-10-01",
            "discharge_date": "2026-10-04",
            "bill_amount": -12000.0,
            "payment_status": "PAID",
        },
    ])
    valid_df, rej_df = validate_and_split_billing(sample, "testrun1", "2026-12-31 09:00:00")
    assert len(valid_df) == 1
    assert valid_df.iloc[0]["claim_id"] == "CLM-1"
    assert len(rej_df) == 1
    assert rej_df.iloc[0]["claim_id"] == "CLM-2"
    assert "negative" in rej_df.iloc[0]["rejection_reason"].lower()


def test_mixed_date_formats_calculate_correct_los():
    sample = pd.DataFrame([
        {
            "claim_id": "CLM-3",
            "patient_id": "P-1003",
            "department": "neuro",
            "admission_date": "03/10/2026",
            "discharge_date": "2026-10-08",
            "bill_amount": 32000.0,
            "payment_status": "PENDING",
        }
    ])
    valid_df, rej_df = validate_and_split_billing(sample, "testrun2", "2026-12-31 09:00:00")
    assert len(rej_df) == 0
    assert int(valid_df.iloc[0]["length_of_stay_days"]) == 5
