import asyncio
import json
import os
import secrets
import shutil
import socket
import time
from pathlib import Path
from typing import Literal

import httpx
import openai
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import auth

MODEL = "Qwen3.5-4B-Q4_K_M"
GGUF = Path(".models") / (MODEL + ".gguf")
ENV_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODE = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
LOCAL = GGUF.exists() and shutil.which("llama-server") is not None


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Probe(Schema):
    result: int


class Config(BaseModel):
    provider: Literal["local", "api", "chatgpt", "off"]
    model: str = Field("", max_length=140)
    key: str = Field("", max_length=600)
    limit: int = Field(60, ge=1, le=500)
    test: bool = False
    env: bool = False


class Link:
    def __init__(self, provider="off", model="", key="", limit=60, token=None):
        self.provider = provider
        self.model = model
        self.key = key
        self.token = token
        self.id = secrets.token_hex(8)
        self.limit = limit
        self.calls = 0
        self.tokens = 0
        self.ms = 0
        self.models = []
        self.error = ""
        self.verified = False

    async def secret(self):
        return await auth.bearer(self.token) if self.provider == "chatgpt" else self.key

    def status(self):
        return dict(
            provider=self.provider,
            model=self.model,
            models=self.models,
            verified=self.verified,
            error=self.error,
            configured=self.provider != "off",
            local=LOCAL,
            env=bool(ENV_KEY),
            defaultModel=MODE,
            connection=self.id,
            limit=self.limit,
            calls=self.calls,
            tokens=self.tokens,
            ms=self.ms,
            registered=auth.PROFILE.exists() and "client" in auth.profile(),
        )


link = Link()
process = None
base = ""
secret = secrets.token_urlsafe(34)
start_lock = asyncio.Lock()


async def shutdown():
    if process and process.returncode is None:
        process.terminate()
        try:
            await asyncio.wait_for(process.wait(), 4)
        except TimeoutError:
            process.kill()
            await process.wait()


async def start_local():
    global process, base
    if not LOCAL:
        raise HTTPException(503, "Нужны llama-server и файл Qwen. См. инструкцию запуска.")
    async with start_lock:
        if process and process.returncode is None:
            return
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        base = "http://127.0.0.1:" + str(port)
        env = {k: os.environ[k] for k in ["PATH", "HOME", "TMPDIR", "LANG"] if k in os.environ}
        process = await asyncio.create_subprocess_exec(
            shutil.which("llama-server"),
            "-m",
            str(GGUF),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--offline",
            "--no-webui",
            "--no-slots",
            "--reasoning",
            "off",
            "--no-agent",
            "-c",
            "16384",
            "-np",
            "1",
            "--log-disable",
            "--alias",
            MODEL,
            env=dict(env, LLAMA_API_KEY=secret),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=2) as client:
                for _ in range(150):
                    if process.returncode is not None:
                        break
                    try:
                        if (await client.get(base + "/health")).status_code == 200:
                            # Never leave the standalone engine accepting uncredentialed requests.
                            if (await client.get(base + "/v1/models")).status_code == 401:
                                return
                            break
                    except httpx.HTTPError:
                        pass
                    await asyncio.sleep(0.2)
        except BaseException:
            await shutdown()
            raise
        await shutdown()
        raise HTTPException(
            503, "Локальный сервер не готов. Проверьте llama-server и свободную память."
        )


def fail(status, code=""):
    if status == 401:
        return HTTPException(401, "Ошибка авторизации. Проверьте ключ или войдите заново.")
    if status == 429 or any(s in code for s in ("limit", "quota", "usage_unavailable")):
        return HTTPException(
            429, "Превышен лимит или недоступна квота. Проверьте план и повторите позже."
        )
    if status in [403, 404]:
        return HTTPException(403, "Модель недоступна для этого аккаунта или нет разрешения.")
    if status == 400:
        return HTTPException(
            400,
            "Модель отклонила формат или объём запроса. Выберите другую модель или сократите материалы.",
        )
    return HTTPException(503, "Сервер AI недоступен или не завершил ответ. Повторите запрос.")


async def catalog(conn):
    if conn.provider == "local":
        await start_local()
        conn.models = [dict(id=MODEL, name=MODEL)]
        return
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        r = await client.get(
            auth.API + "/models", headers={"Authorization": "Bearer " + await conn.secret()}
        )
        if not r.is_success:
            raise fail(r.status_code)
        data = r.json()
        if conn.provider == "chatgpt":
            conn.models = [
                dict(id=m["slug"], name=m["display_name"])
                for m in data["models"]
                if m.get("visibility") == "list"
            ]
        else:
            conn.models = sorted(
                [
                    dict(id=m["id"], name=m["id"])
                    for m in data["data"]
                    if m["id"].startswith(("gpt-", "o1", "o3", "o4", "ft:"))
                    and not any(
                        s in m["id"] for s in ("audio", "tts", "image", "transcribe", "realtime")
                    )
                ],
                key=lambda m: m["id"],
                reverse=True,
            )
        if not conn.models:
            raise fail(403)
        if not conn.model:
            conn.model = conn.models[0]["id"]
        if conn.model not in [m["id"] for m in conn.models]:
            raise fail(404)


async def disconnect():
    global link
    old = link
    link = Link()
    auth.PENDING.clear()
    if old.provider == "local":
        await shutdown()
    if old.token:
        try:
            async with httpx.AsyncClient(timeout=6, trust_env=False) as c:
                r = await c.post(
                    auth.ISSUER + "/api/accounts/oauth/revoke",
                    data={
                        "client_id": old.token["client_id"],
                        "token": old.token.get("refresh_token") or old.token["access_token"],
                    },
                )
                r.raise_for_status()
        except httpx.HTTPError:
            raise HTTPException(
                503, "Локальная сессия закрыта. Отзовите доступ в настройках ChatGPT вручную."
            ) from None


