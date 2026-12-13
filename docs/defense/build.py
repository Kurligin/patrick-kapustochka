"""Собирает index.html и PDF. Запуск: uv run --no-project --with playwright --with pillow python docs/defense/build.py"""
import glob, pathlib, re, sys
from PIL import Image
from playwright.sync_api import sync_playwright

D = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
font = "".join(re.findall(r"@font-face\{.*?\}", (D.parent / "design/live/index.html").read_text()))
CSS = """*{box-sizing:border-box;margin:0}body{background:#dfe3ea;font:500 30px/1.35 Manrope,sans-serif;color:#161c2d;overflow:hidden;font-variant-numeric:tabular-nums}
section{position:absolute;width:1920px;height:1080px;padding:70px 110px;background:#fff;display:none;transform-origin:0 0}section.on{display:block}
.top{font-size:23px;font-weight:650;color:#2457e0;margin-bottom:12px}h2{font-size:55px;line-height:1.12;letter-spacing:-.035em;font-weight:750;white-space:nowrap}
.body{position:absolute;left:110px;right:110px;top:218px;bottom:104px}.src{position:absolute;left:110px;right:200px;bottom:40px;font-size:20px;line-height:1.3;color:#6b7488}.pg{position:absolute;right:110px;bottom:40px;font-size:20px;color:#6b7488}
.g{color:#5d6780}.b{color:#2457e0}.o{color:#c25e00}.s{font-size:24px;line-height:1.36;color:#5d6780}h3{font-size:31px;letter-spacing:-.015em;font-weight:720;line-height:1.22}
.n{font-size:78px;font-weight:780;letter-spacing:-.05em;line-height:1}.cols{display:grid;gap:80px;height:100%}.hr{border-top:2px solid #dfe3ec}
.end{position:absolute;left:0;right:0;bottom:0;background:#141c33;color:#fff;border-radius:18px;padding:24px 32px;font-size:31px;font-weight:650;letter-spacing:-.01em}.end b{color:#ffb75e;font-weight:700}
.bar{display:grid;align-items:center;gap:22px;font-size:29px;font-weight:620}.bar i{display:block;height:46px;border-radius:0 8px 8px 0;background:#b9c1d2}.bar u{text-decoration:none;font-weight:760;font-size:32px}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:17px 18px 17px 0;border-bottom:2px solid #e3e7ef;vertical-align:middle;line-height:1.28}th{font-size:23px;color:#5d6780;font-weight:600}
img{display:block;width:100%;border-radius:16px;box-shadow:0 0 0 2px #dde2ec,0 18px 44px rgba(25,40,80,.13)}svg{position:absolute;left:0;top:0;overflow:visible}.ab{position:absolute}.bx{position:absolute;border-radius:16px;background:#eff3fb;padding:20px 24px}.bx b{font-size:28px;line-height:1.2;display:block;font-weight:720}.bx span{font-size:22px;line-height:1.3;color:#5d6780;display:block;margin-top:6px}"""
S = []
def slide(topic, title, body, src=""):
    S.append(f'<div class="top">{topic}</div><h2>{title}</h2><div class="body">{body}</div>' + (f'<div class="src">{src}</div>' if src else ""))

S.append('''<div class="ab" style="left:110px;top:120px;font-size:25px;font-weight:650;color:#2457e0">Ледокол идей 2026, кейс 1. Интерактивный учебный подкаст</div>
<h2 class="ab" style="left:110px;top:270px;font-size:120px;line-height:1;white-space:normal;width:700px">Живой разбор</h2>
<p class="ab" style="left:110px;top:560px;width:640px;font-size:38px;line-height:1.3">Видеокурс, который можно перебить вопросом. После вопроса меняется сам урок.</p>
<div class="ab" style="left:110px;top:800px;display:flex;gap:44px"><div><div class="n" style="font-size:62px">2</div><p class="s" style="margin-top:8px;width:165px;line-height:1.25">рабочих прототипа</p></div><div><div class="n" style="font-size:62px">8</div><p class="s" style="margin-top:8px;width:165px;line-height:1.25">проверенных идей</p></div><div><div class="n" style="font-size:62px">18</div><p class="s" style="margin-top:8px;width:165px;line-height:1.25">отчётов с исследованиями</p></div></div>
<p class="ab" style="left:850px;top:905px;font-weight:650">Команда «Патрик Капусточка»</p>
<img class="ab" src="img/avans.jpg" style="left:850px;top:210px;width:1000px">''')

