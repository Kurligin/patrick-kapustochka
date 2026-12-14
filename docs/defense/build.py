"""Собирает index.html и PDF. Запуск: uv run --no-project --with playwright --with pillow python docs/defense/build.py"""
import glob, pathlib, re, sys
from PIL import Image
from playwright.sync_api import sync_playwright

D = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
font = "".join(re.findall(r"@font-face\{.*?\}", (D.parent / "design/live/index.html").read_text("utf-8")))
CSS = """*{box-sizing:border-box;margin:0}body{background:#dfe3ea;font:500 30px/1.35 Manrope,sans-serif;color:#161c2d;overflow:hidden;font-variant-numeric:tabular-nums}
section{position:absolute;width:1920px;height:1080px;padding:70px 110px;background:#fff;display:none;transform-origin:0 0}section.on{display:block}
.top{font-size:23px;font-weight:650;color:#2457e0;margin-bottom:12px}h2{font-size:55px;line-height:1.12;letter-spacing:-.035em;font-weight:750;white-space:nowrap}
.body{position:absolute;left:110px;right:110px;top:218px;bottom:104px}.src{position:absolute;left:110px;right:200px;bottom:40px;font-size:20px;line-height:1.3;color:#6b7488}.pg{position:absolute;right:110px;bottom:40px;font-size:20px;color:#6b7488}
.g{color:#5d6780}.b{color:#2457e0}.o{color:#c25e00}.s{font-size:24px;line-height:1.36;color:#5d6780}h3{font-size:31px;letter-spacing:-.015em;font-weight:720;line-height:1.22}
.n{font-size:78px;font-weight:780;letter-spacing:-.05em;line-height:1}.cols{display:grid;gap:80px;height:100%}.hr{border-top:2px solid #dfe3ec}
.end{position:absolute;left:0;right:0;bottom:0;background:#141c33;color:#fff;border-radius:18px;padding:24px 32px;font-size:31px;font-weight:650;letter-spacing:-.01em}.end b{color:#ffb75e;font-weight:700}
.bar{display:grid;align-items:center;gap:22px;font-size:29px;font-weight:620}.bar i{display:block;height:46px;border-radius:0 8px 8px 0;background:#b9c1d2}.bar u{text-decoration:none;font-weight:760;font-size:32px}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:17px 18px 17px 0;border-bottom:2px solid #e3e7ef;vertical-align:middle;line-height:1.28}th{font-size:23px;color:#5d6780;font-weight:600}
img{display:block;width:100%;border-radius:16px;box-shadow:0 0 0 2px #dde2ec,0 18px 44px rgba(25,40,80,.13)}svg{position:absolute;left:0;top:0;overflow:visible}.ab{position:absolute}section.dk{background:radial-gradient(1200px 900px at 74% 46%,#1b2d63,transparent 72%),#0a0e19;color:#f3f6ff}section.dk .g{color:#a3aec8}section.dk .src,section.dk .pg{color:#8f9bb5}h2.w{white-space:normal;text-wrap:balance;font-size:66px;line-height:1.08;max-width:1500px}
.cmp td{padding-block:13px!important}.dots{display:grid;grid-template-columns:repeat(10,29px);gap:7.8px}.dots i{width:29px;height:29px;border-radius:50%;background:#dde2ec}iframe{position:absolute;left:0;top:0;width:1440px;height:810px;border:0;transform:scale(1.33334);transform-origin:0 0}.bx{position:absolute;border-radius:16px;background:#eff3fb;padding:20px 24px}.bx b{font-size:28px;line-height:1.2;display:block;font-weight:720}.bx span{font-size:22px;line-height:1.3;color:#5d6780;display:block;margin-top:6px}"""
S = []
live = (D.parent / "design/live/index.html").read_text("utf-8")
PERSON = live[live.index("const LOOK="):live.index("const $=s=>")].replace('viewBox="30 18 140 140"', 'viewBox="0 0 200 240"')

def dark(html): S.append("<!--dk-->" + html)
def light(title, body): S.append(f'<h2 class="w">{title}</h2><div class="body" style="top:212px">{body}</div>')

