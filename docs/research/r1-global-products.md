# R1. Мировые продукты и практики: интерактивный учебный подкаст с ИИ-ведущими

Дата: 11.12.2026. Статус: готово (волна 1).
Метод: веб-поиск, проверка на официальных страницах, в анонсах и обзорах. Если чего-то не нашёл, так и пишу: «не нашёл» или «не проверял». Подробные карточки по каждому продукту с источниками лежат в приложении в конце файла.

## 1. Короткий итог

1. Формат «два ИИ-ведущих обсуждают твои материалы» стал массовым: NotebookLM (более 30 млн человек и 600 тыс. организаций), Microsoft 365 Copilot (Word, OneDrive, SharePoint), ElevenLabs GenFM, Jellypod (до 4 ведущих), Wondercraft, Speechify. Сам по себе подкаст по документам уже не отличие.
2. Перебить ведущих голосом сейчас можно в трёх продуктах: NotebookLM Interactive mode (бета с декабря 2024), Microsoft 365 Copilot (голосовые вопросы в подкасте Word, GA с апреля 2026) и Speechify Join Podcasts (март 2026). **Все три работают только на английском.** Русского интерактива нет ни у кого из найденных.
3. После вопроса NotebookLM прямо по справке «возвращается к исходному выпуску». Hellia (французский B2B-продукт) тоже: «аватар отвечает, затем эпизод продолжается». **Никто публично не описывает, что отменяет заготовленное продолжение и перестраивает план занятия** под вопрос слушателя. Speechify обещает «направлять обсуждение», но механики не раскрывает.
4. Интерактивные подкасты не знают, что такое курс. Их делали как инструменты «послушать документ», а не как обучение. В них нет автора, который утверждает материал, нет ролей, траектории, прогресса, проверки понимания и выгрузки в LMS. Интерактив NotebookLM даже нельзя раздать по ссылке: другие пользователи не смогут вмешаться.
5. Корпоративное обучение (Synthesia, Docebo, 360Learning, Workday/Sana, Degreed, LinkedIn Learning, Yoodli, Second Nature, Exec) движется от «видео в одну сторону» к живому разговору с ИИ. Но формат там почти всегда **один ИИ-персонаж один на один**: ролевая игра, коуч, опрос, эксперт. Формата «ток-шоу с несколькими ведущими, куда вмешивается слушатель» в LMS и у видеоаватаров я не нашёл.
6. Деньги и тренд подтверждены: Synthesia стоит $4 млрд, агенты объявлены её «core strategic focus». Workday купила Sana за ~$1,1 млрд. ElevenLabs оценена в $11 млрд. Тренажёры ролевых разговоров привлекли десятки миллионов (Yoodli оценили в $300 млн+).
7. Тревожные сигналы. Потребительский интерактивный аудиостартап Huxe от авторов NotebookLM закрылся в мае 2026. Khanmigo, у которого есть доступ к ИИ-тьютору, регулярно открывают только ~15% учеников. Выходит, что одного интерактива мало: нужен заказчик-работодатель и формат, который тянет сам.
8. Ближайшие аналоги кейса: Hellia AI Podcast (B2B, подкаст из документов с вопросами в любой момент и отдельным модулем квизов), NotebookLM Interactive и Microsoft 365 Copilot (перебивание двух ведущих), Google Learn Your Way (учебный диалог «учитель и ученик»: +11 п.п. на отложенном тесте). Целиком кейс (несколько ведущих с образом, перебивание, перестройка плана, ссылки на проверенные материалы, авторство, роли, прогресс, русский) **не закрывает никто из найденных**.

## 2. Сравнительная таблица

Обозначения: «да», «нет», «н/н» (не нашёл), «н/п» (не проверял). «Перебивание» значит, что **слушатель** вмешивается в речь ведущих в реальном времени.

| Продукт | Что делает | Перебивание слушателем | Ведущих / образ | Свои материалы, ссылки на источник | Русский | Корп. режим (SSO, роли, аналитика) | Цена | Запуск | Цифры |
|---|---|---|---|---|---|---|---|---|---|
| Google NotebookLM / Gemini Notebook | Аудио- и видеообзоры по загруженным источникам, квизы, карточки | Да, голосом, бета; только EN; после ответа возврат к исходному выпуску; не передаётся по ссылке | 2 (Brief: 1); без аватара, в видео слайды | Да; цитаты и ссылки в интерфейсе | Аудио и видео да (80+ языков); интерактив нет | Workspace, админ вкл/выкл; ролей курса и аналитики обучения нет | Бесплатно; Pro/Ultra/Workspace | 2023; аудио 09.2024; интерактив 12.2024 | 30 млн+ людей, 600 тыс.+ организаций (07.2026) |
| Microsoft 365 Copilot (аудиообзор и подкаст в Word, OneDrive, SharePoint, Notebooks) | Подкаст или пересказ документа | Да, голосом в подкасте Word; GA 04.2026; en-US | 2 в стиле podcast; без образа | Да (документ); ссылки в ответах н/н | Нет (аудио в OneDrive только для EN-файлов) | Да, M365 (SSO, DLP); курса, ролей и прогресса нет | Входит в лицензию Copilot (н/п) | 2025; интерактив 2026 | н/н |
| Speechify AI Podcasts + Join Podcasts | Подкаст по документу | Да (web, 03.2026), «направлять обсуждение» | Несколько; без образа | Да; н/н | Нет (подкасты только EN) | Личное использование; коммерческое через Studio | н/п | 2025; Join 03.2026 | н/н |
| ElevenLabs GenFM (Reader, Studio) | Подкаст двух соведущих по документам | Нет | 2; без образа | Да; н/н | 32 языка; русский отдельно н/п | Studio для команд (н/п) | н/п | 11.2024 | ElevenLabs: оценка $11 млрд, ARR >$330 млн (2025) |
| Jellypod | Студия ИИ-подкастов с правкой реплик | Нет | До 4 | Да | Мультиязычно; русский н/п | RBAC и MFA везде, SSO в Enterprise | Каталоги: от ~$25/мес (расходятся) | 01.2025 | н/н |
| Wondercraft | Подкасты и аватары для HR и внутренних коммуникаций | Нет (н/н) | Голоса и аватары-презентеры | Да | Много языков; русский н/п | SSO (SAML), MFA, SOC 2 | ~$19–29/мес по каталогам; Enterprise по демо | н/п | «250 000 creatives and teams» (заявление вендора) |
| Hellia AI Podcast (Франция) | Учебный интерактивный аудиоэпизод из документов компании | Да, вопрос в любой момент, отвечает аватар, затем эпизод продолжается | Н/н; есть аватар | Да, контент валидируется; ссылки н/н | Н/н (сайт FR/EN) | GDPR, хостинг в ЕС; SSO и LMS н/н; отдельный AI Quiz | По демо | н/п | н/н |
| Interlude | Аудиокурсы для руководителей из своего каталога | Да, Raise Hand, голосом | 1 ИИ-ментор | Нет (свой каталог) | Н/н | Нет | Н/н | 2026 | н/н |
| Huxe (закрыт) | Персональные аудиобрифы | Да | н/н | Почта, календарь, новости | н/н | Нет | — | 2025, закрыт 22.05.2026 | $4,6 млн инвестиций |
| Synthesia (видео, Video Agents, Sessions) | Учебные видео с аватарами; разговоры с аватаром (ролевая игра, опрос, Expert скоро) | Разговор в реальном времени; про перебивание н/н | 1 аватар на разговор; фотореализм | Video Agents с данными компании; ссылки н/н | Видео в 140+ языках; Sessions «на любом языке» | Enterprise; аналитика навыков в Roleplay | По запросу | 2017; агенты 2025; Sessions 07–10.2026 | Оценка $4 млрд; 90%+ Fortune 100; ARR >$100 млн (04.2025) |
| HeyGen LiveAvatar | Инфраструктура аватара в реальном времени | Не описано в FAQ | 1; фотореализм | Через свой LLM (Lite) | Для неподдерживаемых языков свой ASR/TTS | Enterprise от $40 тыс./год | Кредиты: 30 с (Full) или 1 мин (Lite) | 2025 | н/н |
| D-ID Agents | Аватар-агент по документам | Да, переключатель Enable Interrupt | 1 | Да, в демо подпись источника | 120+ языков | Enterprise через продажи | Free, далее н/н | 2024–2025 | 280 тыс.+ разработчиков с API-ключом |
| Tavus CVI | Видеособеседник, тьютор по RAG | Да, модель очередности реплик | 1; фотореализм, клоны | Да (RAG) | н/п | API | н/п | н/п | н/н |
| Colossyan | Учебные видео с аватарами, SCORM | Нет (Conversation Mode заранее отрендерен); ИИ-ролевые в Enterprise | 2+ в сцене (не вживую) | Да | 120+ языков (Enterprise) | SCORM 1.2/2004 | н/п | н/п | н/н |
| Duolingo Max Video Call | Видеозвонок с персонажем Lily | Разговор в реальном времени | 1, стилизованный (не фотореализм) | Темы уроков | Нет | Нет | В подписке Max | 2024 | н/н |
| Google Learn Your Way | Учебник в форматах, включая аудиоурок «учитель + ученик» | Нет | 2 (учитель и ученик) | Да (учебник) | н/п | Нет (исследование) | — | 09.2025 | +9% сразу, +11 п.п. через 3–5 дней (n=60) |
| Khanmigo / Coursera Coach / ChatGPT Study / Gemini Guided Learning / Claude Learning | ИИ-тьюторы в чате (Coursera: ролевые персонажи и голос) | Нет (чат) | 1 | Coursera: материалы курса | н/п | Khan/Coursera для учреждений | Разное | 2023–2025 | Khanmigo 2,0 млн пользователей; Coach 1 млн+ |
| Docebo, 360Learning, Workday/Sana, Degreed, LinkedIn Learning, Cornerstone | LMS/LXP: генерация курсов и квизов; ИИ-ролевые и коуч голосом | Голосовой диалог 1:1; про перебивание н/н | 1 персонаж | Sana: тьютор по знаниям компании | н/п | Полный корпоративный стек | Лицензии LMS | 2025–2026 | Sana куплена за ~$1,1 млрд |
| Second Nature, Yoodli, Hyperbound, Exec | Голосовые ИИ-тренажёры продаж и soft skills | ИИ сам перебивает пользователя (Exec) | 1 | Сценарии и рубрики | н/п | Да | B2B | 2020–2025 | Yoodli $300 млн+; Second Nature $22 млн; Hyperbound $15 млн |
| Articulate 360, iSpring Suite AI | Авторские инструменты: ИИ-озвучка, генерация квизов и курсов | Нет | Нет ведущих | Квизы с привязкой к исходнику (Articulate) | iSpring: да (н/п для ИИ) | SCORM | Лицензии | 2024–2026 | н/н |
| Podcast+ (Rogers, самосбор) | Учебные подкасты с паузами-вопросами и трекингом в LMS | Нет (выпуск сам задаёт вопросы) | н/н | Свои материалы | EN/FR | LMS, проходной балл | Внутренний проект | 2024 | Количественных результатов нет |

