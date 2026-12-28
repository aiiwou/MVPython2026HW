import asyncio

import async_client as client


def test_concurrency_limit(monkeypatch):
    active = 0
    peak = 0
    seen = []

    async def fake_api(request_id):
        nonlocal active, peak
        seen.append(request_id)
        active += 1
        peak = max(peak, active)
        try:
            await asyncio.sleep(0.01)
            return {"id": request_id}
        finally:
            active -= 1

    monkeypatch.setattr(client, "fake_api", fake_api)
    assert asyncio.run(client.main()) == (50, 0, 0)
    assert sorted(seen) == list(range(1, 51))
    assert peak == 5


def test_success_on_third_attempt(monkeypatch):
    calls = 0

    async def fake_api(request_id):
        nonlocal calls
        calls += 1
        if calls < 3:
            raise ConnectionError("сервер недоступен")
        return {"id": request_id}

    monkeypatch.setattr(client, "fake_api", fake_api)
    response, retries = asyncio.run(client.fetch_with_retry(7))
    assert response == {"id": 7}
    assert calls == 3
    assert retries == 2


def test_retry_delays_and_failure(monkeypatch):
    delays = []

    async def fake_api(request_id):
        raise ConnectionError("сервер недоступен")

    async def record_delay(seconds):
        delays.append(seconds)

    monkeypatch.setattr(client, "fake_api", fake_api)
    monkeypatch.setattr(asyncio, "sleep", record_delay)
    assert asyncio.run(client.fetch_with_retry(1)) == (None, 3)
    assert delays == [0.1, 0.2, 0.4]


def test_timeout_then_success(monkeypatch):
    calls = 0

    async def fake_api(request_id):
        nonlocal calls
        calls += 1
        if calls == 1:
            await asyncio.sleep(1)
        return {"id": request_id}

    monkeypatch.setattr(client, "TIMEOUT", 0.02)
    monkeypatch.setattr(client, "fake_api", fake_api)
    assert asyncio.run(client.fetch_with_retry(3)) == ({"id": 3}, 1)
    assert calls == 2
