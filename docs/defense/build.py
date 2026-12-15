"""Сборка: uv run --no-project --with playwright python build.py [папка снимков]"""

import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

D = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
live = (D.parent / "design/live/index.html").read_text("utf-8")
font = "".join(re.findall(r"@font-face\{.*?\}", live))
PERSON = live[live.index("const LOOK=") : live.index("const $=s=>")]

# Холст тот же, что в макете; в браузере целиком вписывается в окно, на печати — в лист.
CSS = """
:root{--ink:#121e38;--muted:#41516c;--blue:#204ede;--gold:#ffbf59;--line:#cdd7e8;--ice:#ecf2ff;--rust:#9e4b07;--night:#0d1934}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden}
body{background:#0b1222;font:540 30px/1.32 Manrope,sans-serif;color:var(--ink);font-variant-numeric:tabular-nums}
section{position:absolute;inset:0 auto auto 0;width:1920px;height:1080px;padding:74px 96px;display:none;background:white;transform-origin:0 0;overflow:hidden}
section.on{display:block}
h2,h3,b{font-weight:790}
h2{font-size:71px;line-height:1.13;letter-spacing:-.046em;width:max-content;max-width:1550px;white-space:nowrap}
h3{font-size:36px;line-height:1.18;letter-spacing:-.025em}
.body{position:absolute;inset:218px 96px 76px}
.body p{text-wrap:pretty}
svg,img{display:block}
.ab{position:absolute}
.g{color:var(--muted)}
.b{color:var(--blue)}
.o{color:var(--rust)}
.pg{position:absolute;right:96px;top:95px;display:flex;align-items:center;gap:19px;color:var(--blue);font-weight:760;font-size:28px}
.pg svg{width:63px;height:37px}
.dk .pg{color:var(--gold)}
.hr{border-top:2px solid var(--line)}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:56px}
.split{display:grid;grid-template-columns:1fr 1fr;gap:28px}
.s{font-size:25px;color:var(--muted);font-weight:540;line-height:1.29}
.dk{background:var(--night);color:white}
.dk .g{color:#c8d6f5}
[data-p]{overflow:hidden;border-radius:50%;background:#c9d8ff}
[data-p=lev]{background:#ffda9d}
[data-p] svg{width:100%;height:100%}
/* Обложка: две реплики и развилка из урока. */
section:first-child{background:#1843d7}
.cover{position:absolute;inset:0;width:100%;height:100%}
.cover-title{position:absolute;left:92px;top:174px;font-size:202px;letter-spacing:-.065em;line-height:.98}
.lead{position:absolute;left:105px;top:633px;width:816px;font-size:45px;font-weight:570;letter-spacing:-.023em;line-height:1.26;text-wrap:balance}
.credit{position:absolute;left:106px;bottom:80px;color:#e3ebff;font-size:27px;font-weight:630;line-height:1.5}
.question{position:absolute;left:1058px;top:146px;padding:37px 60px 44px;background:var(--gold);color:var(--night);border-radius:68px 68px 68px 8px;letter-spacing:-.034em;font:780 58px/1.13 Manrope,sans-serif;transform:rotate(-4deg)}
.host{width:386px;height:386px;position:absolute;box-shadow:0 0 0 13px #1843d7,0 0 0 16px #91b3ff}
.host svg{transform:translateY(2%) scale(1.01)}
.host[data-p=mira]{left:953px;top:473px;transform:rotate(-7deg)}
.host[data-p=lev]{left:1414px;top:550px;transform:rotate(6deg)}
/* Проблема и переход к макету. */
.player{position:absolute;left:96px;top:248px;width:1110px;border-radius:30px;background:#070e20;overflow:hidden;box-shadow:0 0 0 2px #31405e,0 34px 70px #0003}
.player img{width:100%}
.playbar{display:flex;align-items:center;gap:25px;padding:24px 36px;font-size:26px}
.track{flex:1;height:10px;background:#3b4a69;border-radius:12px}
.track:before{content:'';display:block;width:34%;height:100%;border-radius:12px;background:#86abff}
.request{position:absolute;left:1292px;top:265px;width:512px;padding:35px 40px 42px;border-radius:28px;color:var(--ink);background:white;transform:rotate(4deg);box-shadow:-14px -14px #396aff,0 28px 48px #0003}
.request .g{color:var(--muted);font-weight:690}
.request strong{font-size:85px;letter-spacing:-.055em;font-weight:800}
.request div{display:flex;justify-content:space-between;align-items:center;margin-top:24px;padding-top:22px;border-top:3px dashed #c5d0e3;font-weight:660;font-size:32px}
.request b{background:#ffe5ba;color:#803d00;border-radius:14px;padding:10px 24px}
.quote{position:absolute;left:1278px;top:690px;width:570px;font-size:44px;font-weight:680;line-height:1.22;letter-spacing:-.025em}
.quote span{display:inline-block;color:var(--gold);margin-bottom:18px}
iframe{position:absolute;top:0;left:0;width:1440px;height:810px;border:0;transform:scale(calc(4 / 3));transform-origin:0 0}
/* Управление макетом занимает свободную середину его шапки. */
.live{background:#0a0e19}
.demo-nav,.still b{position:absolute;top:13px;left:50%;transform:translateX(-50%);border-radius:16px;display:flex;align-items:center;gap:20px;padding:8px 18px;font-size:23px;background:#1a2a46;color:#e3ebff;font-weight:650;white-space:nowrap}
.demo-nav button{background:none;border:0;color:white;cursor:pointer;font:inherit;padding:8px}
.demo-nav button:hover,.demo-nav button:focus-visible{color:var(--gold);text-decoration:underline}
.still{display:none}
.still b{top:21px}
/* Исследования и сравнение */
.facts{display:grid;height:100%;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:0 76px}
.fact{display:grid;grid-template-columns:275px 1fr;align-items:center;gap:42px}
.fact:nth-child(n+3){border-top:2px solid var(--line)}
.fact strong{font-size:94px;line-height:1.08;letter-spacing:-.055em;font-weight:800;white-space:nowrap}
.fact p{font-size:29px;font-weight:620;margin-top:16px;line-height:1.3}
.dots{display:grid;grid-template-columns:repeat(10,22px);gap:6px}
.dots i{height:22px;border-radius:50%;background:#e2e8f4}
.bars{height:285px;display:flex;gap:16px;align-items:flex-end;border-bottom:3px solid #c9d4e6}
.bars div{flex:1;font-size:21px;line-height:1.13;font-weight:690}
.bars i{display:block;border-radius:10px 10px 0 0;margin-top:12px}
.cmp{border-spacing:0;width:100%;table-layout:fixed}
.cmp td,.cmp th{line-height:1.24;text-align:center;vertical-align:middle}
.cmp tr>*:first-child{width:750px;text-align:left;padding-left:28px}
.cmp th{font-size:28px;padding-bottom:24px;font-weight:760}
.comparison-note{font-size:24px;color:var(--muted);margin:24px 0 0 28px}
.cmp td{height:86px;border-top:2px solid #dbe2ef;font-size:32px}
.cmp .s{font-size:24px}
.cmp b{letter-spacing:-.025em}
.cmp svg{margin:auto}
.cmp tr:last-child{background:var(--blue);color:white}
.cmp tr:last-child td{border:0;height:110px}
.cmp tr:last-child .s{color:white}
.cmp tr:last-child b{font-size:38px}
.cmp tr:last-child td:first-child{border-radius:20px 0 0 20px}
.cmp tr:last-child td:last-child{border-radius:0 20px 20px 0}
/* Роли и диалог */
.role small{font-size:23px;border:2px dashed #c06a12;border-radius:9px;color:var(--rust);padding:4px 10px;letter-spacing:0}
.role h3{display:flex;gap:16px;align-items:center;font-size:40px}
.symbol{flex:none;color:var(--blue)}
.actions{display:grid;gap:14px;height:228px;margin:32px 0 22px;font-size:29px;align-content:start}
.actions p{padding-left:27px;position:relative}
.actions p:before{content:'';width:9px;height:9px;border-radius:50%;background:var(--blue);position:absolute;left:1px;top:.52em}
.role strong{display:block;font-size:33px;font-weight:760;line-height:1.26;color:var(--blue);letter-spacing:-.023em}
.benefit{position:absolute;inset:auto 0 0;border-radius:32px;padding:41px;background:var(--night);color:white}
.benefit b{font-size:43px;letter-spacing:-.035em;color:var(--gold)}
.benefit p{margin-top:10px;font-size:27px}
.dialog{display:grid;grid-template-columns:840px 1fr;gap:70px}
.chat{background:var(--night);padding:24px 32px;border-radius:32px;display:grid;gap:13px}
.line{display:flex;gap:18px;align-items:end}
.line [data-p]{width:70px;height:70px;flex:none}
.msg{max-width:660px;border-radius:24px 24px 24px 6px;padding:14px 24px;background:#eef3ff;font-size:27px;line-height:1.27;font-weight:620}
.msg b{display:block;font-size:22px;color:var(--blue);margin-bottom:3px}
.line.me{justify-content:end}
.me .msg{background:#ffe5b9;border-radius:24px 24px 6px 24px}
.me b{color:#884300}
.rule{display:flex;gap:25px;align-items:flex-start;padding:21px 0}
.rule:first-child{padding-top:2px}
.rule:last-child{padding-bottom:0}
.rule>b{color:var(--blue);font-size:37px;line-height:1.15;width:48px;flex:none}
.rule h3{font-size:34px}
.rule p{font-size:27px;color:var(--muted);margin-top:7px}
.targets{position:absolute;inset:auto 0 0;display:grid;grid-template-columns:840px 1fr 1fr;gap:46px;align-items:start;padding-top:23px}
.targets p{font-size:27px}
.targets b{font-size:39px;letter-spacing:-.035em;line-height:1.27}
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
    return f'<svg aria-hidden="true" class="symbol" width="{size}" height="{size}" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="{ICONS[name]}"/></svg>'


def wave():
    return '<svg aria-hidden="true" viewBox="0 0 84 48" stroke="currentColor" stroke-width="7" stroke-linecap="round"><path d="M5 21v6m12-16v26M29 5v38m12-29v20m12-16v12M65 8v32m12-21v10"/></svg>'


S = []


def light(title, body):
    S.append(f'<h2>{title}</h2><div class="body">{body}</div>')


S.append(
    """<!--dk-->
