import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import build  # noqa: E402


def test_chaos_switch_makes_pms_fail():
    client = TestClient(build())
    assert client.get("/v1/hotels/hotel-a/reservations/nope").status_code == 404
    client.post("/admin/chaos", json={"error_rate": 1.0})
    assert client.get("/v1/hotels/hotel-a/reservations/nope").status_code == 503