## 3. Разбор ближайших аналогов

**Google NotebookLM / Gemini Notebook: Interactive mode.** Технологически ближе всех и задаёт ожидания пользователей. Как работает: создаёшь новый выпуск в Interactive mode, нажимаешь Join, ведущий «вызывает» тебя, ты задаёшь вопрос голосом, ведущие отвечают по источникам и **возвращаются к исходному выпуску**. Ограничения из справки Google: только английский, бета, только новые выпуски, интерактив не передаётся по ссылке, голос и расшифровка не сохраняются (значит, нет аналитики вопросов), бывают сбои голосов («третий голос», случайная смена спикера). Из отзывов: на старте ведущие огрызались на перебивания (Google пришлось делать «friendliness tuning»), обозреватели отмечают заметную задержку и неловкое встраивание вопроса. Для обучения есть квизы и карточки, прогресс сохраняется с марта 2026. Но курса, автора, ролей и отчётов для L&D нет. Русский поддерживается только в неинтерактивных аудио- и видеообзорах.
Что взять: формат «двое обсуждают, слушатель вмешивается» уже знаком десяткам миллионов людей, объяснять его жюри не надо. Где отличаться: русский язык, перестройка плана вместо возврата к сценарию, раздача курса сотрудникам, аналитика вопросов.

**Microsoft 365 Copilot: голосовые вопросы в подкасте.** Самый опасный аналог для корпоративного рынка, потому что живёт внутри Word и OneDrive и включён по умолчанию для лицензий Copilot. Microsoft сама формулирует нашу проблему: «audio summaries… are one-way… listeners can't clarify or explore without stopping». Ограничения: только en-US; это функция документа, а не курса (нет плана, проверки, прогресса, ролей). Продолжается ли выпуск по старому сценарию или перестраивается, в объявлениях не сказано. Для России продукт фактически недоступен (r4).

**Hellia AI Podcast (Франция).** Ближайший по позиционированию B2B-аналог: корпоративное обучение, эпизоды «из ваших документов», контент проходит валидацию, вопрос в любой момент, отвечает аватар, эпизод продолжается; рядом интервальное повторение и модуль AI Quiz. Не нашёл: сколько ведущих, есть ли ссылки на источник в ответе, меняется ли план, языки (кроме FR/EN), SSO и LMS, цены, клиентов. Вывод: идея кейса уже проверяется на рынке в Европе. Отличие нужно строить на адаптации плана, многоголосом формате, русском языке и цитировании.

**Speechify Join Podcasts.** Потребительский продукт (март 2026): войти в разговор, задать вопрос, «направить обсуждение к нужным темам». Это ближе всего к «адаптации», но механика не раскрыта, только английский, только личное использование.

**Google Learn Your Way (исследование).** Аудиоурок построен как диалог ИИ-учителя и ИИ-ученика, который озвучивает типичные заблуждения, а учитель их разбирает. Это ценный методический приём для двух ведущих: второй ведущий играет «ученика» и задаёт вопросы, которые мог бы задать слушатель. Эффект всей платформы против обычной читалки: +9% на немедленном тесте и +11 п.п. на тесте через 3–5 дней (60 школьников, США). Вклад именно аудиоурока не выделен. Перебивания нет.

**Synthesia Sessions и Video Agents.** Лидер корпоративного видео прямо объявил переход «from static, one-way content to interactive, conversational experiences». Сейчас это ролевые разговоры и опросы с одним аватаром (78% учеников повторяли ролевую игру), Expert Sessions (аватар «знает продукт и процессы») ещё «coming soon». Многоведущего формата и перебивания с перестройкой плана не нашёл. Фотореализм и клоны людей (у нас за рамками). Риск: если Synthesia добавит «Expert Sessions с несколькими аватарами», мировой разрыв закроется. Но в России продукт недоступен, и он не про аудио.