dark("""<h2 class="ab" style="left:110px;top:250px;font-size:168px;line-height:.98;white-space:normal">Живой<br>разбор</h2>
<p class="ab" style="left:118px;top:632px;width:760px;font-size:44px;line-height:1.28">Интерактивная платформа бесшовного обучения с&nbsp;виртуальными наставниками</p>
<p class="ab g" style="left:118px;top:900px;font-size:27px;line-height:1.45">Команда «Патрик Капусточка». Ледокол идей 2026<br>Кейс 1. Интерактивный учебный аудио/видеоподкаст</p>
<div class="ab" style="left:1010px;top:170px;background:#ffb75e;color:#20160a;border-radius:34px 34px 34px 6px;padding:30px 42px;font-size:42px;font-weight:740;letter-spacing:-.02em;line-height:1.18">А если поставщик<br>просит аванс?</div>
<div class="ab" data-p="mira" style="left:960px;top:500px;width:484px;height:580px"></div><div class="ab" data-p="lev" style="left:1390px;top:500px;width:484px;height:580px"></div>""")

dark("""<h2 class="w">Проблема типового видеокурса</h2>
<div class="ab" style="left:110px;top:230px;width:1080px"><div style="border-radius:22px;overflow:hidden;background:#05070d;box-shadow:0 0 0 2px rgba(160,180,230,.22)"><img src="img/case-a.jpg" style="border-radius:0;box-shadow:none"><div style="display:flex;align-items:center;gap:24px;padding:24px 30px;font-size:25px;font-weight:650"><svg style="position:static" width="26" height="30" viewBox="0 0 26 30"><path d="M3 2h7v26H3zM16 2h7v26h-7z" fill="#fff"/></svg><div style="flex:1;height:10px;border-radius:5px;background:rgba(160,180,230,.25)"><div style="width:34%;height:100%;border-radius:5px;background:#7ba2ff"></div></div><span class="g">14:20 / 42:00</span></div></div></div>
<div class="ab" style="left:1265px;top:262px;width:530px;background:#fff;color:#16203c;border-radius:24px;padding:38px 42px;transform:rotate(3deg);box-shadow:0 34px 80px rgba(0,0,0,.5)"><p class="s" style="font-weight:650;color:#3b4a6e">Моя заявка</p><p style="font-size:78px;font-weight:780;letter-spacing:-.045em;line-height:1.15">80 000 ₽</p><div style="display:flex;justify-content:space-between;align-items:center;margin-top:24px;padding-top:26px;border-top:3px dashed #c5cfe6;font-weight:660;font-size:32px">Предоплата <span style="background:#ffe2b5;color:#8a4700;border-radius:14px;padding:10px 22px;font-weight:760">10 %</span></div></div>
<p class="ab" style="left:1265px;top:690px;width:560px;font-size:42px;font-weight:700;line-height:1.2;letter-spacing:-.02em"><span style="color:#ffb75e">«А мою куда отправлять?»</span><br>Спросить некого,<br>видео идёт дальше</p>""")

S.append("<!--live-->" + '<iframe src="../design/live/index.html" title="Макет урока"></iframe>')

dots = lambda n, c: '<div class="dots">' + "".join(f'<i style="background:{c}"></i>' if k < n else "<i></i>" for k in range(100)) + "</div>"
def vb(rows, mx):
    return '<div style="display:flex;gap:30px;align-items:flex-end;height:360px;border-bottom:3px solid #cfd5e2">' + "".join(f'<div style="flex:1;font-size:25px;line-height:1.2;font-weight:640">{t}<div style="height:{v/mx*285:.0f}px;background:{c};border-radius:12px 12px 0 0;margin-top:10px"></div></div>' for v, c, t in rows) + "</div>"
facts = [(dots(49, "#c25e00"), "49 %", "#c25e00", "компаний жалуются, что сотрудники мало вовлечены. Б1 и hh.ru, 2025"), (dots(39, "#c25e00"), "39 %", "#c25e00", "работающих говорят, что после учёбы в работе ничего не поменялось. SuperJob, 2024"),
         (vb([(34, "#b9c1d2", "обычные лекции"), (22, "#2457e0", "активные занятия")], 34), "34 → 22 %", "#2457e0", "студентов не сдали экзамен. Обзор 225 исследований"), (vb([(96, "#b9c1d2", "попробовали"), (17, "#e87f17", "спросили, когда ошиблись")], 96), "17 %", "#c25e00", "занятий с ошибкой, где ученик написал ИИ-помощнику. 18 школ в США")]
