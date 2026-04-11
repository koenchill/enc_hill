# Cedar Hill AI/ML Early Warning System

> **Clinical AI infrastructure for in-hospital deterioration prediction at Cedar Hill Regional Medical Center.**

[![CI](https://github.com/cedarhill/early-warning-system/actions/workflows/lint_and_test.yml/badge.svg)](https://github.com/cedarhill/early-warning-system/actions)
[![Model Gate](https://github.com/cedarhill/early-warning-system/actions/workflows/model_gate.yml/badge.svg)](https://github.com/cedarhill/early-warning-system/actions)

---

## Overview

This repository implements the full lifecycle of the Cedar Hill Early Warning System (CH-EWS):
live EHR data ingestion → PHI de-identification → feature engineering → model training →
real-time inference → clinical alert delivery → outcome monitoring → triggered retraining.

## Architecture

```
EHR / HL7 / FHIR ──► Message Bus ──► Bronze (raw) ──► Silver (clean/de-id) ──► Gold (features)
                                                                                        │
                                                                               Feature Store
                                                                                        │
                                                                          Model Training / Registry
                                                                                        │
                                                                       Real-Time Inference Service
                                                                                        │
                                                                        Clinical Work Queue / Alert
                                                                                        │
                                                                         Outcome Linkage / Monitor
                                                                                        │
                                                                          Triggered Retraining DAG
```

See `docs/architecture/` for full diagrams.

## Repository Layout

| Path | Purpose |
|------|---------|
| `.github/workflows/` | CI/CD: linting, contract tests, model gate, env promotion |
| `config/` | Environment configs, model thresholds, pipeline settings |
| `data_contracts/` | Source schemas (Avro), GE expectation suites, synthetic generator |
| `docs/` | Architecture, governance, operations runbooks |
| `etl/` | Connectors, PHI de-id, Bronze/Silver/Gold layer transforms |
| `features/` | Feature store (Feast), label generation, backfill |
| `models/` | Training, evaluation, fairness, experiment tracking, retraining |
| `registry/` | Model cards, promotion policy, rollback runbook |
| `serving/` | Real-time FastAPI service, shadow routing, alert manager |
| `monitoring/` | Data quality (GE), outcome linkage, SLO dashboards |
| `dags/` | Airflow DAGs for every pipeline stage |
| `infra/` | Compute (Docker/Terraform), streaming (Kafka), IAM templates |
| `tests/` | Unit, integration, data-contract, model-behavioral tests |
| `notebooks/` | Exploratory analysis — never used in production code paths |
| `scripts/` | Setup, secrets rotation, synthetic data helpers |

## Quick Start

```bash
# 1. Clone and set up environment
git clone https://github.com/cedarhill/early-warning-system.git
cd early-warning-system
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure secrets (never commit .env)
cp .env.example .env
# Edit .env with your vault/KMS references

# 3. Spin up local stack (Kafka, MinIO, MLflow, Feast)
docker compose -f infra/compute/docker-compose.yml up -d

# 4. Run contract tests
pytest tests/data_contracts/ -v

# 5. Generate synthetic patients and run a local pipeline dry-run
python scripts/generate_synthetic_data.py --n-patients 500
python dags/local_dry_run.py
```

## Governance & Security

- **No PHI in this repository.** Only schemas, synthetic samples, config templates,
  and approved documentation are stored here.
- Secrets are injected via HashiCorp Vault or AWS Secrets Manager (see `.env.example`).
- Production storage tiers enforce RBAC (see `infra/iam/rbac_matrix.yaml`).
- All model promotions require sign-off per `registry/review_checklist.md`.

## Contributing

See `docs/contributing.md`. All PRs must pass CI gates before merge.
Feature branches → `dev` → `staging` → `main` (production-connected).

## License

Proprietary. Cedar Hill Regional Medical Center. All rights reserved.
