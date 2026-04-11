"""
FHIR R4 connector — pulls Observation, DiagnosticReport, and MedicationAdministration
resources from the EHR FHIR endpoint and publishes to Kafka topics.
"""
from __future__ import annotations
import logging
import time
from datetime import datetime, timezone, timedelta
from typing import Iterator

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from etl.connectors._auth import get_fhir_token
from etl.connectors._producer import KafkaProducer
from config.loader import load_config

logger = logging.getLogger(__name__)
cfg = load_config()


class FHIRConnector:
    """Polls the FHIR R4 endpoint for new clinical events and publishes to Kafka."""

    RESOURCE_TOPIC_MAP = {
        "Observation": "raw.vitals",
        "DiagnosticReport": "raw.labs",
        "MedicationAdministration": "raw.medications",
        "DocumentReference": "raw.notes",
    }

    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or cfg["fhir_base_url"]
        self._token: str | None = None
        self._token_expiry: datetime | None = None
        self.producer = KafkaProducer()

    def _ensure_token(self) -> str:
        if self._token is None or (
            self._token_expiry and datetime.now(timezone.utc) >= self._token_expiry
        ):
            self._token, expires_in = get_fhir_token()
            self._token_expiry = datetime.now(timezone.utc) + timedelta(seconds=expires_in - 60)
        return self._token

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _get(self, url: str, params: dict | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self._ensure_token()}",
                   "Accept": "application/fhir+json"}
        resp = httpx.get(url, headers=headers, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _paginate(self, resource_type: str, since: datetime) -> Iterator[dict]:
        """Yield individual FHIR resources updated since `since`."""
        url = f"{self.base_url}/{resource_type}"
        params = {"_lastUpdated": f"ge{since.isoformat()}", "_count": 200, "_sort": "_lastUpdated"}
        while url:
            bundle = self._get(url, params)
            for entry in bundle.get("entry", []):
                yield entry.get("resource", {})
            # Follow FHIR pagination
            url = next(
                (l["url"] for l in bundle.get("link", []) if l.get("relation") == "next"),
                None
            )
            params = None  # params only on first request

    def poll_since(self, since: datetime) -> int:
        """Pull all new resources since `since` and publish to Kafka. Returns event count."""
        total = 0
        for resource_type, topic in self.RESOURCE_TOPIC_MAP.items():
            for resource in self._paginate(resource_type, since):
                self.producer.publish(topic, resource)
                total += 1
        logger.info("fhir_poll_complete", since=since.isoformat(), events_published=total)
        return total

    def run_continuous(self, poll_interval_seconds: int = 30) -> None:
        """Continuously poll FHIR at `poll_interval_seconds` interval."""
        since = datetime.now(timezone.utc) - timedelta(minutes=5)
        while True:
            try:
                count = self.poll_since(since)
                since = datetime.now(timezone.utc)
                logger.info("fhir_cycle_done", published=count)
            except Exception as exc:
                logger.error("fhir_poll_error", error=str(exc))
            time.sleep(poll_interval_seconds)
