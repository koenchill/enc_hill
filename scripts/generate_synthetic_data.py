#!/usr/bin/env python3
"""Generate synthetic patient data for testing."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from data_contracts.synthetic.generator import generate_cohort

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--n-patients", type=int, default=100)
    p.add_argument("--out", default="data_contracts/synthetic/samples/cohort.json")
    args = p.parse_args()
    cohort = generate_cohort(args.n_patients)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(cohort, f, indent=2)
    print(f"Generated {args.n_patients} synthetic patients → {args.out}")
