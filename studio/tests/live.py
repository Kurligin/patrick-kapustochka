"""Integration test with actual local inference. No provider substitutions."""

import io
import sys
import time

import httpx
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

base = "http://127.0.0.1:8138/api/"
client = httpx.Client(base_url=base, headers={"X-Studio": "1"}, timeout=230)


def run(path, data=None, method="POST", files=None):
    start = time.monotonic()
    r = client.request(method, path, json=data, files=files)
    print(path, round(time.monotonic() - start, 1), r.status_code, flush=True)
    if r.is_error:
        print(r.text, flush=True)
        r.raise_for_status()
    return r.json()


def pdf():
    pdfmetrics.registerFont(TTFont("arial", "/System/Library/Fonts/Supplemental/Arial.ttf"))
    buf = io.BytesIO()
    p = canvas.Canvas(buf)
    p.setFont("arial", 12)
    for i, line in enumerate(
        [
            "Порядок ухода за орхидеями в офисной оранжерее.",
            "Поливайте растение только после полного высыхания субстрата.",
            "Опустите горшок в воду на восемь минут. Не мочите листья.",
            "Дайте воде полностью стечь. Поставьте горшок у восточного окна.",
            "Запишите дату полива в журнал оранжереи.",
        ]
    ):
        p.drawString(35, 720 - i * 20, line)
    p.save()
    return buf.getvalue()


def design(name, data):
    doc = run("extract", files={"file": (name, data)})
    d = dict(docs=[doc], settings={"minutes": 3}, connection=conn)
    if name.endswith(".pdf"):
        print("ANALYSIS", run("design", dict(d, op="analyze")), flush=True)
    d["plan"] = run("design", d)["result"]
    print("COURSE", d["plan"], flush=True)
    course = run("courses", d)
    cid = course["id"]
    if name.endswith(".pdf"):
        new = run(
            "design",
            dict(
                d,
                op="rewrite",
                command="Сократи программу ровно до двух тем. Последнюю тему целиком посвяти записи даты в журнале. Измени название курса.",
            ),
        )["result"]
        print("REWRITE", new, flush=True)
        assert d["plan"] != new
        course = run("courses/" + cid, dict(d, plan=new, rev=course["rev"]), "PUT")
    run("courses/" + cid + "/publish", {"rev": course["rev"]})
    return run("courses/" + cid + "/start", {})


conn = run("connect", {"provider": "local", "test": True, "limit": 100})["connection"]
if len(sys.argv) > 1:
    s = run("sessions/" + sys.argv[1], method="GET")
else:
    other = design(
        "рейсы.md",
        "В велопрокате синий велосипед выдают на 30 минут. При возврате нужно сообщить номер стойки дежурному. Ночные поездки не допускаются.".encode(),
    )
    s = design("Орхидеи.pdf", pdf())
    assert s["course"]["plan"]["title"] != other["course"]["plan"]["title"]
url = "sessions/" + s["id"] + "/"


def ask(op, text=""):
    global s
    req = dict(op=op, text=text, connection=conn, rev=s["rev"])
    ticket = run(url + "prepare", req)
    s = run(url + "accept", dict(ticket, rev=s["rev"]))
    print(text, "ANSWER", s["scene"] or s["quiz"] or s["results"][-1], flush=True)
    return s["scene"]


def play():
    global s
    while s["scene"]:
        s = run(url + "move", dict(op="heard", rev=s["rev"]))


ask("lesson")
ask("ask", "Я вообще не понимаю, что сейчас происходит. Объясните мне, кто вы и чему вы меня учите")
play()
ask(
    "ask",
    "Почему нельзя просто поставить горшок на стопку старых журналов, чтобы он оказался поближе к свету?",
)
play()
gap = ask("ask", "Какой точный денежный штраф у нас в компании установлен за пропуск полива?")
play()
if gap["basis"] == "gap":
    s = run(url + "send", dict(rev=s["rev"], index=0))
route = ask(
    "ask",
    "Хочу подробнее разобрать полив погружением. Добавьте отдельный разбор именно этого шага на моём примере с маленьким горшком.",
)
play()
print("ROUTE", s["changes"], flush=True)
ask("lesson")
play()
ask("quiz")
ask(
    "grade",
    "Я проверю, высох ли субстрат полностью, и только тогда погружу горшок на восемь минут, не намочу листья, дам воде стечь, верну на восточное окно и запишу дату полива в журнал.",
)
print("gap?", gap["basis"], "route?", route["route"], "final", s["results"], flush=True)
assert gap["basis"] == "gap" and route["route"] == "deepen"
