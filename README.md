# Патрик Капусточка

Хакатон «Ледокол идей», кейс 1 — интерактивный учебный видеоурок с двумя ИИ-ведущими.

## Материалы финала: «Живой разбор»

[Презентация (PDF)](docs/defense/Патрик%20Капусточка.pdf) · [Интерактивный показ](docs/defense/README.md) · [Текст защиты](docs/defense/speech.md) · [Источники и смета](docs/defense/evidence.md)

«Живой разбор» объединяет идеи двух прототипов. На третьем слайде — сценарный макет. Инструкции ниже относятся к видеоуроку, а [«Перекличка»](studio/README.md) запускается отдельно.

## Прототип видеоурока

Загружаете документ, система находит в нём противоречия и собирает урок из коротких сцен с
вопросами. Ученик перебивает вопросом, и план урока перестраивается под него. Ответ всегда
подкреплён дословной цитатой. Если ответа в документе нет, вопрос уходит владельцу, а его
утверждённый ответ появляется в уроке и в самом документе.

Это прототип для показа: входа и прав нет, сервер слушает только этот компьютер.

## Запуск

```sh
uv run python -m app
```

Сервер откроется на http://127.0.0.1:8017, описание API — на `/docs`. Нужны:

- [uv](https://docs.astral.sh/uv/), Python 3.12 он поставит сам;
- голоса: ключ OpenRouter (ниже) или Piper в `voices/`,
  `ru_RU-{irina,ruslan,dmitri,denis}-medium.onnx` и `.onnx.json`;
- GigaAM v3 (`v3_e2e_ctc`) в кеше Hugging Face, если нужен голосовой ввод;
- языковая модель: по умолчанию локальная Ollama с `qwen3.5-agent:latest`.

Программа сама ничего не скачивает. Если есть папка `web/`, сервер отдаёт её с корня. База и
озвучка лежат в `data/`: чтобы начать заново, остановите сервер и удалите эту папку.

## Внешняя модель

Подойдёт любой OpenAI-совместимый API, например OpenRouter. Создайте файл `.env` (в git он не
попадает):

```sh
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=имя/модели
LLM_API_KEY=ключ
```

Проверено на `deepseek/deepseek-v4-flash` через OpenRouter. Берите модель с поддержкой
structured outputs. Размышления клиент отключает сам, а если сервер не
принимает часть полей, переходит на более простой запрос. Текст документа, вопросы учеников и
ответы владельца при этом уходят внешнему сервису.

## Голоса

Если в `.env` есть ключ, реплики озвучивает `TTS_MODEL` (по умолчанию
`elevenlabs/eleven-v4-turbo`) по тому же адресу и с тем же ключом. Текст реплик уходит внешнему
сервису. Когда он не отвечает, говорит локальный Piper. `TTS_MODEL=` оставляет только Piper.

Голоса ведущих заданы в `VOICES` (`app/speech.py`), там же синтез: любая функция
`(текст, голос) -> WAV`. Голоса Piper только для демо: их лицензия некоммерческая.

## Как устроено

| Файл | Что делает |
|---|---|
| `app/plan.py` | правила перестройки урока, путь ответа выбирает код |
| `app/quotes.py`, `app/conflicts.py` | дословная проверка цитат, сравнение сроков и чисел |
| `app/teacher.py`, `app/llm.py` | запросы к модели и клиент |
| `app/documents.py` | разбор pdf, docx, pptx, md, txt и zip |
| `app/service.py`, `app/store.py` | ход урока, фоновые задачи, SQLite |
| `app/speech.py` | синтез с кешем и распознавание |

## Проверка

```sh
uv run pytest
uv run ruff check app tests && uv run black --check app tests
```

## «Перекличка» · отдельный прототип в `studio/`

[Код и запуск](studio/README.md) · [Отчёт «Живой разбор» с эскизами](studio/docs/vision/README.md) · [Испытания](studio/docs/TEST-RESULTS.md)

У студии собственный запуск и база. В ней уже можно собрать курс по документу и перебить ведущих. Изменяемые схемы в отчёте пока на обсуждении.

## Концепция и материалы прототипа

- **[Концепция продукта](docs/research/CONCEPT.md)** · [Гипотезы и что отбросили](docs/research/HYPOTHESES.md) · [Независимое ревью идеи](docs/research/r11-independent-review.md)
- [Карточка проекта и сроки](docs/project.md) · [Журнал решений](docs/decisions.md) · [Кейсы организаторов](docs/inbox/)
- [Контракт прототипа: данные, API, правила](docs/prototype-spec.md) · [Макет](docs/design/mockup.html) · [Скриншоты](docs/design/prototype/) · [Пробы голосов](docs/design/voices/)
- [Опрос студентов](docs/research/survey/README.md) · [План ресёрча и выводы](docs/research/PLAN.md)

Отчёты: [мировые продукты](docs/research/r1-global-products.md) · [спрос и цифры](docs/research/r2-demand-numbers.md) · [технологии](docs/research/r3-tech-stack.md) · [Россия и пользователи](docs/research/r4-russia-and-users.md) · [интегратор 1С](docs/research/r5-1c-integrator.md) · [педагогика двух ведущих](docs/research/r6-pedagogy-two-hosts.md) · [экономика](docs/research/r7-economics-archive.md) · [разбор ситуаций](docs/research/r8-debate-cases.md) · [знания экспертов](docs/research/r9-expert-knowledge.md) · [обучение без рук](docs/research/r10-frontline-handsfree.md)

## Исследование: «Поправка в эфире»

**[Бриф для команды (PDF)](research-round-2/product-brief-v2-humanized.pdf)** · [Читать в браузере](research-round-2/product-brief-v2-humanized.md) · [Что изменилось после первого раунда](research-round-2/changes-from-v1.md)

Слушатель перебивает ведущих, когда узнаёт в разговоре свой случай. Ведущие уточняют, что изменилось, сверяются с инструкцией и предлагают похожую задачу. Сможет ли сотрудник объяснить, когда ответ клиенту должен измениться, а когда остаться прежним?

- [Сценарий первой пробы без прототипа](research-round-2/first-test.md)
- [Исходный бриф второго раунда](research-round-2/product-brief-v2.md) · [PDF](research-round-2/product-brief-v2.pdf)
- [Задание](research-round-2/work/TZ.txt) · [Реестр источников](research-round-2/sources.md) · [Проверка расчётов и файлов](research-round-2/work/QA.md)

### Семь направлений

1. [Продуктовые идеи](research-round-2/01-product-discovery/report.md)
2. [Конкуренты и готовые решения](research-round-2/02-market-intelligence/report.md)
3. [Наука об обучении](research-round-2/03-learning-science/report.md)
4. [Архитектура и работа с голосом](research-round-2/04-ai-architecture/report.md)
5. [Интерфейс слушателя и редактор уроков](research-round-2/05-ux-authoring/report.md)
6. [Экономика](research-round-2/06-economics/report.md) · [Расчёт на Python](research-round-2/06-economics/economics.py)
7. [Независимая рецензия](research-round-2/07-independent-review/report.md)

### Первый раунд

[Бриф](final/ledokol-case-brief.md) · [PDF](final/ledokol-case-brief.pdf) · [Обзор](ledokol-podcast-research/report.md) · [Альтернативы](report.md) · [Рецензия](jury-review.md) · [Материалы](research/)