light("Актуальность проблемы",
 '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:46px">' + "".join(f'<div>{v}<div style="font-size:78px;font-weight:790;letter-spacing:-.055em;line-height:1;margin-top:34px;white-space:nowrap;color:{c}">{n}</div><p style="font-size:28px;line-height:1.32;margin-top:16px;font-weight:600">{t}</p></div>' for v, n, c, t in facts) + "</div>")

ok = '<svg style="position:static" width="40" height="40" viewBox="0 0 50 50"><circle cx="25" cy="25" r="25" fill="#2457e0"/><path d="M14 26l8 8 15-17" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
no_ = '<svg style="position:static" width="40" height="40" viewBox="0 0 50 50"><circle cx="25" cy="25" r="22" fill="none" stroke="#c3cad8" stroke-width="4"/></svg>'
light("Сравнение с аналогами",
 '<table class="cmp" style="font-size:33px"><tr><th style="width:690px"></th>' + "".join(f'<th style="font-size:27px;color:#161c2d;font-weight:680;width:336px">{x}</th>' for x in ("Урок можно<br>перебить", "Вопрос меняет<br>остаток урока", "Ответ автора<br>дополняет курс")) + "</tr>" +
 "".join(f'<tr><td style="padding:15px 0"><b>{n}</b> <span class="s">&nbsp;{d}</span></td>' + "".join(f"<td>{ok if x else no_}</td>" for x in v) + "</tr>" for n, d, v in [("NotebookLM", "перебить можно только на английском", (1, 0, 0)), ("D-ID", "вопрос поверх видео", (1, 0, 0)), ("OpenMAIC", "ИИ-учитель и одноклассники", (1, 0, 0)), ("Robocoach", "тренажёр разговора с клиентом", (1, 0, 0)), ("Подкасты GigaChat", "подкаст из документа", (0, 0, 0)), ("Guru", "база знаний компании", (0, 0, 1))]) +
 f'<tr style="background:#e6edfd"><td style="padding:22px 24px;border:0"><b class="b" style="font-size:40px">Живой разбор</b> <span class="s">&nbsp;план на семестр</span></td>' + f'<td style="border:0">{ok}</td>' * 3 + "</tr></table>")

ar = '<defs><marker id="MM" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M2 1l8 5-8 5" fill="none" stroke="#7b879f" stroke-width="2"/></marker></defs>'
ln = lambda d, e="": f'<path d="{d}" fill="none" stroke="#7b879f" stroke-width="3.5" marker-end="url(#MM)" {e}/>'
bx = lambda x, y, w, h, t, s="", c="": f'<div class="bx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{c}"><b>{t}</b><span>{s}</span></div>'
at = lambda x, y, w, html, c="": f'<div class="ab" style="left:{x}px;top:{y}px;width:{w}px;{c}">{html}</div>'

roles = [("Слушатель", "#2457e0", ["Проходит урок и перебивает ведущих", "Решает задачу в конце темы", "Уходит и продолжает с того же места"], "Получает ответ про свою ситуацию"),
         ("Автор курса", "#c25e00", ["Загружает документ", "Проверяет урок и публикует", "Отвечает на новые вопросы"], "Видит, чего не хватает в документе"),
         ("Администратор", "#141c33", ["Добавляет людей и раздаёт роли", "Задаёт лимит расходов на ИИ", "Смотрит, кто прошёл курс"], "Понимает, сколько стоит обучение")]
light("Роли пользователей и&nbsp;польза для компании",
 '<div class="cols" style="grid-template-columns:repeat(3,1fr);gap:56px;height:auto">' + "".join(f'<div style="border-top:8px solid {c};padding-top:24px"><h3 style="font-size:42px;color:{c}">{n}</h3><div style="display:grid;gap:13px;margin-top:20px;font-size:29px;min-height:176px;align-content:start">' + "".join(f"<p>{x}</p>" for x in a) + f'</div><p style="margin-top:22px;font-size:31px;font-weight:720">{g}</p></div>' for n, c, a, g in roles) + "</div>" +
 '<div class="hr ab" style="left:0;right:0;bottom:0;padding-top:30px;display:grid;grid-template-columns:repeat(3,1fr);gap:56px">' + "".join(f'<div><p style="font-size:46px;font-weight:780;letter-spacing:-.04em;line-height:1.1">{a}</p><p style="font-size:27px;margin-top:10px">{b}</p></div>' for a, b in [
  ("Для кого", "Компании, где работают по регламентам: закупки, безопасность, продажи"), ("Без пересъёмки", "Автор дописал ответ, и он появился в курсе для всех"), ("25–80 ₽ за час", "Наш расчёт на слушателя, если он задаст восемь вопросов")]) + "</div>")

