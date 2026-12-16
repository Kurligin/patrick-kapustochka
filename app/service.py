"""Круг урока: разбор документа, публикация, сессия ученика, вопросы владельцу.

Долгая работа (модель, синтез) идёт до транзакции. План меняется только внутри store.tx(),
по свежей записи и без await, поэтому запрос и фоновая задача друг друга не затирают.
"""

import asyncio
import logging
import re
import uuid
from collections.abc import Coroutine, Iterator
from datetime import datetime
from typing import Any

from app import plan as rules
from app.conflicts import with_amount
from app.documents import parse_documents
from app.errors import AppError
from app.models import (
    Ask,
    Change,
    Course,
    Cursor,
    Host,
    Issue,
    Item,
    Line,
    Notice,
    Plan,
    Question,
    Quiz,
    QuizKey,
    Route,
    Scene,
    Section,
    Session,
    SessionQuestion,
    Source,
)
from app.presets import LOOKS, PAIRS
from app.speech import VOICES, Speech
from app.store import Store
from app.teacher import BOTH, Teacher, TopicContent

log = logging.getLogger(__name__)
READY = "Готово к публикации"
CHARS_PER_SECOND = 14  # по замерам озвучки; до неё показываем оценку длительности
MAX_ANSWER_LINE = 220  # длиннее одной репликой слушать тяжело


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def now() -> str:
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def key_lines(key: QuizKey) -> Iterator[Line]:
    yield from (*key.right, *key.wrong, *key.twist)
    if key.twist_question:
        yield Line(speaker="host", text=key.twist_question)
    if key.retry:
        yield from (*key.retry.scene.lines, *key.retry.quiz.intro)
        yield from key_lines(key.retry.key)


def topic_lines(course: Course, topic_id: str) -> Iterator[Line]:
    """Все реплики темы, в том числе закрытые: разборы, повторные объяснения, итог."""
    for item in course.plan.items if course.plan else []:
        if item.topic_id == topic_id:
            yield from item.lines if isinstance(item, Scene) else item.intro
            if key := course.keys.get(item.id):
                yield from key_lines(key)
    if topic_id in course.recaps:
        yield course.recaps[topic_id]


def estimate(course: Course) -> None:
    for topic in course.plan.topics if course.plan else []:
        for line in topic_lines(course, topic.id):
            if not line.audio_url:
                line.duration = round(len(line.text) / CHARS_PER_SECOND, 1)
    set_durations(course)


def set_durations(course: Course) -> None:
    scenes: list[Item] = list(course.plan.items) if course.plan else []
    scenes += [key.retry.scene for key in course.keys.values() if key.retry]
    for scene in scenes:
        if isinstance(scene, Scene):
            scene.duration = round(sum(line.duration for line in scene.lines), 2)


def split_lines(text: str) -> list[str]:
    """Текст владельца без правок, только нарезанный на реплики по предложениям."""
    lines = [""]
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        sentence = sentence.strip()
        if sentence and lines[-1] and len(lines[-1]) + len(sentence) > MAX_ANSWER_LINE:
            lines.append("")
        lines[-1] = f"{lines[-1]} {sentence}".strip()
    return [line for line in lines if line]


