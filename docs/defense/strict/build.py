"""Строгая версия защиты:
uv run -q --no-project --with playwright --with pillow --with python-pptx --with segno python build.py [папка снимков]

Собирает index.html, «Живой разбор.pdf» и «Живой разбор.pptx» (слайды картинками, ролики встроены,
текст выступления из speech.md в заметках). QR стенда — segno. Палитра РТУ МИРЭА и акцент «Лоции», шрифты Geologica
и Golos. Фон тёмных слайдов — bg.py, ролики — films/.
"""

import os
import re
import sys
from io import BytesIO
from pathlib import Path

import segno
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu

D = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
# Логотип партнёра кейса: положить файл сюда, и он появится на титуле рядом с МИРЭА.
PARTNER_LOGO = D / "assets/loodsen-w.png"

FONT = "".join(
    f"@font-face{{font-family:{family};src:url(fonts/{file}-{script}-wght-normal.woff2) format('woff2');"
    f"font-weight:{weights};unicode-range:{rng}}}"
    for family, file, weights in (("Geologica", "geologica", "100 900"), ("Golos", "golos-text", "400 900"))
    for script, rng in (
        ("cyrillic", "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"),
        ("latin", "U+0000-00FF,U+2000-20CF,U+2190-21FF,U+2212"),
    )
)

# Палитра РТУ МИРЭА; фиолетовый «Лоции» — только акцент: наш продукт и ключевые цифры.
CSS = """
:root{--ink:#0B2D50;--navy:#0B2D50;--muted:#4F6880;--blue:#2F74B9;--sky:#A9CBEA;--wash:#EDF3F9;--line:#C9D8E7;--violet:#7B37F2;--lilac:#C4A6FF;--deep:#061B31;--plan:#8FA3B8;--disp:Geologica,Arial,sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden}
body{background:var(--deep);font:400 30px/1.34 Golos,Arial,sans-serif;color:var(--ink);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
section{position:absolute;inset:0 auto auto 0;width:1920px;height:1080px;padding:76px 96px;display:none;background:white;transform-origin:0 0;overflow:hidden}
section.on{display:block}
b,strong{font-weight:600}
h2,h3{font-family:var(--disp);font-weight:600}
h2{position:relative;font-size:64px;line-height:1.1;letter-spacing:-.025em;width:max-content;max-width:1480px;white-space:nowrap}
h3{font-size:34px;line-height:1.18;letter-spacing:-.015em}
.vh{position:absolute;width:1px!important;height:1px;overflow:hidden;clip-path:inset(50%)}
/* Ролик на весь слайд: заголовок и логотип уже внутри кадра. */
.film{position:absolute;inset:0;width:1920px;height:1080px;object-fit:cover}
img.film{display:none}
.body{position:absolute;inset:218px 96px 76px}
.body p{text-wrap:pretty}
svg,img{display:block}
.ab{position:absolute}
.g{color:var(--muted)}
.b{color:var(--blue)}
.o{color:var(--violet)}
.mark{position:absolute;right:96px;top:62px;height:88px}
.pg{position:absolute;right:96px;bottom:30px;font-size:20px;color:var(--muted);letter-spacing:.04em}
.dk .pg{color:var(--sky)}
.hr{border-top:2px solid var(--line)}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:56px}
.s{font-size:24px;color:var(--muted);font-weight:400;line-height:1.29}
.dk{background:var(--navy);color:white}
.dk h2{color:white}
.dk .g{color:var(--sky)}
.bg{position:absolute;inset:0;width:1920px;height:1080px}
/* Титул: интерфейс урока в двух окнах, как на титуле ОПД. */
.logos{position:absolute;left:96px;top:72px;display:flex;align-items:center;gap:40px}
.logos img:first-child{height:124px}
.logos img+img{height:44px;box-sizing:content-box;padding:20px 0 20px 40px;border-left:2px solid #ffffff40}
.cover-title{position:absolute;left:92px;top:262px;font:600 156px/1.0 var(--disp);letter-spacing:-.04em}
.lead{position:absolute;left:96px;top:608px;width:760px;font-size:40px;font-weight:500;letter-spacing:-.01em;line-height:1.28;text-wrap:balance}
.credit{position:absolute;left:96px;bottom:84px;color:var(--sky);font-size:25px;line-height:1.55}
.scene{position:absolute;left:880px;top:170px;width:1000px;height:760px;perspective:2600px}
.win{position:absolute;border-radius:14px;overflow:hidden;background:#0a0e19;box-shadow:0 0 0 2px #86A9CB,0 2px 0 4px #35587D,0 44px 80px rgba(2,12,24,.6)}
.win img{width:100%}
.win .bar{display:flex;gap:9px;align-items:center;height:30px;padding:0 14px;background:#14243B;border-bottom:1px solid #2B4566}
.win .bar i{width:9px;height:9px;border-radius:50%;background:#4F6880}
.win.back{left:120px;top:0;width:820px;transform:rotateY(-14deg) rotateX(4deg);transform-origin:100% 50%;opacity:.9}
.win.front{left:0;top:250px;width:900px;transform:rotateY(-14deg) rotateX(4deg);transform-origin:100% 50%}
/* Проблема типового видеокурса. */
.player{position:absolute;left:96px;top:248px;width:1110px;border-radius:14px;background:#070e20;overflow:hidden;box-shadow:0 0 0 2px #35587D,0 34px 70px rgba(2,12,24,.5)}
.player img{width:100%}
.playbar{display:flex;align-items:center;gap:25px;padding:22px 34px;font-size:25px}
.track{flex:1;height:6px;background:#2B4566;border-radius:3px}
.track:before{content:'';display:block;width:34%;height:100%;border-radius:3px;background:var(--sky)}
.request{position:absolute;left:1292px;top:265px;width:532px;padding:34px 40px 40px;border-radius:12px;color:var(--ink);background:white;border-top:6px solid var(--violet);box-shadow:0 28px 60px rgba(2,12,24,.45)}
.request .g{color:var(--muted);font-weight:500}
.request strong{font:600 84px/1.1 var(--disp);letter-spacing:-.03em}
.request div{display:flex;justify-content:space-between;align-items:center;margin-top:24px;padding-top:22px;border-top:2px solid var(--line);font-weight:500;font-size:32px}
.request b{background:#F1EAFE;color:#5B21C9;border-radius:6px;padding:8px 20px}
.quote{position:absolute;left:1292px;top:690px;width:540px;font-size:42px;font-weight:500;line-height:1.24;letter-spacing:-.01em}
.quote span{display:inline-block;color:var(--lilac);margin-bottom:18px;font-size:39px;font-family:var(--disp);font-weight:600}
/* Исследования и сравнение */
.facts{display:grid;height:100%;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:0 76px}
.fact{display:grid;grid-template-columns:275px 1fr;align-items:center;gap:42px}
.fact:nth-child(n+3){border-top:2px solid var(--line)}
.fact strong{font:600 90px/1.08 var(--disp);letter-spacing:-.035em;white-space:nowrap}
.fact p{font-size:29px;margin-top:16px;line-height:1.3}
.dots{display:grid;grid-template-columns:repeat(10,22px);gap:6px}
.dots i{height:22px;border-radius:3px;background:#E3EBF3}
.bars{height:285px;display:flex;gap:16px;align-items:flex-end;border-bottom:2px solid var(--line)}
.bars div{flex:1;font-size:21px;line-height:1.13;font-weight:500;color:var(--muted)}
.bars i{display:block;border-radius:3px 3px 0 0;margin-top:12px}
.cmp{border-spacing:0;width:100%;table-layout:fixed}
.cmp td,.cmp th{line-height:1.24;text-align:center;vertical-align:middle}
.cmp tr>*:first-child{width:750px;text-align:left;padding-left:28px}
.cmp th{font-size:26px;padding-bottom:24px;font-weight:600;color:var(--muted)}
.comparison-note{font-size:24px;color:var(--muted);margin:24px 0 0 28px}
.cmp td{height:86px;border-top:2px solid var(--wash);font-size:32px}
.cmp .s{font-size:24px}
.cmp tr:last-child{background:var(--violet);color:white}
.cmp tr:last-child td{border:0;height:110px}
.cmp tr:last-child .s{color:#E6DAFD}
.cmp tr:last-child b{font:600 38px var(--disp);letter-spacing:-.02em}
.cmp tr:last-child td:first-child{border-radius:10px 0 0 10px}
.cmp tr:last-child td:last-child{border-radius:0 10px 10px 0}
/* Роли и диалог */
.role small{font:500 22px Golos,sans-serif;border:2px dashed var(--plan);border-radius:6px;color:var(--muted);padding:3px 10px;letter-spacing:0}
.role h3{display:flex;gap:16px;align-items:center;font-size:38px}
.symbol{flex:none;color:var(--blue)}
.actions{display:grid;gap:14px;height:228px;margin:32px 0 22px;font-size:29px;align-content:start}
.actions p{padding-left:27px;position:relative}
.actions p:before{content:'';width:12px;height:2px;background:var(--blue);position:absolute;left:0;top:.66em}
.role strong{display:block;font-size:32px;font-weight:600;line-height:1.26;color:var(--blue);letter-spacing:-.01em}
.benefit{position:absolute;inset:auto 0 0;border-radius:12px;padding:41px;background:var(--navy);color:white}
.benefit b{font:600 42px var(--disp);letter-spacing:-.02em;color:var(--lilac)}
.benefit p{margin-top:10px;font-size:27px;color:var(--wash)}
.dialog{display:grid;grid-template-columns:840px 1fr;gap:70px}
.chat{background:var(--wash);padding:26px 30px;border-radius:12px;display:grid;gap:14px;align-content:start}
.line{display:flex}
.msg{max-width:660px;border-radius:10px;padding:14px 24px;background:white;border:1px solid var(--line);font-size:27px;line-height:1.27}
.msg b{display:block;font-size:21px;color:var(--blue);margin-bottom:3px;letter-spacing:.01em}
.line.me{justify-content:end}
.me .msg{background:#F4EEFE;border-color:#DCCBFB}
.me b{color:var(--violet)}
.rule{display:flex;gap:25px;align-items:flex-start;padding:21px 0}
.rule:first-child{padding-top:2px}
.rule:last-child{padding-bottom:0}
.rule>b{color:var(--blue);font:600 36px/1.15 var(--disp);width:48px;flex:none}
.rule h3{font-size:32px}
.rule p{font-size:27px;color:var(--muted);margin-top:7px}
.targets{position:absolute;inset:auto 0 0;display:grid;grid-template-columns:840px 1fr 1fr;gap:46px;align-items:start;padding-top:23px}
.targets p{font-size:27px}
.targets b{font:600 38px/1.27 var(--disp);letter-spacing:-.02em}
"""
# Векторные пиктограммы в едином масштабе.
ICONS = {
    "listen": "M4 17v-5a8 8 0 0 1 16 0v5 M4 13h3v7H5a1 1 0 0 1-1-1zM20 13h-3v7h2a1 1 0 0 0 1-1z M10 10v5m4-7v9",
    "edit": "M15 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8M9 15l4-1L22 5l-3-3-9 9zM16 5l3 3",
    "tune": "M3 6h6m4 0h8M3 12h12m4 0h2M3 18h3m4 0h11M9 4v4h4V4zM15 10v4h4v-4zM6 16v4h4v-4z",
    "server": "M3 3h18v7H3zM3 14h18v7H3zM7 6.5h2M7 17.5h2",
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0zM15 15l6 6M7 10h6m-3-3v6",
    "screen": "M2 4h20v13H2zM12 17v4M8 21h8M10 8v5l4-2.5z",
    "audio": "M3 10v4m4-8v12m5-16v20m5-15v10m4-7v4",
    "book": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
}