**Голосовые ролевые тренажёры (Exec, Yoodli, Second Nature, Hyperbound) и ролевые модули LMS (Docebo, 360Learning, Sana, Degreed, LinkedIn Learning).** Голосовой диалог в реальном времени здесь уже стандарт, причём в Exec перебивает сам ИИ-покупатель. Но цель другая: тренировать навык разговора, а не передавать знание из проверенных материалов. ИИ здесь оппонент, а не ведущий, и персонаж всегда один. Что полезно взять: рубрики оценки, разбор после сессии, отчёты руководителю. Это готовые образцы того, как L&D хочет видеть «проверку понимания».

## 4. Пробелы рынка (из этого строим отличие)

1. **Нет интерактивного учебного подкаста на русском.** Все три продукта с перебиванием (NotebookLM, Microsoft 365 Copilot, Speechify) работают только на английском. Hellia работает на FR/EN. Неинтерактивные подкасты на русском есть (NotebookLM, вероятно GenFM), а интерактивных нет.
2. **Никто не перестраивает план после вопроса.** NotebookLM по справке возвращается к исходному выпуску, Hellia «продолжает эпизод», Microsoft молчит. Отменять заготовленное продолжение, которое стало неактуальным, пропускать то, что слушатель уже показал, что знает, и углубляться туда, где он «поплыл», публично не описывает никто из найденных. Это главный технический и продуктовый разрыв.
3. **Интерактивные подкасты не умеют быть курсом.** Нет автора, который утверждает источники и сценарий, нет публикации сотрудникам, ролей (автор, слушатель, руководитель), прогресса и проверки понимания с выгрузкой в LMS. В NotebookLM интерактив даже не передаётся по ссылке. LMS, наоборот, курсами управляют, но подкастов с ведущими не имеют. Компании закрывают этот стык сами, как Rogers со своим Podcast+.
4. **Ссылка на источник в момент голосового ответа.** NotebookLM показывает цитаты в интерфейсе чата, D-ID показывает подпись «Source: …» в демо. Голосового ответа ведущего с показом точного фрагмента проверенного материала («это из регламента, раздел 3.2») в подкаст-формате не нашёл. Для корпоративного обучения, где цена ошибки в регламенте или ТБ высокая, это вопрос доверия.
5. **Вопросы слушателей пропадают.** NotebookLM прямо не хранит голос и расшифровку. Нигде не нашёл, чтобы вопросы, заданные во время подкаста, собирались в отчёт для автора курса: где непонятно, каких ответов нет в материалах, что устарело. Для заказчика (L&D) это самостоятельная ценность.
6. **Многоведущий формат с визуальным образом вживую не встречается.** Аватары в реальном времени (Synthesia, HeyGen, D-ID, Tavus) работают только один на один и фотореалистичны, то есть дорогие и упираются в тему клонов. Многоголосые подкасты (NotebookLM, Jellypod до 4 ведущих) не имеют образа. Стилизованный персонаж в реальном времени есть у Duolingo (Lily), но он один и для языков. Ниша «два-три стилизованных ведущих, недорогих в рендере, с перебиванием» пуста.
7. **Ведущие плохо переносят перебивание.** Огрызались на запуске NotebookLM, обозреватели отмечают задержку и неловкое встраивание вопроса. Качество «подхвата» (ведущие признают вопрос, отвечают, связывают со следующей темой) пока никто не сделал эталонным.
8. **Вовлечение не гарантировано.** У Khanmigo регулярно пользуются ~15% тех, у кого есть доступ. Потребительский интерактивный аудиостартап Huxe закрылся. Продукт должен работать и для пассивного слушателя (подкаст играет сам), а интерактив и проверки должны давать работодателю измеримый результат.

## 5. Зародыши гипотез продукта

**Г1. «Учебное ток-шоу» на русском: перебиваешь, и ведущие перестраивают занятие.** Автор загружает утверждённые материалы, система готовит план и реплики 2–3 стилизованных ведущих (один эксперт, второй «ученик», как в Learn Your Way). Слушатель перебивает голосом или текстом, ведущие отвечают по проверенному фрагменту со ссылкой на экране, отменяют заготовленное продолжение и меняют план (пропустить известное, вернуться к непонятому, добавить пример).
Обоснование: пробелы 1, 2, 4, 6. Формат уже знаком по NotebookLM, а значит, обучать рынок не нужно. Microsoft сама признаёт, что одностороннее аудио мешает понять.
Риск: задержка ответа и качество «подхвата» (пробел 7). Нужен замер задержки в r3.

**Г2. Подкаст как курс для L&D: публикация, роли, проверка понимания, карта вопросов.** Это слой, которого нет у интерактивных подкастов: автор утверждает источники и сценарий, курс назначается сотрудникам, ведущие сами задают слушателю контрольные вопросы по ходу (как в Podcast+ у Rogers, но в живом диалоге), прогресс и результаты уходят руководителю или в LMS. Главная фича для покупателя: **карта вопросов** (что спрашивали, где не нашлось ответа в материалах, что устарело) возвращается автору.
Обоснование: пробелы 3 и 5. Платит работодатель, а не слушатель (урок Huxe). L&D получает данные, которых нет ни в NotebookLM, ни в Microsoft Copilot.

**Г3. Узкий вход: регламенты, онбординг и обязательное обучение (ТБ, комплаенс, продукт для продаж) с жёсткой опорой на источник.** Ведущие отвечают только по утверждённым документам и честно говорят «в материалах этого нет, вопрос передан автору», каждая реплика привязана к фрагменту документа.
Обоснование: пробел 4 и запрос на доверие в обязательном обучении. Rogers и Hellia подтверждают спрос на подкасты в корпоративном обучении. Генерация в NotebookLM недетерминирована, и автор её не утверждает, а университетские обзоры прямо называют её «не всегда точной».

## 6. Цифры для презентации

