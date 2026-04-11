"""
Run Great Expectations suites at Bronze, Silver, and Gold tiers.
Failures at Bronze quarantine the batch; failures at Silver/Gold trigger alerts.
"""
from __future__ import annotations
import logging
import sys

import great_expectations as ge
from great_expectations.checkpoint import SimpleCheckpoint

from data_contracts.validation.bronze_expectations import get_vitals_suite, get_labs_suite

logger = logging.getLogger(__name__)


def run_bronze_checks(vitals_path: str, labs_path: str) -> bool:
    """Returns True if all expectations pass."""
    context = ge.get_context()
    all_passed = True

    for path, suite_fn, name in [
        (vitals_path, get_vitals_suite, "bronze.vitals"),
        (labs_path,   get_labs_suite,   "bronze.labs"),
    ]:
        suite = suite_fn()
        batch = context.get_batch(
            {"path": path, "datasource_name": "bronze_parquet"},
            suite,
        )
        result = context.run_validation_operator(
            "action_list_operator",
            assets_to_validate=[batch],
        )
        if not result["success"]:
            logger.error("bronze_expectations_failed", suite=name, path=path)
            all_passed = False
        else:
            logger.info("bronze_expectations_passed", suite=name)

    return all_passed


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--vitals-path", required=True)
    p.add_argument("--labs-path",   required=True)
    args = p.parse_args()
    passed = run_bronze_checks(args.vitals_path, args.labs_path)
    sys.exit(0 if passed else 1)