async def connect(c):
    global link
    if c.provider == "off":
        await disconnect()
        return link.status()
    same = c.provider == link.provider
    token = link.token if same else None
    key = ENV_KEY if c.env else c.key.strip() or (link.key if same else "")
    if c.provider == "api" and (not key or not key.isascii() or any(ord(x) < 33 for x in key)):
        raise HTTPException(400, "Введите ключ API или задайте OPENAI_API_KEY в .env.")
    if c.provider == "chatgpt" and not token:
        raise HTTPException(401, "Войдите через ChatGPT.")
    model = MODEL if c.provider == "local" else c.model.strip()
    current = Link(c.provider, model, key if c.provider == "api" else "", c.limit, token)
    if same and not c.key and not c.env:
        current.calls = link.calls
        current.tokens = link.tokens
    previous = link
    link = current
    auth.PENDING.clear()
    if previous.provider == "local" and c.provider != "local":
        await shutdown()
    try:
        await catalog(current)
        if c.test:
            result = await generate(
                current.id, Probe, "Return the sum as an integer.", {"a": 29, "b": 14}
            )
            if result["result"] != 43:
                raise HTTPException(502, "Сервер отвечает, но модель не прошла контрольный запрос.")
            current.verified = True
    except (httpx.HTTPError, ValueError, KeyError):
        current.error = fail(503).detail
        raise fail(503) from None
    except HTTPException as e:
        current.error = e.detail
        current.verified = False
        raise
    return current.status()


async def local_call(system, prompt, schema):
    await start_local()
    body = dict(
        model=MODEL,
        temperature=0.37,
        max_tokens=3500,
        repeat_penalty=1.05,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "result", "strict": True, "schema": schema},
        },
    )
    async with httpx.AsyncClient(timeout=190, trust_env=False) as client:
        r = await client.post(
            base + "/v1/chat/completions", json=body, headers={"Authorization": "Bearer " + secret}
        )
        if not r.is_success:
            raise fail(r.status_code)
        data = r.json()
        item = data["choices"][0]
        if item["finish_reason"] == "length":
            raise HTTPException(502, "Ответ слишком длинный. Сократите запрос или число тем.")
        return item["message"]["content"], data["usage"]["total_tokens"]


async def cloud_call(conn, system, prompt, schema):
    kwargs = {"max_output_tokens": 5000} if conn.provider == "api" else {}
    async with openai.AsyncOpenAI(
        api_key=await conn.secret(), base_url=auth.API, timeout=150, max_retries=0
    ) as client:
        text = []
        async with await client.responses.create(
            model=conn.model,
            instructions=system,
            input=[{"role": "user", "content": prompt}],
            text={
                "format": {
                    "type": "json_schema",
                    "strict": True,
                    "name": "lesson",
                    "schema": schema,
                }
            },
            stream=True,
            store=False,
            **kwargs,
        ) as stream:
            async for event in stream:
                if event.type == "response.output_text.delta":
                    text.append(event.delta)
                if event.type == "response.completed":
                    if not text:
                        raise HTTPException(502, "Модель не предоставила текстовый ответ.")
                    return "".join(
                        text
                    ), event.response.usage.total_tokens if event.response.usage else 0
                if event.type in ["response.failed", "response.incomplete", "error"]:
                    code = getattr(
                        getattr(getattr(event, "response", None), "error", None), "code", None
                    ) or getattr(event, "code", "")
                    raise fail(502, str(code))
    raise fail(503)


async def generate(connection, kind, system, context):
    current = link
    if current.provider == "off":
        raise HTTPException(409, "AI не подключён. Откройте настройки.")
    if connection != current.id:
        raise HTTPException(409, "Провайдер изменился. Обновите страницу для подтверждения.")
    if not current.model or not any(m["id"] == current.model for m in current.models):
        raise HTTPException(409, "Выберите модель из списка и проверьте подключение.")
    if current.calls >= current.limit:
        current.error = "Лимит запросов исчерпан. Увеличьте его в настройках."
        current.verified = False
        raise HTTPException(429, current.error)
    current.calls += 1
    t = time.monotonic()
    prompt = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
    schema = kind.model_json_schema()
    if current.provider == "local":
        ids = [s["id"] for s in context.get("sources", [])]
        for item in [schema, *schema.get("$defs", {}).values()]:
            props = item.get("properties", {})
            if "minutes" in props:
                props["minutes"].update(minimum=1, maximum=45)
            if "refs" in props and ids:
                props["refs"]["items"].update(enum=ids)
                props["refs"].update(maxItems=min(4, len(ids)), minItems=int("basis" not in props))
            if "lines" in props:
                props["lines"].update(minItems=2, maxItems=4)
            if "topics" in props:
                props["topics"].update(minItems=1, maxItems=8)
    try:
        try:
            if current.provider == "local":
                raw, usage = await local_call(system, prompt, schema)
            else:
                raw, usage = await cloud_call(current, system, prompt, schema)
            current.tokens += usage
            if link != current:
                raise HTTPException(409, "Подключение изменилось. Повторите запрос.")
            result = kind.model_validate_json(raw).model_dump()
            current.error = ""
            current.verified = True
            return result
        except openai.APIStatusError as e:
            raise fail(e.status_code, str(e.code)) from None
        except (openai.OpenAIError, httpx.HTTPError):
            raise fail(503) from None
        except (KeyError, ValueError, TypeError, IndexError, ValidationError):
            raise HTTPException(
                502, "Ответ модели не прошёл проверку структуры. Повторите запрос."
            ) from None
    except HTTPException as e:
        current.error = e.detail
        current.verified = False
        raise
    finally:
        current.ms = round((time.monotonic() - t) * 1000)