bars = [("Вебинары", 50, 0), ("Встречи с экспертами", 37, 1), ("Видеокурсы", 28, 0), ("Электронные курсы", 26, 0), ("Аудиоподкасты", 6, 0)]
slide("Потребность", "Компании учат показом и жалуются на низкую вовлечённость",
 '<div class="cols" style="grid-template-columns:980px 1fr"><div><h3>Какие форматы обучения востребованы, % компаний</h3><div style="display:grid;gap:20px;margin-top:34px">' +
 "".join(f'<div class="bar" style="grid-template-columns:330px 1fr"><span>{t}</span><div style="display:flex;align-items:center;gap:18px"><i style="width:{v*10.4}px;{"background:#2457e0" if h else ""}"></i><u>{v}</u></div></div>' for t, v, h in bars) +
 '</div><p class="s" style="margin:28px 0 0 352px"><b class="b">Встречи с экспертами</b> стоят первыми и в прогнозе на 2–3 года: их назвали 35 % компаний</p></div><div style="display:grid;gap:26px;align-content:start">' +
 "".join(f'<div class="{"hr" if i else ""}" style="display:grid;grid-template-columns:215px 1fr;gap:24px;align-items:center;padding-top:{26 if i else 0}px"><div class="n {c}">{n}</div><p style="font-size:27px;line-height:1.32">{t}</p></div>' for i, (n, t, c) in enumerate([("49 %", "компаний: сотрудники мало вовлечены и не мотивированы учиться", "o"), ("35 %", "компаний: нужен индивидуальный подход", ""), ("39 %", "работающих: обучение ничего не изменило в их работе", "")])) +
 '</div></div><div class="end">Вебинары и видеокурсы есть у многих, но <b>встречи с живым экспертом они не заменили</b></div>',
 "Б1, «Эксперт РА», hh.ru: 204 компании, 2025, без учёта тренингов. SuperJob: опрос 5 000 работающих россиян, 2024, по данным Skillbox Media")

slide("Потребность", "На занятии можно спросить, а у записи спросить некого",
 '''<div class="cols" style="grid-template-columns:1fr 1fr"><div><h3>Сколько времени остаётся на вопросы</h3>
 <p style="margin-top:38px;font-weight:650">Занятие с тренером 1С, 60–90 минут</p><div style="display:flex;gap:6px;height:88px;margin-top:14px;font-weight:700;font-size:26px"><div style="flex:80;background:#dfe4ee;border-radius:12px 0 0 12px;display:flex;align-items:center;padding-left:24px">объяснение и практика</div><div style="flex:24;background:#e87f17;color:#fff;border-radius:0 12px 12px 0;display:grid;place-items:center">5–10 мин</div></div>
 <p style="margin-top:38px;font-weight:650">Запись того же занятия</p><div style="height:88px;margin-top:14px;background:#dfe4ee;border-radius:12px;display:flex;align-items:center;padding-left:24px;font-weight:700;font-size:26px">только объяснение</div>
 <p class="s" style="margin-top:22px">Тренер заранее оставляет это время на вопросы с мест и помощь отставшим</p></div>
 <div><h3>Куда уходит вопрос: опыт поддержки 1С в Авито</h3><p style="font-size:34px;line-height:1.36;margin-top:38px;font-weight:600">«Пользователи предпочитают обращаться в поддержку, а не искать/читать инструкции или смотреть видео»</p>
 <div class="hr" style="margin-top:34px;padding-top:30px;display:grid;grid-template-columns:260px 1fr;gap:26px;align-items:center"><div class="n b" style="font-size:92px">−98 %</div><p>обращений по одной теме, когда бот стал проводить сотрудника по шагам</p></div></div></div>
 <div class="end">Вопрос не пропадает, он уходит в поддержку. <b>Мы возвращаем его внутрь урока</b></div>''',
 "Инфостарт: статья тренера 1С, 2019; статья поддержки 1С в Авито, 09.07.2025. Это опыт двух авторов, а не опрос отрасли")