say = lambda who, t, me=0, cut=0: f'<div style="max-width:660px;justify-self:{"end" if me else "start"}"><p style="font-size:22px;line-height:1.2;font-weight:680;margin-bottom:5px;color:{"#c25e00" if me else "#2457e0"}">{who}</p><div style="background:{"#ffe9cf" if me else "#e6edfd"};border-radius:{"24px 24px 6px 24px" if me else "24px 24px 24px 6px"};padding:13px 24px;font-size:27px;line-height:1.3;font-weight:600">{t}</div></div>'
talk = [("1", "Открытый микрофон", "Говорить можно в любой момент, как в голосовом режиме ChatGPT"), ("2", "Отмена старых реплик", "У каждого продолжения свой номер. Реплики со старым номером выбрасываем"),
        ("3", "Аргументы из документа", "Ведущие помнят разговор и возражают, но держатся пунктов документа"), ("4", "Возврат к уроку", "Урок идёт с того же места, но уже по новому плану")]
light("Голосовой диалог с&nbsp;ведущими",
 '<div style="display:grid;grid-template-columns:860px 1fr;gap:90px"><div style="display:grid;gap:12px;align-content:start">' + say("Слушатель", "Аванс всего восемь тысяч. Зачем мне тут контролёр?", 1) + say("Лев", "Сумма не важна. По § 2 к нему идёт любая предоплата, даже если…") + say("Слушатель перебивает", "Но поставщик проверенный, мы с ним пять лет!", 1) + say("Мира", "Понимаю, но исключения для своих в регламенте нет. Спросить автора?") + "</div><div>" +
 "".join(f'<div class="{"hr" if n != "1" else ""}" style="display:grid;grid-template-columns:54px 1fr;padding:{0 if n == "1" else 20}px 0 20px"><b class="b" style="font-size:34px">{n}</b><div><h3 style="font-size:32px">{a}</h3><p style="font-size:27px;margin-top:6px">{b}</p></div></div>' for n, a, b in talk) + "</div></div>" +
 '<div class="hr ab" style="left:0;right:0;bottom:0;padding-top:24px;display:grid;grid-template-columns:860px 1fr 1fr;gap:45px">' + "".join(f'<p style="font-size:27px"><b class="{c}" style="font-size:30px">{a}</b><br>{b}</p>' for a, b, c in [("Сейчас", "Пробел или кнопка, потом вопрос голосом или текстом", ""), ("0,3 с", "цель: ведущие замолчали", "o"), ("0,9–1,7 с", "цель: начали отвечать", "o")]) + "</div>")

def nb(x, y, w, h, t, d, plan=0, bg="#fff"):
    return f'<div class="bx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;padding:14px 17px;background:{"#fff" if plan else bg};{"border:3px dashed #e8a35c;padding:11px 14px" if plan else ""}"><b style="font-size:26px">{t}</b><span style="font-size:22px;line-height:1.25;margin-top:5px">{d}</span></div>'
legend = lambda x, y: at(x, y, 260, '<span style="display:inline-block;width:40px;height:24px;border:3px dashed #e8a35c;border-radius:7px;vertical-align:-4px;margin-right:12px"></span>добавим за семестр', "font-size:23px;font-weight:640;white-space:nowrap")
lab = lambda x, y, t: at(x, y, 700, t, "font-size:24px;font-weight:700;color:#2457e0")
def ab(x, y, w, h, t, d, plan=0, bg="#eff3fb", big=0):
    dark = bg == "#2457e0"
    return f'<div class="ab" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:22px;padding:0 {28 - 3 * plan}px;display:flex;flex-direction:column;justify-content:center;background:{"#fff" if plan else bg};{"border:3px dashed #e8a35c;" if plan else ""}{"color:#fff;" if dark else ""}"><p style="font-size:{38 if big else 31}px;font-weight:730;letter-spacing:-.02em;line-height:1.2">{t}</p><p style="font-size:{28 if big else 25}px;line-height:1.32;margin-top:8px;color:{"#dbe5ff" if dark else "#5d6780"}">{d}</p></div>'
