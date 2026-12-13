"""Exercise the installed OpenAI SDK with test-only, offline SSE responses."""

import asyncio
import json
import time

import httpx2
import pytest
from fastapi import HTTPException
from server import ai


@pytest.mark.parametrize(
    "provider, terminal",
    [("api", "completed"), ("chatgpt", "completed"), ("chatgpt", "failed"), ("api", "truncated")],
)
def test_sdk(monkeypatch, provider, terminal):
    seen = []

    async def transport(req):
        assert str(req.url) == "https://api.openai.com/v1/responses"
        d = json.loads(req.content)
        seen.append(d)
        assert d["stream"] and not d["store"] and d["input"][0]["role"] == "user"
        assert ("max_output_tokens" in d) == (provider == "api")
        assert (
            d["text"]["format"]["strict"]
            and not d["text"]["format"]["schema"]["additionalProperties"]
        )
        events = [dict(type="response.output_text.delta", delta='{"result":43}')]
        if terminal == "completed":
            events.append(dict(type="response.completed", response={"usage": {"total_tokens": 4}}))
        if terminal == "failed":
            events.append(
                dict(
                    type="response.failed",
                    response={"error": {"code": "subscription_sharing_usage_limit_exceeded"}},
                )
            )
        data = "".join("data: " + json.dumps(event) + "\n\n" for event in events)
        return httpx2.Response(
            200, headers={"content-type": "text/event-stream"}, content=data.encode()
        )

    real = ai.openai.AsyncOpenAI
    monkeypatch.setattr(
        ai.openai,
        "AsyncOpenAI",
        lambda **kw: real(
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(transport)), **kw
        ),
    )
    conn = ai.Link(
        provider,
        model="test",
        key="test",
        token={"access_token": "test", "until": time.time() + 500},
        limit=1,
    )
    conn.models = [dict(id="test", name="test")]
    monkeypatch.setattr(ai, "link", conn)

    async def request():
        return await ai.generate(conn.id, ai.Probe, "add", dict(a=20, b=23))

    if terminal == "completed":
        assert asyncio.run(request())["result"] == 43
        assert conn.tokens == 4 and conn.verified
    else:
        with pytest.raises(HTTPException) as exc:
            asyncio.run(request())
        assert exc.value.status_code == (429 if terminal == "failed" else 503)
        assert not conn.verified
    with pytest.raises(HTTPException) as exc:
        asyncio.run(request())
    assert exc.value.status_code == 429 and len(seen) == 1


def test_bad_probe_cannot_confirm(monkeypatch):
    async def load(link):
        link.models = [{"id": "test", "name": "test"}]

    async def wrong(*a):
        return '{"result":96}', 3

    monkeypatch.setattr(ai, "catalog", load)
    monkeypatch.setattr(ai, "local_call", wrong)
    monkeypatch.setattr(ai, "link", ai.Link())
    with pytest.raises(HTTPException):
        asyncio.run(ai.connect(ai.Config(provider="local", test=True)))
    assert not ai.link.verified


def test_model_secret_never_serialized():
    value = "not-a-real-credential"
    assert value not in str(ai.Link("api", key=value, token={"access_token": value}).status())


def test_oauth_roundtrip(monkeypatch, tmp_path):
    import base64
    import hashlib
    from types import SimpleNamespace
    from urllib.parse import parse_qs, urlparse

    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from server import auth

    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(auth, "PROFILE", tmp_path / "reg.json")
    monkeypatch.setattr(auth, "PENDING", {})
    monkeypatch.setattr(
        jwt.PyJWKClient,
        "get_signing_key_from_jwt",
        lambda *args: SimpleNamespace(key=private.public_key()),
    )

    def start():
        return {k: v[0] for k, v in parse_qs(urlparse(auth.begin(8137)["url"]).query).items()}

    q = start()
    assert q["client_id"] == "dynamic_agent_client"

    async def exchange(client_id, code_verifier, **kwargs):
        assert (
            base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest())
            .decode()
            .strip("=")
            == q["code_challenge"]
        )
        raw = jwt.encode(
            dict(
                sub="user",
                exp=int(time.time()) + 600,
                iss=auth.ISSUER,
                aud=client_id,
                nonce=q["nonce"],
            ),
            private,
            algorithm="RS256",
        )
        return {"scope": auth.PERM, "id_token": raw, "access_token": "test-credential"}

    monkeypatch.setattr(auth, "grant", exchange)
    data = {"state": q["state"], "client_id": "issued", "code": "test"}
    assert asyncio.run(auth.finish(data))["client_id"] == "issued"
    assert "test-credential" not in auth.PROFILE.read_text()
    with pytest.raises(HTTPException):
        asyncio.run(auth.finish(data))
    second = start()
    assert second["client_id"] == "issued" and second["ext_agent_host_id"] == q["ext_agent_host_id"]
    with pytest.raises(HTTPException):
        asyncio.run(auth.finish(dict(data, state=second["state"], client_id="other")))


def test_rejected_oauth_is_readable_without_echoing_credentials():
    from fastapi.testclient import TestClient
    from server.main import app

    with TestClient(app, base_url="http://127.0.0.1:8137") as client:
        result = client.get("/auth/callback?state=bad&code=secret-placeholder")
        assert result.status_code == 400 and "text/html" in result.headers["content-type"]
        assert "secret-placeholder" not in result.text
