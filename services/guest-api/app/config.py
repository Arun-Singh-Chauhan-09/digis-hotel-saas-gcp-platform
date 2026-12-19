"""Runtime settings, read once from environment variables.

Secrets (API key hashes, webhook secret) arrive as env vars from a Kubernetes Secret:
created by the bootstrap script on kind, synced from Secret Manager on GKE.
"""

import json
import os
from dataclasses import dataclass, field


def _int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    database_url: str | None = None
    db_pool_max: int = 5
    db_pool_timeout_s: float = 3.0
    pubsub_project: str = "local-project"
    pubsub_topic: str = "pms-events"
    use_memory_backends: bool = False
    # hotel_id -> sha256 hex digest of that hotel's API key. Raw keys are never stored.
    api_key_hashes: dict[str, str] = field(default_factory=dict)
    webhook_secret: str = ""
    webhook_max_skew_s: int = 300
    rate_limit_rps: float = 20.0
    rate_limit_burst: int = 40
    # Fault injection used only by drill 03 (bad deploy). Always 0 in real values files.
    extra_latency_ms: int = 0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.environ.get("DATABASE_URL"),
            db_pool_max=_int("DB_POOL_MAX", 5),
            db_pool_timeout_s=float(os.environ.get("DB_POOL_TIMEOUT_S", "3")),
            pubsub_project=os.environ.get("PUBSUB_PROJECT", "local-project"),
            pubsub_topic=os.environ.get("PUBSUB_TOPIC", "pms-events"),
            use_memory_backends=os.environ.get("USE_MEMORY_BACKENDS", "false") == "true",
            api_key_hashes=json.loads(os.environ.get("HOTEL_API_KEY_HASHES_JSON", "{}")),
            webhook_secret=os.environ.get("PMS_WEBHOOK_SECRET", ""),
            webhook_max_skew_s=_int("WEBHOOK_MAX_SKEW_S", 300),
            rate_limit_rps=float(os.environ.get("RATE_LIMIT_RPS", "20")),
            rate_limit_burst=_int("RATE_LIMIT_BURST", 40),
            extra_latency_ms=_int("EXTRA_LATENCY_MS", 0),
        )
