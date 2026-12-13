# «Третий стул»: режиссура без генерации видео

**Покупать Higgsfield для сегодняшней версии не нужно.** Основной эффект — после вопроса меняется объяснение и личный маршрут. Видеогенератор не улучшит точность правила, распознавание или время до ответа. Не покупали подписок, не генерировали платные кадры, не отправляли документы или голоса в видеосервисы. Сравнение поставщиков из [исследования](../../research-ai-video/README.md) не означает, что эти сервисы проверены нами.

## Что взяли, а что изменили

Из [концепции «Место за столом»](../../research-ai-video/creative-direction.md) взяли взаимный взгляд, третий канал слушателя, контраст света и смену крупности. Из [архитектуры](../../research-ai-video/technical-architecture.md) — отделение изображения от методиста, сигналы плеера, приоритет прерывания. Из [пайплайна](../../research-ai-video/production-pipeline.md) — фиксированное освещение, короткие переходы, постепенную приёмку и запрет зависимости от финального видео. Из [интеграционного брифа](../../research-ai-video/integration-brief.md) не переносили приложение, переключатели экспериментов, фиксированные реплики, ключи отдельных фраз, примеры доставки или прежний контроллер.

В `public/hosts` — 18 локальных WebP: два бюста × углы 22/26/30/35/40/45/50/56/61 из `demo/public/studio`, без старого звука. Метки файлов — наследие генератора, а имена и роли в курсе задаёт автор. Данные сетки MakeHuman (base и macrodetails) по описанию команды CC0, обработка портретов — ранее сделанный командный ассет, см. `../demo/tools/portraits.py` и `../demo/docs/ARCHITECTURE.md`. Подложка, амплитудный индикатор, композиция, подписи и ракурсы собираются в браузере.

| Событие | Результат |
|---|---|
| `generate`, `prepare` | Разговор ещё не слышен, виден реальный этап. Не показывать активную речь. |
| `play` | Выделяется один ведущий. Уровень колебания берётся из Web Audio Analyser, не из длительности текста. |
| `question`, `permit`, `mic`, `decode` | Разворот к слушателю, фокус на вопросе, отдельные состояния разрешения, записи и распознавания. |
| Пауза, чтение, ошибка | Нет звуковой пульсации. При reduced motion нет покадрового разворота. |
| Источник и программа | Полноценные панели с исходным текстом, номерами, положением и личной веткой. |
| Тест, оценка и завершение | В центре задание или обратная связь; далее конспект и реальные результаты. |

`src/studio.tsx`: `Phase` и состояние сессии управляют композицией; `VirtualHost` принимает `index, active, listen, setup`, `asset()` выбирает кадр. `src/media.ts`: `AudioDirector` отвечает за декодирование, усиление, паузу, очистку и номер поколения. Ни смена кадра, ни `ended` видео не могут записать `heard`. Портрет не двигает губами: это световая скульптура, а не lip-sync.

## Следующий эксперимент, если разрешат расходы

Начать с одного ведущего. Проверить две неподвижные опоры и один бесшовный переход рядом с текущим рендером. Только после сравнения на проекторе — второй ведущий. Применять только свои или лицензированные референсы. Не загружать регламент, имя слушателя, голос, текст урока или реплики. Сохранить исходники, параметры, права на коммерческую демонстрацию и результаты проверки отдельно от курса.

**Ключевой кадр A** (1:1, угольно-чёрный фон):

> Original nonhuman museum light sculpture, adult feminine abstract head and shoulders formed from fine ice-blue optical strands, no hair texture, no skin, matte charcoal void. Left host looks 55 degrees toward frame right. Three-quarter profile, eye line at 43 percent of frame height, both shoulders within crop. Locked 85 mm studio camera, soft cyan edge, dark interior, restrained point density. No lettering, no interface, no mouth motion, no real person's likeness.

**Ключевой кадр B** (та же оптика):

> Complementary nonhuman luminous sculpture, adult masculine abstract bust made of copper contour threads, angular planes, dark interior, warm amber edge. Right host looks 55 degrees toward frame left. Match the first sculpture's eye line, shoulder width, black background, light falloff and 85 mm framing. Keep the two identities distinct. No props, no text, no microphone, no skin, no recognizable person.

**Поворот к зрителю** (опорные кадры в начале и конце):

> Preserve the exact supplied synthetic sculpture, fixed lens, light and silhouette. A single slow horizontal turn from the partner-facing pose to a near-frontal listening pose, then hold still. Keep the mesh attached to the face, no change of expression, no speaking or blinking, no particles breaking away, no camera movement, no cuts. Pure black background, silent.

**Петля спокойного слушания**:

> Use the supplied listening frame at both ends. Four-second seamless silent loop. One subtle nod of acknowledgment, then return to the identical position. No lip movement. Locked eyes and framing, preserve all contour lines. No strobe, camera drift, added objects, text or grain changes.

## Как подключить

1. Предобработать клипы офлайн: одинаковый центр, масштаб и чёрная точка. Нормализовать до 24/25 fps, 720–1024 px, удалить аудиодорожку, экспортировать WebM и H.264 с постером WebP. Отбраковать мерцание, деформацию лица, скачок петли, несоответствие масштаба. В репозитории этих клипов пока нет.
2. Разместить локально в `public/hosts/v2/{0,1}/`. Заменить только `VirtualHost` или внутренний поставщик `asset` на выбор слоёв `idle`, `turn`, `listen`, `active`. Не вводить зависимости от текста или API модели. Монтировать `muted playsInline`, подготовить постер первым. При отсутствии ресурса или reduced motion брать текущий кадр.
3. Передавать номер поколения из контроллера. На смене фазы отменять `requestVideoFrameCallback`, обработчики, `play()` и незавершённые загрузки. Проверять актуальность в каждом callback; в случае задержки и ошибки — текущая статика. Звук главнее видео, не ждать клип для остановки.
4. Проверять поздний `canplay`, смену говорящего, поворот в вопрос, прерывание на первом кадре, полноэкранный режим, телефон, 20 минут нагрузки и повторное открытие без сети. Сравнивать понятность, усталость, время до звука и частоту сбоев. Покупка оправдана только если серия улучшает восприятие и разрешена её эксплуатация. Для настоящего lip-sync нужен отдельный синхронный рендер с отметками времени, не случайная петля говорящего лица.
