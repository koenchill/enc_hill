"""
HL7 v2 MLLP listener — accepts inbound ADT / ORU feeds and publishes to Kafka.
Runs as a persistent TCP server on HL7V2_LISTENER_PORT.
"""
from __future__ import annotations
import asyncio
import logging
from datetime import datetime, timezone

import hl7

from etl.connectors._producer import KafkaProducer
from config.loader import load_config

logger = logging.getLogger(__name__)
cfg = load_config()

MLLP_START = b"\x0b"
MLLP_END   = b"\x1c\x0d"

MSG_TYPE_TOPIC = {
    "ADT": "raw.admissions",
    "ORU": "raw.labs",
    "RDE": "raw.medications",
}


def _parse_message(raw: str) -> dict | None:
    try:
        msg = hl7.parse(raw)
        msg_type = str(msg["MSH.F9.R1.C1"])
        return {
            "raw_hl7": raw,
            "message_type": msg_type,
            "patient_mrn": str(msg["PID.F3"]),
            "encounter_id": str(msg["PV1.F19"]),
            "message_datetime": str(msg["MSH.F7"]),
            "source_system": str(msg["MSH.F3"]),
            "ingestion_ts_utc": int(datetime.now(timezone.utc).timestamp() * 1000),
        }
    except Exception as exc:
        logger.warning("hl7_parse_error", error=str(exc))
        return None


class MLLPServerProtocol(asyncio.Protocol):
    def __init__(self, producer: KafkaProducer):
        self.producer = producer
        self._buf = b""

    def connection_made(self, transport):
        peer = transport.get_extra_info("peername")
        logger.info("hl7_connection", peer=peer)
        self.transport = transport

    def data_received(self, data: bytes):
        self._buf += data
        while MLLP_START in self._buf and MLLP_END in self._buf:
            start = self._buf.index(MLLP_START) + 1
            end   = self._buf.index(MLLP_END)
            raw   = self._buf[start:end].decode("utf-8", errors="replace")
            self._buf = self._buf[end + len(MLLP_END):]
            self._handle(raw)
            ack = MLLP_START + b"MSH|^~\\&|||ACK||" + MLLP_END
            self.transport.write(ack)

    def _handle(self, raw: str):
        parsed = _parse_message(raw)
        if parsed:
            msg_type = parsed["message_type"]
            topic = MSG_TYPE_TOPIC.get(msg_type, "raw.unclassified")
            self.producer.publish(topic, parsed)


async def run_server(host: str = "0.0.0.0", port: int = 2575):
    producer = KafkaProducer()
    loop = asyncio.get_running_loop()
    server = await loop.create_server(
        lambda: MLLPServerProtocol(producer), host, port
    )
    logger.info("hl7_listener_started", host=host, port=port)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(run_server(port=cfg.get("hl7v2_port", 2575)))