class Service:
    def __init__(self, store: Store, teacher: Teacher, speech: Speech, warm: bool = True) -> None:
        self.store = store
        self.warm = warm  # будить модель при старте урока: нужно только локальной
        self.teacher = teacher
        self.speech = speech
        self._tasks: set[asyncio.Task[None]] = set()
        self._answering: set[str] = set()  # курсы, где прямо сейчас применяют ответ владельца

    # --- фоновые задачи ---

    def spawn(self, job: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(job)
        self._tasks.add(task)  # без ссылки задачу может убрать сборщик мусора
        task.add_done_callback(self._tasks.discard)

    async def stop(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    def recover(self) -> None:
        """После перезапуска фоновых задач нет: не оставляем курс в вечном ожидании."""
        with self.store.tx():
            for course in self.store.all(Course):
                if course.status == "processing":
                    course.status, course.stage = "failed", ""
                    course.error = "Сервер перезапустили во время разбора. Загрузите файл ещё раз"
                elif course.status == "voicing":
                    course.status, course.stage = "draft", READY
                    course.error = "Сервер перезапустили во время озвучки. Опубликуйте ещё раз"
                else:
                    continue
                self.store.save(course)

    def _edit(self, course_id: str, **fields: Any) -> None:
        with self.store.tx():
            course = self.store.get(Course, course_id)
            for name, value in fields.items():
                setattr(course, name, value)
            self.store.save(course)

    # --- курс ---

    def create_course(self, files: list[tuple[str, bytes]]) -> Course:
        course = Course(
            id=new_id(), title=files[0][0][:120], stage="Читаю материалы", hosts=PAIRS[0].hosts
        )
        self.store.save(course)
        self.spawn(self._process(course.id, files))
        return course

    async def _process(self, course_id: str, files: list[tuple[str, bytes]]) -> None:
        try:
            title, sections = await asyncio.to_thread(parse_documents, files)
            self._edit(course_id, title=title, sections=sections, stage="Ищу противоречия")
            issues = await self.teacher.find_conflicts(sections)
            self._edit(course_id, stage="Ищу, чего не хватает")
            # про эти предложения владельца уже спросили, второй раз как о пробеле не спрашиваем
            asked = {quote for issue in issues for quote in issue.originals}
            gaps = await self.teacher.find_gaps(sections)
            issues += [gap for gap in gaps if not asked & set(gap.originals)]
            self._edit(course_id, stage="Выбираю темы урока")
            made_title, topics, situation = await self.teacher.outline(sections)
            if made_title and len({section.file for section in sections}) > 1:
                title = made_title[:120]
            by_id = {section.id: section for section in sections}
            for number, issue in enumerate(issues, 1):
                issue.id = f"issue{number}"
                places = [spot.section_id for spot in issue.spots]
                issue.topic_id = next((t.id for t in topics if t.id in places), None)
            for topic in topics:
                places = [topic.id]
                for issue in issues:
                    if issue.topic_id == topic.id:
                        places += [spot.section_id for spot in issue.spots]
                topic.files = list(dict.fromkeys(by_id[place].file for place in places))
            items: list[Item] = []
            keys: dict[str, QuizKey] = {}
            recaps: dict[str, Line] = {}
            for number, topic in enumerate(topics, 1):
                stage = f"Пишу сцены: тема {number} из {len(topics)}, «{topic.title}»"
                self._edit(course_id, stage=stage)
                made = await self.teacher.topic(topic, by_id[topic.id], topic.id == situation)
                items += made.items
                keys |= made.keys
                recaps[topic.id] = made.recap
            with self.store.tx():
                course = self.store.get(Course, course_id)
                course.title, course.issues = title, issues
                course.plan = Plan(topics=topics, items=items)
                course.keys, course.recaps = keys, recaps
                estimate(course)
                course.status, course.stage = "draft", READY
                self.store.save(course)
        except AppError as error:
            self._edit(course_id, status="failed", stage="", error=error.detail)
        except Exception:
            log.exception("разбор курса %s", course_id)
            detail = "Не получилось разобрать документ. Попробуйте ещё раз"
            self._edit(course_id, status="failed", stage="", error=detail)

    def set_hosts(self, course_id: str, hosts: list[Host]) -> Course:
        if sorted(host.id for host in hosts) != ["expert", "host"]:
            raise AppError("Нужны ровно двое ведущих: expert и host", 422)
        looks = {look["id"] for look in LOOKS}
        if any(host.voice not in VOICES or host.look not in looks for host in hosts):
            raise AppError("Такого голоса или образа нет в списке", 422)
        with self.store.tx():
            course = self._editable(course_id)
            if course.hosts != hosts:
                course.hosts = hosts
                self._to_draft(course)
        return course

    def _editable(self, course_id: str) -> Course:
        course = self.store.get(Course, course_id)
        if course.status not in ("draft", "published") or course.plan is None:
            raise AppError("Менять курс можно, когда он разобран и не озвучивается", 409)
        return course

    def _to_draft(self, course: Course) -> None:
        """После правки урок надо озвучить заново. Готовые реплики возьмутся из кеша."""
        course.status, course.stage, course.ready_topics = "draft", READY, []
        self.store.save(course)

    def set_topic(self, course_id: str, topic_id: str, enabled: bool) -> Course:
        with self.store.tx():
            course = self._editable(course_id)
            topic = next((t for t in course.plan.topics if t.id == topic_id), None)
            if topic is None:
                raise AppError("Такой темы нет в плане урока", 404)
            if topic.enabled != enabled:
                topic.enabled = enabled
                if not any(t.enabled for t in course.plan.topics):
                    raise AppError("В уроке должна остаться хотя бы одна тема", 409)
                course.plan.version += 1
                self._to_draft(course)
        return course

    async def answer_issue(self, course_id: str, issue_id: str, answer: str) -> Course:
        """Исправить документ по ответу владельца и пересобрать темы, где изменился текст."""
        if course_id in self._answering:
            raise AppError("Предыдущий ответ ещё применяется, подождите несколько секунд", 409)
        self._answering.add(course_id)
        try:
            course = self._editable(course_id)
            issue = next((i for i in course.issues if i.id == issue_id), None)
            if issue is None:
                raise AppError("Такого замечания нет", 404)
            texts = [option.text for option in issue.options]
            if answer == BOTH:
                sentences = issue.originals
            elif answer in texts:
                chosen = issue.originals[texts.index(answer)]
                sentences = [with_amount(old, answer) or chosen for old in issue.originals]
            else:
                sentences = [await self.teacher.rule(issue, answer)] * len(issue.spots)
            changed = self._amend(course, issue, sentences)
            fresh: dict[str, TopicContent] = {}
            for topic in course.plan.topics:
                if topic.id in changed:
                    section = next(s for s in course.sections if s.id == topic.id)
                    situation = any(
                        isinstance(item, Quiz)
                        and item.topic_id == topic.id
                        and item.mode == "situation"
                        for item in course.plan.items
                    )
                    fresh[topic.id] = await self.teacher.topic(topic, section, situation)

            with self.store.tx():
                # правку повторяем на свежей записи: пока модель писала, курс могли изменить
                course = self._editable(course_id)
                issue = next(i for i in course.issues if i.id == issue_id)
                self._amend(course, issue, sentences)
                issue.answer = answer
                for other in course.issues:  # три разных срока: после правки спорить уже не о чем
                    if other.kind == "conflict" and other.answer is None:
                        if len({spot.quote for spot in other.spots}) == 1:
                            other.answer = answer
                for topic_id, content in fresh.items():
                    rules.replace_topic(course.plan, topic_id, content.items)
                    course.keys |= content.keys
                    course.recaps[topic_id] = content.recap
                titles = {s.id: s.title for s in course.sections}
                places = dict.fromkeys(titles[spot.section_id] for spot in issue.spots)
                where = ", ".join(f"«{title}»" for title in places)
                course.changes.append(Change(at=now(), text=f"{where}, «{issue.title}»: {answer}"))
                estimate(course)
                self._to_draft(course)
            return course
        finally:
            self._answering.discard(course_id)

    @staticmethod
    def _amend(course: Course, issue: Issue, sentences: list[str]) -> set[str]:
        """Поставить новые предложения на место прежних. Вернуть разделы с новым текстом."""
        by_id = {section.id: section for section in course.sections}
        changed: set[str] = set()
        for spot, sentence in zip(issue.spots, sentences, strict=True):
            section, old = by_id[spot.section_id], spot.quote
            if old == sentence:
                continue
            if old and old in section.text:
                section.text = section.text.replace(old, sentence, 1)
            else:
                section.text = f"{section.text.rstrip()} {sentence}"
            changed.add(section.id)
            # та же фраза могла участвовать и в других замечаниях
            for other in course.issues:
                for place in other.spots:
                    if old and place.section_id == section.id and place.quote == old:
                        place.quote = sentence
            spot.quote = sentence
        return changed

    def publish(self, course_id: str) -> Course:
        with self.store.tx():
            course = self._editable(course_id)
            if course_id in self._answering:
                raise AppError("Ответ ещё применяется, подождите несколько секунд", 409)
            left = sum(i.kind == "conflict" and i.answer is None for i in course.issues)
            if left:
                raise AppError(f"Сначала выберите верный вариант в противоречиях: {left}", 409)
            course.status, course.stage, course.error = "voicing", "Озвучиваю урок", None
            course.ready_topics = []
            self.store.save(course)
        self.spawn(self._voice(course_id))
        return course

    async def _voice(self, course_id: str) -> None:
        try:
            course = self.store.get(Course, course_id)
            topics = [t for t in course.plan.topics if t.enabled] if course.plan else []
            for number, topic in enumerate(topics, 1):
                stage = f"Озвучиваю тему {number} из {len(topics)}: «{topic.title}»"
                self._edit(course_id, stage=stage)
                lines = list(topic_lines(course, topic.id))
                await self.speech.voice_lines(lines, course.hosts)
                clips = {(line.speaker, line.text): line for line in lines}
                with self.store.tx():
                    # запись могла измениться, пока шла озвучка, поэтому берём её заново
                    fresh = self.store.get(Course, course_id)
                    for line in topic_lines(fresh, topic.id):
                        if clip := clips.get((line.speaker, line.text)):
                            line.audio_url, line.duration = clip.audio_url, clip.duration
                    set_durations(fresh)
                    fresh.ready_topics.append(topic.id)
                    self.store.save(fresh)
            self._edit(course_id, status="published", stage="Опубликован")
        except Exception as error:
            if not isinstance(error, AppError):
                log.exception("озвучка курса %s", course_id)
            detail = error.detail if isinstance(error, AppError) else "Не получилось озвучить урок"
            self._edit(course_id, status="draft", stage=READY, error=detail, ready_topics=[])

    def document(self, course_id: str) -> str:
        course = self.store.get(Course, course_id)
        parts = [f"# {course.title}"]
        parts += [f"## {section.title}\n{section.text}" for section in course.sections]
        parts.append("## История изменений")
        changes = [f"- {c.at}: {c.text}" for c in course.changes]
        parts.append("\n".join(changes) or "Изменений не было.")
        return "\n\n".join(parts) + "\n"

    # --- сессия ученика ---

    def create_session(self, course_id: str) -> Session:
        with self.store.tx():
            course = self.store.get(Course, course_id)
            if not course.plan or not (course.status == "published" or course.ready_topics):
                raise AppError("Урок ещё не опубликован", 409)
            # во время озвучки можно посмотреть готовые темы, остальных в этой сессии не будет
            topics = {t.id for t in course.plan.topics if t.enabled}
            if course.status != "published":
                topics &= set(course.ready_topics)
            plan = rules.only_topics(course.plan, topics)
            session = Session(
                id=new_id(),
                course_id=course_id,
                title=course.title,
                hosts=course.hosts,
                plan=plan,
                cursor=Cursor(item_id=plan.items[0].id),
                keys=course.keys,
                recaps=course.recaps,
            )
            self.store.save(session)
        if self.warm:
            self.spawn(self.teacher.warm())
        return session

    def set_cursor(self, session_id: str, cursor: Cursor) -> Cursor:
        with self.store.tx():
            session = self.store.get(Session, session_id)
            rules.index_of(session.plan, cursor.item_id)
            session.cursor = cursor
            self.store.save(session)
        return cursor

    async def ask(self, session_id: str, text: str, item_id: str) -> dict[str, Any]:
        session = self.store.get(Session, session_id)
        course = self.store.get(Course, session.course_id)
        item = session.plan.items[rules.index_of(session.plan, item_id)]
        topic = rules.topic_title(session.plan, item.topic_id)
        found = await self.teacher.answer(course.sections, topic, text)

        route, source, ahead = self._route(session.plan, item_id, found.sources)
        if route == "missing" and not found.about_work:
            route = "off"  # погоду и анекдоты владельцу не передаём
        scene: Scene | None = None
        if route == "off":
            lines = [
                Line(speaker="host", text="Это не про работу в компании. Давайте вернёмся к уроку.")
            ]
        elif route == "missing":
            lines = [
                Line(
                    speaker="host",
                    text="В документе ответа на это нет. Вопрос уже у владельца курса, "
                    "и как только он ответит, разбор появится в этом уроке.",
                )
            ]
        elif route == "insert" and source:
            lines = [Line(speaker="host", text="В уроке этого не было. Разберём прямо сейчас.")]
            scene = Scene(
                id=f"insert-{new_id()}",
                kind="insert",
                topic_id=item.topic_id,
                title=text if len(text) <= 60 else source.title,
                bullets=[source.quote],
                source=source,
                lines=[
                    Line(speaker="host", text=text),
                    Line(speaker="expert", text=found.answer),
                ],
            )
            scene.visual, _ = await asyncio.gather(
                self.teacher.visual(source.title, source.quote),
                self.speech.voice_lines(scene.lines, session.hosts),
            )
            scene.duration = round(sum(line.duration for line in scene.lines), 2)
        else:
            lines = [Line(speaker="expert", text=found.answer)]
            if ahead:
                title = rules.topic_title(session.plan, ahead.topic_id)
                lead = f"Подробнее об этом будет дальше, в теме «{title}»."
                lines.append(Line(speaker="host", text=lead))
        await self.speech.voice_lines(lines, session.hosts)
        if route == "missing":
            await self._to_owner(session, item.topic_id, topic, text)

        with self.store.tx():
            session = self.store.get(Session, session_id)
            if scene:
                rules.insert_after(session.plan, item_id, [scene])
                self.store.save(session)
        later = ahead and {
            "topic_id": ahead.topic_id,
            "title": rules.topic_title(session.plan, ahead.topic_id),
            "item_id": ahead.id,
        }
        return {
            "route": route,
            "lines": lines,
            "source": source,
            "later": later,
            "plan": session.plan,
        }

    @staticmethod
    def _route(
        plan: Plan, item_id: str, sources: list[Source]
    ) -> tuple[Route, Source | None, Item | None]:
        """Первый источник, который есть в уроке; если таких нет — просто первый."""
        for source in sources:
            route, ahead = rules.choose_route(plan, item_id, source.section_id)
            if route != "insert":
                return route, source, ahead
        return ("insert", sources[0], None) if sources else ("missing", None, None)

    async def _to_owner(self, session: Session, topic_id: str, topic: str, text: str) -> None:
        """Записать вопрос владельцу, одинаковые по смыслу склеить."""
        known = [q for q in self.store.all(Question, session.course_id) if q.status == "open"]
        same = next((q.id for q in known if q.text.lower() == text.lower()), None)
        if same is None:
            try:
                number = await self.teacher.same_question(text, [q.text for q in known])
            except AppError:  # лучше два похожих вопроса, чем один потерянный
                number = None
            same = known[number].id if number is not None else None
        with self.store.tx():
            question = self.store.get(Question, same) if same else None
            if question is None or question.status != "open":  # пока думали, на него ответили
                question = Question(
                    id=new_id(),
                    course_id=session.course_id,
                    text=text,
                    variants=[text],
                    topic_id=topic_id,
                    topic_title=topic,
                )
            else:
                question.count += 1
                if text not in question.variants:
                    question.variants.append(text)
            question.asks.append(Ask(session_id=session.id, text=text))
            self.store.save(question)
            fresh = self.store.get(Session, session.id)
            if all(q.id != question.id for q in fresh.questions):
                fresh.questions.append(SessionQuestion(id=question.id, text=text))
                self.store.save(fresh)

    def tell_now(self, session_id: str, topic_id: str, item_id: str) -> dict[str, Any]:
        with self.store.tx():
            session = self.store.get(Session, session_id)
            recap = session.recaps.get(topic_id)
            if recap is None:
                raise AppError("Такой темы нет в плане урока", 404)
            next_id = rules.tell_now(session.plan, topic_id, item_id, recap)
            self.store.save(session)
        return {"plan": session.plan, "next_item_id": next_id}

    async def answer_quiz(
        self,
        session_id: str,
        quiz_id: str,
        choice: int | None = None,
        text: str | None = None,
        skip: bool = False,
    ) -> dict[str, Any]:
        session = self.store.get(Session, session_id)
        quiz, key = rules.open_quiz(session, quiz_id)
        if skip:
            with self.store.tx():
                session = self.store.get(Session, session_id)
                rules.skip_quiz(session, quiz_id)
                self.store.save(session)
            return self._quiz_result(session, None, [], None, done=True)
        if quiz.mode == "choice":
            if choice is None:
                raise AppError("Выберите вариант ответа", 422)
            with self.store.tx():
                session = self.store.get(Session, session_id)
                correct, lines, source = rules.answer_choice(session, quiz_id, choice)
                self.store.save(session)
            return self._quiz_result(session, correct, lines, source, done=True)
        if not text:
            raise AppError("Напишите или скажите, как вы поступите", 422)
        return await self._situation(session, quiz, key, text)

    async def _situation(
        self, session: Session, quiz: Quiz, key: QuizKey, text: str
    ) -> dict[str, Any]:
        sections = self.store.get(Course, session.course_id).sections
        section = next((s for s in sections if s.id == quiz.topic_id), sections[0])
        first = bool(key.twist)
        correct: bool | None = None
        if first:
            talk = await self.teacher.discuss(section, quiz.question, text)
            lines = [*talk, *key.twist, Line(speaker="host", text=key.twist_question)]
        else:
            correct, comment = await self.teacher.mark(section, quiz.question, text)
            lines = [comment]
        await self.speech.voice_lines(lines, session.hosts)
        with self.store.tx():
            session = self.store.get(Session, session.id)
            change = rules.twist_situation if first else rules.finish_situation
            change(session, quiz.id)
            self.store.save(session)
        return self._quiz_result(
            session, correct, lines, None if first else key.source, done=not first
        )

    @staticmethod
    def _quiz_result(
        session: Session,
        correct: bool | None,
        lines: list[Line],
        source: Source | None,
        done: bool,
    ) -> dict[str, Any]:
        return {
            "correct": correct,
            "lines": lines,
            "source": source,
            "plan": session.plan,
            "done": done,
        }

    # --- владелец ---

    def questions(self, course_id: str) -> list[Question]:
        self.store.get(Course, course_id)
        return sorted(self.store.all(Question, course_id), key=lambda q: (-q.count, q.status))

    async def draft(self, question_id: str, notes: str) -> dict[str, str | None]:
        question = self.store.get(Question, question_id)
        if question.status != "open":
            raise AppError("На этот вопрос уже ответили", 409)
        may_ask = not question.follow_up_used
        text, follow_up = await self.teacher.draft(question.text, notes, may_ask)
        if follow_up:
            with self.store.tx():
                question = self.store.get(Question, question_id)
                question.follow_up_used = True  # уточняем не больше одного раза
                self.store.save(question)
        return {"text": text, "follow_up": follow_up}

    async def approve(self, question_id: str, title: str, text: str) -> Question:
        question = self.store.get(Question, question_id)
        course = self.store.get(Course, question.course_id)
        base = await self._answer_scene(question, title, text, course.hosts)
        base.visual = await self.teacher.visual(title, text)
        # у сессии могут быть другие ведущие, поэтому озвучиваем сцену под каждую пару
        scenes: dict[str, Scene] = {}
        for ask in question.asks:
            if ask.session_id not in scenes:
                hosts = self.store.get(Session, ask.session_id).hosts
                scene = await self._answer_scene(question, title, text, hosts)
                scenes[ask.session_id] = scene.model_copy(update={"visual": base.visual})

        with self.store.tx():
            question = self.store.get(Question, question_id)
            if question.status != "open":
                raise AppError("На этот вопрос уже ответили", 409)
            course = self.store.get(Course, question.course_id)
            if course.plan is None:
                raise AppError("У курса ещё нет плана", 409)
            section = Section(id=f"s{len(course.sections) + 1}", title=title, text=text)
            course.sections.append(section)
            course.changes.append(
                Change(at=now(), text=f"добавлен раздел «{title}» по вопросу «{question.text}»")
            )
            rules.add_answer(course.plan, self._placed(base, section))
            self.store.save(course)
            asked: dict[str, str] = {}
            for ask in question.asks:
                asked.setdefault(ask.session_id, ask.text)
            for session_id, asked_text in asked.items():
                session = self.store.get(Session, session_id)
                scene = self._placed(scenes.get(session_id, base), section)
                rules.add_answer(session.plan, scene, session.cursor.item_id)
                session.notices.append(
                    Notice(id=question.id, question=asked_text, item_id=scene.id)
                )
                for asked_question in session.questions:
                    if asked_question.id == question.id:
                        asked_question.status = "answered"
                self.store.save(session)
            question.status = "answered"
            self.store.save(question)
        return question

    async def _answer_scene(
        self, question: Question, title: str, text: str, hosts: list[Host]
    ) -> Scene:
        asked = question.text.rstrip("?!. ")
        lines = [Line(speaker="host", text=f"Частый вопрос: {asked}?")]
        lines += [Line(speaker="expert", text=part) for part in split_lines(text)]
        await self.speech.voice_lines(lines, hosts)
        return Scene(
            id=f"answer-{question.id}",
            kind="answer",
            topic_id=question.topic_id,
            title=title,
            bullets=[split_lines(text)[0]],
            lines=lines,
            duration=round(sum(line.duration for line in lines), 2),
        )

    @staticmethod
    def _placed(scene: Scene, section: Section) -> Scene:
        source = Source(section_id=section.id, title=section.title, quote=section.text)
        return scene.model_copy(deep=True, update={"source": source})
