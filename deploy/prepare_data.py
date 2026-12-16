"""Собрать папку данных для открытого стенда из рабочей data/, не трогая её.

    uv run python deploy/prepare_data.py [--force]

Берутся опубликованные курсы (кроме лишних из DROP), их озвучка и голоса Piper.
Сессии учеников не переносятся: стенд начинается с чистого листа.
"""

import argparse
import re
import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data"
TARGET = ROOT / "deploy" / "data"
DROP = {"6_Евстратов_Макиевский_Пороговое"}  # черновик, жюри он ни к чему
AUDIO = re.compile(r"/audio/([0-9a-f]{32})\.wav")


def prepare(source: Path, target: Path, voices: Path | None) -> list[str]:
    target.mkdir(parents=True)
    db = sqlite3.connect(target / "app.db")
    with sqlite3.connect(source / "app.db") as src:
        src.backup(db)  # согласованная копия, даже если рабочий сервер запущен
    gone = [
        row[0]
        for row in db.execute(
            "SELECT id FROM records WHERE kind = 'Course' AND json_extract(data, '$.title') IN "
            f"({','.join('?' * len(DROP))})",
            sorted(DROP),
        )
    ]
    db.executemany("DELETE FROM records WHERE course_id = ?", [(i,) for i in gone])
    db.execute("DELETE FROM records WHERE kind = 'Session'")
    db.commit()
    db.execute("VACUUM")
    names = {m for (data,) in db.execute("SELECT data FROM records") for m in AUDIO.findall(data)}
    titles = [t for (t,) in db.execute("SELECT json_extract(data, '$.title') FROM records")]
    db.close()
    (target / "audio").mkdir()
    for name in names:
        shutil.copy2(source / "audio" / f"{name}.wav", target / "audio")
    if voices and voices.is_dir():
        shutil.copytree(voices, target / "voices")
    return titles


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="пересобрать, стерев прежнюю папку")
    args = parser.parse_args()
    if TARGET.exists():
        if not args.force:
            raise SystemExit(f"{TARGET} уже есть. Пересобрать заново: --force")
        shutil.rmtree(TARGET)
    titles = prepare(SOURCE, TARGET, ROOT / "voices")
    print("Курсы на стенде:", ", ".join(titles))


if __name__ == "__main__":
    main()
