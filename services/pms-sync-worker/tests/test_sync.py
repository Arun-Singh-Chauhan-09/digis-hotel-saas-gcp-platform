from app.attempts import AttemptTracker
from app.sync import Action, Outcome, PmsRejected, PmsUnavailable, decide, process_event

EVENT = {
    "event_id": "e1",
    "hotel_id": "hotel-a",
    "reservation_id": "r1",
    "version": 2,
    "type": "reservation.updated",
    "occurred_at": "2026-12-19T10:00:00Z",
}
RES = {
    "reservation_id": "r1",
    "guest_ref": "g1",
    "status": "confirmed",
    "check_in": "2026-12-20",
    "check_out": "2026-12-22",
}


class Pms:
    def __init__(self, exc=None):
        self.exc = exc

    def get_reservation(self, hotel_id, reservation_id):
        if self.exc:
            raise self.exc
        return dict(RES)


class Store:
    def __init__(self):
        self.versions = {}

    def apply_pms_reservation(self, hotel_id, reservation, version):
        key = (hotel_id, reservation["reservation_id"])
        if self.versions.get(key, 0) >= version:
            return False
        self.versions[key] = version
        self.last = reservation
        return True


def test_applies_then_redelivery_is_harmless():
    store = Store()
    assert process_event(EVENT, Pms(), store).outcome is Outcome.APPLIED
    assert process_event(EVENT, Pms(), store).outcome is Outcome.STALE
    assert decide(process_event(EVENT, Pms(), store), 1, 5) is Action.ACK


def test_older_version_never_overwrites_newer():
    store = Store()
    process_event({**EVENT, "version": 5}, Pms(), store)
    assert process_event({**EVENT, "version": 3}, Pms(), store).outcome is Outcome.STALE


def test_pms_outage_retries_then_dead_letters():
    """Drill 01 in miniature."""
    result = process_event(EVENT, Pms(PmsUnavailable("503")), Store())
    assert result.outcome is Outcome.RETRY
    assert [decide(result, n, 5) for n in range(1, 6)] == [Action.NACK] * 4 + [Action.DEAD_LETTER]


def test_rejected_or_malformed_goes_straight_to_dlq():
    assert (
        decide(process_event(EVENT, Pms(PmsRejected("404")), Store()), 1, 5) is Action.DEAD_LETTER
    )
    assert decide(process_event({"event_id": "x"}, Pms(), Store()), 1, 5) is Action.DEAD_LETTER


def test_cancellation_sets_status():
    store = Store()
    process_event({**EVENT, "type": "reservation.cancelled"}, Pms(), store)
    assert store.last["status"] == "cancelled"


def test_attempt_tracker_prefers_pubsub_count_and_is_bounded():
    t = AttemptTracker(cap=2)
    assert t.attempt("m1", 7) == 7
    assert [t.attempt("m1", None) for _ in range(3)] == [1, 2, 3]
    t.attempt("m2", None)
    t.attempt("m3", None)
    assert t.attempt("m1", None) == 1  # evicted, counting restarts