def icon(name, size=52):
    return f'<svg aria-hidden="true" class="symbol" width="{size}" height="{size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="{ICONS[name]}"/></svg>'


S = []


def light(title, body):
    S.append(f'<h2>{title}</h2><div class="body">{body}</div>')


def window(cls, src, alt):
    return f'<div class="win {cls}"><div class="bar"><i></i><i></i><i></i></div><img src="{src}" alt="{alt}"></div>'


partner = f'<img src="assets/{PARTNER_LOGO.name}" alt="Лоция">' if PARTNER_LOGO.exists() else ""
S.append(
    f"""<!--dk--><img class="bg" src="assets/bg-cover.jpg" alt="">
<div class="logos"><img src="assets/mirea-w.png" alt="РТУ МИРЭА">{partner}</div>
<h2 class="cover-title">Живой<br>разбор</h2>
<p class="lead">Интерактивная платформа бесшовного обучения с&nbsp;виртуальными наставниками</p>
<p class="credit">Команда «Патрик Капусточка». Ледокол идей 2026<br>Кейс 1. Интерактивный учебный аудио/видеоподкаст</p>
<div class="scene">{window("back", "../img/live-a.jpg", "Урок до вопроса: обычный маршрут")}{window("front", "../img/live-b.jpg", "Урок после вопроса об авансе: маршрут через контролёра")}</div>
"""
)

S.append("""<!--dk--><img class="bg" src="assets/bg-dark.jpg" alt=""><h2>Проблема типового видеокурса</h2>
<div class="player"><img src="../img/case-a.jpg" alt="Заявка на 80 тысяч без предоплаты, обычный маршрут">
<div class="playbar"><svg width="22" height="26" viewBox="0 0 26 30"><path d="M3 2h7v26H3zM16 2h7v26h-7z" fill="#fff"/></svg><div class="track"></div><span class="g">14:20 / 42:00</span></div></div>
<div class="request"><p class="g">Моя заявка</p><strong>80 000 ₽</strong><div>Предоплата <b>10 %</b></div></div>
<p class="quote"><span>«А мою куда отправлять?»</span><br>Спросить некого,<br>видео идёт дальше</p>""")



