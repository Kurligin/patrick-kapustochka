"""Озвучка и распознавание. Синтез сменный: любая функция «текст + голос -> WAV»."""

import asyncio
import hashlib
import io
import json
import logging
import os
import re
import threading
import wave
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, NamedTuple

import httpx

from app.config import Settings
from app.errors import AppError
from app.limits import Budget
from app.models import Host, Line

Synthesize = Callable[[str, str], bytes]
log = logging.getLogger(__name__)


class Voice(NamedTuple):
    title: str
    gender: str
    cloud: str  # голос в облаке
    local: str  # голос Piper


VOICES = {
    "boris": Voice("Борис Андреевич", "male", "george", "dmitri"),
    "elena": Voice("Елена", "female", "sarah", "irina"),
    "dasha": Voice("Даша", "female", "jessica", "irina"),
    "artem": Voice("Артём", "male", "will", "ruslan"),
    "viktor": Voice("Виктор Сергеевич", "male", "bill", "denis"),
    "irina": Voice("Ирина Павловна", "female", "matilda", "irina"),
}
CLOUD_RATE = 24000
CLOUD_THREADS = 4
TTS_THREADS, STT_THREADS = 2, 1  # вместе не больше 3 ядер: ноутбук общий
MAX_STT_SECONDS = 25
GIGAAM = Path.home() / ".cache/huggingface/hub/models--istupakov--gigaam-v3-onnx/snapshots"
SPOKEN = [
    (re.compile(r"\bт\.\s?е\."), "то есть"),
    (re.compile(r"\bт\.\s?д\."), "так далее"),
    (re.compile(r"\bт\.\s?п\."), "тому подобное"),
    (re.compile(r"\bруб\."), "рублей"),
    (re.compile(r"№\s?"), "номер "),
]


def spoken(text: str) -> str:
    for pattern, full in SPOKEN:
        text = pattern.sub(full, text)
    return text


def _options(threads: int) -> Any:
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    return options