def pair(a, av, aw, b, bv, bw, col="#2457e0"):
    return f'<div style="display:grid;gap:10px;margin-top:26px"><span class="s">{a}</span><div class="bar" style="grid-template-columns:auto 1fr;justify-content:start"><i style="width:{aw}px"></i><u>{av}</u></div><span class="s" style="margin-top:8px">{b}</span><div class="bar" style="grid-template-columns:auto 1fr"><i style="width:{bw}px;background:{col}"></i><u style="color:{col}">{bv}</u></div></div>'
slide("Что говорят исследования", "Вопросы помогают учиться, но сами люди спрашивают редко",
 '<div class="cols" style="grid-template-columns:repeat(3,1fr);gap:64px">' + "".join(f'<div><h3 style="min-height:78px">{h}</h3>{c}<p class="s" style="margin-top:26px;min-height:100px">{n}</p><p class="hr" style="padding-top:20px;font-size:27px;font-weight:650">{d}</p></div>' for h, c, n, d in [
  ("На активных занятиях реже проваливают экзамен", pair("Обычная лекция", "33,8 %", 338, "Активное занятие", "21,8 %", 218), "Метаанализ 225 исследований. Студенты точных и естественных наук", "Слушатель должен действовать, а не только смотреть"),
  ("Вопросы внутри лекции лучше готовых ответов", pair("Слайды с ответами", "0,47", 282, "Вопросы по ходу", "0,55", 330), "703 студента, средний балл от 0 до 1. Эффект небольшой, d ≈ 0,23", "После темы урок сам даёт задачу"),
  ("Кнопки «спросить ИИ» недостаточно", pair("Хоть раз попробовали", "96 %", 336, "Писали, когда ошибались", "17 %", 60, "#c25e00"), "18 школ, два года. 17 % — доля занятий с ошибкой, где обычный ученик написал ИИ", "Не ждём вопроса: ведущие спрашивают первыми")]) +
 '</div><div class="end">Поэтому у нас два пути: <b>слушатель перебивает сам или получает случай от ведущих</b></div>',
 "Freeman и др., PNAS, 2014. Chan и др., Communications Psychology, 2025. Oreopoulos, Low, EdWorkingPaper 26-1551, 2026 (препринт)")

slide("Что говорят исследования", "Ошибки других продуктов стали правилами нашего урока",
 '<table style="font-size:28px"><tr><th style="width:290px"></th><th style="width:690px">Что случилось</th><th>Как делаем мы</th></tr>' + "".join(f'<tr><td style="padding-block:25px"><span class="n {c}" style="font-size:62px">{n}</span></td><td>{a}<div class="s" style="font-size:22px;margin-top:5px">{s}</div></td><td style="font-weight:680;font-size:30px">{d}</td></tr>' for n, a, s, d, c in [
  ("−17 %", "Оценки школьников, у которых забрали обычный ChatGPT, оказались ниже, чем у тех, кто им не пользовался", "Почти 1 000 школьников, математика", "В задаче ведущие подсказывают, а готовое решение не выдают", "o"),
  ("3 из 3", "ИИ-подкасты по научным статьям содержали ошибки, чаще в конце", "NotebookLM, три статьи о Марсе", "Пункт документа виден на экране рядом с ответом", "o"),
  ("17–33 %", "Ответы юридических ИИ-сервисов с поиском по документам бывают выдуманы", "Доля запросов с ошибкой у разных сервисов", "Развилки до публикации проверяет автор. Нет ответа — так и говорим", "o"),
  ("«Не всегда хочется»", "Студенты курса с ИИ-ведущими чаще выбирали режим без остановок", "MAIC, университет Цинхуа", "Вопрос урока можно пропустить. Он вернётся один раз, в конце", "g")]).replace('class="n g" style="font-size:62px"', 'class="g" style="font-size:33px;font-weight:720;line-height:1.15;display:block"') + '</table>',
 "Bastani и др., PNAS, 2025. Flynn, Peters, AGU, 2025. Magesh и др., J. of Empirical Legal Studies, 2025. Yu и др., MAIC, 2024 (препринт)")

