"""
CH-EWS Real-Time Inference Service — FastAPI
Triggered by Kafka consumer on new clinical events.
Loads champion model from MLflow registry; returns risk score + tier.
"""
from __future__ import annotations
import logging
import os
import time
from contextlib import asynccontextmanager

import mlflow.pyfunc
import numpy as np
import pandas as pd
import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

with open("config/model_thresholds.yaml") as f:
    _THRESHOLDS = yaml.safe_load(f)

# ── Model loading ──────────────────────────────────────────────────────────────
_model = None

def load_model():
    global _model
    model_name = f"ch_ews_12h"
    alias = os.getenv("MODEL_ALIAS", "champion")
    try:
        _model = mlflow.pyfunc.load_model(f"models:/{model_name}@{alias}")
        logger.info("model_loaded", name=model_name, alias=alias)
    except Exception as exc:
        logger.error("model_load_failed", error=str(exc))
        _model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield


app = FastAPI(title="CH-EWS Inference Service", version="1.0.0", lifespan=lifespan)


# ── Request / Response schemas ─────────────────────────────────────────────────
class PredictRequest(BaseModel):
    encounter_id: str
    features: dict[str, float | int | None]


class PredictResponse(BaseModel):
    encounter_id: str
    risk_score: float
    risk_tier: str           # high | medium | low
    alert_channel: str
    model_version: str
    inference_latency_ms: float


def _assign_tier(score: float) -> tuple[str, str]:
    tiers = _THRESHOLDS["risk_tiers"]
    if score >= tiers["high"]["score_threshold"]:
        return "high", tiers["high"]["alert_channel"]
    if score >= tiers["medium"]["score_threshold"]:
        return "medium", tiers["medium"]["alert_channel"]
    return "low", tiers["low"]["alert_channel"]


# ── Endpoints ──────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    if _model is None:
        raise HTTPException(status_code=503, detail="Model not loaded — fallback mode active")

    t0 = time.perf_counter()
    try:
        feature_df = pd.DataFrame([req.features])
        score = float(_model.predict(feature_df)[0])
    except Exception as exc:
        logger.error("inference_error", encounter_id=req.encounter_id, error=str(exc))
        raise HTTPException(status_code=500, detail="Inference failed") from exc

    latency_ms = (time.perf_counter() - t0) * 1000
    tier, channel = _assign_tier(score)

    logger.info("prediction_served", encounter_id=req.encounter_id,
                score=round(score, 4), tier=tier, latency_ms=round(latency_ms, 1))

    return PredictResponse(
        encounter_id=req.encounter_id,
        risk_score=round(score, 4),
        risk_tier=tier,
        alert_channel=channel,
        model_version=os.getenv("MODEL_ALIAS", "champion"),
        inference_latency_ms=round(latency_ms, 1),
    )


@app.post("/reload-model")
def reload_model():
    """Hot-reload model from registry without restarting the service."""
    load_model()
    return {"status": "reloaded", "model_loaded": _model is not None}
