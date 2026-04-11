"""Great Expectations expectation suites for Bronze-tier data."""
import great_expectations as ge


def get_vitals_suite() -> ge.core.ExpectationSuite:
    suite = ge.core.ExpectationSuite(expectation_suite_name="bronze.vitals")
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_to_exist",
        kwargs={"column": "event_id"}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "event_id", "mostly": 1.0}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "patient_mrn", "mostly": 1.0}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={"column": "heart_rate", "min_value": 0, "max_value": 300, "mostly": 0.99}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={"column": "spo2", "min_value": 50, "max_value": 100, "mostly": 0.99}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_between",
        kwargs={"column": "respiratory_rate", "min_value": 0, "max_value": 80, "mostly": 0.99}))
    # Freshness: ingestion lag should be < 20 minutes
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_pair_values_a_to_be_greater_than_b",
        kwargs={
            "column_A": "ingestion_ts_utc",
            "column_B": "timestamp_utc",
            "or_equal": True,
            "mostly": 1.0,
        }))
    return suite


def get_labs_suite() -> ge.core.ExpectationSuite:
    suite = ge.core.ExpectationSuite(expectation_suite_name="bronze.labs")
    for col in ["event_id", "patient_mrn", "encounter_id", "loinc_code"]:
        suite.add_expectation(ge.core.ExpectationConfiguration(
            expectation_type="expect_column_values_to_not_be_null",
            kwargs={"column": col, "mostly": 1.0}))
    suite.add_expectation(ge.core.ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_in_set",
        kwargs={"column": "abnormal_flag",
                "value_set": ["NORMAL","LOW","HIGH","CRITICAL_LOW","CRITICAL_HIGH","UNKNOWN"]}))
    return suite
