# Библиотека постановки / Resonance

Для компактной защиты достаточно существующих поз. Эти промпты нужны, если после пробы решено заказать новую сценографию или заменить **весь** комплект. Здесь нет команды на генерацию, расход — только у пользователя после подтверждения.

## Как пользоваться

- **Картинки 01–06.** Вариант L2: Runway Gen-4 Image (`gen4_image`), входные изображения через `referenceImages` у поддерживаемого метода; теги `lera`, `max`, `room` привязать к файлам, а не просто написать имена. Не более трёх референсов в этих рецептах. Вариант L3 — Soul 2.0 с доступными референсами или доской стиля. Если режим допускает только одну картинку, подать уже собранный черновой кадр, не три независимых портрета. Теги в другом редакторе не магические ключевые слова. [S052](https://docs.dev.runwayml.com/api.md) [S006](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-soul-to-generate-images)
- **Движение 07–15.** Вариант L2: `gen4_turbo` I2V, `promptImage` — утверждённый первый кадр, `promptText` — только действие. 1280:720, 5 секунд, брать пригодный фрагмент. Вариант L3: Seedance 2.5 I2V, 10 с 720p только при подтверждённой стоимости. Начало и конец задавать файлами лишь там, где есть оба поля; одинаковые граничные кадры не гарантируют идеальный цикл. Удалять генерированный звук у немых вставок. [S052](https://docs.dev.runwayml.com/api.md) [S013](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-seedance) [S055](https://higgsfield.ai/blog/seedance-2-5-pricing-2026)
- **Говорящий дубль 08** — только загрузка подходящего портрета и звука в Lipsync Studio. Если у модели нет поля описания движения, текст 08 — задание редактору, не вводить его вместо озвучки. Sync для готового видео получает клип и отдельный звук, а не литературное описание. [S017](https://higgsfield.ai/lipsync-studio) [S009](https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-lipsync-voiceover-and-aspect-ratios) [S076](https://sync.so/docs/developer-guides/speaker-selection.md)
- Свет и непрерывность держит **изображение**. Два физических мастера ¾ и анфас на роль, одна линза общего плана, один фон, одно соотношение сторон. При работе с исходными скульптурами точное лицо и костюм важнее слов в 01–02. Не применять промпты для человеческих лиц сотрудников. Перед отправкой готового командного ассета во внешний сервис проверить право именно на такую передачу.

## 01 · Лера, мастер портрета

Вход: чистый текст для новой внешности или собственный утверждённый рисунок. Ни одной фотографии реального человека. Сделать анфас, затем ¾ по 05.

> Original fictional adult woman, a precise and approachable learning editor. Narrow chin, straight short bob with a single diagonal edge, matte graphite high collar with one small rectangular clasp. A sculptural portrait made of dark smoked glass with a finely etched inner surface. Natural proportions, readable eyelids, relaxed closed lips, shoulders visible. A large soft neutral key above the lens and a restrained ice-blue edge on her left. Front view at eye height, long portrait lens, nearly black seamless background, quiet museum-object photography. Center the whole head including the hairline and collar.

## 02 · Макс, мастер портрета

Вход: текст; можно ту же доску материала и света, не лицо Леры. Сохранить как отдельную идентичность.

> Original fictional adult man, an inquisitive support trainee who thinks out loud. Broad shoulders, short textured hair, rounded nose, charcoal jacket with softly curved lapels. A sculptural portrait made of dark smoked glass with a finely etched inner surface. Lifesize features, thoughtful eyes, relaxed closed lips. A large soft neutral key above the lens and a restrained copper edge on his right. Front view at eye height, long portrait lens, nearly black seamless background. Frame the entire hairline and collar with generous space around the silhouette.

## 03 · Студия без людей

Вход: собственный эскиз перспективы, если есть. Сохранить лучший чистый фон `room` навсегда. Текст и дисплеи потом в DOM.

> Empty intimate broadcast set seen from the guest seat. Two low arcs of matte graphite form a divided circular desk at the very bottom of a 16:9 frame. A narrow opening in the desk points to the viewer. Dark midnight cyclorama, faint brushed metal edge, one soft ceiling source, cool reflection on the far left, warm copper reflection on the far right. The center forty percent is quiet and nearly black, a blank surface for live typography. Level horizon, eye-height camera, 40 mm equivalent lens, precise architectural perspective. All surfaces are unmarked.

## 04 · W, общий план

Вход: `lera` и `max` в ¾, `room`. Надёжнее сначала вручную наложить портреты на фон. При дрейфе лица использовать этот коллаж как финальный W.

> Stage the two supplied sculptures in the reference room. The female editor sits at the left fifth facing screen right. The male trainee sits at the right fifth facing screen left. Their eyes share a horizon. Both mouths rest closed. The opening in the desk stays centered in the foreground. Preserve each reference silhouette, collar and edge light. Leave the space between them empty. Locked eye-level broadcast two-shot, restrained contrast and clear separation from the wall.

## 05 · L, полукрупный Леры

Вход: мастер Леры + W или чистый фон. Для проекта без нового бюджета — кроп исходной Леры, не генерация.

> Medium close-up of the supplied female editor from the guest side of the same desk. Her left shoulder is nearest the lens and her gaze lands just off camera to screen right. Match the reference chin, diagonal bob, clasp and cool edge light. Keep the nose and lips clearly visible, shoulders level and expression neutral. A quiet strip of empty space remains to the right of her face. Eye-level portrait lens, same ceiling light and wall.

## 06 · M, полукрупный Макса

Вход: мастер Макса + фон; не отражать чужое лицо по горизонтали.

> Medium close-up of the supplied male trainee, looking just off lens toward screen left. Match the short hair texture, rounded nose, curved lapels and copper rim from the reference. Calm closed mouth, a little curiosity in the eyes. Frame the face toward the right with open space in his direction of gaze. Same ceiling light and wall, same height as the reverse shot, eye-level portrait lens.

## 07 · Слушает, idle A

Вход: мастер ¾ соответствующего лица с закрытым ртом. Два отдельных задания; в первый бюджет достаточно одного. Пробовать вырезать 3–4 с без шва.

> The listener breathes almost imperceptibly. The eyes remain on the person opposite. A single slow blink occurs near the middle. Closed lips stay relaxed. The shoulders settle back into their exact resting posture. The camera, exposure and background remain perfectly still.

## 08 · Говорит, точный звук

Вход: Макс M с видимым ртом + собственный WAV `retract` со словами «Тогда я зря отправил клиента искать кнопку». Не вклеивать русский текст в поле motion. Альтернатива: готовый M-видеомастер + тот же WAV в Sync. Если пластика стекла не распознана — D со звуком.

> The trainee calmly retracts his earlier suggestion. Keep his eyes on his colleague and the head almost still. Follow the supplied speech exactly, with a small release of the jaw at the end and relaxed closed lips in the pause. Preserve the face, collar, framing and light throughout.

## 09 · Задумался

Вход: M или L; оставить 1,2–1,6 с, не зацикливать жест.

> A brief thoughtful glance drops toward the desk, holds for a beat, then returns to the colleague. The chin follows only slightly. The mouth stays closed. The camera remains fixed and the studio light is constant.

## 10 · Уточняет

Вход: Лера почти анфас. Это **перед** вопросом, не артикуляция вопроса. Взять 0,8 с.

> The editor inclines her head a few degrees and gently raises one eyebrow as if checking a detail with the guest. Her closed mouth remains neutral. She settles into direct eye contact. Same framing and exposure, one restrained movement.

## 11 · Реагирует на вмешательство

Вход: два отдельных лица ¾. Конечный `you` подготовить заранее, не ждать поворота на «Стоп». Лучше всего смонтировать мгновенную смену поз, этот ролик только для последующей реакции.

> The listener notices the guest at the camera. The eyes shift to the lens first, followed by a small, composed head turn. The listener holds a receptive front-facing pose with closed lips. The rest of the body and the light stay still. The camera stays locked.

## 12 · Естественная пауза, idle B

Вход: U на одного актёра. Держать основу постером, видео использовать для живого вдоха.

> A quiet pause facing the guest. Only a small breath moves the collar. The gaze stays steady, the lips are comfortably closed, and the head returns to its starting position. A motionless camera observes an evenly lit, unchanged set.

## 13 · Реакция партнёра

Вход: ¾ **второго** лица. Оставить один кивок около 0,7 с. Разрешить после объяснения, не до проверки ответа.

> The colleague acknowledges the explanation with one very small downward nod and returns to the original eyeline. The shoulders stay quiet, lips closed, eyes on the other speaker. Hold the final neutral expression. Static camera and stable reflections.

## 14 · Переход на документ

Вход: только пустой стол, без документа и лиц. Если нужен точный момент, заменить CSS-маской по событию.

> A single soft reflection travels along the lower edge of the graphite desk toward the center opening and settles. The middle of the frame remains blank, dark and still. The desk geometry, light sources and camera stay in place.

## 15 · Интро

Вход: пустой W или сведённый W с утверждёнными портретами. Вырезать не больше 2 с, затем название поверх силами клиента. Пропускать при повторном входе.

> The broadcast space wakes up in one quiet gesture. A cool edge on the left and a warm edge on the right gradually reveal the two arcs of the desk. A very short slow push forward resolves into the supplied wide composition. All surfaces remain unmarked. Hold a calm, dark central opening for the first line of the show.

## 16 · Дополнительный вариант: удивление без пантомимы

Вход: M, только если различие между услугой и скоростью уже объяснено. Кадр 0,5–0,8 с.

> A tiny lift of both eyebrows signals a new distinction. The expression immediately relaxes into attentive listening. Closed lips, fixed shoulders, locked-off framing, unchanged light.

## Проверка партии

Сравнить первый, средний и последний кадры с мастером на одном листе. Если блик внезапно оказался с другой стороны, изменились брови или человек начал говорить в реакции, сначала обрезать, потом вернуться к постеру. Вместо трёх повторов с тем же описанием менять только **одно** условие: движение → опора → длительность. В журнал занести входные файлы и их хеши, модель и дату, параметры, число кредитов до кнопки, результат, выбранные in/out, ограничения использования. Seed при наличии записать, но не обещать совпадение после обновления модели.
