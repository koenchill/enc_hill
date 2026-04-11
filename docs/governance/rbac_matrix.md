# RBAC Matrix

See `infra/iam/rbac_matrix.yaml` for the machine-readable version.
This document provides the clinical and compliance narrative.

## Principle of Minimum Necessary Access

Per HIPAA Security Rule §164.312(a)(1), access to PHI and de-identified data is
restricted to the minimum necessary for each role's job function.

- **Bronze tier** contains raw data including PHI. Only the data engineering role
  and service accounts may read or write Bronze.
- **Silver tier** contains de-identified data. Data scientists and clinical informatics
  may read Silver for validation and research purposes.
- **Audit logs** are read-only for ML Ops and clinical informatics; the inference
  service account has append-only write access for prediction audit records.

## Access Review Schedule

Access grants are reviewed every 90 days by the CMIO and ML Ops lead.
Departing employees are offboarded within 24 hours of separation.
