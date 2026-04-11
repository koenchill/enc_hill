#!/usr/bin/env bash
# Create Kafka topics from infra/streaming/kafka_topics.yaml
# Requires kafka-topics.sh on PATH or running via Docker exec
set -euo pipefail

BROKER="${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}"

declare -A TOPICS
TOPICS["raw.vitals"]="6"
TOPICS["raw.labs"]="6"
TOPICS["raw.medications"]="3"
TOPICS["raw.notes"]="3"
TOPICS["raw.admissions"]="3"
TOPICS["raw.unclassified"]="2"
TOPICS["dead.letter"]="1"

for topic in "${!TOPICS[@]}"; do
    partitions="${TOPICS[$topic]}"
    kafka-topics.sh --bootstrap-server "$BROKER" \
        --create --if-not-exists \
        --topic "$topic" \
        --partitions "$partitions" \
        --replication-factor 1  # 1 for local dev; 3 in prod
    echo "  Created topic: $topic (partitions=$partitions)"
done