light("Архитектура решения",
 '<div class="ab" style="left:380px;top:0;width:880px;height:520px;border-radius:30px;background:#e6edfd"></div><svg width="1700" height="720">' + ar + "".join(ln(d, 'marker-start="url(#MM)"') for d in ("M312 290H368", "M1272 290H1328", "M820 532V576")) + "</svg>" +
 at(0, 14, 300, '<h3 style="font-size:34px">Браузер</h3>') + ab(0, 74, 300, 410, "Портал", "Урок со сценами и ведущими, кабинет автора, настройки") +
 at(416, 14, 800, '<h3 style="font-size:34px">Сервер <span class="g" style="font-weight:600">&nbsp;Python, FastAPI, Pipecat</span></h3>') +
 ab(416, 74, 808, 180, "Режиссёр урока", "Помнит план и место слушателя, решает, что будет после вопроса", 0, "#2457e0", 1) +
 ab(416, 276, 256, 208, "Подготовка", "Сценарий и озвучка, один раз на всех", 0, "#fff") + ab(692, 276, 256, 208, "RAG", "Поиск и проверка цитат", 0, "#fff") + ab(968, 276, 256, 208, "Контроль", "Вход, роли, лимит расходов", 1) +
 at(1340, 14, 360, '<h3 style="font-size:34px">Сменные модели</h3>') + "".join(ab(1340, 74 + 140 * k, 360, 130, t, d) for k, (t, d) in enumerate([("Языковая", "Qwen, YandexGPT"), ("Распознавание", "GigaAM"), ("Голоса", "SpeechKit, Qwen3-TTS")])) +
 ab(380, 588, 880, 108, "PostgreSQL и файловое хранилище", "Курсы, прогресс, поисковый индекс, озвучка", 1) + legend(1424, 630))

R = lambda n, g=26: [(210 + k * ((1490 + g) / n), (1490 + g) / n - g) for k in range(n)]
rag = [(0, "До урока", [("Разбираем файлы", "PDF, Word, презентации, текст", 0), ("Делим на пункты", "Помним раздел и страницу", 0), ("Ищем противоречия", "Разные сроки и суммы разберёт автор", 0), ("Строим два индекса", "По смыслу (BGE-M3) и по точным словам", 1)]),
       (206, "Вопрос", [("Уточнение", "К «а если аванс?» добавляем тему урока", 1), ("Гибридный поиск", "По смыслу и по словам, 30 пунктов", 1), ("Реранкер", "Оставляет 5 лучших из 30", 1), ("Пишем ответ", "Только по этим пунктам", 0)]),
       (412, "Проверка", [("Сверяем цитату", "Код ищет её в документе дословно", 0), ("Цитата нашлась", "Показываем сцену и пункт", 0), ("Ответа нет", "Говорим честно, спрашиваем автора", 0), ("Автор ответил", "Новый пункт попадает в поиск", 0)])]
light("Поиск ответов по&nbsp;документам (RAG)",
 '<svg width="1760" height="700">' + ar + "".join(ln(f"M{x + w + 2:.0f} {y + 68}H{x + w + 20:.0f}") for y, _, b in rag for k, (x, w) in enumerate(R(len(b))[:-1]) if not (y == 412 and k == 1)) +
 ln("M1523 344V378H387V404") + ln("M1702 480H1738V68H1708") + "</svg>" +
 "".join(at(0, y + 46, 190, t, "font-size:30px;font-weight:720;color:#2457e0") + "".join(nb(round(x), y, round(w), 136, *b, "#eff3fb") for (x, w), b in zip(R(len(bs)), bs)) for y, t, bs in rag) +
 '<div class="hr ab" style="left:0;right:0;top:590px;padding-top:24px;display:grid;grid-template-columns:190px 1fr 280px;gap:20px;align-items:center"><b style="font-size:30px" class="b">Замеры</b><p style="font-size:27px;line-height:1.36">30–50 контрольных вопросов. Смотрим, нашёлся ли нужный пункт, верна ли цитата и признались ли ведущие, когда ответа нет</p></div>' + legend(1424, 636))

cost = [("GigaChat 3.5, без учёта рассуждений", 24, 89), ("Qwen3.6 35B", 31, 116), ("DeepSeek V4.1 Flash", 40, 149), ("YandexGPT Pro 5.1", 77, 288)]
zones = [("Облако в России", "#2457e0", "Все модели по API", "Документы и голос уходят в облако", "24–77 тыс. ₽", "при активном диалоге<br>89–288 тыс. ₽"),
         ("Гибрид", "#c25e00", "Речь и поиск у себя, модель и голоса в облаке", "Уходит только текст вопроса и нужные пункты", "23–75 тыс. ₽", "и небольшой сервер у компании"),
         ("Свой контур", "#141c33", "Все модели у себя, карта на 96 ГБ", "Наружу не уходит ничего", "≈ 210 тыс. ₽", "аренда сервера, за реплики не платим")]
