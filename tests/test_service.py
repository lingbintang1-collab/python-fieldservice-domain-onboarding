from src.fieldservice_service import WorkOrder, decide_follow_up
import io
import json
import urllib.error

import pytest

from src.fieldservice_service import InfraiClient, InfraiError


def test_dispatched_order_with_photos_is_ready_for_follow_up():
    order = WorkOrder("WO-7", "Ari", ("arrival.jpg",), "dispatched", "customer@example.com")
    result = decide_follow_up(order)
    assert result.should_send is True
    assert "WO-7" in result.subject


def test_dispatched_order_without_photos_is_held():
    order = WorkOrder("WO-8", "Ari", (), "dispatched", "customer@example.com")
    assert decide_follow_up(order).should_send is False


@pytest.mark.parametrize("exhausted", [False, True])
def test_unsuccessful_429_retries_with_backoff(monkeypatch, exhausted):
    calls = []
    sleeps = []
    monkeypatch.setattr("src.fieldservice_service.time.sleep", sleeps.append)

    def opener(request, timeout):
        calls.append(request)
        if exhausted or len(calls) < 3:
            raise urllib.error.HTTPError(
                request.full_url, 429, "Too Many Requests",
                {"Retry-After": "3"} if len(calls) == 1 else {},
                io.BytesIO(json.dumps({"ok": False, "error": {"code": "RATE_LIMITED"}}).encode()),
            )
        return io.BytesIO(b'{"ok": true, "data": {"verification": {"status": "pending"}}}')

    client = InfraiClient(key="test", opener=opener)
    if exhausted:
        with pytest.raises(InfraiError) as error:
            client.verify_domain("example.com")
        assert error.value.status == 429
    else:
        assert client.verify_domain("example.com") == "pending"
    assert len(calls) == 3
    assert sleeps == [3, 2]