def film(name, title):
    # В печати и PPTX вместо ролика — постер (кадр кульминации).
    S.append(
        f'<!--film--><h2 class="vh">{title}</h2>'
        f'<video class="film" src="assets/{name}.mp4" poster="assets/{name}.jpg" muted playsinline preload="auto"></video>'
        f'<img class="film" src="assets/{name}.jpg" alt="{title}">'
    )


film("f1", "Регламент стал уроком")
film("f2", "Перебил — урок перестроился")
film("f3", "Ответа нет — курс дополнился")


def dots(n, color):
    return (
        '<div class="dots">'
        + "".join(f'<i style="background:{color}"></i>' if k < n else "<i></i>" for k in range(100))
        + "</div>"
    )


def vb(rows, mx):
    return (
        '<div class="bars">'
        + "".join(
            f'<div>{t}<i style="height:{v / mx * 214:.1f}px;background:{c}"></i></div>'
            for v, c, t in rows
        )
        + "</div>"
    )


facts = [
    (
        dots(49, "var(--violet)"),
        "49 %",
        "var(--violet)",
        "опрошенных компаний отметили низкую вовлечённость в обучение. Б1 и hh.ru, 2025",
    ),
    (
        dots(39, "var(--violet)"),
        "39 %",
        "var(--violet)",
        "работающих не заметили изменений в работе после обучения. SuperJob, 2024",
    ),
    (
        vb([(34, "var(--line)", "обычные лекции"), (22, "var(--blue)", "активные занятия")], 34),
        "34 → 22 %",
        "var(--blue)",
        "студентов не сдали экзамен: лекции и активные занятия. Обзор 225 исследований, Freeman и др.",
    ),
    (
        dots(17, "var(--violet)"),
        "17 %",
        "var(--violet)",
        "занятий с ошибкой — в такой доле случаев ученик писал Khanmigo. Медиана по ученикам, 18 школ США",
    ),
]
light(
    "Актуальность проблемы",
    '<div class="facts">'
    + "".join(
        f'<div class="fact">{graph}<div><strong style="color:{color}">{number}</strong><p>{description}</p></div></div>'
        for graph, number, color, description in facts
    )
    + "</div>",
)

ok = '<svg width="46" height="46" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="24" cy="24" r="21" stroke-width="2.5"/><path d="M15 24.5l6.5 6.5L33 18" stroke-width="3.2"/></svg>'
no_ = '<svg width="48" height="48"><path d="M14 24h20" stroke="#9DB2C6" stroke-width="3" stroke-linecap="round"/></svg>'
CSS += ".cmp svg{color:var(--blue)} .cmp tr:last-child svg{color:white}"

competitors = [
    ("NotebookLM", "возврат к исходному выпуску", (1, 0, 0)),
    ("D-ID", "вопрос поверх видео", (1, 0, 0)),
    ("OpenMAIC", "ИИ-учитель и одноклассники", (1, 0, 0)),
    ("Robocoach", "тренажёр разговора с клиентом", (0, 0, 0)),
    ("Подкасты GigaChat", "подкаст из документа", (0, 0, 0)),
    ("Guru", "база знаний с ответами экспертов", (0, 0, 1)),
]
light(
    "Сравнение с аналогами",
    '<table class="cmp"><tr><th></th>'
    + "".join(
        f"<th>{t}</th>"
        for t in (
            "Можно<br>перебить",
            "Вопрос меняет<br>остаток урока",
            "Эксперт дополняет<br>материалы",
        )
    )
    + "</tr>"
    + "".join(
        f'<tr><td><b>{name}</b> <span class="s">&nbsp;{desc}</span></td>'
        + "".join(
            f'<td aria-label="{"Есть" if x else "Не подтверждено"}">{ok if x else no_}</td>'
            for x in values
        )
        + "</tr>"
        for name, desc, values in competitors
    )
    + '<tr><td><b>Живой разбор</b> <span class="s">&nbsp;план на семестр</span></td>'
    + f"<td>{ok}</td>" * 3
    + '</tr></table><p class="comparison-note">Прочерк — функция не подтверждена в изученных материалах. Для нашего проекта показан целевой сценарий.</p>',
)

ar = '<defs><marker id="MM" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M2 1l8 5-8 5" fill="none" stroke="#5F7992" stroke-width="2"/></marker></defs>'


def ln(d, e=""):
    return (
        f'<path d="{d}" fill="none" stroke="#5F7992" stroke-width="2.5" marker-end="url(#MM)" {e}/>'
    )


def at(x, y, w, html, c=""):
    return f'<div class="ab" style="left:{x}px;top:{y}px;width:{w}px;{c}">{html}</div>'


roles = [
    (
        "Слушатель",
        [
            "Проходит урок и перебивает ведущих",
            "Решает задачу в конце темы",
            "Уходит и продолжает с того же места",
        ],
        "Получает ответ про свою ситуацию",
    ),
    (
        "Автор курса",
        ["Загружает документ", "Проверяет урок и публикует", "Отвечает на новые вопросы"],
        "Видит, чего не хватает в документе",
    ),
    (
        "Администратор <small>План</small>",
        [
            "Добавляет людей и раздаёт роли",
            "Задаёт лимит расходов на ИИ",
            "Смотрит, кто прошёл курс",
        ],
        "Понимает, сколько стоит обучение",
    ),
]
benefits = [
    ("Для кого", "Компании, где работают по регламентам: закупки, безопасность, продажи"),
    ("Без пересъёмки", "Автор проверяет ответ и публикует обновление курса"),
    ("24–77 ₽ за час", "Оценка для восьми вопросов при готовой озвучке"),
]
light(
    "Роли пользователей и&nbsp;польза для компании",
    '<div class="cols">'
    + "".join(
        f'<div class="role"><h3>{icon(pic, 62)}{name}</h3><div class="actions">'
        + "".join(f"<p>{task}</p>" for task in tasks)
        + f"</div><strong>{goal}</strong></div>"
        for (name, tasks, goal), pic in zip(roles, ("listen", "edit", "tune"), strict=True)
    )
    + '</div><div class="cols benefit">'
    + "".join(f"<div><b>{a}</b><p>{b}</p></div>" for a, b in benefits)
    + "</div>",
)


def say(who, text, me=False):
    return f'<div class="line {"me" if me else ""}"><div class="msg"><b>{who}</b>{text}</div></div>'