| Цифра | Что означает | Источник | Дата |
|---|---|---|---|
| 30 млн+ человек и 600 тыс.+ организаций | Масштаб NotebookLM (Gemini Notebook): формат «подкаст по документам» стал массовым | https://blog.google/innovation-and-ai/products/gemini-notebook/notebooklm-gemini-notebook/ | 16.07.2026 |
| 80+ языков, интерактив только EN | Обычные Audio Overviews есть на русском, вмешаться в разговор на русском нельзя | https://support.google.com/notebooklm/answer/16212820?hl=en | справка, просмотр 11.12.2026 |
| en-US only, GA 02.04.2026 | Microsoft 365 Copilot: голосовые вопросы в подкасте только на английском | https://mc.merill.net/message/MC1183009 | апрель–май 2026 |
| «audio summaries… are one-way… listeners can't clarify» | Сама Microsoft формулирует проблему одностороннего аудио | https://mc.merill.net/message/RM523206 | 10.04.2026 |
| $4 млрд оценка, раунд $200 млн | Synthesia, лидер корпоративного видео для обучения, ставит на интерактивных агентов | https://synthesia.io/post/series-e-200-million-4-billion-valuation-future-work | 26.01.2026 |
| 90%+ Fortune 100 | Доля крупнейших компаний, использующих Synthesia | там же | 26.01.2026 |
| ARR > $100 млн | Выручка Synthesia | https://techcrunch.com/2026/01/26/synthesia-hits-4b-valuation-lets-employees-cash-in | апрель 2025 (данные), статья 01.2026 |
| 78% | Доля учеников, повторивших ролевую игру с аватаром Synthesia более одного раза | https://www.synthesia.io/post/sessions-interactive-avatar-platform | 01.10.2026 |
| ~$1,1 млрд | Workday покупает Sana (ИИ-платформа обучения с тьютором и генерацией курсов) | https://newsroom.workday.com/2025-09-16-Workday-Signs-Definitive-Agreement-to-Acquire-Sana | 16.09.2025 |
| На 50% быстрее, 86% завершения | Кейс вендора: Workday создаёт курсы в Sana Learn; курс по ответственному ИИ | https://blog.workday.com/en-us/workday-built-courses-faster-sana-learn.html | 2025–2026 (вендор) |
| $11 млрд оценка; ARR > $330 млн | ElevenLabs: голосовой ИИ (основа подкастов и агентов) | https://elevenlabs.io/blog/series-d | 02.2026 |
| $300 млн+ оценка, раунд $40 млн | Yoodli: голосовые ролевые тренажёры для сотрудников | https://techcrunch.com/2025/12/05/ex-googlers-yoodli-triples-valuation-to-300m-with-ai-built-to-assist-not-replace-people | 05.12.2025 |
| $22 млн | Second Nature, ИИ-тренажёр продаж (клиенты Zoom, Oracle, Adobe) | https://siliconangle.com/2025/10/17/second-nature-raises-22m-ai-sales-training-platform/ | 17.10.2025 |
| $15 млн | Hyperbound, ИИ-тренажёр продаж | https://india.entrepreneur.com/news-and-trends/hyperbound-raises-usd-15-mn-to-expand-ai-sales-training/497218 | 09.2025 |
| +9% и +11 п.п. | Learn Your Way (Google, с аудиоуроком «учитель + ученик») против обычной читалки: сразу и через 3–5 дней | https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/ | 09.2025 |
| ~15% | Доля учеников с доступом к Khanmigo, которые регулярно им пользуются: доступ к ИИ-тьютору не равен вовлечению | https://www.edtechinnovationhub.com/news/only-15-percent-of-students-with-access-to-khanmigo-actually-use-it-khan-academy-admits | 05.2026 |
| $4,6 млн и закрытие | Huxe (бывшие авторы NotebookLM): потребительское интерактивное аудио закрылось | https://techcrunch.com/2026/05/22/audio-generation-app-huxe-founded-by-former-notebooklm-developers-shuts-down/ | 22.05.2026 |
| 1 млн+ | Учащихся, которым помог Coursera Coach | https://blog.coursera.org/coursera-coach-providing-essential-learner-support | н/п (пост без даты) |

## 7. Список источников

Все ссылки, использованные в отчёте (полные карточки с привязкой к фактам в приложении ниже):

- https://360learning.com/blog/product-update-ai-roleplay/
- https://360learning.com/product/ai-roleplay/
- https://arxiv.org/html/2509.18664v1
- https://awesomeagents.ai/reviews/review-notebooklm/
- https://blog.coursera.org/accelerating-product-and-platform-innovations-across-coursera-and-udemy/
- https://blog.coursera.org/coursera-coach-providing-essential-learner-support
- https://blog.duolingo.com/video-call
- https://blog.google/innovation-and-ai/products/gemini-notebook/notebooklm-gemini-notebook/
- https://blog.google/technology/google-labs/notebook-lm-audio-video-overviews-more-languages-longer-content/
- https://blog.google/technology/google-labs/notebooklm-new-features-december-2024/
- https://blog.workday.com/en-us/workday-built-courses-faster-sana-learn.html
- https://businesswire.com/news/home/20250408521985/en/docebo-unveils-ai-first-learning-platform-at-docebo-inspire-2025
- https://cybernews.com/ai-news/tavus-griffin-ai-model/
- https://d-id.com/ai-agents
- https://degreed.com/experience/artificial-intelligence
- https://elevenlabs.io/blog/500m-arr-and-new-investors
- https://elevenlabs.io/blog/genfm-on-elevenreader
- https://elevenlabs.io/blog/genfm-podcasts-in-projects
- https://elevenlabs.io/blog/series-d
- https://exec.com/news
- https://geekwire.com/2026/yoodlis-next-act-ai-that-can-teach-workers-almost-any-job-skill/
- https://help.heygen.com/en/articles/12758516-introducing-liveavatar
- https://help.heygen.com/en/articles/12758866-liveavatar-faq
- https://india.entrepreneur.com/news-and-trends/hyperbound-raises-usd-15-mn-to-expand-ai-sales-training/497218
- https://investors.duolingo.com/news-releases/news-release-details/duolingo-launches-ai-powered-video-call-android
- https://itsfoss.com/open-notebooklm/
- https://learning.linkedin.com/customer-success-center/product-updates/all-updates/q1-26
- https://lps.colossyan.com/go/scorm-authoring
- https://mc.merill.net/message/MC1183009
- https://mc.merill.net/message/RM523206
- https://newsroom.workday.com/2025-09-16-Workday-Signs-Definitive-Agreement-to-Acquire-Sana
- https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/
- https://sanalabs.com/learning-platform-ai-tutor
- https://siliconangle.com/2025/10/17/second-nature-raises-22m-ai-sales-training-platform/
- https://speechify.com/news/speechify-launches-join-podcasts-feature/
- https://speechify.com/podcasts/
- https://studygenie.io/ai-podcast-generator
- https://support.google.com/notebooklm/answer/16212820
- https://support.microsoft.com/en-us/Microsoft-Copilot/podcasts-in-microsoft-copilot
- https://support.microsoft.com/en-US/onedrive/generate-audio-overviews-with-copilot-in-onedrive
- https://support.microsoft.com/en-US/sharepoint/copilot-in-sharepoint/generate-audio-overviews-with-ai
- https://support.microsoft.com/en-us/viva/learning/linkedin-role-play
- https://synthesia.io/post/series-e-200-million-4-billion-valuation-future-work
- https://techcommunity.microsoft.com/t5/microsoft-365-insider-blog/listen-to-an-audio-overview-of-a-document-with-microsoft-365/ba-p/4439362
- https://techcrunch.com/2024/11/27/elevenlabs-new-feature-is-a-notebooklm-competitor-for-creating-genai-podcasts
- https://techcrunch.com/2025/01/14/googles-notebooklm-had-to-teach-its-ai-podcast-hosts-not-to-act-annoyed-at-humans
- https://techcrunch.com/2025/08/06/google-takes-on-chatgpts-study-mode-with-new-guided-learning-tool-in-gemini/
- https://techcrunch.com/2025/09/23/former-notebooklm-devs-new-app-huxe-taps-audio-to-help-you-with-news-and-research
- https://techcrunch.com/2025/12/05/ex-googlers-yoodli-triples-valuation-to-300m-with-ai-built-to-assist-not-replace-people
- https://techcrunch.com/2026/01/26/synthesia-hits-4b-valuation-lets-employees-cash-in
- https://techcrunch.com/2026/05/22/audio-generation-app-huxe-founded-by-former-notebooklm-developers-shuts-down/
- https://techcrunch.com/2026/07/22/synthesias-ai-training-platform-is-moving-beyond-videos-into-live-coaching/
- https://the-decoder.com/synthesia-rolls-out-version-3-0-of-its-video-avatar-platform/
- https://uwm.edu/cetl/notebooklms-audio-overview-feature-a-powerful-learning-tool/
- https://voicebot.ai/2022/04/25/virtual-being-developer-hour-one-raises-20m
- https://wondercraft.ai/create/hr-internal-comms
- https://workspaceupdates.googleblog.com/2026/03/new-ways-to-customize-and-interact-with-your-content-in-NotebookLM.html
- https://www.annualreport.khanacademy.org/
- https://www.articulate.com/360/ai-assistant
- https://www.articulate.com/360/whats-new/april-2026/
- https://www.colossyan.com/learning-and-development
- https://www.cornerstoneondemand.com/resources/article/immerse-companion-datasheet/
- https://www.docebo.com/whatsnew/2026-january/
- https://www.edtechinnovationhub.com/news/only-15-percent-of-students-with-access-to-khanmigo-actually-use-it-khan-academy-admits
- https://www.exec.com/ai-roleplay
- https://www.fastcompany.com/91439393/ai-tutor-chatgpt-openai
- https://www.hellia.ai/en/product/ai-podcast
- https://www.ispringsolutions.com/blog/ispring-suite-ai-fall-2026-updates
- https://www.jellypod.com/pricing/llms.txt
- https://www.joininterlude.com/
- https://www.learningguild.com/articles/podcast-unleashed-how-we-transformed-learning-with-ai-and-social-engagement
- https://www.synthesia.io/post/interactive-avatar-api-real-time-avatars
- https://www.synthesia.io/post/sessions-interactive-avatar-platform
- https://www.synthesia.io/post/synthesia-3-0-the-next-era-of-video
- https://www.tavus.io/blog/starter-kit-how-create-ai-tutor
- https://www.testingcatalog.com/ai-podcast-studio-jellypod-now-live-after-successful-beta-phase.md
- https://www.tomsguide.com/ai/claudes-new-learning-modes-take-on-chatgpts-study-mode-heres-what-they-do
- https://www.windowscentral.com/microsoft/copilot-podcasts-announcement-2025

