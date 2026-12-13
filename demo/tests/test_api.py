import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from studio.api import create_app


class Double:
    name = "test"
    calls = 0
    failure = False
    block = False

    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()

    async def classify(self, text):
        self.calls += 1
        self.entered.set()
        while self.block and not self.release.is_set():
            await asyncio.sleep(0.01)
        if self.failure:
            raise TimeoutError()
        return "example"


@pytest.fixture
def pair(tmp_path):
    p = Double()
    with TestClient(create_app(tmp_path / "sessions.db", p), base_url="http://localhost") as c:
        yield c, p


def new(c):
    return c.post("/api/session").json()["key"]


def send(c, key, path, **data):
    return c.post("/api/" + path, headers={"Authorization": "Bearer " + key}, json=data)


def cut(c, k, epoch, base=0):
    assert send(c, k, "cut", epoch=epoch, base=base).status_code == 200


def test_isolation_and_no_replay(pair):
    c, p = pair
    a, b = new(c), new(c)
    cut(c, a, 1)
    ticket = send(
        c, a, "turn", epoch=1, text="А если доставка быстрая?", mode="presentation"
    ).json()["ticket"]
    assert send(c, b, "commit", epoch=1, ticket=ticket).status_code == 409
    assert send(c, a, "commit", epoch=1, ticket=ticket).json()["state"]["ask"] == "clarify"
    assert send(c, a, "commit", epoch=1, ticket=ticket).status_code == 409
    assert send(c, a, "current").json()["state"]["history"] == ["А если доставка быстрая?"]
    assert not send(c, b, "current").json()["state"]["history"]
    assert send(c, "invalid", "current").status_code == 401
    assert p.calls == 0


def test_cut_inflight_model_and_stale_commit(pair):
    c, p = pair
    k = new(c)
    cut(c, k, 1)
    p.block = True
    with ThreadPoolExecutor(1) as pool:
        request = pool.submit(
            send, c, k, "turn", epoch=1, text="Мне бы иллюстрацию из жизни", mode="live"
        )
        assert p.entered.wait(timeout=2)
        cut(c, k, 2)
        p.release.set()
        assert request.result(timeout=3).status_code == 409
    ticket = send(c, k, "turn", epoch=2, text="Проще", mode="presentation").json()["ticket"]
    cut(c, k, 3)
    assert send(c, k, "commit", epoch=2, ticket=ticket).status_code == 409
    assert send(c, k, "cut", epoch=2, base=0).status_code == 409
    assert not send(c, k, "current").json()["state"]["history"]


def test_unseen_commit_can_be_revoked(pair):
    c, _ = pair
    k = new(c)
    cut(c, k, 1)
    ticket = send(c, k, "turn", epoch=1, text="В заказе быстрая", mode="presentation").json()[
        "ticket"
    ]
    send(c, k, "commit", epoch=1, ticket=ticket).raise_for_status()
    cut(c, k, 2, 0)
    assert not send(c, k, "current").json()["state"]["history"]


def test_no_model_in_presentation_and_graceful_failure(pair):
    c, p = pair
    k = new(c)
    p.failure = True
    for n, mode in enumerate(("presentation", "live"), 1):
        cut(c, k, n, n - 1)
        result = send(c, k, "turn", epoch=n, text="Мне бы иллюстрацию из жизни", mode=mode).json()
        ack = send(c, k, "commit", ticket=result["ticket"], epoch=n).json()
        assert ack["state"]["lines"][0] == "unknown"
    assert p.calls == 1
    assert send(c, k, "current", pseudo="unused").status_code == 200
    assert c.post("/api/session", headers={"origin": "https://example.com"}).status_code == 403