class Cloud:
    """Синтез через API, совместимый с OpenAI."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.BaseTransport | None = None,
        budget: Budget | None = None,
    ) -> None:
        self._model = settings.tts_model
        self._budget = budget or Budget()
        self._http = httpx.Client(
            base_url=settings.llm_base_url,
            headers={"Authorization": f"Bearer {settings.llm_api_key.get_secret_value()}"},
            timeout=10,
            transport=transport,
        )

    def __call__(self, text: str, voice: str) -> bytes:
        body = {
            "model": self._model,
            "input": text,
            "voice": VOICES[voice].cloud,
            "response_format": "pcm",
        }
        self._budget.spend()  # кончился бюджет — скажет следующий синтез, Piper
        reply = self._http.post("/audio/speech", json=body)
        if reply.status_code == 429 or reply.status_code >= 500:
            self._budget.spend()
            reply = self._http.post("/audio/speech", json=body)
        # тело ошибки не показываем: в нём бывает кусок ключа
        if reply.status_code != 200 or not reply.content:
            raise AppError(f"Озвучка ответила кодом {reply.status_code}", 503)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as audio:
            audio.setparams((1, 2, CLOUD_RATE, 0, "NONE", ""))
            audio.writeframes(reply.content)
        return buffer.getvalue()


class Piper:
    """Запасной синтез. Голоса грузятся при первой фразе."""

    def __init__(self, voices_dir: Path) -> None:
        self._dir = voices_dir
        self._voices: dict[str, Any] = {}

    def __call__(self, text: str, voice: str) -> bytes:
        if voice not in self._voices:
            self._voices[voice] = self._load(voice)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as audio:
            self._voices[voice].synthesize_wav(text, audio)
        return buffer.getvalue()

    def _load(self, voice: str) -> Any:
        import onnxruntime
        from piper_tts import PiperVoice
        from piper_tts.config import PiperConfig

        model = self._dir / f"ru_RU-{VOICES[voice].local}-medium.onnx"
        if not model.is_file():
            raise AppError(f"Голос «{voice}» не установлен", 503)
        config = json.loads(Path(f"{model}.json").read_text(encoding="utf-8"))
        session = onnxruntime.InferenceSession(
            str(model), sess_options=_options(TTS_THREADS), providers=["CPUExecutionProvider"]
        )
        return PiperVoice(config=PiperConfig.from_dict(config), session=session)


class Speech:
    def __init__(self, engines: dict[str, Synthesize], audio_dir: Path) -> None:
        self._engines = engines  # по порядку: не справился первый, говорит следующий
        self._audio_dir = audio_dir
        audio_dir.mkdir(parents=True, exist_ok=True)
        self._recognizer: Any = None
        # Piper в один поток: его фонемизатор держит общее состояние
        self._tts = {
            name: ThreadPoolExecutor(1 if name == "piper" else CLOUD_THREADS, name)
            for name in engines
        }
        self._stt = ThreadPoolExecutor(1, "stt")

    async def voice_lines(self, lines: Iterable[Line], hosts: list[Host]) -> None:
        """Озвучить реплики на месте: записать адрес файла и длительность."""
        voices = {host.id: host.voice for host in hosts}
        lines = list(lines)
        said = await asyncio.gather(*(self.say(line.text, voices[line.speaker]) for line in lines))
        for line, (url, duration) in zip(lines, said, strict=True):
            line.audio_url, line.duration = url, duration

    async def say(self, text: str, voice: str) -> tuple[str, float]:
        *better, last = self._engines
        for engine in better:
            try:
                return await self._say(engine, text, voice)
            except AppError as error:
                log.warning("%s не озвучил реплику: %s", engine, error.detail)
        return await self._say(last, text, voice)

    async def _say(self, engine: str, text: str, voice: str) -> tuple[str, float]:
        key = f"{engine}\n{voice}\n{text}"  # у каждого синтеза свой кеш
        name = hashlib.sha256(key.encode()).hexdigest()[:32]
        path = self._audio_dir / f"{name}.wav"
        if not path.exists():
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(self._tts[engine], self._write, engine, text, voice, path)
        with wave.open(str(path)) as audio:
            return f"/audio/{name}.wav", round(audio.getnframes() / audio.getframerate(), 2)

    def _write(self, engine: str, text: str, voice: str, path: Path) -> None:
        if path.exists():
            return
        try:
            data = self._engines[engine](spoken(text), voice)
        except AppError:
            raise
        except Exception as error:  # движок сменный, его ошибок заранее не знаем
            raise AppError("Не получилось озвучить реплику", 503) from error
        draft = path.with_suffix(f".{threading.get_ident()}.part")
        draft.write_bytes(data)
        os.replace(draft, path)

    @staticmethod
    def can_recognize() -> bool:
        return any(GIGAAM.glob("*/v3_e2e_ctc.onnx"))

    async def recognize(self, data: bytes) -> str:
        try:
            with wave.open(io.BytesIO(data)) as audio:
                shape = (audio.getframerate(), audio.getnchannels(), audio.getsampwidth())
                # длину считаем по данным: при потоковой записи в заголовке стоит заглушка
                frames = audio.readframes(audio.getnframes())
        except (wave.Error, EOFError) as error:
            raise AppError("Нужна запись в формате WAV") from error
        if shape != (16000, 1, 2):
            raise AppError("Нужен WAV 16 кГц, один канал, 16 бит")
        seconds = len(frames) / 32000
        if seconds > MAX_STT_SECONDS:
            raise AppError(f"Запись длиннее {MAX_STT_SECONDS} секунд", 413)
        if seconds < 0.2:
            raise AppError("Запись слишком короткая")
        loop = asyncio.get_running_loop()
        return (await loop.run_in_executor(self._stt, self._recognize, frames)).strip()

    def _recognize(self, frames: bytes) -> str:
        import numpy as np

        if self._recognizer is None:
            import onnx_asr

            # только готовая папка из кеша: без неё библиотека полезла бы в сеть
            found = sorted(GIGAAM.glob("*/v3_e2e_ctc.onnx"))
            if not found:
                raise AppError("Модель распознавания не установлена", 503)
            self._recognizer = onnx_asr.load_model(
                "gigaam-v3-e2e-ctc",
                path=found[-1].parent,
                sess_options=_options(STT_THREADS),
                providers=["CPUExecutionProvider"],
            )
        samples = np.frombuffer(frames, dtype="<i2").astype("float32") / 32768
        return str(self._recognizer.recognize(samples, sample_rate=16000))

    def close(self) -> None:
        for pool in self._tts.values():
            pool.shutdown(wait=False, cancel_futures=True)
        self._stt.shutdown(wait=False, cancel_futures=True)