local = [("Языковая", "Qwen4 35B, T-pro 2.0"), ("Распознавание", "GigaAM-v4"), ("Голоса", "Qwen3-TTS, CosyVoice 3"), ("Поиск", "BGE-M3")]
light("Оценка затрат и&nbsp;варианты размещения",
 '<div style="display:grid;grid-template-columns:640px 1fr;gap:70px"><div><h3 style="font-size:32px">Час урока на человека, ₽</h3><div style="display:flex;gap:30px;font-size:23px;font-weight:640;margin:10px 0 20px"><span><i style="display:inline-block;width:20px;height:20px;border-radius:5px;background:#2457e0;margin-right:9px;vertical-align:-2px"></i>8 вопросов</span><span><i style="display:inline-block;width:20px;height:20px;border-radius:5px;background:#e87f17;margin-right:9px;vertical-align:-2px"></i>30 реплик, активный диалог</span></div>' +
 "".join(f'<p style="font-size:25px;font-weight:660;margin-top:14px">{n}</p>' + "".join(f'<div style="display:flex;align-items:center;gap:12px;margin-top:5px"><div style="width:{v * 1.85:.0f}px;height:24px;border-radius:0 7px 7px 0;background:{c}"></div><b style="font-size:25px">{v}</b></div>' for v, c in ((a, "#2457e0"), (b, "#e87f17"))) for n, a, b in cost) +
 '</div><div><h3 style="font-size:32px">В месяц на 500 человек, по 2 часа каждому</h3><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:30px;margin-top:22px">' +
 "".join(f'<div style="border-top:7px solid {c};padding-top:18px"><h3 style="font-size:31px;color:{c}">{n}</h3><p style="font-size:25px;margin-top:12px;min-height:102px">{w}</p><p style="font-size:25px;margin-top:10px;min-height:102px">{d}</p><p style="font-size:37px;font-weight:780;letter-spacing:-.04em;margin-top:14px;white-space:nowrap">{m}</p><p class="s" style="font-size:23px;margin-top:4px">{e}</p></div>' for n, c, w, d, m, e in zones) + "</div></div></div>" +
 '<div class="hr ab" style="left:0;right:0;bottom:0;padding-top:24px;display:grid;grid-template-columns:300px repeat(4,1fr);gap:24px;align-items:center"><h3 style="font-size:29px">Локальные<br>замены</h3>' + "".join(f'<p style="font-size:25px"><b style="font-weight:720">{a}</b><br>{b}</p>' for a, b in local) + "</div>")

tick = lambda c: f'<svg style="position:static;flex:none" width="36" height="36" viewBox="0 0 50 50"><circle cx="25" cy="25" r="25" fill="{c}"/><path d="M14 26l8 8 15-17" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
todo = '<svg style="position:static;flex:none" width="36" height="36" viewBox="0 0 50 50"><circle cx="25" cy="25" r="22" fill="none" stroke="#e87f17" stroke-width="5" stroke-dasharray="9 7"/></svg>'
row = lambda ic, t: f'<div style="display:flex;gap:16px;align-items:center;font-size:27px;font-weight:610;line-height:1.2">{ic}<p>{t}</p></div>'
done = ["Двое ведущих на экране", "Вопрос прямо во время речи", "Отмена старого продолжения", "Перестройка плана", "Ответ с пунктом документа", "Сообщение, что ответа нет", "Пауза и продолжение", "Проверка понимания", "Создание и публикация курса", "Замена языковой модели"]
left = ["Голосовой диалог без кнопки", "Смена условия на экране, пока в макете", "Вход и три роли", "Лимит расходов на человека", "Гибридный поиск и реранкер", "Работа многих слушателей сразу"]
light("Соответствие требованиям кейса",
 '<div style="display:grid;grid-template-columns:500px 1fr;gap:70px"><div><img src="img/p-studio.jpg" style="height:270px;object-fit:cover;object-position:0 0"><p style="margin:12px 0 26px;font-size:25px">Здесь автор собирает курс</p><img src="img/p-later.jpg" style="height:270px;object-fit:cover;object-position:0 0"><p style="margin-top:12px;font-size:25px">А здесь идёт урок с вопросами</p></div>' +
 '<div><h3 class="b" style="font-size:36px">Уже работает</h3><div style="display:grid;grid-template-columns:1fr 1fr;gap:20px 40px;margin-top:24px">' + "".join(row(tick("#2457e0"), x) for x in done) + '</div><h3 class="o hr" style="font-size:36px;margin-top:36px;padding-top:30px">План на семестр</h3><div style="display:grid;grid-template-columns:1fr 1fr;gap:20px 40px;margin-top:24px">' + "".join(row(todo, x) for x in left) + "</div></div></div>")

