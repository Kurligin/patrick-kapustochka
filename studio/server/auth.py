"""Public loopback Sign in with ChatGPT. No credentials shared with other apps."""

import asyncio
import base64
import hashlib
import json
import os
import secrets
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import HTTPException

ROOT = Path(os.getenv("STUDIO_DATA", ".data"))
ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
ISSUER = "https://auth.openai.com"
API = "https://api.openai.com/v1"
TOKEN = ISSUER + "/api/accounts/oauth/token"
PERM = "chatgpt.tokens.use.direct"
PROFILE = ROOT / "registration.json"
PENDING = {}
LOCK = asyncio.Lock()


def save(profile):
    temp = PROFILE.with_suffix(".tmp")
    temp.write_text(json.dumps(profile))
    temp.chmod(0o600)
    temp.replace(PROFILE)


def profile():
    if not PROFILE.exists():
        save({"host": "urn:uuid:" + str(uuid.uuid4())})
    return json.loads(PROFILE.read_text())


def begin(port, fresh=False):
    pr = profile()
    issued = None if fresh else pr.get("client")
    state, nonce, pkce = [secrets.token_urlsafe(48) for _ in range(3)]
    uri = f"http://127.0.0.1:{port}/auth/callback"
    PENDING.clear()
    PENDING[state] = (time.monotonic() + 600, nonce, pkce, issued, uri)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(pkce.encode()).digest()).decode().rstrip("=")
    )
    params = dict(
        client_id=issued or "dynamic_agent_client",
        ext_agent_host_id=pr["host"],
        response_type="code",
        redirect_uri=uri,
        scope="openid profile email offline_access resource.invoke " + PERM,
        resource=API,
        state=state,
        nonce=nonce,
        code_challenge_method="S256",
        code_challenge=challenge,
    )
    if not issued:
        params["agent_name_hint"] = "Pereklichka"
    return {"url": ISSUER + "/api/accounts/authorize?" + urlencode(params)}


async def grant(**args):
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.post(TOKEN, data={**args, "resource": API})
        if r.status_code != 200:
            raise HTTPException(401, "Сессия ChatGPT недействительна. Войдите заново.")
        token = r.json()
        if "scope" in token and PERM not in token["scope"].split():
            raise HTTPException(403, "План ChatGPT не разрешён для этого приложения.")
        token["until"] = time.time() + token["expires_in"] - 60
        return token


async def finish(q):
    pending = PENDING.pop(q.get("state", ""), None)
    if not pending or pending[0] < time.monotonic():
        raise HTTPException(400, "Вход устарел или не был начат в студии.")
    _, nonce, verifier, issued, uri = pending
    cid = q.get("client_id", issued)
    if (
        q.get("error")
        or not q.get("code")
        or not cid
        or cid == "dynamic_agent_client"
        or issued
        and issued != cid
    ):
        raise HTTPException(400, "Вход отменён или регистрация не завершена.")
    token = await grant(
        grant_type="authorization_code",
        code=q["code"],
        code_verifier=verifier,
        redirect_uri=uri,
        client_id=cid,
    )
    if PERM not in token.get("scope", "").split():
        raise HTTPException(403, "Нет разрешения на использование плана.")
    raw = token["id_token"]
    keys = jwt.PyJWKClient(ISSUER + "/.well-known/jwks.json", timeout=15)
    key = await asyncio.to_thread(keys.get_signing_key_from_jwt, raw)
    claims = jwt.decode(
        raw,
        key.key,
        algorithms=["RS256"],
        issuer=ISSUER,
        audience=cid,
        options={"require": ["exp", "sub", "nonce"]},
    )
    pr = profile()
    if claims["nonce"] != nonce or issued and claims["sub"] != pr["sub"]:
        raise HTTPException(403, "Не удалось подтвердить выбранный аккаунт.")
    save(dict(host=pr["host"], client=cid, sub=claims["sub"]))
    return dict(token, client_id=cid)


async def bearer(token):
    async with LOCK:
        if token["until"] <= time.time():
            if not token.get("refresh_token"):
                raise HTTPException(401, "Войдите в ChatGPT заново.")
            token.update(
                await grant(
                    grant_type="refresh_token",
                    client_id=token["client_id"],
                    refresh_token=token["refresh_token"],
                )
            )
        return token["access_token"]
