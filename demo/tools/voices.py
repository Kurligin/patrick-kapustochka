"""Run as python -m tools.voices with the pinned Silero package (non-commercial)."""

from pathlib import Path
import hashlib
import subprocess
import time
import wave
import sys

import numpy as np
import torch

from studio.script import CLIPS

PACKAGE = Path(".models/v5_4_ru.pt")
CHECKSUM = "10642dda88b3e2dd1685bf974253447bcf3c95333213d3e34f516ceab85580cc"
VOICES = {"lera": "kseniya", "max": "aidar"}


def main():
    if hashlib.sha256(PACKAGE.read_bytes()).hexdigest() != CHECKSUM:
        raise SystemExit("Not the expected Silero package")
    torch.set_num_threads(4)
    tts = torch.package.PackageImporter(PACKAGE).load_pickle("tts_models", "model")
    torch.manual_seed(29)
    with wave.open("tests/question.wav", "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", ""))
        a = tts.apply_tts(text="А если доставка быстрая?", speaker="baya", sample_rate=48000)
        w.writeframes((a.numpy() * 31000).clip(-32760, 32760).astype("<i2").tobytes())
    for key, clip in CLIPS.items():
        if len(sys.argv) > 1 and key not in sys.argv[1:]:
            continue
        start = time.perf_counter()
        audio = tts.apply_tts(
            text=clip["text"].replace("«", "").replace("»", ""),
            speaker=VOICES[clip["host"]],
            sample_rate=48000,
        ).numpy()
        non_silent = np.where(np.abs(audio) > 0.008)[0]
        audio = audio[max(0, non_silent[0] - 2200) : non_silent[-1] + 6800]
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "f32le",
                "-ar",
                "48000",
                "-ac",
                "1",
                "-i",
                "-",
                "-af",
                "highpass=f=60,loudnorm=I=-17:TP=-1.5:LRA=7",
                "-ar",
                "48000",
                "-b:a",
                "112k",
                f"public/voices/{key}.mp3",
            ],
            input=audio.tobytes(),
            check=True,
        )
        print(key, round(len(audio) / 48000, 2), round(time.perf_counter() - start, 2), flush=True)


if __name__ == "__main__":
    main()
