"""
Synthetic patient data generator using Faker.
Produces schema-valid Avro-compatible dicts for testing pipelines without PHI.
"""
from __future__ import annotations
import json
import random
import uuid
from datetime import datetime, timezone, timedelta
from faker import Faker

fake = Faker()
random.seed(42)


def _now_ms() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def _ts_ms(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


def synthetic_patient() -> dict:
    return {
        "patient_mrn": f"SYN-{uuid.uuid4().hex[:8].upper()}",
        "age": random.randint(18, 95),
        "sex": random.choice(["M", "F"]),
        "race_ethnicity": random.choice([
            "white_non_hispanic", "black_non_hispanic",
            "hispanic", "asian", "other", "unknown"
        ]),
        "unit": random.choice(["3W", "4E", "ICU-A", "ED", "2N"]),
    }


def synthetic_vital(patient_mrn: str, encounter_id: str,
                    base_time: datetime | None = None) -> dict:
    if base_time is None:
        base_time = datetime.now(timezone.utc) - timedelta(hours=random.uniform(0, 48))
    return {
        "event_id": str(uuid.uuid4()),
        "patient_mrn": patient_mrn,
        "encounter_id": encounter_id,
        "timestamp_utc": _ts_ms(base_time),
        "heart_rate": round(random.gauss(80, 15), 1),
        "systolic_bp": round(random.gauss(120, 18), 1),
        "diastolic_bp": round(random.gauss(75, 12), 1),
        "respiratory_rate": round(random.gauss(16, 3), 1),
        "spo2": round(min(100, random.gauss(97, 2)), 1),
        "temperature_c": round(random.gauss(37.0, 0.5), 1),
        "source_system": "synthea",
        "ingestion_ts_utc": _now_ms(),
    }


def generate_cohort(n_patients: int = 100, vitals_per_patient: int = 20) -> dict:
    patients = [synthetic_patient() for _ in range(n_patients)]
    vitals = []
    for p in patients:
        enc_id = f"ENC-{uuid.uuid4().hex[:8].upper()}"
        base = datetime.now(timezone.utc) - timedelta(hours=48)
        for i in range(vitals_per_patient):
            vitals.append(synthetic_vital(
                p["patient_mrn"], enc_id,
                base + timedelta(hours=i * 2 + random.uniform(-0.5, 0.5))
            ))
    return {"patients": patients, "vitals": vitals}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-patients", type=int, default=100)
    parser.add_argument("--out", default="data_contracts/synthetic/samples/cohort.json")
    args = parser.parse_args()
    cohort = generate_cohort(args.n_patients)
    import os; os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(cohort, f, indent=2)
    print(f"Generated {args.n_patients} synthetic patients → {args.out}")