## Приложение: карточки продуктов (подробные заметки с источниками)

### 1. Google NotebookLM (с 16.07.2026 переименован в Gemini Notebook)

- Что делает: загружаешь источники (PDF, документы, сайты, видео, EPUB) и получаешь Audio Overview: подкаст-разговор ведущих по этим материалам. Форматы: Deep Dive (два ведущих, по умолчанию), Brief (один спикер, до 2 минут), Critique (два ведущих, разбор), Debate (два ведущих, дебаты). Длина: короче / обычно / длиннее, вариант «длиннее» только на английском. Источник: https://support.google.com/notebooklm/answer/16212820
- Интерактивный режим (запущен в декабре 2024, бета): при создании выбираешь Interactive mode, во время прослушивания жмёшь Join, ведущие «вызывают» тебя, ты задаёшь вопрос голосом, они отвечают по источникам и возвращаются к исходному выпуску. Источники: https://blog.google/technology/google-labs/notebooklm-new-features-december-2024/ , справка выше.
- Ограничения интерактива (по справке Google): только английский; только для новых выпусков; поделиться интерактивом по ссылке нельзя (другие пользователи не смогут вмешиваться); голос и расшифровка вопросов не сохраняются; возможны задержки на старте и сбои звука (случайная смена спикера, «третий голос»). Важно для нас: после ответа выпуск ВОЗВРАЩАЕТСЯ к исходному сценарию, план не перестраивается (в справке: «answer based on your sources, then resume the original overview»).
- Языки: обычные Audio Overviews в 80+ языках, русский есть; полноценные (не короткие) неанглийские выпуски с 25.08.2025. Video Overviews (видео-слайды с закадровым ведущим, с 29.07.2025) тоже в 80+ языках с 25.08.2025. Cinematic Video Overviews (март 2026, Gemini 3 + Nano Banana Pro + Veo 3) только английский, 18+. Источники: https://blog.google/technology/google-labs/notebook-lm-audio-video-overviews-more-languages-longer-content/ , https://workspaceupdates.googleblog.com/2026/03/new-ways-to-customize-and-interact-with-your-content-in-NotebookLM.html
- Визуальный образ ведущих: нет аватаров; в Video Overviews иллюстрации и слайды, ведущий за кадром.
- Опора на источники: да, только загруженные источники; цитаты и ссылки на источники в чате и при прослушивании («explore relevant quotes, get citations… while listening»).
- Проверка понимания: квизы и флэш-карточки, с марта 2026 прогресс сохраняется между сессиями. Источник: workspaceupdates 2026/03 выше.
- Корпоративный режим: доступен клиентам Google Workspace, админ может включить/выключить NotebookLM, отдельных админ-настроек для новых функций нет. Нет курса как сущности, ролей «автор/слушатель», трекинга прогресса сотрудников, LMS-аналитики.
- Цифры: «более 30 млн человек и более 600 000 организаций» пользуются (Google, 16.07.2026). Источник: https://blog.google/innovation-and-ai/products/gemini-notebook/notebooklm-gemini-notebook/
- Год: запуск 2023 (Project Tailwind), Audio Overviews сентябрь 2024, интерактив декабрь 2024.
- Слабые места: интерактив только на английском и в бете; после вопроса возврат к старому сценарию, а не адаптация; интерактив не передаётся по ссылке (нельзя раздать сотрудникам); нет авторского контроля над сценарием в смысле «курса»; сбои голосов.

### 2. ElevenLabs GenFM (ElevenReader и ElevenLabs Studio)

- Что делает: превращает статьи, PDF, книги, рассылки в подкаст двух ИИ-соведущих; запуск на iOS в ноябре 2024, затем Android и Studio (там можно править сценарий). Источники: https://elevenlabs.io/blog/genfm-on-elevenreader , https://elevenlabs.io/blog/genfm-podcasts-in-projects , https://techcrunch.com/2024/11/27/elevenlabs-new-feature-is-a-notebooklm-competitor-for-creating-genai-podcasts
- Ведущие: два. Языки: 32, по TechCrunch. Перебивание слушателем: не нашёл (выпуск генерируется заранее). Аватары: нет.
- Цифры компании ElevenLabs: раунд Series D $500 млн при оценке $11 млрд (февраль 2026, лид Sequoia), всего привлечено $781 млн; ARR более $330 млн на конец 2025, по более позднему посту компании свыше $500 млн за первые 4 месяца 2026. Источники: https://elevenlabs.io/blog/series-d , https://elevenlabs.io/blog/500m-arr-and-new-investors
- Отдельно: у ElevenLabs есть платформа голосовых агентов (Agents / Conversational AI) с перебиванием, это «кирпич» для нашей задачи, а не готовый учебный продукт (подробнее в r3).

### 3. Jellypod

- Что делает: студия ИИ-подкастов, до 4 ИИ-ведущих в выпуске, редактирование каждой реплики, мультиязычные ведущие (число языков на странице цен не указано). Публичный запуск 07.01.2025 после двухмесячной беты. Источники: https://www.jellypod.com/pricing/llms.txt , https://www.testingcatalog.com/ai-podcast-studio-jellypod-now-live-after-successful-beta-phase.md
- Перебивание слушателем: не нашёл. Аватары: не нашёл (видео = аудиограммы и шорты).
- Корпоратив: тарифы Starter / Creator / Business / Enterprise; SSO (SAML/OIDC) только Enterprise; RBAC и MFA на всех тарифах; доп. место $20/мес. Цены тарифов на странице не указаны, сторонние каталоги называют $25–29 / $59 / $200 в месяц (расходятся).
- Инвестиции: не нашёл.

### 4. Wondercraft

- Что делает: ИИ-аудио и видео: подкасты по документам, клон голоса (например, CEO), перевод, ИИ-аватары-презентеры. Отдельный сценарий HR / внутренние коммуникации / обучение: превращение политик и учебных документов в короткие подкасты, раздача через Slack, почту, встраивание. Источник: https://wondercraft.ai/create/hr-internal-comms
- Клиенты на странице: Spotify (политики в подкасты для внутренних команд), World Bank (перевод подкастов на 10 языков); логотипы Medtronic, Workday, PwC, Siemens, Amazon. Заявлено «250 000 creatives and teams».
- Корпоратив: SSO (Outlook / Google, SAML), MFA, SOC 2, GDPR, «данные не используются для обучения моделей».
- Перебивание слушателем, квизы, аналитика обучения: на странице не упоминаются (не нашёл).
- Цена: бесплатный тариф и платные от ~$19–29/мес по каталогам (Capterra $29 Basic), Enterprise по демо. Официальную цену не проверял.