ph = [(4, "#e87f17", "1–4", "Перебить и перестроить", "Живой голос без кнопки, вопрос меняет сцену"), (5, "#2457e0", "5–9", "Портал целиком", "Вход, роли, прогресс, RAG, лимиты"), (5, "#141c33", "10–14", "Пилот", "Сравниваем наш урок с записью и чатом")]
team = [("Сервер", "Вход, роли, сессии, прогресс"), ("ИИ и поиск", "RAG, замеры, план урока, расходы"), ("Интерфейс", "Сцены, ведущие, кабинет автора"), ("Речь и качество", "Перебивание, голоса, задержки, тесты"), ("Методика", "Курсы, задачи для проверки, пилот")]
light("План работ и&nbsp;распределение задач",
 '<div style="display:flex;gap:12px">' + "".join(f'<div style="flex:{w}"><div style="height:72px;background:{c};color:#fff;border-radius:14px;display:flex;align-items:center;padding-left:26px;font-size:29px;font-weight:720">Недели {n}</div><h3 style="font-size:34px;margin-top:20px">{t}</h3><p style="margin-top:8px;padding-right:30px;font-size:27px">{d}</p></div>' for w, c, n, t, d in ph) + "</div>" +
 '<div class="hr ab" style="left:0;right:0;top:262px;padding-top:28px"><h3 style="font-size:34px">Распределение задач</h3><div style="display:grid;grid-template-columns:repeat(5,1fr);gap:30px;margin-top:20px">' + "".join(f'<div style="border-left:5px solid #2457e0;padding-left:20px"><p style="font-size:29px;font-weight:720">{a}</p><p style="font-size:25px;line-height:1.34;margin-top:6px">{b}</p></div>' for a, b in team) + "</div></div>" +
 '<div class="hr ab" style="left:0;right:0;bottom:0;padding-top:26px;display:grid;grid-template-columns:1fr 1fr;gap:70px">' + "".join(f'<div><h3 style="font-size:32px">{a}</h3><p style="font-size:27px;margin-top:8px">{b}</p></div>' for a, b in [("Первая версия (MVP)", "Одна компания и полный путь: документ, урок, вопрос, ответ автора"), ("Полный продукт", "Много компаний, установка у заказчика, связь с его системой обучения")]) + "</div>")

risk = [("Голос учит не лучше чата", "Уберём голос, вопросы авторам оставим"), ("ИИ ошибётся в ответе", "Рядом виден пункт, а правила проверил автор"), ("Автор не отвечает", "Сначала показываем ему самые частые вопросы"), ("Ответ приходит долго", "Урок озвучен заранее, вживую готовим только ответ")]
lane = lambda y, t, s, c: f'<div class="bx" style="left:0;top:{y}px;width:330px;height:112px;background:{c}"><b>{t}</b><span>{s}</span></div>'
light("Пилот и&nbsp;основные риски",
 '<svg width="900" height="520">' + ar + "".join(ln(f"M336 {y}H392") for y in (112, 240, 368)) + ln("M608 240H656") + "</svg>" + '<h3 style="font-size:34px">Пилот</h3>' +
 lane(56, "Запись", "Обычный видеокурс", "#eef1f6") + lane(184, "Текст и чат", "Регламент и вопросы к ИИ", "#eef1f6") + lane(312, "Живой разбор", "Наш урок", "#dfe8fd") +
 bx(402, 56, 200, 368, "Сразу", "Новая заявка, которой не было в уроке") + bx(666, 56, 200, 368, "Через неделю", "Ещё одна новая заявка") +
 '<div class="ab" style="left:960px;top:0;width:740px"><h3 style="font-size:34px">Основные риски</h3>' + "".join(f'<div class="{"hr" if k else ""}" style="margin-top:{20 if k else 14}px;padding-top:{18 if k else 0}px"><p style="font-size:29px;font-weight:710" class="o">{a}</p><p style="font-size:27px;margin-top:4px">{b}</p></div>' for k, (a, b) in enumerate(risk)) + "</div>" +
 '<div class="hr ab" style="left:0;right:0;bottom:0;padding-top:28px;display:grid;grid-template-columns:repeat(4,1fr);gap:40px">' + "".join(f'<div><p style="font-size:40px;font-weight:780;letter-spacing:-.035em">{a}</p><p style="font-size:26px;margin-top:4px">{b}</p></div>' for a, b in [("5 человек", "в команде на семестр"), ("1 сервер", "для первой версии"), ("45–60 человек", "на пилот, по 15–20 в группе"), ("Модели по API", "с лимитом расходов")]) + "</div>")