yes = [("Урок сам спрашивает", "Вопросы по ходу лекции дали прирост у 703 студентов"), ("Ответ только по документу", "Ошибку ИИ на слух не заметить, нужен пункт на экране"), ("Знания эксперта остаются в курсе", "67 % компаний зависят от отдельных сотрудников")]
no = [("Курс после внедрения 1С", "У самой 1С уже есть помощник «Кот учёный»"), ("Оживить архив вебинаров", "Запись встречи пересматривают 5–10 %"), ("Урок перед тренажёром продаж", "Место занято: голосовой тренажёр Robocoach"), ("Спор двух ведущих", "В регламентах нет дилемм, их пришлось бы собирать отдельно"), ("Обучение в дороге", "Учёбу в пути выбирают 10 %, диалог отвлекает водителя")]
lst = lambda a, c, p: "".join(f'<div class="hr" style="padding:{p}px 0"><h3 style="color:{c}">{t}</h3><p class="s" style="margin-top:5px">{d}</p></div>' for t, d in a)
slide("Как пришли к идее", "Проверили восемь идей: три соединили, от пяти отказались",
 f'<div class="cols" style="grid-template-columns:1fr 1fr"><div><p class="b" style="font-weight:700;margin-bottom:18px">Вошли в «Живой разбор»</p>{lst(yes,"#161c2d",34)}<p class="hr" style="padding-top:34px;font-size:31px;font-weight:680;line-height:1.35">Вместе получается круг: вопрос меняет урок, а пробел в документе закрывает автор</p></div><div><p class="g" style="font-weight:700;margin-bottom:18px">Отказались</p>{lst(no,"#5d6780",20)}</div></div>',
 "Наши исследования от 11–12.12.2026, 18 отчётов. РШУ, 726 человек, 2026. МТС Линк о пересмотре записей. TalentCards, 600 линейных сотрудников, не Россия")

slide("Идея", "Один вопрос меняет условие, маршрут и основание",
 '''<div style="display:grid;grid-template-columns:1fr 1fr;gap:44px"><div><h3 style="margin-bottom:18px">Ведущие разбирают заявку</h3><img src="img/case-a.jpg"></div><div><h3 class="o" style="margin-bottom:18px">«А если поставщик просит 10 % авансом?»</h3><img src="img/case-b.jpg"></div></div>
 <table style="margin-top:34px;font-size:30px"><tr>''' + "".join(f'<td style="border:0;width:33%;padding:0 20px 0 0"><span class="s">{a}</span><div style="font-weight:720;font-size:32px;margin-top:4px"><span class="g">{b}</span> → <span class="o">{c}</span></div></td>' for a, b, c in [("Предоплата", "нет", "10 %"), ("Куда идёт заявка", "обычный маршрут", "контролёр"), ("Пункт регламента", "§ 1", "§ 2")]) + "</tr></table><div class=\"end\">Сотрудник видит, <b>какое условие поменяло решение</b> и где это написано</div>",
 "Кадры из кликабельного макета. Регламент Р-7 учебный")

seg = lambda items: '<div style="display:flex;gap:8px;margin-top:16px">' + "".join(f'<div style="flex:{w}"><div style="height:30px;border-radius:8px;background:{c}"></div><p style="font-size:23px;line-height:1.2;margin-top:10px;font-weight:650;color:{k}">{t}</p></div>' for t, w, c, k in items) + "</div>"
G = "#cfd6e4"
slide("Идея", "Дальше под вопрос подстраивается урок, а потом и сам курс",
 '<div class="cols" style="grid-template-columns:1fr 1fr"><div><h3>Ответ есть дальше в уроке</h3><p class="s" style="margin-top:10px">Слушатель решает: подождать или разобрать сейчас</p><p style="margin-top:40px;font-weight:650">Было</p>' +
 seg([("Обычный маршрут", 40, "#2457e0", "#161c2d"), ("Когда нужен контролёр", 36, G, "#161c2d"), ("Чего не хватает", 24, G, "#161c2d")]) + '<p style="margin-top:44px;font-weight:650">Стало</p>' +
 seg([("Обычный маршрут", 21, "#2457e0", "#161c2d"), ("Когда нужен контролёр", 34, "#e87f17", "#c25e00"), ("дальше", 15, G, "#5d6780"), ("уже разобрали", 14, f"repeating-linear-gradient(120deg,{G} 0 8px,#fff 8px 15px)", "#5d6780"), ("Чего не хватает", 16, G, "#161c2d")]) +
 '''<p class="s" style="margin-top:44px">Меняется только дорожка этого слушателя. Тема второй раз целиком не идёт</p></div>
 <div><h3>Ответа в документе нет</h3><p class="s" style="margin-top:10px">Ведущие так и говорят, вопрос уходит автору курса</p><img src="img/p-owner.jpg" style="margin-top:30px;height:395px;object-fit:cover;object-position:0 0"><p style="font-size:26px;margin-top:22px;font-weight:620">Автор отвечает своими словами, система оформляет пункт и сцену. Ответ получают все, кто спрашивал</p></div></div>
 <div class="end">Каждый вопрос без ответа <b>делает документ компании полнее</b></div>''',
 "Справа кадр из рабочего прототипа: автор отвечает на вопрос про обмен товара")

