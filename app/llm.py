"""OpenAI-совместимый клиент: ответ строго по JSON-схеме, без режима размышлений."""

import asyncio
import json
import logging
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.errors import AppError
from app.limits import Budget

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)
# (отключать размышления, строгая схема): на код 400 переходим к следующему виду запроса
RETRY_PAUSE = 1.0
MODES = [(True, True), (True, False), (False, True), (False, False)]


class LLM:
    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
        budget: Budget | None = None,
    ) -> None:
        key = settings.llm_api_key.get_secret_value()
        self._budget = budget or Budget()
        self._model = settings.llm_model
        self._http = httpx.AsyncClient(
            base_url=settings.llm_base_url.rstrip("/") + "/",
            headers={"Authorization": f"Bearer {key}"} if key else {},
            transport=transport,
        )
        self._mode = 0  # какой вид запроса из MODES понял сервер

    async def ask(
        self,
        system: str,
        user: str,
        schema: type[T],
        *,
        max_tokens: int = 2000,
        timeout: float = 120,
    ) -> T:
        for attempt in (1, 2):
            # часть серверов молча пропускает response_format, поэтому второй раз схема и в тексте
            text = await self._complete(system, user, schema, max_tokens, timeout, attempt == 2)
            try:
                return schema.model_validate_json(text[text.find("{") : text.rfind("}") + 1])
            except ValidationError as error:
                log.warning("ответ модели не по схеме, ошибок: %d", error.error_count())
        raise AppError("Языковая модель вернула негодный ответ. Попробуйте ещё раз", 502)

    def _body(
        self, system: str, user: str, schema: type[BaseModel], limit: int, explain: bool, mode: int
    ) -> dict[str, Any]:
        no_reasoning, strict = MODES[mode]
        json_schema = schema.model_json_schema()
        body: dict[str, Any] = {"model": self._model, "max_tokens": limit}
        if no_reasoning or strict:  # самый простой запрос идёт без настроек
            body |= {"temperature": 0.2, "presence_penalty": 0}
        if strict:
            body |= {
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": schema.__name__, "strict": True, "schema": json_schema},
                },
            }
        else:
            body["response_format"] = {"type": "json_object"}
        if no_reasoning:
            # это поле понимают и OpenRouter, и Ollama; think в /v1 Ollama пропускает
            body["reasoning"] = {"effort": "none"}
        else:
            body["max_tokens"] = limit * 3  # размышления не отключить, оставляем на них место
        if explain or not strict:
            system += "\nОтветь одним объектом JSON по схеме: "
            system += json.dumps(json_schema, ensure_ascii=False)
        body["messages"] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        return body

    async def _complete(
        self,
        system: str,
        user: str,
        schema: type[BaseModel],
        max_tokens: int,
        timeout: float,
        explain: bool,
    ) -> str:
        mode, retried = self._mode, False
        while True:
            body = self._body(system, user, schema, max_tokens, explain, mode)
            self._budget.spend()
            try:
                response = await self._http.post("chat/completions", json=body, timeout=timeout)
                if response.status_code in (400, 422) and mode + 1 < len(MODES):
                    mode += 1  # сервер не знает часть полей
                    continue
                if not retried and (response.status_code == 429 or response.status_code >= 500):
                    retried = True
                    await asyncio.sleep(RETRY_PAUSE)
                    continue
                response.raise_for_status()
                self._mode = max(self._mode, mode)  # запоминаем только то, что сработало
                return response.json()["choices"][0]["message"]["content"] or ""
            except httpx.TimeoutException as error:
                raise AppError("Языковая модель не ответила вовремя", 504) from error
            except httpx.HTTPStatusError as error:
                # тело ответа не пишем: в нём бывает кусок ключа
                log.error("языковая модель вернула код %d", error.response.status_code)
                detail = "Языковая модель отказала в ответе. Проверьте её настройки"
                if error.response.status_code == 401:
                    detail = "Языковая модель не приняла ключ. Проверьте LLM_API_KEY"
                raise AppError(detail, 502) from None
            except httpx.HTTPError as error:
                if not retried:
                    retried = True
                    await asyncio.sleep(RETRY_PAUSE)
                    continue
                detail = "Языковая модель недоступна. Проверьте, что она запущена"
                raise AppError(detail, 503) from error
            except (KeyError, IndexError, TypeError, ValueError) as error:
                raise AppError("Языковая модель вернула негодный ответ", 502) from error

    async def close(self) -> None:
        await self._http.aclose()
