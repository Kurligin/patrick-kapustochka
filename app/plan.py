"""Правила перестройки плана. Чистые функции: решает код, модель сюда не ходит."""

from app.errors import AppError
from app.models import Item, Line, Plan, Quiz, QuizKey, Route, Scene, Session, Source

EXPLAIN = "-explain"


def index_of(plan: Plan, item_id: str) -> int:
    for index, item in enumerate(plan.items):
        if item.id == item_id:
            return index
    raise AppError("Такой сцены или вопроса нет в плане урока", 404)


def is_content(item: Item) -> bool:
    return isinstance(item, Scene) and item.kind != "recap"


def topic_title(plan: Plan, topic_id: str) -> str:
    return next((topic.title for topic in plan.topics if topic.id == topic_id), "")


def choose_route(plan: Plan, item_id: str, section_id: str | None) -> tuple[Route, Item | None]:
    """Путь ответа и, для темы впереди, сцена, с которой она начнётся."""
    current = index_of(plan, item_id)
    if section_id is None:
        return "missing", None
    here = plan.items[current].topic_id
    # итог на старом месте значит, что тему уже рассказали раньше срока
    told = any(item.id == f"{section_id}-recap" for item in plan.items)
    if section_id == here or told:
        return "now", None
    for index, item in enumerate(plan.items):
        covers = item.topic_id == section_id or (
            isinstance(item, Scene) and item.source and item.source.section_id == section_id
        )
        if is_content(item) and covers:
            return ("now", None) if index <= current or item.topic_id == here else ("later", item)
    return "insert", None


def insert_after(plan: Plan, item_id: str, items: list[Item]) -> None:
    position = index_of(plan, item_id) + 1
    plan.items[position:position] = items
    plan.version += 1


def tell_now(plan: Plan, topic_id: str, item_id: str, recap: Line) -> str:
    """Перенести сцены темы сразу после текущей, на старом месте оставить краткий итог."""
    current = index_of(plan, item_id)
    if not topic_title(plan, topic_id):
        raise AppError("Такой темы нет в плане урока", 404)
    if plan.items[current].topic_id == topic_id:
        raise AppError("Эта тема идёт прямо сейчас", 409)
    ahead = plan.items[current + 1 :]
    moved = [item for item in ahead if is_content(item) and item.topic_id == topic_id]
    if not moved:
        raise AppError("Эта тема уже прозвучала", 409)
    if ahead[: len(moved)] == moved:  # тема и так следующая, в том числе при повторном нажатии
        return moved[0].id

    rest: list[Item] = []
    has_recap = any(isinstance(i, Scene) and i.id == f"{topic_id}-recap" for i in plan.items)
    for item in ahead:
        if item not in moved:
            rest.append(item)
        elif item is moved[0] and not has_recap:
            rest.append(
                Scene(
                    id=f"{topic_id}-recap",
                    kind="recap",
                    topic_id=topic_id,
                    title=f"Коротко: {topic_title(plan, topic_id)}",
                    bullets=moved[0].bullets[:1],
                    visual=moved[0].visual,
                    source=moved[0].source,
                    lines=[recap],
                    duration=recap.duration,
                    status="covered",
                )
            )
    plan.items = [*plan.items[: current + 1], *moved, *rest]
    plan.version += 1
    return moved[0].id


def add_answer(plan: Plan, scene: Scene, cursor_item_id: str | None = None) -> None:
    """Сцена с утверждённым ответом: в конец своей темы, но не раньше текущего места ученика."""
    current = index_of(plan, cursor_item_id) if cursor_item_id else -1
    in_topic = [
        index
        for index, item in enumerate(plan.items)
        if is_content(item) and item.kind != "insert" and item.topic_id == scene.topic_id
    ]
    position = max(in_topic[-1] if in_topic else len(plan.items) - 1, current) + 1
    if plan.items[position - 1].id.endswith(EXPLAIN):
        position += 1  # повторный вопрос должен идти сразу за объяснением
    plan.items.insert(position, scene)
    plan.version += 1


def replace_topic(plan: Plan, topic_id: str, items: list[Item]) -> None:
    """Новые сцены и вопрос темы на прежнем месте. Утверждённые ответы в теме сохраняем."""
    old = [item for item in plan.items if item.topic_id == topic_id]
    answers = [item for item in old if isinstance(item, Scene) and item.kind == "answer"]
    position = plan.items.index(old[0]) if old else len(plan.items)
    scenes = [item for item in items if isinstance(item, Scene)]
    quizzes = [item for item in items if isinstance(item, Quiz)]
    rest = [item for item in plan.items if item.topic_id != topic_id]
    plan.items = [*rest[:position], *scenes, *answers, *quizzes, *rest[position:]]
    plan.version += 1


def only_topics(plan: Plan, topic_ids: set[str]) -> Plan:
    """План для ученика: только выбранные темы."""
    return Plan(
        version=plan.version,
        topics=[topic for topic in plan.topics if topic.id in topic_ids],
        items=[item for item in plan.items if item.topic_id in topic_ids],
    )


def open_quiz(session: Session, quiz_id: str) -> tuple[Quiz, QuizKey]:
    item = session.plan.items[index_of(session.plan, quiz_id)]
    key = session.keys.get(quiz_id)
    if not isinstance(item, Quiz) or key is None:
        raise AppError("Это не вопрос, а сцена", 400)
    if item.status != "todo":
        raise AppError("На этот вопрос ответ уже принят", 409)
    return item, key


def skip_quiz(session: Session, quiz_id: str) -> None:
    """Пропустить вопрос; первый раз он вернётся в конце урока."""
    quiz, key = open_quiz(session, quiz_id)
    if not key.returned:
        again = quiz.model_copy(deep=True, update={"id": f"{quiz_id}-again"})
        session.plan.items.append(again)
        session.keys[again.id] = key.model_copy(deep=True, update={"returned": True})
    quiz.status = "skipped"
    session.plan.version += 1


def answer_choice(
    session: Session, quiz_id: str, choice: int
) -> tuple[bool, list[Line], Source | None]:
    quiz, key = open_quiz(session, quiz_id)
    if not 0 <= choice < len(quiz.options):
        raise AppError("Такого варианта ответа нет", 422)
    quiz.status = "done"
    session.plan.version += 1
    if choice == key.correct:
        return True, key.right, key.source
    if key.retry:
        scene = key.retry.scene.model_copy(deep=True, update={"id": f"{quiz_id}{EXPLAIN}"})
        repeat = key.retry.quiz.model_copy(deep=True, update={"id": f"{quiz_id}-retry"})
        session.keys[repeat.id] = key.retry.key
        insert_after(session.plan, quiz_id, [scene, repeat])
    return False, key.wrong, key.source


def twist_situation(session: Session, quiz_id: str) -> None:
    """Первый ответ разобран: вводная изменилась, вопрос ждёт второго решения."""
    quiz, key = open_quiz(session, quiz_id)
    if not key.twist:
        raise AppError("Вводная уже изменилась, ответьте на новый вопрос", 409)
    quiz.question = " ".join([*(line.text for line in key.twist), key.twist_question])
    key.twist = []
    session.plan.version += 1


def finish_situation(session: Session, quiz_id: str) -> None:
    quiz, key = open_quiz(session, quiz_id)
    if key.twist:
        raise AppError("Сначала ответьте на исходный вопрос", 409)
    quiz.status = "done"
    session.plan.version += 1
