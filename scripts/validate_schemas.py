#!/usr/bin/env python3
"""Validate all Avro schemas in data_contracts/schemas/."""
import fastavro, glob, json, sys

errors = []
for path in glob.glob("data_contracts/schemas/*.avsc"):
    try:
        with open(path) as f:
            schema = json.load(f)
        fastavro.parse_schema(schema)
        print(f"  OK  {path}")
    except Exception as e:
        print(f"  FAIL {path}: {e}")
        errors.append(path)
sys.exit(1 if errors else 0)