S = [x.replace('"MM"', f'"m{i}"').replace("#MM)", f"#m{i})") for i, x in enumerate(S)]
body = "".join(f'<section class="{"dk" if s.startswith("<!--dk") else ""}">{s}{"" if i in (0, 2) else f'<span class="pg">{i+1}</span>'}</section>' for i, s in enumerate(S))
JS = PERSON + "document.querySelectorAll('[data-p]').forEach(e=>e.innerHTML=person(e.dataset.p));addEventListener('message',e=>{const m=/^deck:(-?1)$/.exec(e.data);m&&(g(+m[1]),focus())});const s=[...document.querySelectorAll('section')];let i=Math.max(0,(+location.hash.slice(1)||1)-1);function f(){const k=Math.min(innerWidth/1920,innerHeight/1080);s.forEach((e,j)=>{e.classList.toggle('on',j===i);e.style.transform=`translate(${(innerWidth-1920*k)/2}px,${(innerHeight-1080*k)/2}px) scale(${k})`});history.replaceState(0,'','#'+(i+1));const q=s[i].querySelector('iframe');q?setTimeout(()=>q.focus(),50):focus()}function g(d){i=Math.min(s.length-1,Math.max(0,i+d));f()}addEventListener('resize',f);addEventListener('keydown',e=>{const d={ArrowRight:1,PageDown:1,' ':1,ArrowLeft:-1,PageUp:-1}[e.key];if(d){e.preventDefault();g(d)}});addEventListener('click',()=>g(1));f()"
(D / "index.html").write_text(f'<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Живой разбор</title><style>{font}{CSS}</style></head><body>{body}<script>{JS}</script></body></html>', encoding="utf-8")

CHECK = """()=>{const q=document.querySelector('section.on'),out=[],end=q.querySelector('.end'),b=q.querySelector('.body');
if(b)for(const e of b.querySelectorAll('p,h3,table,img,.bx,.bar')){const r=e.getBoundingClientRect();if(r.bottom>b.getBoundingClientRect().bottom+3||r.right>1812||(e.classList.contains('bx')&&e.scrollHeight>e.clientHeight+2)||(end&&!end.contains(e)&&r.bottom>end.getBoundingClientRect().top-6))out.push(e.textContent.slice(0,45)||e.src)}
const h=q.querySelector('h2');if(h&&h.getBoundingClientRect().left+h.scrollWidth>1815||h&&h.scrollWidth>h.clientWidth+2)out.push('ЗАГОЛОВОК');return out}"""
with sync_playwright() as p:
    ex = [e for e in sorted(glob.glob(str(pathlib.Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell*"))) if not e.endswith((".txt", ".pak"))]
    g = p.chromium.launch(executable_path=ex[-1] if ex else None).new_page(viewport={"width": 1920, "height": 1080})
    ims = []
    for i in range(len(S)):
        g.goto("about:blank"); g.goto(f"file://{D}/index.html#{i+1}"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(250)
        if bad := g.evaluate(CHECK): print("не помещается", i + 1, bad)
        f = (OUT or D) / f"n{i+1}.png"; g.screenshot(path=f)
        ims += [Image.open(D / "img" / x).convert("RGB").resize((1920, 1080)) for x in ("live-a.jpg", "live-b.jpg")] if i == 2 else [Image.open(f).convert("RGB")]
        if not OUT: f.unlink()
ims[0].save(D / "Патрик Капусточка.pdf", save_all=True, append_images=ims[1:], resolution=144, quality=92)