<svg class="cover" viewBox="0 0 1920 1080" fill="none" aria-hidden="true">
 <g stroke="#668aff" stroke-width="3"><circle cx="1408" cy="570" r="530"/><circle cx="1408" cy="570" r="610" stroke-dasharray="3 15"/></g>
 <path d="M904 322 C930 396 1124 326 1135 502 M1316 720 C1430 722 1305 935 1480 904 M1776 718 C1855 692 1800 505 1940 505" stroke="#ffc365" stroke-width="6"/>
 <circle cx="904" cy="322" r="13" fill="#ffc365"/><circle cx="1371" cy="821" r="10" fill="#ffc365"/>
 <path d="M1692 348l14 46 46 14-46 14-14 46-14-46-46-14 46-14Z" fill="#fff"/>
</svg>
<h2 class="cover-title">Живой<br>разбор</h2>
<p class="lead">Интерактивная платформа бесшовного обучения с&nbsp;виртуальными наставниками</p>
<p class="credit">Команда «Патрик Капусточка». Ледокол идей 2026<br>Кейс 1. Интерактивный учебный аудио/видеоподкаст</p>
<div class="question">А если поставщик<br>просит аванс?</div>
<div class="host" data-p="mira"></div><div class="host" data-p="lev"></div>
"""
    + f'<div class="ab" style="left:106px;top:73px;width:106px">{wave()}</div>'
)

S.append("""<!--dk--><h2>Проблема типового видеокурса</h2>
<div class="player"><img src="img/case-a.jpg" alt="Заявка на 80 тысяч без предоплаты, обычный маршрут">
<div class="playbar"><svg width="26" height="30" viewBox="0 0 26 30"><path d="M3 2h7v26H3zM16 2h7v26h-7z" fill="#fff"/></svg><div class="track"></div><span class="g">14:20 / 42:00</span></div></div>
<div class="request"><p class="g">Моя заявка</p><strong>80 000 ₽</strong><div>Предоплата <b>10 %</b></div></div>
<p class="quote"><span>«А мою куда отправлять?»</span><br>Спросить некого,<br>видео идёт дальше</p>""")

S.append("""<!--live--><iframe src="../design/live/index.html" title="Макет урока"></iframe>
<nav class="demo-nav" aria-label="Управление показом">
<button data-step="-1">← Назад</button><span>Макет · без микрофона</span><button data-step="1">Далее →</button>
</nav>""")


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
        dots(49, "#a95006"),
        "49 %",
        "#a95006",
        "опрошенных компаний отметили низкую вовлечённость в обучение. Б1 и hh.ru, 2025",
    ),
    (
        dots(39, "#a95006"),
        "39 %",
        "#a95006",
        "работающих не заметили изменений в работе после обучения. SuperJob, 2024",
    ),
    (
        vb([(34, "#9baccc", "обычные лекции"), (22, "var(--blue)", "активные занятия")], 34),
        "34 → 22 %",
        "var(--blue)",
        "студентов не сдали экзамен: лекции и активные занятия. Обзор 225 исследований, Freeman и др.",
    ),
    (
        dots(17, "#a95006"),
        "17 %",
        "#a95006",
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

ok = '<svg width="48" height="48" viewBox="0 0 48 48"><circle cx="24" cy="24" r="23" fill="currentColor"/><path d="M13 24l8 8 15-17" stroke="var(--check,white)" fill="none" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
no_ = '<svg width="48" height="48"><path d="M12 24h24" stroke="#62728d" stroke-width="4" stroke-linecap="round"/></svg>'
CSS += ".cmp svg{color:var(--blue)} .cmp tr:last-child svg{color:white;--check:var(--blue)}"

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

ar = '<defs><marker id="MM" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M2 1l8 5-8 5" fill="none" stroke="#54709f" stroke-width="2"/></marker></defs>'


def ln(d, e=""):
    return (
        f'<path d="{d}" fill="none" stroke="#54709f" stroke-width="3.5" marker-end="url(#MM)" {e}/>'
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
    avatar = "" if me else f'<div data-p="{"mira" if who == "Мира" else "lev"}"></div>'
    return f'<div class="line {"me" if me else ""}">{avatar}<div class="msg"><b>{who}</b>{text}</div></div>'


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
.pilot>svg,.body>svg{position:absolute;inset:0;overflow:visible}
.node,.bx{position:absolute;display:flex;flex-direction:column;justify-content:center;line-height:1.2;padding:0 20px;background:#f1f5ff;border:2px solid #afc4ef;border-radius:20px}
.node p:first-child,.bx b{font-size:30px;font-weight:770;letter-spacing:-.026em}
.node p+p,.bx span{font-size:25px;margin-top:8px;line-height:1.24;color:var(--muted)}
.node.white{background:white}
.node.primary{background:var(--blue);color:white;border-color:var(--blue);padding:0 28px}
.node.primary p:first-child{font-size:40px}
.node.primary p+p{color:white;font-size:28px}
.plan{background:#fffbf3;border:3px dashed #c06a12}
.plan p:first-child,.plan b{color:#874206}
.bx b{font-size:27px}
.bx span{font-size:24px}
.bx{border-radius:16px;padding:0 17px}
.legend{display:flex;align-items:center;font-size:23px;gap:12px;white-space:nowrap;color:var(--rust);font-weight:680}
.legend+.legend{margin-top:12px}
.legend:first-child{color:var(--muted)}
.legend i:not(.plan){border:2px solid #90abdf;background:#f1f5ff}
.legend i{width:42px;height:26px;border-radius:7px;flex:none}
/* Смета */
.budget{display:grid;grid-template-columns:645px 1fr;gap:54px}
.budget h3{font-size:33px}
.key{display:flex;gap:21px;font-size:23px;font-weight:650;margin:16px 0 24px}
.key span{display:flex;align-items:center;gap:10px}
.key i{width:19px;height:19px;border-radius:6px;display:inline-block}
.price{margin-top:19px}
.price p{font-size:26px;font-weight:680}
.price div{display:flex;align-items:center;gap:12px;margin-top:4px;font-size:25px;line-height:1.1}
.price i{height:20px;border-radius:0 6px 6px 0}
.zones{display:grid;grid-template-columns:repeat(3,1fr);margin-top:32px}
.zone{padding:0 16px}
.zone:first-child{padding-left:0}
.zone+.zone{border-left:2px solid var(--line);padding-left:24px}
.zone h3{color:var(--blue);font-size:31px;white-space:nowrap}
.zone p{font-size:25px;margin-top:20px;min-height:122px}
.zone b{font-size:39px;letter-spacing:-.045em;white-space:nowrap}
.zone .s{margin-top:12px;font-size:24px}
.budget-note{position:absolute;bottom:158px;font-size:24px;color:var(--muted)}
.local{position:absolute;bottom:0;left:0;right:0;display:grid;grid-template-columns:224px repeat(4,1fr);gap:30px;align-items:center;background:var(--ice);padding:28px 32px;border-radius:22px;font-size:25px}
.local h3{font-size:29px;color:var(--blue)}
.local b{line-height:1.6}
/* Проверка кейса и этапы пилота */
.proof{display:grid;grid-template-columns:546px 1fr;gap:68px}
.shots img{width:100%;height:304px;object-fit:cover;object-position:top;border-radius:18px;border:2px solid var(--line);box-shadow:0 14px 30px #152b5a10}
.shots p{margin:14px 0 40px;font-size:26px;font-weight:680}
.items{display:grid;grid-template-columns:1fr 1fr;gap:26px 34px;margin-top:32px}
.items>div{display:flex;align-items:center;gap:16px;font-weight:640;line-height:1.24;font-size:27px}
.proof h3{font-size:40px}
.proof .hr{padding-top:37px;margin-top:44px}
.road{display:flex;gap:18px}
.phase{position:relative;padding-left:28px;display:grid;gap:10px;align-content:start}
.phase:before{content:'';position:absolute;top:22px;left:32px;right:12px;height:3px;background:var(--line)}
.phase:first-child{padding-left:0}
.phase:last-child:before{display:none}
.phase b{position:relative;width:max-content;background:white;padding-right:28px;color:var(--blue);font-size:33px}
.phase h3{margin-top:15px;font-size:35px}
.phase p{padding-right:28px;font-size:27px}
.phase:not(:last-child):after{content:'';position:absolute;width:18px;height:18px;right:13px;border:solid var(--blue);border-width:3px 3px 0 0;transform:rotate(45deg);top:13px}
.team{position:absolute;inset:273px 0 auto;padding-top:27px}
.team>div{display:grid;grid-template-columns:repeat(5,1fr);gap:38px;margin-top:26px}
.team b{display:block;font-size:30px;letter-spacing:-.02em;margin:12px 0 7px}
.team p{font-size:26px;color:var(--muted)}
.scope{position:absolute;inset:auto 0 0;background:var(--ice);border-radius:24px;padding:30px 38px;gap:65px;font-size:27px}
.scope h3{font-size:32px;margin-bottom:8px;color:var(--blue)}
.pilot{position:absolute;inset:0 auto auto 0;width:892px}
.pilot h3,.risks h3{font-size:39px}
.pilot .bx{padding:0 20px}
.pilot .bx b{font-size:28px}
.pilot .bx span{font-size:24px}
.pilot .day{background:var(--blue);border-color:var(--blue);color:white}
.pilot .day span{color:white}
.metric{position:absolute;top:539px;left:0;width:885px;font-size:27px;font-weight:690;color:var(--blue)}
.risks{position:absolute;inset:0 0 auto 954px}
.risks div{padding:18px 0}
.risks b{font-size:30px;letter-spacing:-.012em}
.risks p{margin-top:6px;font-size:27px;color:var(--muted)}
.needs{position:absolute;inset:auto 0 0;display:grid;grid-template-columns:.94fr .9fr 1.18fr 1fr;gap:24px;color:white;background:var(--night);padding:38px 44px;border-radius:28px}
.needs b{font-size:42px;color:var(--gold);letter-spacing:-.034em}
.needs p{font-size:26px;margin-top:7px}
@media screen and (prefers-reduced-motion:no-preference){section.on .body,section.on .player{animation:appear .24s ease-out}
section.on .question{animation:ask .4s ease-out}
@keyframes appear{from{opacity:0;transform:translateY(12px)}}
@keyframes ask{from{opacity:0;transform:translateY(26px) rotate(0)}}}
@page{size:1920px 1080px;margin:0}
@media print{html,body{height:auto;overflow:visible;background:white}
section,section.on{display:block;position:relative;transform:none!important;break-after:page;break-inside:avoid}
section:last-of-type{break-after:auto}
section.live{display:none}
.still{display:block;position:relative;width:1920px;height:1080px;break-after:page;break-inside:avoid}
.still img{width:100%;height:100%}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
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


def ab(x, y, w, h, t, d, plan=0, bg=None, big=0):
    kind = "plan" if plan else "primary" if big else "white" if bg == "#fff" else ""
    return f'<div class="node {kind}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><p>{t}</p><p>{d}</p></div>'


light(
    "Архитектура решения",
    '<div class="ab" style="left:380px;top:0;width:880px;height:540px;border-radius:30px;background:#e6edfd"></div><svg width="1700" height="720">'
    + ar
    + "".join(
        ln(d, 'marker-start="url(#MM)"') for d in ("M312 290H368", "M1272 290H1328", "M820 552V596")
    )
    + "</svg>"
    + at(0, 14, 300, '<h3 style="font-size:34px">Браузер</h3>')
    + ab(
        0,
        74,
        300,
        410,
        "Два прототипа",
        "Урок со сценами, кабинет автора и настройки. Объединение — в плане",
    )
    + at(
        416,
        14,
        800,
        '<h3 style="font-size:34px">Сервер <span class="g" style="font-weight:600">&nbsp;Python, FastAPI · в плане Pipecat</span></h3>',
    )
    + ab(
        416,
        74,
        808,
        180,
        "Режиссёр урока",
        "Помнит план и место слушателя, решает, что будет после вопроса",
        0,
        "#2457e0",
        1,
    )
    + ab(416, 276, 256, 208, "Подготовка", "Общий сценарий и озвучка урока", 0, "#fff")
    + ab(692, 276, 256, 208, "RAG", "Поиск по словам и проверка цитат", 0, "#fff")
    + ab(968, 276, 256, 208, "Контроль", "Вход, роли, лимит расходов", 1)
    + at(1340, 14, 360, '<h3 style="font-size:34px">Сменные модели</h3>')
    + "".join(
        ab(1340, 74 + 140 * k, 360, 130, t, d)
        for k, (t, d) in enumerate(
            [
                ("Языковая", "Qwen, GPT по API · в плане YandexGPT"),
                ("Распознавание", "GigaAM, Whisper"),
                ("Голоса", "Silero, Piper, ElevenLabs · в плане SpeechKit"),
            ]
        )
    )
    + ab(
        380,
        608,
        880,
        136,
        "PostgreSQL и файловое хранилище",
        "Курсы, прогресс, поисковый индекс, озвучка",
        1,
    )
    + legend(1424, 654),
)


def R(n, g=26):
    return [(210 + k * ((1490 + g) / n), (1490 + g) / n - g) for k in range(n)]


rag = [
    (
        0,
        "До урока",
        [
            ("Разбираем файлы", "PDF, Word, презентации, текст", 0),
            ("Делим на пункты", "Помним раздел и страницу", 0),
            ("Ищем противоречия", "Разные сроки и суммы разберёт автор", 0),
            ("Строим два индекса", "По смыслу (BGE-M3) и по точным словам", 1),
        ],
    ),
    (
        206,
        "Вопрос",
        [
            ("Уточнение", "К «а если аванс?» добавляем тему урока", 1),
            ("Гибридный поиск", "По смыслу и по словам, 30 пунктов", 1),
            ("Реранкер", "Оставляет 5 лучших из 30", 1),
            ("Пишем ответ", "По найденным фрагментам", 0),
        ],
    ),
    (
        412,
        "Проверка",
        [
            ("Сверяем цитату", "Код ищет её в документе дословно", 0),
            ("Есть опора", "Показываем ответ и пункт документа", 0),
            ("Ответа нет", "Обозначаем пробел. Вопрос — автору", 0),
            ("Автор ответил", "После публикации пункт доступен в поиске", 0),
        ],
    ),
]
light(
    "Поиск ответов по&nbsp;документам (RAG)",
    '<svg width="1750" height="700">'
    + ar
    + "".join(
        ln(f"M{x + w + 2:.0f} {y + 76}H{x + w + 20:.0f}")
        for y, _, b in rag
        for k, (x, w) in enumerate(R(len(b))[:-1])
        if not (y == 412 and k == 1)
    )
    + ln("M1523 364V386H387V404")
    + ln("M386 570V604H1140V572")
    + ln("M1702 488H1738V76H1708")
    + "</svg>"
    + "".join(
        at(0, y + 54, 190, t, "font-size:30px;font-weight:720;color:#2457e0")
        + "".join(
            nb(round(x), y, round(w), 152, *b) for (x, w), b in zip(R(len(bs)), bs, strict=True)
        )
        for y, t, bs in rag
    )
    + '<div class="hr ab" style="left:0;right:0;top:650px;padding-top:24px;display:grid;grid-template-columns:190px 1fr 315px;gap:20px;align-items:center"><b style="font-size:30px" class="b">Замеры</b><p style="font-size:28px;line-height:1.36">30–50 контрольных вопросов. Смотрим, нашёлся ли нужный пункт, верна ли цитата и признались ли ведущие, когда ответа нет</p></div>'
    + legend(1424, 687),
)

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
        "24–77 тыс. ₽",
        "при активном диалоге<br>89–288 тыс. ₽",
    ),
    (
        "Гибрид",
        "Распознавание и поиск у себя, ответы и голоса в облаке",
        "Уходят вопрос, выдержки и текст для озвучки",
        "22–75 тыс. ₽",
        "и небольшой сервер у компании",
    ),
    (
        "Свой контур",
        "Все модели у себя, карта на 96 ГБ",
        "Документы и голос в контуре компании",
        "≈ 210 тыс. ₽",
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
        for v, color in ((x, "var(--blue)"), (y, "#df7612"))
    )
    + "</div>"
    for name, x, y in cost
)
options = "".join(
    f'<div class="zone"><h3>{n}</h3><p>{w}</p><p>{d}</p><b>{m}</b><div class="s">{e}</div></div>'
    for n, w, d, m, e in zones
)
light(
    "Оценка затрат и&nbsp;варианты размещения",
    '<div class="budget"><div><h3>Час урока на человека, ₽</h3><div class="key"><span><i style="background:var(--blue)"></i>8 вопросов</span><span><i style="background:#df7612"></i>30 реплик, активный диалог</span></div>'
    + bars
    + '</div><div><h3>В месяц на 500 человек, по 2 часа каждому</h3><div class="zones">'
    + options
    + "</div></div></div>"
    + '<p class="budget-note">Оценка при готовом уроке. В облаке считаем только вызовы моделей, без серверов приложения и сопровождения.</p><div class="local"><h3>Локальные<br>замены</h3>'
    + "".join(f"<p><b>{a}</b><br>{b}</p>" for a, b in local)
    + "</div>",
)


def tick(c):
    return f'<svg style="position:static;flex:none" width="36" height="36" viewBox="0 0 50 50"><circle cx="25" cy="25" r="25" fill="{c}"/><path d="M14 26l8 8 15-17" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'


todo = '<svg style="position:static;flex:none" width="36" height="36" viewBox="0 0 50 50"><circle cx="25" cy="25" r="22" fill="none" stroke="#e87f17" stroke-width="5" stroke-dasharray="9 7"/></svg>'


def row(ic, t):
    return f"<div>{ic}<p>{t}</p></div>"


done = [
    "Двое ведущих на экране",
    "Вопрос прямо во время речи",
    "Отмена старого продолжения",
    "Перестройка плана",
    "Ответ с пунктом документа",
    "Сообщение, что ответа нет",
    "Пауза и продолжение",
    "Проверка понимания",
    "Создание и публикация курса",
    "Замена языковой модели",
]
left = [
    "Голосовой диалог без кнопки",
    "Смена условия на экране, пока в макете",
    "Вход и три роли",
    "Лимит расходов на человека",
    "Гибридный поиск и реранкер",
    "Работа многих слушателей сразу",
]
light(
    "Соответствие требованиям кейса",
    '<div class="proof"><div class="shots"><img src="img/p-studio.jpg" alt="Редактор курса"><p>«Перекличка»: редактор курса</p><img src="img/p-later.jpg" alt="Плеер урока"><p>Видеоурок: плеер с вопросами</p></div>'
    + '<div><h3 class="b">Работает в двух прототипах</h3><div class="items">'
    + "".join(row(tick("#204ede"), x) for x in done)
    + '</div><h3 class="o hr">План на семестр</h3><div class="items">'
    + "".join(row(todo, x) for x in left)
    + "</div></div></div>",
)

ph = [
    (4, "1–4", "Перебить и перестроить", "Живой голос без кнопки, вопрос меняет сцену"),
    (5, "5–9", "Портал целиком", "Вход, роли, прогресс, RAG, лимиты"),
    (5, "10–14", "Пилот", "Сравниваем наш урок с записью и чатом"),
]
team = [
    ("Сервер", "Вход, роли, сессии, прогресс"),
    ("ИИ и поиск", "RAG, замеры, план урока, расходы"),
    ("Интерфейс", "Сцены, ведущие, кабинет автора"),
    ("Речь и качество", "Перебивание, голоса, задержки, тесты"),
    ("Методика", "Курсы, задачи для проверки, пилот"),
]
scope = [
    ("Первая версия (MVP)", "Одна компания и полный путь: документ, урок, вопрос, ответ автора"),
    ("Полный продукт", "Много компаний, установка у заказчика, связь с его системой обучения"),
]
light(
    "План работ и&nbsp;распределение задач",
    '<div class="road">'
    + "".join(
        f'<div class="phase" style="flex:{w}"><b>Недели {n}</b><h3>{t}</h3><p>{d}</p></div>'
        for w, n, t, d in ph
    )
    + "</div>"
    + '<div class="hr team"><h3>Распределение задач</h3><div>'
    + "".join(
        f"<div>{icon(pic, 45)}<b>{a}</b><p>{b}</p></div>"
        for (a, b), pic in zip(team, ("server", "search", "screen", "audio", "book"), strict=True)
    )
    + "</div></div>"
    + '<div class="split scope">'
    + "".join(f"<div><h3>{a}</h3><p>{b}</p></div>" for a, b in scope)
    + "</div>",
)

risk = [
    ("Голос учит не лучше чата", "Проверим, помогает ли перестройка плана"),
    ("ИИ ошибётся в ответе", "Покажем источник, спорное передадим автору"),
    ("Автор не отвечает", "Сначала показываем ему самые частые вопросы"),
    ("Ответ приходит долго", "Урок озвучен заранее, вживую готовим только ответ"),
]
needs = [
    ("5 человек", "в команде на семестр"),
    ("1 сервер", "для первой версии"),
    ("45–60 человек", "на пилот, по 15–20 в группе"),
    ("Модели по API", "с лимитом расходов"),
]
light(
    "Пилот и&nbsp;основные риски",
    '<div class="pilot"><svg width="890" height="520">'
    + ar
    + "".join(ln(f"M322 {y}H371") for y in (144, 294, 444))
    + ln("M611 294H655")
    + "</svg><h3>Пилот</h3>"
    + nb(0, 80, 315, 128, "Запись", "Обычный видеокурс")
    + nb(0, 230, 315, 128, "Текст и чат", "Регламент и вопросы к ИИ")
    + nb(0, 380, 315, 128, "Живой разбор", "Наш урок", accent=True)
    + nb(380, 80, 225, 428, "Сразу", "Новая заявка, без подсказок")
    + nb(664, 80, 225, 428, "Через неделю", "Повторная проверка на другой заявке")
    + "</div>"
    + '<p class="metric">Сравним долю верных решений с обоснованием по регламенту.</p>'
    + '<div class="risks"><h3>Основные риски</h3>'
    + "".join(
        f'<div class="{"hr" if i else ""}"><b>{a}</b><p>{b}</p></div>'
        for i, (a, b) in enumerate(risk)
    )
    + "</div>"
    + '<div class="needs">'
    + "".join(f"<div><b>{a}</b><p>{b}</p></div>" for a, b in needs)
    + "</div>",
)

# Изолируем id маркеров разных схем в одном документе.
S = [x.replace('"MM"', f'"m{i}"').replace("#MM)", f"#m{i})") for i, x in enumerate(S)]


def section(index, content):
    if content.startswith("<!--live"):
        return (
            f'<section class="live">{content}</section>'
            '<div class="still"><img src="img/live-a.jpg" alt="Обычный маршрут">'
            "<b>Макет · до вопроса</b></div>"
            '<div class="still"><img src="img/live-b.jpg" alt="Маршрут через контролёра">'
            "<b>Макет · после вопроса</b></div>"
        )
    theme = "dk" if content.startswith("<!--dk") else ""
    page = "" if index in (1, 3) else f'<span class="pg">{wave()}{index}</span>'
    return f'<section class="{theme}">{content}{page}</section>'


body = "\n".join(section(i, slide) for i, slide in enumerate(S, 1))
JS = (
    PERSON
    + """