Y = '<b class="b" style="font-size:30px">да</b>'; N = '<span style="color:#8a93a6">нет</span>'; Q = '<span style="color:#8a93a6">не увидели</span>'
rows = [("NotebookLM", "Подкаст по вашим файлам", Y, N, Q, "перебить можно только на английском"), ("OpenMAIC", "ИИ-учитель и одноклассники", Y, Q, Q, "интерфейс есть"), ("D-ID Agentic Videos", "Вопрос поверх видео", Y, N, Q, "не указан"), ("Подкасты GigaChat", "Подкаст из документа", N, N, Q, Y), ("Robocoach", "Тренажёр разговора с клиентом", Y, "другая задача", Q, Y), ("Guru", "База знаний", "не урок", "не урок", Y, "не проверяли")]
slide("Аналоги", "Перебить урок уже можно, но дальше он идёт по-старому",
 '<table style="font-size:27px"><tr><th style="width:560px"></th><th>Можно перебить<br>вопросом</th><th>Вопрос меняет<br>остаток урока</th><th>Пробел закрывает<br>автор</th><th style="width:330px">Русский язык</th></tr>' +
 "".join(f'<tr><td><b>{a}</b> <span class="s">&nbsp;{b}</span></td><td>{c}</td><td>{d}</td><td>{e}</td><td>{f}</td></tr>' for a, b, c, d, e, f in rows) +
 f'<tr style="background:#e9effd"><td style="padding:24px 18px;border:0"><b class="b" style="font-size:31px">Живой разбор</b> <span class="s">&nbsp;по итогам MVP</span></td>' + f'<td style="border:0">{Y}</td>' * 4 + '</tr></table><p style="margin-top:28px;font-size:28px">Обычный чат с регламентом удобен для справки. Но он <b>ждёт готового вопроса и не знает, понял ли человек</b>.</p>',
 "Справка, описания и открытый код на 12.12.2026. Сами продукты не запускали, закрытых решений могли не увидеть")

slide("Что уже есть", "Подход уже работает в двух прототипах",
 '<div class="cols" style="grid-template-columns:repeat(3,1fr);gap:40px;height:auto">' + "".join(f'<div><img src="img/{i}.jpg"><h3 style="margin-top:28px">{t}</h3><p class="s" style="margin-top:8px">{d}</p></div>' for i, t, d in [
  ("p-studio", "Создание курса", "Автор загружает документ, настраивает ведущих, правит программу и публикует версию"), ("p-later", "Урок с вопросами", "Двое ведущих, ответ с пунктом документа, выбор «сейчас или позже», новая сцена в уроке"), ("p-gap", "Честное «ответа нет»", "Вопрос уходит автору, его ответ дополняет документ и появляется в уроке")]) +
 '</div><div class="ab" style="left:0;right:0;bottom:0;display:grid;grid-template-columns:1fr 1fr;gap:80px"><div class="hr" style="padding-top:20px"><b class="b">Показали в макете</b><p style="margin-top:6px">Вопрос меняет заявку прямо на экране</p></div><div class="hr" style="padding-top:20px"><b class="o">Ещё предстоит</b><p style="margin-top:6px">Соединить прототипы и перебивать без кнопки</p></div></div>',
 "Слева прототип «Перекличка», в центре и справа прототип видеоурока. Кадры настоящие")

