# Прототип к созвону 12.12 — что собираем

Основание: Иван 12.12 «подсоберём рабочий прототип на сегодняшний созвон». Это прототип для показа команде, а не этап /build: полная спека будет после созвона. Репозиторий `repos/patrick-kapustochka`, порт 8017.

## Показываем один круг
Загрузил документ → система разобрала, показала подозрения и план → выбрал ведущих → опубликовал → ученик смотрит, перебивает, дорожка меняется → вопрос без ответа у владельца → владелец утвердил ответ → он появился в уроке и в скачанном документе.

## Стек
- Python 3.12, uv, FastAPI, SQLite.
- Языковая модель — по API (решение Ивана 12.12). Адрес, имя модели и ключ берутся из переменных окружения `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, протокол OpenAI-совместимый. Сервис — OpenRouter (Иван 12.12). Пока ключа нет, по умолчанию локальная Ollama `qwen3.5-agent:latest` на 127.0.0.1:11434 без режима размышлений. Ключ вписывает сам Иван, в код, журнал и вывод он не попадает.
- Синтез — Piper, голоса из `voices/`. Лицензия некоммерческая, только для демо.
- Распознавание — GigaAM v3 через onnx-asr, уже скачана в кеш Hugging Face.
- Экраны — по макету `design/mockup.html`: Иван 12.12 «пока норм, это всё равно демо», функции ещё обсудим. Чего сервер не умеет, в интерфейсе не показываем.
- Интерфейс — HTML, CSS и JS без сборки, отдаёт FastAPI из `web/`.
- Сцены играют прямо в браузере (решение Ивана 12.12), MP4 не рендерим.

## Данные
- `Line {speaker: "expert"|"host", text, audio_url, duration}` — duration в секундах.
- `Source {section_id, title, quote}` — quote дословно есть в разделе, иначе ответ не считается найденным.
- `Scene {id, type: "scene", kind: "lesson"|"recap"|"insert"|"answer", topic_id, title, bullets: [str], source: Source|null, lines: [Line], duration, status: "todo"|"covered"}`
- `Quiz {id, type: "quiz", topic_id, mode: "choice"|"situation", intro: [Line], question, options: [str], status: "todo"|"done"|"skipped"}`. У situation options пуст, ответ свободный. Правильный ответ клиенту заранее не отдаём.
- `Plan {version, topics: [{id, title}], items: [Scene|Quiz]}` — порядок items и есть порядок показа. План у каждой сессии свой, исходный урок общий.
- `Host {id: "expert"|"host", name, role, voice, look}`; voice — ключ из списка голосов, look — ключ образа.

## API
| Метод | Что делает |
|---|---|
| GET /api/presets | `{voices: [{id, title, gender}], looks: [{id, title}], pairs: [{id, title, hosts: [Host]}]}` |
| GET /api/courses | `[{id, title, status}]` |
| POST /api/courses | multipart `file` (pdf, docx, pptx, md, txt, zip с ними) → `{id}` |
| GET /api/courses/{id} | `{id, title, status: "processing"/"draft"/"voicing"/"published"/"failed", stage, error, sections: [{id, title, text}], issues: [{section_id, title, text}], hosts: [Host], plan: Plan или null}` |
| PUT /api/courses/{id}/hosts | `{hosts: [Host]}` |
| POST /api/courses/{id}/publish | озвучивает и публикует |
| POST /api/courses/{id}/sessions | `Session` |
| GET /api/sessions/{id} | `Session {id, course_id, title, hosts, plan, cursor, notices: [{id, question, item_id}], questions: [{id, text, status}]}` |
| PUT /api/sessions/{id}/cursor | `{item_id, offset}` |
| POST /api/stt | тело — WAV 16 кГц моно → `{text}` |
| POST /api/sessions/{id}/ask | `{text, item_id}` → `{route: "now"/"later"/"insert"/"missing"/"off", lines, source, later: {topic_id, title, item_id} или null, plan}` |
| POST /api/sessions/{id}/tell-now | `{topic_id, item_id}` → `{plan, next_item_id}` |
| POST /api/sessions/{id}/quiz/{quiz_id} | `{choice: int}`, `{text}` или `{skip: true}` → `{correct: bool или null, lines, source, plan, done: bool}` |
| GET /api/courses/{id}/questions | `[{id, text, variants: [str], count, topic_id, topic_title, status: "open"/"answered"}]`, частые выше |
| POST /api/questions/{id}/draft | `{notes}` → `{text, follow_up}`: агент оформляет слова владельца и задаёт не больше одного уточнения |
| POST /api/questions/{id}/approve | `{title, text}` → дополняет документ и урок |
| GET /api/courses/{id}/document.md | текущий документ и история изменений |
| GET /audio/{hash}.wav | озвучка |

### Добавлено после макета
- POST /api/courses принимает и несколько файлов: поле `files`, `file` остаётся.
- `Scene.visual {kind: "facts"|"flow"|"line"|"vs", items}`. Для facts, flow, line items — `[{title, text}]`, 2–4 штуки: факты, шаги по порядку, шкала сроков. Для vs items — ровно два `{title, lines: [str]}`: сначала «нельзя», потом «можно». Вид выбирает модель по смыслу. `bullets` остаётся запасным.
- `issues: [{id, kind: "conflict"|"gap", section_id, topic_id, title, text, options: [{text, section_title}], answer: str или null}]`. У gap options пуст.
- PUT /api/courses/{id}/issues/{issue_id} `{answer}` → курс. Ответ попадает в документ и в историю изменений, затронутая тема пересобирается. Публиковать можно, когда закрыты все conflict.
- PUT /api/courses/{id}/topics/{topic_id} `{enabled: bool}` → курс. В `Plan.topics` появляются `enabled` и `files: [str]`.
- Пары в presets — по аудитории: «Опытные» (Борис Андреевич, look boris, и Елена, elena), «После вуза» (Даша, dasha, и Артём, artem), «Руководители» (Виктор Сергеевич, viktor, и Ирина Павловна, irina). Первым идёт expert.
- Во время озвучки у курса есть `ready_topics: [topic_id]`: готовые темы можно смотреть, пока остальные в очереди.

- POST /api/questions/{id}/draft не помнит прежних слов: `notes` — весь текст владельца. После уточнения экран присылает `<заметки>\nУточнение: <вопрос>\nОтвет: <ответ>`.

Ошибки: код 4xx/5xx и `{detail}` по-русски.

## Правила перестройки
1. Модель находит раздел и цитату, а путь выбирает код: раздел текущей или пройденной темы → `now`; темы впереди → `later`, ответ одной фразой; раздел есть, но в уроке его нет → `insert`, новая сцена сразу после текущей; раздела или дословной цитаты нет → `missing`, вопрос уходит владельцу. Вопрос вообще не о работе → `off`, владельцу не уходит.
2. `tell-now`: сцены темы переносятся сразу после текущей, на старом месте остаётся одна короткая сцена `recap` со `status: "covered"` и вопрос темы.
3. Ошибка в вопросе: ведущий объясняет, после вопроса вставляется короткая сцена с другим объяснением и повторный вопрос, один раз.
4. Пропущенный вопрос один раз возвращается в конце.
5. Situation: ученик решает → двое ведущих разбирают с двух сторон в рамках правил → вводная меняется, он решает ещё раз → показан пункт документа.
6. Утверждённый ответ: новый раздел документа, сцена `answer` в теме базового урока; тем, кто спрашивал, — `notices` и та же сцена в их плане впереди курсора.
7. Одинаковые по смыслу вопросы без ответа склеиваются.

## Не входит
Вход и права, HyperFrames и выгрузка MP4, генерация картинок и музыки, мобильная версия.
