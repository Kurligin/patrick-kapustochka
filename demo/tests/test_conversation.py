import pytest
from studio.lesson import start, turn


def run(*texts):
    s = start()
    for t in texts:
        s = turn(s, t)
    return s


@pytest.mark.parametrize(
    "text",
    [
        "Почему нельзя перенести быструю доставку?",
        "Где написано про быструю доставку?",
        "Можно ли перенести дату при быстрой доставке?",
    ],
)
def test_ask_about_rule_not_an_answer(text):
    s = run(text)
    assert "fast" in s["lines"] and not s["errors"] and not s["pending"]
    assert s["fact"] == "regular"


def test_comparing_is_not_a_correction():
    s = run("Чем отличается быстрая доставка от обычной?")
    assert "compare" in s["lines"] and not s["errors"] and not s["pending"]


def test_deictic_yes_returns_after_hypothesis():
    s = run("Допустим, указана услуга быстрой доставки", "Да")
    assert not s["changes"] and not s["branch"] and s["fact"] == "regular"
    assert run("Допустим, указана услуга быстрой доставки", "Применить к заказу")["fact"] == "fast"


def test_confirm_only_for_the_exact_proposal():
    s = run("В карточке доставка по клику", "Да, ошибся, на самом деле в заказе быстрая доставка")
    assert s["pending"] == "fast" and s["fact"] == "regular"
    assert run("В заказе быстрая", "Да, это просто пример")["branch"] == "fast"
    assert run("В заказе быстрая", "Да, но ничего не меняй")["fact"] == "regular"
    assert run("В заказе быстрая", "Да, я не уверен")["fact"] == "regular"
    assert run("В заказе быстрая", "это вопрос, а не исправление")["fact"] == "regular"


def test_resume_preserves_exact_task_and_reasons():
    s = run("В данных заказа", "Нельзя", "А если доставка по клику?", "Вернуться к заказу")
    assert s["ask"] == "fastWhy" and "fast" in s["lines"]
    s = run("в заказе быстрая", "да", "проверю даты", "Откуда это следует?")
    assert s["ask"] == "regularWhy" and "button" in s["lines"]


def test_ambiguous_information_is_not_resolved_by_guessing():
    assert run("Не знаю, какой тип доставки")["ask"] == "clarify"
    assert run("Я не знаю, курьер быстро едет или это услуга")["ask"] == "clarify"
    assert run("В заказе написано экспресс")["ask"] == "clarify"
    assert run("А если доставка быстрая?", "Не знаю, какой тип доставки")["ask"] == "clarify"
    assert run("Доставка быстрая?", "Не знаю", "Просто водитель спешит")["ask"] == "buttonCase"
    assert run("А если доставка быстрая?", "Там указана именно эта услуга")["ask"] == "confirm"


def test_free_answer_includes_reason_and_action():
    assert (
        run(
            "в заказе быстрая",
            "да",
            "Проверю доступные даты, ведь быстро едет курьер, услуга обычная",
        )["ask"]
        == "done"
    )
    assert run("В данных заказа", "Нельзя, так как это услуга быстрой доставки")["ask"] == "done"
    assert run("В данных заказа", "Нельзя, потому что курьер уже рядом")["ask"] == "fastWhy"
    assert run("В данных заказа", "Я не откажу клиенту, проверю доступные даты")["ask"] != "done"
    assert run("В данных заказа", "Нельзя, это название услуги", "Напомни правило")["ask"] == "done"


def test_no_phantom_grades_before_asking():
    s = turn(start(), "я бы открыл заказ", at="intro")
    assert not s["passed"] and not s["errors"] and s["ask"] == "buttonCase"
    s = turn(start(), "Я бы пообещал завтра", at="intro")
    assert not s["errors"] and "noPromise" in s["lines"]


def test_commonly_heard_delivery_phrases():
    assert "speed" in run("А если доставка быстрая?", "Просто курьер уже под домом")["lines"]
    assert "missing" in run("А если у меня нет такой кнопочки?")["lines"]
    assert "example" in run("Можно пример из практики?")["lines"]
    assert "unknown" in run("Могу поменять адрес, если доставка обычная?")["lines"]


def test_spoken_labels_are_equivalent_to_buttons_and_preserve_negation():
    assert run("В данных заказа.")["ask"] == "fastCase"
    assert run("Доставка быстрая.", "Это именно услуга.", "Только пример.")["ask"] == "return"
    assert run("В этом заказе быстрая доставка", "Не исправляй!")["fact"] == "regular"
    assert run("Я ошибся. В этом заказе не обычная, а быстрая доставка.")["pending"] == "fast"
    assert run("Не услуга «Быстрая», а просто высокая скорость")["fact"] == "regular"
    assert (
        run("В карточке написано быстрая доставка", "Верно, это другой пример")["branch"] == "fast"
    )


def test_negative_or_contradictory_answers_do_not_pass():
    assert (
        run("В данных заказа", "Нельзя", "Это не название услуги, дело в скорости")["ask"] != "done"
    )
    assert run("В данных заказа", "Нельзя", "Услуга тут ни при чем")["ask"] != "done"
    assert run("В заказе быстрая", "Да", "Проверю даты", "Это не обычная доставка")["ask"] != "done"
    assert (
        run("В заказе быстрая", "Да", "Не буду проверять доступные даты, ведь доставка обычная")[
            "ask"
        ]
        != "done"
    )
    assert run("Кнопки нет", "Не надо звонить в поддержку")["ask"] != "fastCase"
    assert run("В данных заказа", "Можем поменять дату, так как это услуга")["ask"] != "done"


def test_ambiguity_after_a_correction_is_not_another_fact():
    assert (
        run("В заказе быстрая", "Да", "А если доставка быстрая?", "Курьер едет быстро")["pending"]
        == "regular"
    )
    assert (
        run("А если доставка быстрая?", "Я не знаю, курьер быстро едет или название услуги")["ask"]
        == "clarify"
    )
    assert run("А если доставка быстрая?", "Не знаю название услуги")["ask"] == "clarify"
    assert run("А если доставка быстрая?", "Это служба экспресс-доставки")["ask"] == "clarify"


@pytest.mark.parametrize(
    "reply",
    [
        "Нужно исправлять?",
        "А что значит применить?",
        "Не применяй",
        "Не подтверждаю",
        "Не нужно менять",
        "Я не хочу исправлять",
        "Можно ли исправить этот заказ?",
        "Нет, в этом заказе всё по-старому",
        "Наверное, нет",
    ],
)
def test_ask_or_negation_doesnt_authorize_change(reply):
    s = run("В карточке написано быстрая доставка", reply)
    assert s["fact"] == "regular" and not s["changes"]
    s = run("Допустим, в заказе быстрая доставка", reply)
    assert s["fact"] == "regular" and not s["changes"]


def test_approved_changes_use_explicit_consent():
    for reply in [
        "Да",
        "Исправьте заказ, пожалуйста",
        "Это наш заказ",
        "Всё верно, меняем",
        "Примени к заказу",
    ]:
        assert run("В заказе быстрая доставка", reply)["fact"] == "fast", reply