### 5. Microsoft 365 Copilot: аудиообзоры-подкасты + голосовые вопросы в реальном времени

- Что делает: Copilot в Word (web и Windows 2506+), OneDrive, SharePoint, Copilot Notebooks генерирует audio overview документа в двух стилях: summary и podcast («Two AI hosts engage in a natural, conversational discussion…»). Есть плеер, скорость, транскрипт. Источники: https://support.microsoft.com/en-US/sharepoint/copilot-in-sharepoint/generate-audio-overviews-with-ai , https://support.microsoft.com/en-US/onedrive/generate-audio-overviews-with-copilot-in-onedrive , https://techcommunity.microsoft.com/t5/microsoft-365-insider-blog/listen-to-an-audio-overview-of-a-document-with-microsoft-365/ba-p/4439362
- Перебивание: да. «Real-time voice interactions in a podcast in Word»: «audio summaries… are one-way… With this feature, you can ask questions with your voice while listening and get answers instantly». GA с 02.04.2026, завершение раскатки к концу мая 2026, только en-US, включено по умолчанию для лицензий Copilot, админ-настроек нет. Возвращается ли выпуск к исходному сценарию или перестраивается, в сообщении не сказано (не нашёл). Источники: https://mc.merill.net/message/MC1183009 , https://mc.merill.net/message/RM523206
- Языки: аудиообзоры в OneDrive только для английских файлов; в Copilot Notebooks языков больше (по справке). Русский для интерактива: нет.
- Корпоратив: внутри Microsoft 365 (SSO, DLP-политики Copilot могут блокировать генерацию). Но это функция «прослушать документ», а не курс: нет автора курса, плана занятия, проверки понимания, прогресса.
- Потребительский Copilot тоже анонсировал Copilot Podcasts (2025) с возможностью «говорить с Copilot во время подкаста», только английский. Источники: https://support.microsoft.com/en-us/Microsoft-Copilot/podcasts-in-microsoft-copilot , https://www.windowscentral.com/microsoft/copilot-podcasts-announcement-2025

### 6. Speechify AI Podcasts + Join Podcasts

- Что делает: подкаст по документу или запросу (iOS, web); с 10.03.2026 функция Join Podcasts: слушатель «входит в разговор», задаёт вопросы ведущим в реальном времени, просит пояснить или «направляет обсуждение к нужным темам». Сначала web. Источники: https://speechify.com/news/speechify-launches-join-podcasts-feature/ , https://speechify.com/podcasts/
- Ведущие: несколько (число не указано). Языки: подкасты пока только английский (по странице продукта). Перестраивается ли план выпуска: в релизе не сказано. Корпоратив: подкасты для личного использования, коммерческие через отдельную Speechify Studio. Аватары: нет.

### 7. Huxe (стартап бывших авторов NotebookLM), закрыт

- Основатели Raiza Martin, Jason Spielman, Stephen Hughes (экс-NotebookLM), основан конец 2024, привлекли ~$4,6 млн. Персональные аудиобрифы (новости, почта, календарь); слушатель мог перебить аудио, попросить другое объяснение, больше деталей или сменить тему. Закрылся 22.05.2026. Источники: https://techcrunch.com/2025/09/23/former-notebooklm-devs-new-app-huxe-taps-audio-to-help-you-with-news-and-research , https://techcrunch.com/2026/05/22/audio-generation-app-huxe-founded-by-former-notebooklm-developers-shuts-down/
- Вывод для нас: потребительский «интерактивный аудио-компаньон» без B2B-заказчика не выжил даже у сильной команды. Аргумент в пользу корпоративной модели (платит работодатель за обучение, а не слушатель за удобство). Это наша интерпретация, а не заявление Huxe.

### 8. Hellia AI Podcast (Франция, группа Hello Escape), корпоративное обучение

- Ближе всех к кейсу из найденных B2B. Интерактивный учебный аудиоэпизод, «generated from your documents», «validated content becomes the episode» (контент проверяется перед публикацией). «At any moment, the learner can ask a question: the avatar answers, then the episode resumes». Есть база знаний, интервальное повторение, отдельный модуль AI Quiz («Measure what was really retained»). GDPR, хостинг в ЕС, ISO 27001 в процессе, Qualiopi. Источник: https://www.hellia.ai/en/product/ai-podcast
- Не нашёл на странице: число ведущих, голос или текст для вопроса, ссылки на источник в ответе, перестройку плана (только «episode resumes»), SSO, SCORM, языки (сайт FR/EN, русского нет), цены, клиентов.

### 9. Interlude (joininterlude.com)

- Премиальная аудиоплатформа для руководителей: свои курсы (AI, стратегия, лидерство, 4–6 глав по ~1 часу). Кнопка Raise Hand, вопрос голосом, ИИ-ментор отвечает голосом в реальном времени; прогресс синхронизируется между устройствами. Оператор Cyans SEZC Ltd (Ангилья), © 2026. Источник: https://www.joininterlude.com/
- Не нашёл: опору на корпоративные документы (только собственный каталог), B2B-функции, цены, языки, ссылки на источники.

### 10. StudyGenie (студенческий, не корпоративный)

- По описанию поиска: «tap to interrupt», тьютор отвечает по материалам курса. Источник: https://studygenie.io/ai-podcast-generator . Детально не проверял.

### 11. Synthesia (видео-аватары; Video Agents, Sessions, Interactive Avatar API)

- Основной продукт: учебные видео с ИИ-аватарами по сценарию, 140+ языков (русский в списке языков озвучки Synthesia исторически есть, но в посте отдельно не назван), 240+ аватаров.
- Интерактив: в Synthesia 3.0 (2025) появились Video Agents: агента можно вставить в любую точку видео, он ведёт разговор со зрителем в реальном времени, отвечает и задаёт вопросы, имеет доступ к данным компании. Источник: https://www.synthesia.io/post/synthesia-3-0-the-next-era-of-video , https://the-decoder.com/synthesia-rolls-out-version-3-0-of-its-video-avatar-platform/
- Roleplay Sessions (22.07.2026): сотрудник практикует сложный разговор (продажа, оценка работы, жалоба клиента) с аватаром, который отвечает и возражает, оценивается по рубрике; только Enterprise; «рассуждение» на моделях OpenAI, аватар и голос свои. Источник: https://techcrunch.com/2026/07/22/synthesias-ai-training-platform-is-moving-beyond-videos-into-live-coaching/
- Sessions (01.10.2026): платформа двусторонних разговоров с аватаром: Roleplay и Survey доступны, Expert Sessions (аватар, который «знает ваш продукт и процессы» и ведёт шаг за шагом) «coming soon». «78% of learners returned to attempt a roleplay more than once». Один аватар на разговор (по описанию). Про перебивание и ссылки на источники в посте нет. Источник: https://www.synthesia.io/post/sessions-interactive-avatar-platform
- Interactive Avatar API: режим «принеси свой стек» (свой LLM, ASR, TTS, Synthesia рендерит аватар с липсинком), только Enterprise; полный стек анонсирован на 01.10.2026. Источник: https://www.synthesia.io/post/interactive-avatar-api-real-time-avatars
- Цифры: Series E $200 млн при оценке $4 млрд (26.01.2026, лид GV); предыдущая оценка $2,1 млрд (Series D, начало 2025); «used by over 90% of the Fortune 100», «50,000+ teams», «2M+ users»; ARR перешёл $100 млн в апреле 2025 (TechCrunch). Источники: https://synthesia.io/post/series-e-200-million-4-billion-valuation-future-work , https://techcrunch.com/2026/01/26/synthesia-hits-4b-valuation-lets-employees-cash-in
- Стратегия (цитата из поста Series E): ожидают «a transition from static, one-way content to interactive, conversational experiences», агенты стали «core strategic focus». Это прямое подтверждение тренда, в который попадает кейс.
- Слабое место для нашей задачи: формат «один аватар, один на один» (ролевая игра, опрос, эксперт). Формата «два ведущих обсуждают тему, слушатель вмешивается» не нашёл.

