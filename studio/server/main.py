import asyncio
from contextlib import asynccontextmanager
from html import escape
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import ai, auth, documents, speech
from .routes import api


@asynccontextmanager
async def lifetime(app):
    yield
    await ai.shutdown()


app = FastAPI(lifespan=lifetime, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def guard(req: Request, call_next):
    origin = req.headers.get("origin")
    host = req.headers.get("host", "")
    if (
        req.url.hostname not in ["127.0.0.1", "localhost"]
        or req.method not in ["GET", "HEAD"]
        and (req.headers.get("x-studio") != "1" or origin and origin != "http://" + host)
    ):
        return JSONResponse({"detail": "Только для локальной студии."}, 403)
    if int(req.headers.get("content-length", "0")) > 19 * 1024**2:
        return JSONResponse({"detail": "Слишком большой запрос."}, 413)
    response = await call_next(req)
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; font-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'; media-src 'self' blob:",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store"
            if req.url.path.startswith(("/auth", "/api"))
            else "no-cache",
        }
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(req, e):
    return JSONResponse(
        {"detail": "Проверьте поля и размер данных: " + ".".join(map(str, e.errors()[0]["loc"]))},
        422,
    )


@app.get("/api/status")
async def status():
    return {**ai.link.status(), **speech.status()}


@app.post("/api/connect")
async def connect(c: ai.Config):
    return await ai.connect(c)


@app.post("/api/login")
async def login(req: Request, body: dict):
    return auth.begin(req.url.port, bool(body.get("fresh")))


def sign_in_page(text, code=200):
    return HTMLResponse(
        f"""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Перекличка · ChatGPT</title>
    <body style="background:#f6f7fa;color:#192032;font:18px/1.5 system-ui;margin:12vh auto;max-width:540px;padding:24px"><h1>Перекличка</h1><p>{escape(text)}</p><p>Закройте эту вкладку и вернитесь к настройкам студии.</p><a href="/#settings">Открыть настройки здесь</a></body></html>""",
        status_code=code,
    )


@app.get("/auth/callback")
async def callback(req: Request):
    previous = ai.link
    try:
        token = await auth.finish(req.query_params)
    except HTTPException as e:
        return sign_in_page(e.detail, e.status_code)
    except Exception:
        return sign_in_page("Не удалось подтвердить вход. Повторите попытку.", 401)
    if ai.link != previous:
        return sign_in_page("Настройки изменились. Войдите заново.", 409)
    current = ai.Link("chatgpt", token=token)
    ai.link = current
    if previous.provider == "local":
        await ai.shutdown()
    try:
        await ai.catalog(current)
    except HTTPException as e:
        current.error = e.detail
    except Exception:
        current.error = "Не удалось загрузить доступные модели."
    return sign_in_page(
        "Вход через ChatGPT выполнен. "
        + (current.error or "Выберите модель и проверьте соединение.")
    )


@app.post("/api/extract")
async def read(file: UploadFile):
    return await asyncio.to_thread(
        documents.extract, file.filename, await file.read(documents.MAX_BYTES + 1)
    )


app.include_router(api)
app.include_router(speech.api)

if Path("dist").is_dir():
    app.mount("/", StaticFiles(directory="dist", html=True))