document.querySelectorAll('[data-p]').forEach(e => e.innerHTML = person(e.dataset.p));
const slides = Array.from(document.querySelectorAll('section'));
let index = 0;
function g(delta) {
  const previous = slides[index];
  index = Math.min(slides.length-1, Math.max(0, index+delta));
  if (previous !== slides[index]) {
    previous.querySelector('iframe')?.contentWindow.postMessage('deck:reset', '*');
  }
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  slides.forEach((s,j) => {
    s.classList.toggle('on', j===index);
    s.style.transform = `translate(${(innerWidth-1920*k)/2}px,${(innerHeight-1080*k)/2}px) scale(${k})`;
  });
  history.replaceState(null, '', '#' + (index+1));
  const demo = slides[index].querySelector('iframe');
  if (demo) requestAnimationFrame(() => { if (demo.closest('.on')) demo.focus() });
  else window.focus();
}
function fromHash() { const n = Number.parseInt(location.hash.slice(1),10) || 1; g(n-1-index) }
addEventListener('message', e => {
  const frame = slides[index].querySelector('iframe');
  if (!frame || e.source !== frame.contentWindow) return;
  if (e.data === 'deck:1' || e.data === 'deck:-1') g(Number(e.data.slice(5)));
});
addEventListener('keydown', e => {
  if(e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
  const demo = slides[index].querySelector('iframe');
  if (e.key === ' ' && demo) {
    e.preventDefault(); demo.focus(); demo.contentWindow.postMessage('deck:space','*'); return;
  }
  const delta = {ArrowRight:1,PageDown:1,' ':1,ArrowLeft:-1,PageUp:-1}[e.key];
  if (delta) { e.preventDefault(); g(delta); }
});
addEventListener('resize', () => g(0));
addEventListener('hashchange', fromHash);
addEventListener('click', e => {
  const button = e.target.closest('[data-step]');
  if (button) g(Number(button.dataset.step));
  else if (!slides[index].classList.contains('live') && !window.getSelection().toString()) g(1);
});
fromHash();
"""
)
HTML = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Живой разбор</title><style>{font}{CSS}</style></head>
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


def render():
    index = D / "index.html"
    # Проверяем ещё не записанную версию, не оставляя битые файлы при сбое.
    if OUT:
        OUT.mkdir(exist_ok=True, parents=True)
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
            if OUT:
                if i == 2:
                    page.wait_for_timeout(350)
                page.screenshot(path=OUT / f"n{i + 1}.png")
        page.emulate_media(media="print")
        page.evaluate("Promise.all([...document.images].map(img=>img.decode()))")
        page.evaluate("document.fonts.ready")
        pdf = page.pdf(print_background=True, prefer_css_page_size=True)
        browser.close()
    if errors:
        raise ValueError(errors)
    index.write_text(HTML, encoding="utf-8")
    (D / "Патрик Капусточка.pdf").write_bytes(pdf)


if __name__ == "__main__":
    render()