### 12. HeyGen LiveAvatar (бывший Interactive Avatar)

- Аватар в реальном времени по WebRTC; отдельная платформа liveavatar.com, отдельная подписка (Free, Essential, Business, Enterprise от $40 000/год). Режим Full: встроенные ASR (Deepgram, AssemblyAI), LLM (OpenAI 4o-mini), TTS (ElevenLabs Flash v2.5); 1 кредит = 30 с. Режим Lite: свой стек, 1 кредит = 1 мин. Языки: для неподдерживаемых советуют Lite со своими ASR/TTS. Источники: https://help.heygen.com/en/articles/12758866-liveavatar-faq , https://help.heygen.com/en/articles/12758516-introducing-liveavatar
- Это инфраструктура (один аватар-собеседник), а не учебный продукт. Перебивание в FAQ не описано.

### 13. D-ID Agents

- Аватар-агенты для разговора «лицом к лицу» в реальном времени, переключатель «Enable Interrupt», ответы по подключённым документам и сайтам, в демо подпись источника («Source: Returns policy.pdf»), можно ограничить агента только загруженной информацией. 120+ языков. Сценарии обучения: тренажёр возражений в LMS-курсе, виртуальный пациент (SIU School of Medicine). 280 000+ разработчиков с API-ключом. Цены агентов на странице нет (free tier, далее по запросу). Источник: https://d-id.com/ai-agents

### 14. Colossyan

- Генератор учебных видео с аватарами для L&D: экспорт SCORM 1.2 / 2004 (xAPI по одним страницам есть, по другим в планах), ветвление, Conversation Mode (две и более аватаров в диалоговой сцене, заранее отрендерено), «conversational AI agents» для ролевых тренировок (продажи, сервис, менеджеры) в Enterprise. Источники: https://lps.colossyan.com/go/scorm-authoring , https://www.colossyan.com/learning-and-development . Интерактивных многоведущих «вживую» не нашёл.

### 15. Tavus (Conversational Video Interface)

- Инфраструктура реалистичного видео-собеседника: модели очередности реплик Sparrow (заявлено «interruption-aware», медиана 55 мс предсказания смены говорящего, самоотчёт), восприятие Raven (видит вовлечённость и замешательство по лицу), база знаний (RAG) по учебным файлам; гайды «как сделать ИИ-тьютора». Источники: https://www.tavus.io/blog/starter-kit-how-create-ai-tutor , https://cybernews.com/ai-news/tavus-griffin-ai-model/
- Для нас минус: фотореализм и клоны людей (у нас за рамками). Один собеседник.

### 16. Hour One

- Видео-аватары для бизнеса, Series A $20 млн (04.2022), всего ~$25 млн. Интерактивного режима и новостей 2025–2026 не нашёл. Источник: https://voicebot.ai/2022/04/25/virtual-being-developer-hour-one-raises-20m

### 17. ИИ-тьюторы и учебные режимы

- **Google Learn Your Way (Google Labs/Research, сентябрь 2025)**: учебник превращается в несколько форматов, включая «audio lesson»: смоделированный разговор ИИ-учителя и ученика с визуальными пособиями, ученик озвучивает типичные заблуждения, учитель их разбирает. Это самый близкий к кейсу «формат двух голосов для обучения» у крупного игрока. Исследование на 60 школьниках США: +9% на немедленном тесте, +11 п.п. на тесте через 3–5 дней по сравнению с обычной электронной читалкой (эффект всей платформы, не только аудиоурока). Перебивания нет. Источники: https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/ , https://arxiv.org/html/2509.18664v1
- **Gemini Guided Learning** (06.08.2025, на моделях LearnLM): пошаговые объяснения, наводящие вопросы. Текстовый чат. Источник: https://techcrunch.com/2025/08/06/google-takes-on-chatgpts-study-mode-with-new-guided-learning-tool-in-gemini/
- **ChatGPT Study Mode** (29.07.2025, все тарифы включая бесплатный): пошаговый разбор, упражнения. Текст (и голос ChatGPT в целом), нет «ведущих», нет курса. Источник: https://www.fastcompany.com/91439393/ai-tutor-chatgpt-openai
- **Claude Learning mode** (апрель 2025 в Claude for Education, 14.08.2025 для всех): сократический стиль, работает в Projects с загруженными документами. Источник: https://www.tomsguide.com/ai/claudes-new-learning-modes-take-on-chatgpts-study-mode-heres-what-they-do
- **Khanmigo (Khan Academy)**: 2,0 млн пользователей в учебном году 2024–25, 770 тыс. школьников в программе партнёрства с округами. По словам CLO Khan Academy, регулярно пользуются только ~15% учеников, у которых есть доступ (май 2026). Голосового режима для «ведущих» не нашёл. Источники: https://www.annualreport.khanacademy.org/ , https://www.edtechinnovationhub.com/news/only-15-percent-of-students-with-access-to-khanmigo-actually-use-it-khan-academy-admits . Вывод: «доступ к ИИ-тьютору» сам по себе не создаёт вовлечения; нужен формат, который тянет (у нас подкаст «играет сам», вопрос по желанию).
- **Coursera Coach**: ИИ-помощник в курсах, на Gemini для интерактивных инструкций (U-Michigan, 30.10.2024); голос: ролевые ИИ-персонажи и устные ответы в Dialogue-активностях; заявлено «более 1 млн учащихся» получили помощь Coach. Источники: https://blog.coursera.org/coursera-coach-providing-essential-learner-support , https://blog.coursera.org/accelerating-product-and-platform-innovations-across-coursera-and-udemy/
- **Duolingo Max Video Call**: видеозвонок с анимированным персонажем Lily в реальном времени, помнит прошлые звонки, транскрипт после; не исправляет посреди разговора, чтобы не сбивать поток; языки: английский, испанский, французский, немецкий, итальянский, португальский + японский, корейский. Один персонаж, стилизованный (не фотореализм), это близко к нашему визуальному решению. Источники: https://blog.duolingo.com/video-call , https://investors.duolingo.com/news-releases/news-release-details/duolingo-launches-ai-powered-video-call-android
- **LinkedIn Learning AI coaching / AI Role Play**: практика разговоров голосом или текстом, разбор по транскрипту с примерами формулировок; с Q1 2026 сценарии можно настраивать под приоритеты компании; на Azure OpenAI. Источники: https://support.microsoft.com/en-us/viva/learning/linkedin-role-play , https://learning.linkedin.com/customer-success-center/product-updates/all-updates/q1-26

### 18. Корпоративные LMS/LXP и авторские инструменты с генеративным ИИ

