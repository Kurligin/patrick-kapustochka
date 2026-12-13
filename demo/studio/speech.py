"""One MLX lane for both models. No microphone files or remote downloads."""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from importlib.util import find_spec
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
WORKER = ThreadPoolExecutor(max_workers=1, thread_name_prefix="studio-mlx")


async def on_device(fn, *args):
    return await asyncio.get_running_loop().run_in_executor(WORKER, fn, *args)


def whisper_path():
    root = (
        Path.home()
        / ".cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots"
    )
    candidates = [Path(".models/whisper"), *root.glob("*")]
    if find_spec("mlx_whisper"):
        return next(
            (
                d
                for d in candidates
                if (d / "weights.safetensors").exists() and (d / "config.json").exists()
            ),
            None,
        )


@lru_cache(maxsize=1)
def local_whisper():
    import mlx_whisper

    return mlx_whisper


def transcribe(pcm):
    import numpy as np

    path = whisper_path()
    if path is None:
        raise RuntimeError("No local speech model")
    audio = np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
    if np.max(np.abs(audio)) < 0.007:
        return ""
    result = local_whisper().transcribe(
        audio,
        path_or_hf_repo=str(path),
        language="ru",
        temperature=0,
        verbose=None,
        condition_on_previous_text=False,
    )
    return result["text"].strip()[:400]
