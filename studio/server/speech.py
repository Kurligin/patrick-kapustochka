import asyncio
import hashlib
import io
import os
import re
import textwrap
import wave
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

os.environ["HF_HUB_OFFLINE"] = "1"
model = Path(".models/v5_4_ru.pt")
checksum = "10642dda88b3e2dd1685bf974253447bcf3c95333213d3e34f516ceab85580cc"
whisper = next(
    (
        d
        for d in [
            Path(".models/whisper"),
            *(
                Path.home()
                / ".cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots"
            ).glob("*"),
        ]
        if (d / "weights.safetensors").exists() and (d / "config.json").exists()
    ),
    None,
)
voices = ThreadPoolExecutor(1)
ears = ThreadPoolExecutor(1)
api = APIRouter(prefix="/api")


def status():
    return dict(
        tts=model.exists() and bool(find_spec("torch")),
        stt=bool(whisper and find_spec("mlx_whisper")),
    )


@lru_cache(maxsize=1)
def tts():
    if hashlib.sha256(model.read_bytes()).hexdigest() != checksum:
        raise ValueError("checksum")
    import torch

    torch.set_num_threads(4)
    return torch.package.PackageImporter(model).load_pickle("tts_models", "model")


@lru_cache(maxsize=18)
def synth(text, voice):
    buf = io.BytesIO()
    text = re.sub("[*#_`]+", " ", text).replace("—", ", ")
    with wave.open(buf, "wb") as sound:
        sound.setparams((1, 2, 48000, 0, "NONE", ""))
        for chunk in textwrap.wrap(text, 350):
            samples = tts().apply_tts(text=chunk, speaker=voice, sample_rate=48000)
            sound.writeframes((samples.numpy() * 31000).clip(-32760, 32760).astype("<i2").tobytes())
    return buf.getvalue()


def transcribe(data):
    import mlx_whisper
    import numpy as np

    pcm = np.frombuffer(data, dtype="<i2").astype("float32") / 32768
    if np.max(np.abs(pcm)) < 0.007:
        return ""
    result = mlx_whisper.transcribe(
        pcm,
        path_or_hf_repo=str(whisper),
        language="ru",
        temperature=0,
        verbose=None,
        condition_on_previous_text=False,
    )
    return result["text"].strip()[:1800]


class Speak(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    voice: Literal["kseniya", "aidar", "xenia", "baya"]


@api.post("/speech")
async def speak(body: Speak):
    try:
        result = await asyncio.get_running_loop().run_in_executor(
            voices, synth, body.text, body.voice
        )
        return Response(result, media_type="audio/wav")
    except Exception:
        raise HTTPException(
            503, "Локальная озвучка Silero недоступна. Повторите или выберите текст."
        ) from None


@api.post("/dictate")
async def dictate(req: Request):
    data = await req.body()
    if not status()["stt"]:
        raise HTTPException(503, "Не найдена модель Whisper на этом Mac.")
    if not 4800 <= len(data) <= 32000 * 61 or len(data) % 2:
        raise HTTPException(422, "Запишите от 1 до 60 секунд речи.")
    try:
        text = await asyncio.get_running_loop().run_in_executor(ears, transcribe, data)
    except Exception:
        raise HTTPException(
            503, "Whisper не смог распознать речь. Повторите или напечатайте вопрос."
        ) from None
    if not text:
        raise HTTPException(422, "Не слышно речи. Проверьте микрофон и повторите.")
    return dict(text=text)
