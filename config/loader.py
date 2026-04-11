"""Environment-aware config loader."""
from __future__ import annotations
import os
import yaml


def load_config(env: str | None = None) -> dict:
    env = env or os.getenv("APP_ENV", "development")
    path = os.path.join(os.path.dirname(__file__), "environments", f"{env}.yaml")
    with open(path) as f:
        return yaml.safe_load(f)