ar = '<defs><marker id="MM" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="5" markerHeight="5" orient="auto"><path d="M2 1l8 5-8 5" fill="none" stroke="#7b879f" stroke-width="2"/></marker></defs>'
ln = lambda d: f'<path d="{d}" fill="none" stroke="#7b879f" stroke-width="3.5" marker-end="url(#MM)"/>'
bx = lambda x, y, w, h, t, s="", c="": f'<div class="bx" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{c}"><b>{t}</b><span>{s}</span></div>'
slide("Как реализуем", "Урок собран из сцен, поэтому его можно менять на ходу",
 '<h3>До урока: готовим один раз для всех</h3><svg width="1700" height="758">' + ar + ln("M372 130H436") + ln("M812 130H876") + ln("M1252 130H1316") + ln("M332 500H396") + ln("M732 500H796") + "".join(ln(f"M1132 500H1170V{y}H1204") for y in (382, 500, 618)) + "</svg>" +
 bx(0, 62, 365, 136, "Документ компании", "Регламент, памятка, презентация") + bx(445, 62, 360, 136, "Сцены", "Случай, шаги, сравнение, цитата") + bx(885, 62, 360, 136, "Проверка автором", "Условия и развилки") + bx(1325, 62, 375, 136, "Готовый урок", "Голоса ведущих уже записаны", "background:#dfe8fd") +
 '<h3 class="ab" style="top:262px">Во время урока: вживую собираем только ответ</h3>' +
 bx(0, 420, 325, 160, "Вопрос", "Голосом или текстом. Старая речь останавливается", "background:#fdeedd") + bx(405, 420, 320, 160, "Поиск в документе", "Сервер на Python находит пункт") + bx(805, 420, 320, 160, "Выбор продолжения", "Код решает, куда пойдёт урок") +
 bx(1215, 330, 485, 104, "Ответ найден", "Меняем сцену на экране", "padding:16px 24px;background:#dfe8fd") + bx(1215, 448, 485, 104, "Тема будет дальше", "Предлагаем перенести её сюда", "padding:16px 24px;background:#dfe8fd") + bx(1215, 566, 485, 104, "Ответа нет", "Передаём вопрос автору", "padding:16px 24px;background:#dfe8fd") +
 '<div class="ab" style="left:0;top:690px;font-size:28px;font-weight:640">Браузер рисует сцену по описанию. Видеофайл заново не создаём, поэтому ответ не ждёт монтажа.</div>')

st = [("Недели 1–4", "Перебить и перестроить", ["Соединяем два прототипа", "Вопрос меняет сцену", "Остановка речи и возврат"], "Вопрос про аванс меняет заявку, старая речь не возвращается", "#e87f17"), ("Недели 5–9", "Полный путь курса", ["Вход, роли, прогресс", "Перебивание без кнопки", "Ответ автора в курсе"], "Одна компания проходит путь от документа до дополненного курса", "#2457e0"), ("Недели 10–14", "Пилот", ["Три группы слушателей", "Лимит расходов, замер задержек", "Исправления и отчёт"], "Есть ответ, учит ли урок лучше записи и чата", "#141c33")]
slide("Как реализуем", "За семестр: сначала самое рискованное, в конце пилот",
 '<div class="cols" style="grid-template-columns:repeat(3,1fr);gap:26px;height:auto">' + "".join(f'<div><div style="background:{c};color:#fff;border-radius:12px;padding:15px 22px;font-size:25px;font-weight:700">{w}</div><h3 style="margin-top:30px;font-size:38px">{t}</h3><div style="margin-top:20px;display:grid;gap:14px;font-size:30px">' + "".join(f"<p>{x}</p>" for x in l) + f'</div><div class="hr" style="margin-top:32px;padding-top:26px"><span class="s">Готово, когда</span><p style="font-weight:680;font-size:30px;margin-top:5px">{g}</p></div></div>' for w, t, l, g, c in st) +
 '</div><div class="ab" style="left:0;right:0;bottom:0;display:grid;grid-template-columns:1fr 1fr 1fr;gap:26px;border-top:2px solid #dfe3ec;padding-top:22px">' + "".join(f'<div><b style="font-size:27px">{a}</b><p class="s" style="margin-top:6px">{b}</p></div>' for a, b in [("Пять направлений", "Сервер, ИИ и поиск, интерфейс, речь и качество, методика"), ("Главный риск", "Микрофон слышит самих ведущих. Кнопка и текст остаются запасным путём"), ("После MVP", "Много компаний, установка у заказчика, связь с системой обучения")]) + "</div>")

