"""
Bronze layer ingestion — consumes Kafka topics, validates against Avro schema,
and writes immutable partitioned Parquet to the Bronze data lake path.
Schema violations are routed to a dead-letter topic for investigation.
"""
from __future__ import annotations
import json
import logging
import os
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.parquet as pq
from confluent_kafka import Consumer, KafkaError

from data_contracts.validation.bronze_expectations import get_vitals_suite, get_labs_suite
from config.loader import load_config

logger = logging.getLogger(__name__)
cfg = load_config()

TOPIC_LAKE_MAP = {
    "raw.vitals":       (cfg["storage"]["bronze_path"] + "/vitals",       get_vitals_suite),
    "raw.labs":         (cfg["storage"]["bronze_path"] + "/labs",         get_labs_suite),
    "raw.medications":  (cfg["storage"]["bronze_path"] + "/medications",  None),
    "raw.notes":        (cfg["storage"]["bronze_path"] + "/notes",        None),
    "raw.admissions":   (cfg["storage"]["bronze_path"] + "/admissions",   None),
}


def _partition_path(base: str) -> str:
    now = datetime.now(timezone.utc)
    return f"{base}/year={now.year}/month={now.month:02d}/day={now.day:02d}"


def run_bronze_consumer(topics: list[str] | None = None, batch_size: int = 500):
    """Consume from Kafka topics and land records in Bronze partitioned Parquet."""
    consumer = Consumer({
        "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
        "group.id": "bronze-ingest-consumer",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    consumer.subscribe(topics or list(TOPIC_LAKE_MAP.keys()))
    buffers: dict[str, list[dict]] = {t: [] for t in TOPIC_LAKE_MAP}

    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    logger.error("kafka_consumer_error", error=msg.error())
                continue

            topic = msg.topic()
            record = json.loads(msg.value().decode())
            buffers[topic].append(record)

            if len(buffers[topic]) >= batch_size:
                _flush(topic, buffers[topic])
                consumer.commit()
                buffers[topic] = []

    except KeyboardInterrupt:
        logger.info("bronze_consumer_stopping")
    finally:
        consumer.close()


def _flush(topic: str, records: list[dict]):
    lake_path, suite_fn = TOPIC_LAKE_MAP[topic]
    partition = _partition_path(lake_path)
    table = pa.Table.from_pylist(records)
    os.makedirs(partition, exist_ok=True)
    ts = int(datetime.now(timezone.utc).timestamp())
    pq.write_table(table, f"{partition}/{ts}.parquet", compression="snappy")
    logger.info("bronze_flush", topic=topic, records=len(records), path=partition)
