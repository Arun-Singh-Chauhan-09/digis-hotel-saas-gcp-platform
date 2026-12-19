"""What to do with one PMS event. Pure logic, so every failure path is unit-tested.

Flow for each event:
  1. Fetch the full reservation from the hotel's PMS (the slow, flaky dependency).
  2. Upsert it, only if its version is newer than what we already have (idempotent:
     Pub/Sub delivers at least once, and redeliveries must be harmless).
  3. Decide: ack, nack (Pub/Sub redelivers with backoff), or dead-letter.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol


class PmsUnavailable(Exception):
    """5xx, timeout or connection error: worth retrying."""


class PmsRejected(Exception):
    """4xx such as 404: retrying will never help, so the event goes straight to the DLQ."""


class Outcome(Enum):
    APPLIED = "applied"
    STALE = "stale"  # we already hold this version or a newer one
    RETRY = "retry"
    POISON = "poison"


class Action(Enum):
    ACK = "ack"
    NACK = "nack"
    DEAD_LETTER = "dead_letter"


class PmsClient(Protocol):
    def get_reservation(self, hotel_id: str, reservation_id: str) -> dict[str, Any]: ...


class BookingStore(Protocol):
    def apply_pms_reservation(
        self, hotel_id: str, reservation: dict[str, Any], version: int
    ) -> bool: ...


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    reason: str = ""


REQUIRED = ("event_id", "hotel_id", "reservation_id", "version", "type")


def process_event(event: dict[str, Any], pms: PmsClient, store: BookingStore) -> Result:
    missing = [k for k in REQUIRED if k not in event]
    if missing:
        return Result(Outcome.POISON, f"missing fields: {','.join(missing)}")
    try:
        reservation = pms.get_reservation(event["hotel_id"], event["reservation_id"])
    except PmsUnavailable as exc:
        return Result(Outcome.RETRY, f"pms unavailable: {exc}")
    except PmsRejected as exc:
        return Result(Outcome.POISON, f"pms rejected: {exc}")
    if event["type"] == "reservation.cancelled":
        reservation = {**reservation, "status": "cancelled"}
    try:
        applied = store.apply_pms_reservation(event["hotel_id"], reservation, int(event["version"]))
    except Exception as exc:  # noqa: BLE001 - DB outage is transient
        return Result(Outcome.RETRY, f"store error: {type(exc).__name__}")
    return Result(Outcome.APPLIED if applied else Outcome.STALE)


def decide(result: Result, attempt: int, max_attempts: int) -> Action:
    if result.outcome in (Outcome.APPLIED, Outcome.STALE):
        return Action.ACK
    if result.outcome is Outcome.POISON:
        return Action.DEAD_LETTER
    return Action.DEAD_LETTER if attempt >= max_attempts else Action.NACK
