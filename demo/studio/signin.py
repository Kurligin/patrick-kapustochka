"""Optional interactive local sign-in, never used by default. No saved tokens or CLI agent."""

import base64
import hashlib
import json
import os
import secrets
import tempfile
import time
import uuid
import webbrowser
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

ISSUER = "https://auth.openai.com"
API = "https://api.openai.com/v1"
PLAN = "chatgpt.tokens.use.direct"
NEW = "dynamic_agent_client"


def random_key():
    return secrets.token_urlsafe(48)


@dataclass
class Attempt:
    host: str
    uri: str
    client: str = NEW
    state: str = field(default_factory=random_key, repr=False)
    nonce: str = field(default_factory=random_key, repr=False)
    verifier: str = field(default_factory=random_key, repr=False)

    def url(self):
        digest = hashlib.sha256(self.verifier.encode()).digest()
        params = dict(
            client_id=self.client,
            ext_agent_host_id=self.host,
            redirect_uri=self.uri,
            response_type="code",
            resource=API,
            state=self.state,
            nonce=self.nonce,
            scope="openid profile email offline_access resource.invoke " + PLAN,
            code_challenge_method="S256",
            code_challenge=base64.urlsafe_b64encode(digest).decode().rstrip("="),
        )
        if self.client == NEW:
            params["agent_name_hint"] = "Резонанс"
        return ISSUER + "/api/accounts/authorize?" + urlencode(params)

    def form(self, url):
        args = parse_qs(urlsplit(url).query)
        if args.get("state") != [self.state] or "error" in args or len(args.get("code", [])) != 1:
            raise ValueError("Authorization denied")
        (client,) = args.get("client_id", [self.client])
        if client == NEW or self.client not in (client, NEW):
            raise ValueError("Invalid registration")
        return dict(
            client_id=client,
            code=args["code"][0],
            grant_type="authorization_code",
            code_verifier=self.verifier,
            redirect_uri=self.uri,
            resource=API,
        )


def identity(data, client, nonce, key):
    import jwt

    if PLAN not in data.get("scope", "").split():
        raise ValueError("Use your ChatGPT plan not granted")
    claims = jwt.decode(
        data["id_token"],
        key,
        algorithms=["RS256"],
        issuer=ISSUER,
        audience=client,
        options={"require": ["exp", "sub", "iss", "aud", "nonce"]},
    )
    if claims["nonce"] != nonce or not claims["sub"]:
        raise ValueError("Identity mismatch")
    return claims["sub"]


def authorize(host, client):
    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if (
                self.headers.get("Host") != f"127.0.0.1:{port}"
                or urlsplit(self.path).path != "/auth/callback"
            ):
                self.send_error(404)
                return
            self.server.result = self.path
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write("Вернитесь в терминал Резонанса. Это окно можно закрыть.".encode())

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        port = server.server_port
        auth = Attempt(host, f"http://127.0.0.1:{port}/auth/callback", client)
        server.timeout, server.result = 1, None
        if not webbrowser.open(auth.url()):
            raise RuntimeError("No browser")
        until = time.monotonic() + 180
        while time.monotonic() < until and not server.result:
            server.handle_request()
        if not server.result:
            raise TimeoutError()
        return auth.form(server.result), auth.nonce


def remember(path, data):
    # Only the public host/client IDs and a subject digest. No refresh/access/ID tokens.
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(data, out)
    os.replace(out.name, path)


def connect():
    import jwt
    from .providers import Responses

    path = Path(".data/registration.json")
    data = (
        json.loads(path.read_text())
        if path.exists()
        else {"host": uuid.uuid4().urn, "accounts": []}
    )
    remember(path, data)
    print(
        "Live • Use your ChatGPT plan. До 10 запросов на запуск. Только текст неразобранных вопросов.\n"
        "Могут использоваться лимиты или кредиты. Управление: https://chatgpt.com/settings/usage"
    )
    print("0 — новый аккаунт или рабочее пространство")
    for i, account in enumerate(data["accounts"], 1):
        print(i, "— регистрация …" + account["client"][-6:])
    index = int(input("Номер регистрации: "))
    if not 0 <= index <= len(data["accounts"]):
        raise ValueError()
    record = data["accounts"][index - 1] if index else None
    if input("Continue with ChatGPT [yes/N] ").strip() != "yes":
        raise ValueError()
    form, nonce = authorize(data["host"], record["client"] if record else NEW)
    client = form["client_id"]
    with httpx.Client(timeout=12, trust_env=False) as http:
        tokens = (
            http.post(ISSUER + "/api/accounts/oauth/token", data=form).raise_for_status().json()
        )
        jwks = jwt.PyJWKClient(ISSUER + "/.well-known/jwks.json", timeout=10)
        key = jwks.get_signing_key_from_jwt(tokens["id_token"]).key
        sub = identity(tokens, client, nonce, key)
        verified = {"client": client, "subject": hashlib.sha256(sub.encode()).hexdigest()}
        if record and record != verified:
            raise ValueError("Account changed")
        if verified not in data["accounts"]:
            data["accounts"].append(verified)
            remember(path, data)
            input(
                "Вы используете план ChatGPT для Live. Управление: https://chatgpt.com/settings/usage [Enter]"
            )
        token = tokens["access_token"]
        models = (
            http.get(API + "/models", headers={"Authorization": "Bearer " + token})
            .raise_for_status()
            .json()
        )
        available = [m for m in models["models"] if m.get("visibility") == "list"]
        if not available:
            raise ValueError("No models")
        for i, m in enumerate(available, 1):
            print(i, m["display_name"])
        model = int(input("Номер модели для Live: "))
        if not 1 <= model <= len(available):
            raise ValueError()
        return Responses(token, available[model - 1]["slug"], plan=True)