lane = lambda y, t, s, c: f'<div class="bx" style="left:0;top:{y}px;width:470px;height:112px;background:{c}"><b>{t}</b><span>{s}</span></div>'
slide("Как докажем пользу", "Пилот ответит, нужен ли голос или хватит чата",
 '<svg width="1120" height="520">' + ar + "".join(ln(f"M478 {y}H556") for y in (106, 238, 370)) + ln("M806 238H856") + "</svg>" +
 '<h3>Три группы по 15–20 человек, один документ</h3>' + lane(50, "Запись", "Обычный видеокурс", "#eef1f6") + lane(182, "Текст и чат", "Регламент и вопросы к ИИ", "#eef1f6") + lane(314, "Живой разбор", "Вопросы, случай, перестройка", "#dfe8fd") +
 bx(566, 50, 236, 376, "Сразу", "Тест и новая заявка, которой не было в уроке. Без подсказок") + bx(866, 50, 236, 376, "Через неделю", "Ещё одна новая заявка. Ответы проверяют, не зная группу") +
 '<div class="ab" style="left:1180px;top:0;width:520px"><h3>Что решим по итогам</h3>' + "".join(f'<div class="hr" style="margin-top:22px;padding-top:20px"><b class="{c}" style="font-size:28px">{a}</b><p style="font-size:27px;margin-top:5px">{b}</p></div>' for a, b, c in [("Разбор учит лучше чата", "Развиваем голос и сцены", "b"), ("Разницы нет", "Убираем голос, оставляем вопросы автору", "o"), ("Авторы не отвечают", "Меняем способ сбора ответов", "g")]) +
 '</div><div class="end">Отдельно считаем, сколько людей перебили урок и <b>сколько пробелов закрыли авторы</b></div>',
 "Группы такого размера дадут первый сигнал, а не окончательное доказательство")

S = [x.replace('"MM"', f'"m{i}"').replace("#MM)", f"#m{i})") for i, x in enumerate(S)]
body = "".join(f'<section>{s}{f"""<span class="pg">{i+1}</span>""" if i else ""}</section>' for i, s in enumerate(S))
JS = "const s=[...document.querySelectorAll('section')];let i=Math.max(0,(+location.hash.slice(1)||1)-1);function f(){const k=Math.min(innerWidth/1920,innerHeight/1080);s.forEach((e,j)=>{e.classList.toggle('on',j===i);e.style.transform=`translate(${(innerWidth-1920*k)/2}px,${(innerHeight-1080*k)/2}px) scale(${k})`});history.replaceState(0,'','#'+(i+1))}function g(d){i=Math.min(s.length-1,Math.max(0,i+d));f()}addEventListener('resize',f);addEventListener('keydown',e=>{const d={ArrowRight:1,PageDown:1,' ':1,ArrowLeft:-1,PageUp:-1}[e.key];if(d){e.preventDefault();g(d)}});addEventListener('click',()=>g(1));f()"
(D / "index.html").write_text(f'<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Живой разбор</title><style>{font}{CSS}</style></head><body>{body}<script>{JS}</script></body></html>')

CHECK = """()=>{const q=document.querySelector('section.on'),out=[],end=q.querySelector('.end'),b=q.querySelector('.body');
if(b)for(const e of b.querySelectorAll('p,h3,table,img,.bx,.bar')){const r=e.getBoundingClientRect();if(r.bottom>b.getBoundingClientRect().bottom+3||r.right>1812||(e.classList.contains('bx')&&e.scrollHeight>e.clientHeight+2)||(end&&!end.contains(e)&&r.bottom>end.getBoundingClientRect().top-6))out.push(e.textContent.slice(0,45)||e.src)}
const h=q.querySelector('h2');if(h.getBoundingClientRect().left+h.scrollWidth>1815||h.scrollWidth>h.clientWidth+2)out.push('ЗАГОЛОВОК');return out}"""
with sync_playwright() as p:
    ex = [e for e in sorted(glob.glob(str(pathlib.Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell*"))) if not e.endswith((".txt", ".pak"))]
    g = p.chromium.launch(executable_path=ex[-1]).new_page(viewport={"width": 1920, "height": 1080})
    ims = []
    for i in range(len(S)):
        g.goto("about:blank"); g.goto(f"file://{D}/index.html#{i+1}"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(250)
        if bad := g.evaluate(CHECK): print("не помещается", i + 1, bad)
        f = (OUT or D) / f"n{i+1}.png"; g.screenshot(path=f); ims.append(Image.open(f).convert("RGB"))
        if not OUT: f.unlink()
ims[0].save(D / "Патрик Капусточка.pdf", save_all=True, append_images=ims[1:], resolution=144, quality=92)
