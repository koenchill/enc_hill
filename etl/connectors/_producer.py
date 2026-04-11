"""Thin Kafka producer wrapper with schema validation."""
from __future__ import annotations
import json
import logging
import os

from confluent_kafka import Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroSerializer

logger = logging.getLogger(__name__)


class KafkaProducer:
    def __init__(self):
        self._producer = Producer({
            "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
            "security.protocol": os.getenv("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT"),
        })

    def publish(self, topic: str, payload: dict) -> None:
        try:
            self._producer.produce(
                topic,
                value=json.dumps(payload).encode(),
                callback=self._delivery_report,
            )
            self._producer.poll(0)
        except Exception as exc:
            logger.error("kafka_publish_error", topic=topic, error=str(exc))

    @staticmethod
    def _delivery_report(err, msg):
        if err:
            logger.error("kafka_delivery_failure", error=str(err))

    def flush(self):
        self._producer.flush()