talk = [
    ("1", "Открытый микрофон · план", "Голос слушателя остановит речь ведущих без нажатия кнопки"),
    (
        "2",
        "Отмена старых реплик",
        "У каждого продолжения свой номер. Реплики со старым номером выбрасываем",
    ),
    (
        "3",
        "Аргументы из документа",
        "Ведущие помнят разговор и возражают, но держатся пунктов документа",
    ),
    ("4", "Возврат к уроку", "Урок идёт с того же места, но уже по новому плану"),
]
chat = (
    say("Слушатель", "Аванс всего восемь тысяч. Зачем мне тут контролёр?", 1)
    + say("Лев", "По § 2 к нему идёт любая предоплата, даже если сумма…")
    + say("Слушатель перебивает", "Но поставщик проверенный, мы с ним пять лет!", 1)
    + say("Мира", "Понимаю, но исключения для своих в регламенте нет. Спросить автора?")
)
targets = [
    ("Сейчас", "Пробел или кнопка, потом вопрос голосом или текстом", ""),
    ("0,3 с", "от начала вопроса до тишины", "o"),
    ("0,9–1,7 с", "от конца вопроса до ответа", "o"),
]
light(
    "Голосовой диалог с&nbsp;ведущими",
    '<div class="dialog"><div class="chat">'
    + chat
    + "</div><div>"
    + "".join(
        f'<div class="rule {"hr" if n != "1" else ""}"><b>{n}</b><div><h3>{a}</h3><p>{b}</p></div></div>'
        for n, a, b in talk
    )
    + '</div></div><div class="hr targets">'
    + "".join(f'<p><b class="{c}">{"Цель: " if c else ""}{a}</b><br>{b}</p>' for a, b, c in targets)
    + "</div>",
)
# Технические схемы: сплошной контур — прототип, пунктир — план на семестр.
CSS += """
.body>svg{position:absolute;inset:0;overflow:visible}
.node,.bx{position:absolute;display:flex;flex-direction:column;justify-content:center;line-height:1.2;padding:0 20px;background:#F5F8FC;border:2px solid var(--line);border-radius:8px}
.node p:first-child,.bx b{font-size:30px;font-weight:600;letter-spacing:-.01em}
.node p+p,.bx span{font-size:25px;margin-top:8px;line-height:1.24;color:var(--muted)}
.node.white{background:white}
.plan{background:white;border:2px dashed var(--plan)}
.plan p:first-child,.plan b{color:var(--muted)}
.bx b{font-size:27px}
.bx span{font-size:24px}
.bx{padding:0 17px}
.legend{display:flex;align-items:center;font-size:23px;gap:12px;white-space:nowrap;color:var(--muted)}
.legend+.legend{margin-top:12px}
.legend i:not(.plan){border:2px solid var(--line);background:#F5F8FC}
.legend i{width:42px;height:26px;border-radius:5px;flex:none}
/* Смета */
.budget{display:grid;grid-template-columns:645px 1fr;gap:54px}
.budget h3{font-size:31px}
.key{display:flex;gap:21px;font-size:23px;margin:16px 0 24px;color:var(--muted)}
.key span{display:flex;align-items:center;gap:10px}
.key i{width:19px;height:19px;border-radius:3px;display:inline-block}
.price{margin-top:19px}
.price p{font-size:26px;font-weight:500}
.price div{display:flex;align-items:center;gap:12px;margin-top:4px;font-size:25px;line-height:1.1}
.price i{height:20px;border-radius:0 4px 4px 0}
.zones{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:26px}
.zone{display:flex;flex-direction:column;padding:26px 22px 24px;border-radius:14px;background:var(--wash)}
.zone h3{color:var(--violet);font-size:30px;white-space:nowrap}
.zone p{font-size:24px;margin-top:12px;line-height:1.3}
.zone .sum{margin-top:auto;padding-top:18px;color:var(--violet);white-space:nowrap}
.zone b{font:600 72px/1 var(--disp);letter-spacing:-.04em}
.zone .sum span{font:600 26px var(--disp);margin-left:8px}
.zone .s{margin-top:10px;font-size:22px}
.zone.pick{background:var(--violet);color:white}
.zone.pick h3,.zone.pick .sum{color:white}
.zone.pick .s{color:#E6DAFD}
.price b{color:var(--muted)}
.price div:first-of-type b{color:var(--violet);font-weight:700}
.budget-note{position:absolute;bottom:158px;font-size:24px;color:var(--muted)}
.local{position:absolute;bottom:0;left:0;right:0;display:grid;grid-template-columns:224px repeat(4,1fr);gap:30px;align-items:center;background:#F4EEFE;padding:28px 32px;border-radius:10px;font-size:25px}
.local h3{font-size:28px;color:var(--violet)}
.local b{line-height:1.6}
/* План на семестр и пилот. */
.weeks{display:flex;gap:28px}
.weeks>div{border-top:6px solid var(--sky);padding-top:16px}
.weeks>div:last-child{border-color:var(--violet)}
.weeks b{font:600 26px var(--disp);color:var(--blue)}
.weeks>div:last-child b{color:var(--violet)}
.weeks h3{margin-top:6px;font-size:36px}
.crew{display:flex;align-items:center;justify-content:space-between;margin-top:34px;padding-top:26px;border-top:2px solid var(--line)}
.crew h3{font-size:30px}
.crew b{display:flex;align-items:center;gap:12px;font-size:28px;font-weight:500;white-space:nowrap}
.trial{position:absolute;left:0;right:0;bottom:0;height:484px;border-radius:16px;background:var(--wash);padding:42px 44px}
.trial>h3{font-size:38px}
.steps{display:grid;grid-template-columns:1fr 56px 1fr 56px 1fr;align-items:center;margin-top:36px}
.steps>svg{justify-self:center;color:var(--blue)}
.step{align-self:start}
.step>p{font:600 28px var(--disp);color:var(--blue);margin-bottom:20px}
.grp{display:flex;justify-content:space-between;align-items:center;background:white;border:2px solid var(--line);border-radius:10px;padding:12px 22px;font-size:29px;font-weight:600}
.grp+.grp{margin-top:14px}
.grp span{font-size:23px;font-weight:400;color:var(--muted)}
.grp.ours{background:var(--violet);border-color:var(--violet);color:white}
.grp.ours span{color:#E6DAFD}
.task{background:white;border-radius:10px;border-top:6px solid var(--blue);padding:22px 26px;font-size:32px;font-weight:600}
.when{position:relative;display:flex;justify-content:space-between;margin-top:34px}
.when:before{content:'';position:absolute;left:14px;right:14px;top:12px;height:4px;background:var(--blue)}
.when div{position:relative;display:flex;flex-direction:column;align-items:flex-start;font-size:27px;font-weight:500}
.when div:last-child{align-items:flex-end}
.when i{width:28px;height:28px;border-radius:50%;background:var(--blue);border:5px solid var(--wash);box-sizing:content-box;margin:-5px -5px 8px}
.score b{display:block;font:600 58px/1.12 var(--disp);letter-spacing:-.03em;color:var(--violet)}
.score b+p{font:400 30px/1.3 Golos,Arial,sans-serif;color:var(--ink);margin:14px 0 0}
/* Финал: стенд и QR на тёмном фоне, логотипы как на титуле. */
.end-lead{position:absolute;left:96px;top:608px;width:780px;font-size:40px;font-weight:500;letter-spacing:-.01em;line-height:1.28;text-wrap:balance}
.qr{position:absolute;left:1130px;top:150px;width:694px;background:white;border-radius:24px;padding:56px 0 44px;color:var(--navy);text-align:center}
.qr svg{width:540px;height:540px;margin:0 auto}
.qr p{font:600 44px var(--disp);letter-spacing:-.015em;margin-top:34px}
.qr span{display:block;font-size:32px;margin-top:6px;color:var(--muted)}
@media screen and (prefers-reduced-motion:no-preference){section.on .body,section.on .player,section.on .scene{animation:appear .24s ease-out}
@keyframes appear{from{opacity:0;transform:translateY(12px)}}
}
@page{size:1920px 1080px;margin:0}
@media print{html,body{height:auto;overflow:visible;background:white}
section,section.on{display:block;position:relative;transform:none!important;break-after:page;break-inside:avoid}
section:last-of-type{break-after:auto}
video.film{display:none}
img.film{display:block}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def nb(x, y, w, h, t, d, plan=0, *, accent=False):
    return f'<div class="bx {"plan" if plan else "day" if accent else ""}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><b>{t}</b><span>{d}</span></div>'


def legend(x, y):
    return at(
        x - 24,
        y - 22,
        322,
        '<div class="legend"><i></i>есть в прототипах</div>'
        '<div class="legend"><i class="plan"></i>добавим за семестр</div>',
    )


def ab(x, y, w, h, t, d, plan=0, bg=None):
    kind = "plan" if plan else "white" if bg == "#fff" else ""
    return f'<div class="node {kind}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><p>{t}</p><p>{d}</p></div>'


# Архитектура: рамки — группы, на стрелках протоколы, фиолетовым — ядро продукта.
CSS += """
.frame{position:absolute;border:2px solid var(--line);border-radius:20px}
.frame>span{position:absolute;left:26px;top:-25px;padding:0 12px;background:white;font:600 34px/46px var(--disp);letter-spacing:-.015em;white-space:nowrap}
.col{position:absolute;font:600 34px/46px var(--disp);letter-spacing:-.015em}
.wire{position:absolute;font-size:24px;font-weight:600;color:var(--muted);white-space:nowrap;text-align:center}
.node.big p:first-child{font:600 40px var(--disp);letter-spacing:-.02em}
.node.big p+p{font-size:28px}
.soon{display:inline-block;font-style:normal;font-size:22px;line-height:1.3;border:2px dashed var(--plan);border-radius:6px;padding:0 10px;margin-top:6px}
"""


def frame(x, y, w, h, label):
    return f'<div class="frame" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><span>{label}</span></div>'


def wire(cx, y, text):
    return f'<div class="wire" style="left:{cx - 100}px;top:{y}px;width:200px">{text}</div>'


def soon(name):
    return f'<br><i class="soon">{name} за семестр</i>'


FT, FB = 24, 716  # верх и низ рамок
BW, SX, SW, MX, MW = 280, 380, 800, 1340, 388  # браузер, рамки сервера и моделей
IX, IW = SX + 32, SW - 64  # ряд блоков сервера
MOD = (IW - 40) // 3  # модуль сервера: три в ряд с шагом 20
MID = 80 + 208 + 93  # середина среднего блока моделей
BX = (BW + SX) // 2  # подписи стрелок — в зазоре до рамки сервера
light(
    "Архитектура решения",
    frame(SX, FT, SW, FB - FT, 'Сервер <span class="g">&nbsp;Python, FastAPI</span>')
    + frame(MX, FT, MW, FB - FT, "Сменные модели")
    + '<div class="col" style="left:0;top:2px">Браузер</div>'
    + '<svg width="1728" height="786">'
    + ar
    + ln(f"M{BW + 4} 150H{IX - 4}")
    + ln(f"M{BW + 4} 214H{IX - 4}", 'stroke-dasharray="8 7"')
    + ln(f"M{BW + 4} 384H{IX - 4}")
    + ln(f"M{SX + SW + 4} {MID}H{MX - 4}")
    + ln(f"M{IX + MOD // 2} 474V544")
    + "</svg>"
    + wire(BX, 104, "HTTP")
    + wire(BX, 222, "Pipecat")
    + wire(BX, 338, "HTTP")
    + wire((SX + SW + MX) // 2, MID - 80, "API или<br>локально")
    + f'<div class="wire" style="left:{IX + MOD // 2 + 18}px;top:492px;text-align:left">SQL, файлы</div>'
    + ab(0, 80, BW, 190, "Урок", "Сцены и вопросы ведущим")
    + ab(0, 298, BW, 172, "Кабинет автора", "Документ, проверка, публикация")
    + f'<div class="node accent big" style="left:{IX}px;top:80px;width:{IW}px;height:190px;padding:0 28px">'
    "<p>Режиссёр урока</p><p>Помнит план и место слушателя, решает, что после вопроса</p></div>"
    + "".join(
        ab(IX + k * (MOD + 20), 298, MOD, 172, t, d, k == 2, "#fff")
        for k, (t, d) in enumerate(
            [("Подготовка", "Сценарий и озвучка"), ("RAG", "Поиск и сверка цитат"), ("Контроль", "Вход, роли, лимит расходов")]
        )
    )
    + ab(IX, 548, 2 * MOD + 20, 136, "SQLite и файлы", "Курсы, занятия, озвучка", 0, "#fff")
    + ab(IX + 2 * (MOD + 20), 548, MOD, 136, "PostgreSQL", "Вместо SQLite", 1)
    + "".join(
        ab(MX + 24, 80 + k * 208, MW - 48, 186, t, d, 0, "#fff")
        for k, (t, d) in enumerate(
            [
                ("Языковая", "Qwen, GPT по API" + soon("YandexGPT")),
                ("Распознавание", "GigaAM, Whisper"),
                ("Голоса", "Silero, Piper, ElevenLabs" + soon("SpeechKit")),
            ]
        )
    )
    + legend(24, 572),
)


# Встраивание в продукты «Лоции»: предложение, названия продуктов только текстом.
CSS += """
.contour{position:absolute;inset:0;border:2px solid var(--line);border-radius:24px}
.contour-head{position:absolute;left:40px;top:30px;display:flex;align-items:center;gap:26px;font-size:26px;color:var(--muted)}
.contour-head img{height:40px;padding-right:26px;border-right:2px solid var(--line)}
.node.accent{background:var(--violet);border-color:var(--violet);color:white}
.node.accent p+p{color:#EFE6FE}
"""
light(
    "Как встраивается в&nbsp;продукты «Лоции»",
    '<div class="contour"></div><svg width="1728" height="786">'
    + ar
    + "".join(ln(d) for d in ("M482 420H650", "M1076 420H1244", "M864 318V204H270V316"))
    + ln("M864 523V597", 'marker-start="url(#MM)"')
    + "</svg>"
    + at(
        40,
        30,
        1000,
        '<div class="contour-head"><img src="assets/loodsen-n.png" alt="Лоция">'
        "<span>Закрытый контур компании, как в LooC</span></div>",
    )
    + ab(60, 320, 420, 200, "ИТого", "База знаний компании", 0, "#fff")
    + '<div class="node accent" style="left:654px;top:320px;width:420px;height:200px">'
    "<p>Живой разбор</p><p>Делает из статей уроки с&nbsp;ведущими</p></div>"
    + ab(1248, 320, 420, 200, "LINK", "Корпоративный портал, раздел онбординга", 0, "#fff")
    + ab(654, 600, 420, 150, "«Строка»", "ИИ-платформа: языковые и&nbsp;речевые модели", 0, "#fff")
    + at(482, 372, 168, "статьи", "text-align:center;font-size:24px;color:var(--muted)")
    + at(1078, 372, 166, "урок", "text-align:center;font-size:24px;color:var(--muted)")
    + at(890, 540, 300, "модели", "font-size:24px;color:var(--muted)")
    + at(270, 158, 594, "ответы автора на вопросы слушателей → новые статьи", "text-align:center;font-size:24px;color:var(--muted);white-space:nowrap;display:flex;justify-content:center"),
)

# Слайд RAG в трёх компоновках; стрелки только короткие и прямые. Выбор — RAG_LAYOUT.
RAG_LAYOUT = os.environ.get("RAG_LAYOUT", "a")  # a — поток, b — лестница, c — карточки
CSS += """
.lane{position:absolute;border-radius:16px;background:var(--wash)}
.lane .bx:not(.plan),.card .bx:not(.plan){background:white}
.card{position:absolute;border:2px solid var(--line);border-radius:16px;background:#F5F8FC}
.tag{position:absolute;font:600 30px var(--disp);color:var(--blue);white-space:nowrap}
.metric{position:absolute;border-top:2px solid var(--line);padding-top:20px}
.metric b{font-size:30px;color:var(--blue)}
.metric p{font-size:28px;line-height:1.36;margin-top:6px}
.tight .bx{padding:0 14px}
"""
prep = [
    ("Разбираем файлы", "PDF, Word, презентации, текст", 0),
    ("Делим на пункты", "Помним раздел и страницу", 0),
    ("Ищем противоречия", "Разные сроки и суммы разберёт автор", 0),
    ("Строим два индекса", "По смыслу (BGE-M3) и по точным словам", 1),
]
ask = [
    ("Уточнение", "К «а если аванс?» добавляем тему урока", 1),
    ("Гибридный поиск", "По смыслу и по словам, 30 пунктов", 1),
    ("Реранкер", "Оставляет 5 лучших из 30", 1),
    ("Пишем ответ", "По найденным фрагментам", 0),
]
quote = ("Сверяем цитату", "Код ищет её в документе дословно", 0)
found = ("Есть опора", "Показываем ответ и пункт документа", 0)
gap = ("Ответа нет", "Обозначаем пробел. Вопрос — автору", 0)
reply = ("Автор ответил", "После публикации пункт доступен в поиске", 0)
METRIC = "30–50 контрольных вопросов. Смотрим, нашёлся ли нужный пункт, верна ли цитата и признались ли ведущие, когда ответа нет"


def right(x, y, x2):
    return ln(f"M{x + 4} {y}H{x2 - 4}")


def down(x, y, y2):
    return ln(f"M{x} {y + 4}V{y2 - 4}")


def tag(x, y, text):
    return f'<div class="tag" style="left:{x}px;top:{y}px">{text}</div>'


def metric(x, y, w):
    return f'<div class="metric" style="left:{x}px;top:{y}px;width:{w}px"><b>Замеры</b><p>{METRIC}</p></div>'


def prep_band(h):
    """Подготовка документа одной полосой сверху: 4 шага слева направо."""
    w, g, bh = 386, 40, h - 82
    boxes = "".join(nb(32 + k * (w + g), 62, w, bh, *s) for k, s in enumerate(prep))
    arrows = "".join(right(32 + w + k * (w + g), 62 + bh // 2, 32 + (k + 1) * (w + g)) for k in range(3))
    return f'<div class="lane" style="left:0;top:0;width:1728px;height:{h}px">{tag(32, 14, "До урока")}{boxes}</div>', arrows


def svg(arrows):
    # Стрелки последним слоем: фон полос и карточек их не закрывает.
    return '<svg width="1728" height="786">' + ar + arrows + "</svg>"


def rag_a():
    """Один поток вопроса слева направо, развилка уходит вниз под сверкой."""
    band, arrows = prep_band(216)
    w, g, y, h = 263, 30, 298, 170
    x = [k * (w + g) for k in range(6)]
    row = ask + [quote, found]
    boxes = '<div class="tight">' + "".join(nb(x[k], y, w, h, *s) for k, s in enumerate(row))
    arrows += "".join(right(x[k] + w, y + h // 2, x[k + 1]) for k in range(5))
    y2 = y + h + 64
    boxes += nb(x[4], y2, w, h, *gap) + nb(x[5], y2, w, h, *reply) + "</div>"
    arrows += down(x[4] + w // 2, y + h, y2) + right(x[4] + w, y2 + h // 2, x[5])
    return band + tag(0, 250, "Вопрос") + boxes + metric(0, y2, 760) + legend(824 + 24, y2 + 36 + 22) + svg(arrows)


def rag_b():
    """Лестница: каждый шаг вопроса спускается на ступень, развилка внизу."""
    pw, bw, bh, bg = 420, 372, 132, 44
    py = [64 + k * (bh + bg) for k in range(4)]
    lane = (
        f'<div class="lane" style="left:0;top:0;width:{pw}px;height:748px">{tag(24, 14, "До урока")}'
        + "".join(nb(24, py[k], bw, bh, *s) for k, s in enumerate(prep))
        + "</div>"
    )
    arrows = "".join(down(24 + bw // 2, py[k] + bh, py[k + 1]) for k in range(3))
    w, h = 288, 150
    cx = [480 + c * (w + 32) for c in range(4)]
    ry = [56 + r * (h + 40) for r in range(4)]
    steps = [  # (строка, колонка, шаг)
        (0, 0, ask[0]), (0, 1, ask[1]),
        (1, 1, ask[2]), (1, 2, ask[3]),
        (2, 2, quote), (2, 3, found),
        (3, 2, gap), (3, 3, reply),
    ]
    boxes = "".join(nb(cx[c], ry[r], w, h, *s) for r, c, s in steps)
    for r in range(4):
        c = 0 if r == 0 else 1 if r == 1 else 2
        arrows += right(cx[c] + w, ry[r] + h // 2, cx[c + 1])
    arrows += down(cx[1] + w // 2, ry[0] + h, ry[1]) + down(cx[2] + w // 2, ry[1] + h, ry[2]) + down(cx[2] + w // 2, ry[2] + h, ry[3])
    return lane + tag(480, 0, "Вопрос") + boxes + metric(480, ry[2], 608) + legend(cx[3] + 24, 70 + 22) + svg(arrows)


def rag_c():
    """Три крупных шага вопроса карточками; внутри карточки шаги сверху вниз."""
    band, arrows = prep_band(196)
    cw, cg, cy, ch = 533, 64, 222, 446
    cards = ""
    stacks = [("Поиск", ask[:3]), ("Ответ", [ask[3], quote])]
    for k, (name, items) in enumerate(stacks):
        x = k * (cw + cg)
        n, ig = len(items), 26
        bh = (ch - 72 - (n - 1) * ig) // n
        cards += f'<div class="card" style="left:{x}px;top:{cy}px;width:{cw}px;height:{ch}px">{tag(24, 12, name)}'
        cards += "".join(nb(20, 56 + j * (bh + ig), cw - 40, bh, *s) for j, s in enumerate(items)) + "</div>"
        arrows += "".join(down(x + cw // 2, cy + 56 + j * (bh + ig) + bh, cy + 56 + (j + 1) * (bh + ig)) for j in range(n - 1))
        arrows += right(x + cw, cy + ch // 2, x + cw + cg)
    x, bh, ig = 2 * (cw + cg), (ch - 72 - 52) // 3, 26
    ys = [56 + j * (bh + ig) for j in range(3)]
    cards += (
        f'<div class="card" style="left:{x}px;top:{cy}px;width:{cw}px;height:{ch}px">{tag(24, 12, "Итог")}'
        + "".join(nb(20, y, cw - 40, bh, *s) for y, s in zip(ys, (found, gap, reply)))
        + "</div>"
    )
    arrows += down(x + cw // 2, cy + ys[1] + bh, cy + ys[2])
    bottom = (
        '<div class="hr ab" style="left:0;right:0;top:686px;padding-top:20px;display:grid;grid-template-columns:190px 1fr 315px;gap:20px;align-items:center">'
        f'<b style="font-size:30px" class="b">Замеры</b><p style="font-size:28px;line-height:1.36">{METRIC}</p></div>'
    )
    return band + cards + bottom + legend(1424, 718) + svg(arrows)


light("Поиск ответов по&nbsp;документам (RAG)", {"a": rag_a, "b": rag_b, "c": rag_c}[RAG_LAYOUT]())

cost = [
    ("GigaChat 3.5, без учёта рассуждений", 24, 89),
    ("Qwen3.6 35B", 31, 116),
    ("DeepSeek V4.1 Flash", 40, 149),
    ("YandexGPT Pro 5.1", 77, 288),
]
zones = [
    (
        "Облако в России",
        "Все модели по API",
        "Документы и голос уходят в облако",
        "24–77",
        "при активном диалоге<br>89–288 тыс. ₽",
    ),
    (
        "Гибрид",
        "Распознавание и поиск у себя, ответы и голоса в облаке",
        "Уходят вопрос, выдержки и текст для озвучки",
        "22–75",
        "и небольшой сервер у компании",
    ),
    (
        "Свой контур",
        "Все модели у себя, карта на 96 ГБ",
        "Документы и голос в контуре компании",
        "≈ 210",
        "аренда сервера, за реплики не платим",
    ),
]
local = [
    ("Языковая", "Qwen4 35B, T-pro 2.0"),
    ("Распознавание", "GigaAM-v4"),
    ("Голоса", "Qwen3-TTS, CosyVoice 3"),
    ("Поиск", "BGE-M3"),
]
bars = "".join(
    f'<div class="price"><p>{name}</p>'
    + "".join(
        f'<div><i style="width:{v * 1.82:.1f}px;background:{color}"></i><b>{v}</b></div>'
        for v, color in ((x, "var(--violet)"), (y, "var(--lilac)"))
    )
    + "</div>"
    for name, x, y in cost
)
options = "".join(
    # Первым вариантом выделено облако: с него начинаем, если компания разрешит.
    f'<div class="zone{" pick" if k == 0 else ""}"><h3>{n}</h3><p>{w}</p><p>{d}</p>'
    f'<div class="sum"><b>{m}</b><span>тыс. ₽</span></div><div class="s">{e}</div></div>'
    for k, (n, w, d, m, e) in enumerate(zones)
)
light(
    "Оценка затрат и&nbsp;варианты размещения",
    '<div class="budget"><div><h3>Час урока на человека, ₽</h3><div class="key"><span><i style="background:var(--violet)"></i>8 вопросов</span><span><i style="background:var(--lilac)"></i>30 реплик, активный диалог</span></div>'
    + bars
    + '</div><div><h3>В месяц на 500 человек, по 2 часа каждому</h3><div class="zones">'
    + options
    + "</div></div></div>"
    + '<p class="budget-note">Оценка при готовом уроке. В облаке считаем только вызовы моделей, без серверов приложения и сопровождения.</p><div class="local"><h3>Локальные<br>замены</h3>'
    + "".join(f"<p><b>{a}</b><br>{b}</p>" for a, b in local)
    + "</div>",
)


weeks = [
    (4, "1–4", "Перебить и перестроить"),
    (5, "5–9", "Портал для одной компании"),
    (5, "10–14", "Пилот"),
]
team = [("Сервер", "server"), ("ИИ и поиск", "search"), ("Интерфейс", "screen"), ("Речь", "audio"), ("Методика", "book")]
groups = [("Запись", ""), ("Текст и чат", ""), ("Живой разбор", " ours")]
step_arrow = '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h15M13 6l6 6-6 6"/></svg>'
light(
    "План на семестр и&nbsp;пилот",
    '<div class="weeks">'
    + "".join(f'<div style="flex:{w}"><b>Недели {n}</b><h3>{t}</h3></div>' for w, n, t in weeks)
    + '</div><div class="crew"><h3>Команда из 5 человек</h3>'
    + "".join(f"<b>{icon(pic, 36)}{a}</b>" for a, pic in team)
    + '</div><div class="trial"><h3>Пилот: учит ли «Живой разбор» лучше записи и&nbsp;чата?</h3><div class="steps">'
    + '<div class="step"><p>1. Учат один регламент</p>'
    + "".join(f'<div class="grp{c}">{g}<span>15–20 сотрудников</span></div>' for g, c in groups)
    + f"</div>{step_arrow}"
    + '<div class="step"><p>2. Решают новую заявку</p><div class="task">Без подсказок</div>'
    + '<div class="when"><div><i></i>Сразу</div><div><i></i>Через неделю</div></div></div>'
    + step_arrow
    + '<div class="step score"><p>3. Сравниваем группы</p><b>Доля верных решений</b><p>со ссылкой на пункт регламента</p></div>'
    + "</div></div>",
)

STAND = "https://ledokol.kurligin.ru"
qr = segno.make(STAND, error="m").svg_inline(dark="#0B2D50", scale=1, border=0, omitsize=True)
S.append(
    f"""<!--dk--><img class="bg" src="assets/bg-cover.jpg" alt="">
<div class="logos"><img src="assets/mirea-w.png" alt="РТУ МИРЭА">{partner}</div>
<h2 class="cover-title">Живой<br>разбор</h2>
<p class="end-lead">Можно перебить ведущих и&nbsp;разобрать свою рабочую ситуацию</p>
<div class="qr">{qr}<p>Работающий стенд</p><span>{STAND.removeprefix("https://")}</span></div>
"""
)

# Изолируем id маркеров разных схем в одном документе.
S = [x.replace('"MM"', f'"m{i}"').replace("#MM)", f"#m{i})") for i, x in enumerate(S)]


def section(index, content):
    if content.startswith("<!--film"):
        return f'<section class="dk">{content}</section>'
    dark = content.startswith("<!--dk")
    # Титул и финал несут логотипы сами: без номера и знака в углу.
    bare = '<div class="logos">' in content
    page = "" if bare else f'<span class="pg">{index}</span>'
    mark = "" if bare else f'<img class="mark" src="assets/mirea-{"w" if dark else "n"}.png" alt="РТУ МИРЭА">'
    return f'<section class="{"dk" if dark else ""}">{content}{mark}{page}</section>'


body = "\n".join(section(i, slide) for i, slide in enumerate(S, 1))
JS = (
    """
const slides = Array.from(document.querySelectorAll('section'));
let index = 0;
function g(delta) {
  const previous = slides[index];
  index = Math.min(slides.length-1, Math.max(0, index+delta));
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  slides.forEach((s,j) => {
    s.classList.toggle('on', j===index);
    s.style.transform = `translate(${(innerWidth-1920*k)/2}px,${(innerHeight-1080*k)/2}px) scale(${k})`;
  });
  // Ролик всегда с начала при входе на слайд и на паузе после ухода: так он совпадает с речью.
  if (previous !== slides[index]) {
    previous.querySelectorAll('video').forEach(v => v.pause());
    slides[index].querySelectorAll('video').forEach(v => { v.currentTime = 0; v.play().catch(() => {}); });
  }
  history.replaceState(null, '', '#' + (index+1));
}
function fromHash() { const n = Number.parseInt(location.hash.slice(1),10) || 1; g(n-1-index) }
addEventListener('keydown', e => {
  if(e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
  const delta = {ArrowRight:1,PageDown:1,' ':1,ArrowLeft:-1,PageUp:-1}[e.key];
  if (delta) { e.preventDefault(); g(delta); }
});
addEventListener('resize', () => g(0));
addEventListener('hashchange', fromHash);
addEventListener('click', () => { if (!window.getSelection().toString()) g(1); });
fromHash();
"""
)
HTML = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Живой разбор</title><style>{FONT}{CSS}</style></head>
<body>{body}<script>{JS}</script></body></html>"""

# Проверяем реальные текстовые строки, включая абсолютное позиционирование в схемах.
CHECK = """() => {
  const slide = document.querySelector('section.on');
  const bad = [], walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
  for(let n; n=walker.nextNode(); ) {
    if(!n.textContent.trim()) continue;
    const r=document.createRange(); r.selectNodeContents(n);
    const owner=n.parentElement.closest('.bx,.node,.body,section');
    const box=owner.getBoundingClientRect();
    for(const a of r.getClientRects()) {
      if(a.top < box.top-4 || a.bottom > box.bottom+4 || a.left < box.left-4 || a.right > box.right+4) {
        bad.push([n.textContent.slice(0,52), Math.round(a.right-box.right), Math.round(a.bottom-box.bottom)]);
      }
    }
  }
  return bad;
}"""


def notes():
    """Тексты слайдов из speech.md: по блоку на слайд, по порядку."""
    text = (D / "speech.md").read_text(encoding="utf-8").split("\n## ")[0]
    found = re.findall(r"\*\*Слайд (\d+)\..*?\*\* · \d+:\d\d\n\n(.*?)(?=\n---|\Z)", text, re.DOTALL)
    if [int(n) for n, _ in found] != list(range(1, len(S) + 1)):
        raise ValueError(f"speech.md: {len(found)} блоков на {len(S)} слайдов")
    return [x.strip() for _, x in found]


def pptx(shots):
    deck = Presentation()
    deck.slide_width, deck.slide_height = W, H = Emu(12192000), Emu(6858000)
    for shot, content, say in zip(shots, S, notes(), strict=True):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        if movie := re.search(r'src="assets/(f\d)\.mp4"', content):
            name = movie[1]
            slide.shapes.add_movie(
                str(D / f"assets/{name}.mp4"),
                0,
                0,
                W,
                H,
                poster_frame_image=str(D / f"assets/{name}.jpg"),
                mime_type="video/mp4",
            )
        else:
            slide.shapes.add_picture(BytesIO(shot), 0, 0, W, H)
        slide.notes_slide.notes_text_frame.text = say
    out = BytesIO()
    deck.save(out)
    return out.getvalue()


def render():
    index = D / "index.html"
    # Проверяем ещё не записанную версию, не оставляя битые файлы при сбое.
    if OUT:
        OUT.mkdir(exist_ok=True, parents=True)
    shots = []
    with sync_playwright() as pw:
        # Системный Chrome подходит и без загрузки отдельного Chromium.
        options = {} if Path(pw.chromium.executable_path).exists() else {"channel": "chrome"}
        browser = pw.chromium.launch(**options)
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, reduced_motion="reduce")
        page.route(
            index.as_uri(),
            lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=HTML),
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("requestfailed", lambda r: errors.append(r.url[:120]))
        page.goto(index.as_uri())
        page.evaluate("document.fonts.ready")
        for i in range(len(S)):
            page.evaluate("(i) => g(i-index)", i)
            if bad := page.evaluate(CHECK):
                raise ValueError(f"Слайд {i + 1}: не помещается {bad}")
            shots.append(page.screenshot(type="jpeg", quality=92))
            if OUT:
                page.screenshot(path=OUT / f"n{i + 1}.png")
        page.evaluate("g(-index)")
        page.emulate_media(media="print")
        page.evaluate("Promise.all([...document.images].map(img=>img.decode()))")
        page.evaluate("document.fonts.ready")
        pdf = page.pdf(print_background=True, prefer_css_page_size=True)
        browser.close()
    if errors:
        raise ValueError(errors)
    deck = pptx(shots)
    index.write_text(HTML, encoding="utf-8")
    (D / "Живой разбор.pdf").write_bytes(pdf)
    (D / "Живой разбор.pptx").write_bytes(deck)


if __name__ == "__main__":
    render()
