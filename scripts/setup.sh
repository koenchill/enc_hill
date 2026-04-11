#!/usr/bin/env bash
# One-time local development setup
set -euo pipefail

echo "=== CH-EWS Local Setup ==="

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cp -n .env.example .env
echo "→ Edit .env with your local configuration before running."

echo "→ Spinning up local Docker stack..."
docker compose -f infra/compute/docker-compose.yml up -d

echo "→ Creating Kafka topics..."
sleep 10  # wait for Kafka to be ready
bash scripts/create_kafka_topics.sh

echo "→ Generating synthetic test data..."
python scripts/generate_synthetic_data.py --n-patients 100

echo ""
echo "Setup complete. Run 'python dags/local_dry_run.py' to verify the pipeline."
