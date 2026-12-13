from pathlib import Path
from studio.script import CLIPS, SOURCE


def test_spoken_lines_have_offline_recordings_and_provenance():
    assert {v["host"] for v in CLIPS.values()} == {"max", "lera"}
    missing = []
    for key, clip in CLIPS.items():
        f = Path(f"public/voices/{key}.mp3")
        if not f.exists() or f.stat().st_size < 5000:
            missing.append(key)
        if clip["source"]:
            assert clip["source"] in SOURCE["quotes"]
    assert not missing
