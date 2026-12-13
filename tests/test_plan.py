import pytest

from app import plan as rules
from app.errors import AppError
from app.models import Cursor, Line, Plan, QuizKey, Session
from tests.conftest import choice, choice_key, line, scene

RECAP = Line(speaker="host", text="итог", duration=2.0)


def ids(plan: Plan) -> list[str]:
    return [item.id for item in plan.items]


def make_session(plan: Plan) -> Session:
    keys = {i.id: choice_key(i.topic_id) for i in plan.items if i.type == "quiz"}
    return Session(
        id="x",
        course_id="c",
        title="t",
        hosts=[],
        plan=plan,
        cursor=Cursor(item_id=plan.items[0].id),
        keys=keys,
    )


@pytest.mark.parametrize(
    ("current", "section", "route", "ahead"),
    [
        ("s1-a", "s1", "now", None),  # текущая тема
        ("s2-a", "s1", "now", None),  # пройденная
        ("s1-b", "s3", "later", "s3-a"),  # впереди
        ("s1-a", "s4", "insert", None),  # в уроке нет
        ("s1-a", None, "missing", None),
    ],
)
def test_route(plan, current, section, route, ahead):
    got, item = rules.choose_route(plan, current, section)
    assert (got, item and item.id) == (route, ahead)


def test_route_knows_inserted_section(plan):
    extra = scene("ins", "s4", "insert").model_copy(update={"topic_id": "s1"})
    rules.insert_after(plan, "s1-a", [extra])
    for current in ("ins", "s1-b"):
        assert rules.choose_route(plan, current, "s4")[0] == "now"


def test_tell_now_moves_topic_and_leaves_recap(plan):
    assert rules.tell_now(plan, "s3", "s1-a", RECAP) == "s3-a"
    assert ids(plan) == [
        "s1-a", "s3-a", "s3-b", "s1-b", "s1-quiz",
        "s2-a", "s2-b", "s2-quiz", "s3-recap", "s3-quiz",
    ]  # fmt: skip
    recap = plan.items[8]
    assert (recap.kind, recap.status, recap.lines, recap.duration) == (
        "recap",
        "covered",
        [RECAP],
        2.0,
    )
    assert plan.version == 2


def test_tell_now_twice_changes_nothing(plan):
    rules.tell_now(plan, "s3", "s1-a", RECAP)
    before = plan.model_copy(deep=True)
    assert rules.tell_now(plan, "s3", "s1-a", RECAP) == "s3-a"
    assert plan == before


def test_tell_now_two_topics_keeps_single_recap(plan):
    for topic in ("s3", "s2", "s3"):
        rules.tell_now(plan, topic, "s1-a", RECAP)
    assert ids(plan)[:5] == ["s1-a", "s3-a", "s3-b", "s2-a", "s2-b"]
    assert sorted(i for i in ids(plan) if "recap" in i) == ["s2-recap", "s3-recap"]
    assert len(ids(plan)) == len(set(ids(plan))) == 11


def test_tell_now_rejects_current_and_past_topics(plan):
    for topic, current in (("s1", "s1-a"), ("s1", "s2-a")):
        with pytest.raises(AppError):
            rules.tell_now(plan, topic, current, RECAP)


def test_wrong_answer_repeats_once(plan):
    session = make_session(plan)
    correct, _, _ = rules.answer_choice(session, "s1-quiz", 0)
    assert correct is False
    assert ids(plan)[2:5] == ["s1-quiz", "s1-quiz-explain", "s1-quiz-retry"]
    size = len(plan.items)
    assert rules.answer_choice(session, "s1-quiz-retry", 0)[0] is False
    assert len(plan.items) == size  # второй раз не повторяем
    with pytest.raises(AppError):
        rules.answer_choice(session, "s1-quiz", 1)  # ответ уже принят


def test_right_answer_keeps_plan(plan):
    session = make_session(plan)
    size = len(plan.items)
    assert rules.answer_choice(session, "s1-quiz", 1)[0] is True
    assert len(plan.items) == size


def test_bad_choice_leaves_quiz_open(plan):
    session = make_session(plan)
    for wrong in (-1, 3):
        with pytest.raises(AppError):
            rules.answer_choice(session, "s1-quiz", wrong)
    assert plan.items[2].status == "todo"


def test_skipped_quiz_returns_once(plan):
    session = make_session(plan)
    rules.skip_quiz(session, "s1-quiz")
    assert ids(plan)[-1] == "s1-quiz-again"
    assert [plan.items[2].status, plan.items[-1].status] == ["skipped", "todo"]
    size = len(plan.items)
    rules.skip_quiz(session, "s1-quiz-again")
    assert len(plan.items) == size


def test_returned_quiz_still_explains_mistake(plan):
    session = make_session(plan)
    rules.skip_quiz(session, "s1-quiz")
    rules.answer_choice(session, "s1-quiz-again", 0)
    assert ids(plan)[-2:] == ["s1-quiz-again-explain", "s1-quiz-again-retry"]


def test_situation_needs_two_answers(plan):
    plan.items[2] = choice("s1-quiz", "s1").model_copy(update={"mode": "situation"})
    session = make_session(plan)
    session.keys["s1-quiz"] = QuizKey(twist=[line("Вводная.")], twist_question="Теперь?")
    with pytest.raises(AppError):
        rules.finish_situation(session, "s1-quiz")
    rules.twist_situation(session, "s1-quiz")
    assert plan.items[2].question == "Вводная. Теперь?"
    with pytest.raises(AppError):
        rules.twist_situation(session, "s1-quiz")
    rules.finish_situation(session, "s1-quiz")
    assert plan.items[2].status == "done"


def test_answer_does_not_split_explanation_and_retry(plan):
    session = make_session(plan)
    rules.answer_choice(session, "s1-quiz", 0)
    rules.add_answer(plan, scene("answer", "s1", "answer"), "s1-quiz-explain")
    assert ids(plan)[3:6] == ["s1-quiz-explain", "s1-quiz-retry", "answer"]


def test_replace_topic_keeps_place_and_approved_answer(plan):
    rules.add_answer(plan, scene("answer", "s2", "answer"))
    rules.replace_topic(plan, "s2", [scene("new", "s2"), choice("new-quiz", "s2")])
    assert ids(plan) == [
        "s1-a", "s1-b", "s1-quiz", "new", "answer", "new-quiz", "s3-a", "s3-b", "s3-quiz",
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("cursor", "before", "after"),
    [(None, "s1-b", "s1-quiz"), ("s1-a", "s1-b", "s1-quiz"), ("s3-a", "s3-a", "s3-b")],
)
def test_answer_lands_in_topic_but_ahead_of_cursor(plan, cursor, before, after):
    rules.add_answer(plan, scene("answer", "s1", "answer"), cursor)
    position = ids(plan).index("answer")
    assert (ids(plan)[position - 1], ids(plan)[position + 1]) == (before, after)


def test_repeated_question_is_answered_on_the_spot(plan):
    extra = scene("ins", "s4", "insert").model_copy(update={"topic_id": "s1"})
    rules.insert_after(plan, "s1-a", [extra])
    assert rules.choose_route(plan, "s1-a", "s4")[0] == "now"  # вставку ученик уже видел
    rules.tell_now(plan, "s3", "s1-a", RECAP)
    assert rules.choose_route(plan, "s1-a", "s3")[0] == "now"  # тему рассказали раньше срока
