import io
import time
import wave

import numpy as np
from scipy.signal import resample_poly
from server import speech

for voice in ["kseniya", "aidar", "baya", "xenia"]:
    t = time.monotonic()
    wav = speech.synth("Расскажите подробнее, как вернуть книгу в библиотеку до закрытия.", voice)
    with wave.open(io.BytesIO(wav)) as w:
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32")
        rate = w.getframerate()
    print(voice, len(pcm) / rate, round(time.monotonic() - t, 2), np.std(pcm), flush=True)
    assert np.std(pcm) > 100
    if voice in ["kseniya", "aidar"]:
        sample = resample_poly(pcm, 16000, rate).astype("<i2").tobytes()
        open(".work/" + voice + ".pcm", "wb").write(sample)
        t = time.monotonic()
        text = speech.transcribe(sample)
        print(text, time.monotonic() - t, flush=True)
        assert "книг" in text.lower()
