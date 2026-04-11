# Notebooks

Exploratory notebooks for data analysis, model prototyping, and ad-hoc investigation.

## Rules

1. **Never import from notebooks into production code.** All production logic lives in `etl/`, `features/`, `models/`, or `serving/`.
2. **Strip output before committing.** Use `jupyter nbconvert --clear-output` or the pre-commit hook.
3. **Never load real PHI.** Use `data_contracts/synthetic/samples/` for notebook exploration.
4. **Name notebooks** with date and author: `YYYYMMDD_author_description.ipynb`

## Contents

| Notebook | Description |
|----------|-------------|
| `exploratory/` | EDA on synthetic cohorts |
| `modeling/` | Model prototyping and SHAP analysis |
| `evaluation/` | Calibration curves, subgroup deep-dives |
