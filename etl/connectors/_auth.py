"""SMART-on-FHIR OAuth2 client credentials token acquisition."""
from __future__ import annotations
import os
import httpx


def get_fhir_token() -> tuple[str, int]:
    """Returns (access_token, expires_in_seconds)."""
    resp = httpx.post(
        os.environ["FHIR_TOKEN_URL"],
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["FHIR_CLIENT_ID"],
            "client_secret": os.environ["FHIR_CLIENT_SECRET"],
            "scope": "system/*.read",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"], data.get("expires_in", 3600)
