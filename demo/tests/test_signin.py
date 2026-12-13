"""No network, no real account, no secrets."""

from urllib.parse import parse_qs, urlsplit
import asyncio
import time
import pytest
import httpx
from studio import signin, providers


def test_scopes_and_state_and_issued_client():
    auth = signin.Attempt("urn:uuid:host", "http://127.0.0.1:1234/auth/callback")
    params = parse_qs(urlsplit(auth.url()).query)
    assert params["client_id"] == ["dynamic_agent_client"]
    assert params["code_challenge_method"] == ["S256"] and auth.verifier not in auth.url()
    assert signin.PLAN in params["scope"][0]
    for query in [
        "?state=bad&code=x&client_id=test",
        "?state=" + auth.state + "&error=access_denied",
        "?state=" + auth.state + "&code=x&client_id=dynamic_agent_client",
    ]:
        with pytest.raises(ValueError):
            auth.form(query)
    form = auth.form("?state=" + auth.state + "&code=x&client_id=issued")
    assert (
        form["client_id"] == "issued"
        and form["code_verifier"] == auth.verifier
        and form["redirect_uri"] == auth.uri
    )
    returning = signin.Attempt("host", auth.uri, "issued")
    assert "agent_name_hint" not in returning.url() and returning.nonce != auth.nonce
    with pytest.raises(ValueError):
        returning.form("?state=" + returning.state + "&code=x&client_id=changed")


def test_validate_scope_identity_and_signature():
    jwt = pytest.importorskip("jwt")
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    claims = dict(
        iss="https://auth.openai.com", sub="account", aud="issued", nonce="n", exp=time.time() + 300
    )

    def verify(claims, scope=signin.PLAN):
        data = {"scope": scope, "id_token": jwt.encode(claims, key, algorithm="RS256")}
        return signin.identity(data, "issued", "n", key.public_key())

    assert verify(claims) == "account"
    with pytest.raises(ValueError):
        verify(claims, "openid")
    with pytest.raises(ValueError):
        verify(dict(claims, nonce="other"))
    with pytest.raises(jwt.InvalidTokenError):
        verify(dict(claims, aud="other"))


def test_fail_closed_on_unfinished_stream(monkeypatch):
    calls = []

    def respond(request):
        assert str(request.url) == "https://api.openai.com/v1/responses"
        calls.append(request)
        body = 'data: {"type":"response.output_text.delta","delta":"B"}\n\n'
        return httpx.Response(
            200, text=body + ('data: {"type":"response.completed"}\n\n' if len(calls) == 2 else "")
        )

    factory = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: factory(transport=httpx.MockTransport(respond), **kw)
    )
    model = providers.Responses("synthetic", "test", plan=True)
    with pytest.raises(RuntimeError):
        asyncio.run(model.classify("пример"))
    assert asyncio.run(model.classify("пример")) == "example"
    model.remaining = 0
    with pytest.raises(RuntimeError):
        asyncio.run(model.classify("пример"))
    assert len(calls) == 2
