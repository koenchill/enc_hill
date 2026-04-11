"""
Shadow deployment router.
Routes a configurable fraction of requests to the challenger model
for comparison against the champion. Challenger predictions are logged
but never surfaced to clinicians.
"""
from __future__ import annotations
import logging
import os
import random

import httpx

logger = logging.getLogger(__name__)

CHAMPION_URL   = os.getenv("CHAMPION_INFERENCE_URL",   "http://ews-champion:8000")
CHALLENGER_URL = os.getenv("CHALLENGER_INFERENCE_URL", "http://ews-challenger:8000")
SHADOW_RATE    = float(os.getenv("SHADOW_RATE", "0.10"))  # 10% of traffic to challenger


async def route(encounter_id: str, features: dict) -> dict:
    """Send request to champion (always) and optionally to challenger (shadow)."""
    payload = {"encounter_id": encounter_id, "features": features}

    async with httpx.AsyncClient(timeout=10) as client:
        champion_resp = await client.post(f"{CHAMPION_URL}/predict", json=payload)
        champion_resp.raise_for_status()
        champion_result = champion_resp.json()

        if random.random() < SHADOW_RATE:
            try:
                challenger_resp = await client.post(f"{CHALLENGER_URL}/predict", json=payload)
                challenger_result = challenger_resp.json()
                logger.info("shadow_prediction",
                            encounter_id=encounter_id,
                            champion_score=champion_result["risk_score"],
                            challenger_score=challenger_result["risk_score"],
                            champion_tier=champion_result["risk_tier"],
                            challenger_tier=challenger_result["risk_tier"])
            except Exception as exc:
                logger.warning("shadow_prediction_failed", error=str(exc))

    return champion_result
