import pytest
import pandas as pd
from data_contracts.synthetic.generator import generate_cohort


@pytest.fixture(scope="session")
def synthetic_cohort():
    return generate_cohort(n_patients=20, vitals_per_patient=10)


@pytest.fixture(scope="session")
def synthetic_vitals_df(synthetic_cohort):
    return pd.DataFrame(synthetic_cohort["vitals"])