Общая картина: почти все встроили (1) генерацию курса из документов, (2) генерацию квизов, (3) ИИ-озвучку, (4) ролевой ИИ-тренажёр «один на один». Формата «подкаст с ведущими, которых можно перебить» в LMS не нашёл; ближайшее, что встречено рядом с LMS, это генерация подкастов в коммуникационном модуле MangoApps (июль 2026, не обучение).

- **Docebo**: AI Virtual Coaching / AI Roleplay в Creator (анонс на Docebo Inspire, апрель 2025): аватар с синтезированным голосом, тренер задаёт личность, роль и ход разговора, в конце отчёт; январь 2026 AI Video Coaching; июль 2026 рубрики 1–5 с весами и порогом, проверка менеджером. Harmony это копилот администратора, не коуч. Кредиты списываются при прохождении симуляции. Источники: https://www.docebo.com/whatsnew/2026-january/ , https://businesswire.com/news/home/20250408521985/en/docebo-unveils-ai-first-learning-platform-at-docebo-inspire-2025
- **360Learning**: AI Roleplay встроен в LMS, практика в чате или голосом, модуль или шаг траектории; фокус на новых руководителях (сложные разговоры, оценка работы). Есть AI Companion. Подкастов не нашёл. Источник: https://360learning.com/product/ai-roleplay/ , https://360learning.com/blog/product-update-ai-roleplay/
- **Workday + Sana**: Workday объявила покупку Sana за ~$1,1 млрд (16.09.2025). Sana Learn: генерация курсов из документов и SCORM, ИИ-тьютор внутри курса (отвечает по знаниям компании), голосовые сценарные звонки для практики (переговоры, обратная связь). Кейсы вендора: Workday делает курсы на 50% быстрее, курс по ответственному ИИ прошли 86%; Ebury: курс «3 недели → 3 часа». Источники: https://newsroom.workday.com/2025-09-16-Workday-Signs-Definitive-Agreement-to-Acquire-Sana , https://blog.workday.com/en-us/workday-built-courses-faster-sana-learn.html , https://sanalabs.com/learning-platform-ai-tutor
- **Degreed Maestro**: ИИ-коуч текстом и голосом 24/7, переключение режимов, транскрипт, помнит прошлые разговоры, ролевые репетиции продаж. Источник: https://degreed.com/experience/artificial-intelligence
- **Cornerstone Immerse Companion**: ролевые игры, коучинг, наставничество в реальном времени (голос не подтверждён). Источник: https://www.cornerstoneondemand.com/resources/article/immerse-companion-datasheet/
- **Articulate 360 AI Assistant** (Rise, Storyline): ИИ-озвучка (TTS v3 с 03.03.2026, автосубтитры, автоперевод озвучки), генерация квизов 3–25 вопросов с привязкой к исходному контенту и ссылками на слайды (15.10.2026), документ → урок Rise (бета, апрель 2026). Диалоговых ведущих нет. Источники: https://www.articulate.com/360/ai-assistant , https://www.articulate.com/360/whats-new/april-2026/
- **iSpring Suite AI** (бывший Suite Max, переименован осенью 2025): ИИ-генератор курса из описания и документов, перевод, голоса ElevenLabs с июня 2026 (лимит 200 000 символов в месяц), браузерные ролевые сценарии. iSpring широко используется и в России, это мост к российскому рынку (подробнее в r4). Источник: https://www.ispringsolutions.com/blog/ispring-suite-ai-fall-2026-updates
- **EdApp / SafetyCulture, Absorb**: отдельно не проверял (вне фокуса; в первой выдаче ничего про голосовые диалоги не встретилось).

### 19. Голосовые ролевые тренажёры (sales, soft skills): ближе всех к живому диалогу с перебиванием

- **Second Nature**: ИИ-собеседник для тренировки продаж; Series B $22 млн (октябрь 2025, лид Sienna VC, участвует Zoom), всего >$37 млн; клиенты Zoom, Oracle, Adobe. Источник: https://siliconangle.com/2025/10/17/second-nature-raises-22m-ai-sales-training-platform/
- **Yoodli**: ролевые тренировки и речь; Series B $40 млн (декабрь 2025, WestBridge), оценка утроилась до $300 млн+, всего ~$60 млн; клиенты Google, Snowflake, Databricks, RingCentral; позиционирование «ИИ помогает, а не заменяет людей»; в 2026 расширяется на «почти любой рабочий навык». Источники: https://techcrunch.com/2025/12/05/ex-googlers-yoodli-triples-valuation-to-300m-with-ai-built-to-assist-not-replace-people , https://geekwire.com/2026/yoodlis-next-act-ai-that-can-teach-workers-almost-any-job-skill/
- **Hyperbound**: ИИ-покупатели для холодных звонков и продаж; $15 млн (сентябрь 2025, лид Peak XV, YC). Источник: https://india.entrepreneur.com/news-and-trends/hyperbound-raises-usd-15-mn-to-expand-ai-sales-training/497218
- **Exec (exec.com)**: голосовой ИИ-покупатель, который «interrupt, push back, give vague answers, and adapt»; ИИ-коуч после сессии; 30.11.2026 Group Roleplays (несколько людей в одной сессии с ИИ). Инвестиции не нашёл. Источник: https://www.exec.com/ai-roleplay , https://exec.com/news
- Общее для класса: ИИ играет роль «собеседника-оппонента», перебивает ИИ, а не слушатель; задача тренировать навык, а не передавать знание из материалов курса; один ИИ-персонаж; оценка по рубрике. Это соседний, но другой сценарий.

### 20. Корпоративная практика: Podcast+ в Rogers Communications (Канада)

- Самосборное решение L&D-команды (Learning Guild, 25.09.2024): подкасты на голосах Azure Speech (английский и французский), выпуск периодически останавливается и задаёт слушателю вопросы, результаты уходят в LMS с проходным баллом (подходит для обязательного обучения), обсуждение в Viva Engage. Цифр нет, отзыв слушателя: «I liked that it was a discussion instead of a module». Источник: https://www.learningguild.com/articles/podcast-unleashed-how-we-transformed-learning-with-ai-and-social-engagement
- Вывод: корпоративный спрос на «подкаст с проверкой понимания и трекингом» есть настолько, что компании собирают его сами.

### 21. Открытые аналоги (коротко, подробно у другого агента)

- Podcastfy (github.com/souzatharsis/podcastfy): открытый генератор подкастов из сайтов, PDF, видео, многоязычный; лицензия Apache 2.0 в README, но на странице есть значок CC BY-NC-SA, проверить перед коммерческим использованием.
- Open NotebookLM (gabrielchua): PDF → подкаст на Llama 3.1 + MeloTTS. Источник: https://itsfoss.com/open-notebooklm/
- Интерактивного перебивания в открытых генераторах подкастов не нашёл.

### 22. Отзывы о слабых местах интерактива NotebookLM

- На запуске ведущие раздражались на перебивания («I was getting to that»); Josh Woodward (VP Google Labs) назвал это «oddly adversarial», команда сделала «friendliness tuning» (январь 2025). Источник: https://techcrunch.com/2025/01/14/googles-notebooklm-had-to-teach-its-ai-podcast-hosts-not-to-act-annoyed-at-humans
- Обзор: «Join Mode is clunky — there is noticeable latency, and the hosts sometimes struggle to integrate your question smoothly». Источник: https://awesomeagents.ai/reviews/review-notebooklm/ (один обозреватель).
- Университет Висконсин-Милуоки: Audio Overview «экспериментальный, не всегда точный и полный», годится как дополнение к чтению. Источник: https://uwm.edu/cetl/notebooklms-audio-overview-feature-a-powerful-learning-tool/
