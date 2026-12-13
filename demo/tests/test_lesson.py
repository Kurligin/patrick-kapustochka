import pytest
from studio.lesson import start, turn


def run(*texts):
    s = start()
    for t in texts:
        s = turn(s, t)
    return s


@pytest.mark.parametrize(
    "q",
    [
        "А если доставка быстрая?",
        "Стоп! Тут быстрая доставка",
        "А у нас быстро привезут",
        "Клиент сказал «быстрая»",
        "экспресс?",
    ],
)
def test_ambiguous_is_not_a_fact(q):
    s = run(q)
    assert (s["fact"], s["ask"], s["route"]) == ("regular", "clarify", "button")
    assert run(q, "Не могу сказать")["ask"] == "clarify"
    assert not run(q, "Не знаю")["errors"]


@pytest.mark.parametrize(
    "q",
    [
        "Стоп. В заказе написано: «Быстрая доставка»",
        "Я ошибся, подключена услуга быстрой доставки",
        "А если доставка быстрая?|В этом. Тут так и написано",
        "Клиент сказал быстрая|Название услуги",
    ],
)
def test_real_correction_replaces_future(q):
    s = run(*q.split("|"))
    assert s["ask"] == "confirm" and s["fact"] == "regular"
    s = turn(s, "Да, исправь")
    assert s["fact"] == "fast" and s["route"] == "contrast" and s["ask"] == "regularCase"
    assert s["lines"][0] == "retract" and "button" not in s["lines"]
    assert s["changes"][-1] == ["regular", "fast"]
    assert turn(s, "Объясни проще")["ask"] == "regularCase"


def test_branch_returns_to_original():
    s = run("Что если это услуга «Быстрая доставка»?")
    assert s["fact"] == "regular" and s["branch"] == "fast" and s["ask"] == "return"
    s = turn(s, "Вернёмся к заказу")
    assert not s["branch"] and s["ask"] == "buttonCase" and "button" in s["lines"]
    assert not s["changes"]
    assert run("быстрая?", "услуга", "это другой пример")["ask"] == "return"


@pytest.mark.parametrize(
    "q",
    [
        "Не быстрая, обычная",
        "Курьер просто быстро едет",
        "Просто водитель уже рядом",
        "Это не услуга, он мчит",
    ],
)
def test_speed_is_not_service(q):
    s = run("А если быстрая?", q)
    assert s["fact"] == "regular" and s["ask"] == "buttonCase" and "speed" in s["lines"]


def test_missing_source_and_absent_button():
    s = run("Как вернуть товар?")
    assert "unknown" in s["lines"] and not s["errors"]
    for answer in ["Написать в поддержку", "Дождаться звонка курьера"]:
        s = run("Кнопки нет", answer)
        assert not s["errors"] and s["ask"] == "fastCase"
    assert "unknown" in run("А если быстрая доставка из Китая?")["lines"]


def test_action_without_reason_does_not_pass():
    s = run("В заказе услуга быстрая", "да")
    s = turn(s, "Перенести нельзя")
    assert s["errors"] and s["ask"] == "regularCase"
    s = turn(s, "Проверить даты")
    assert s["ask"] == "regularWhy"
    s = turn(s, "потому что курьер уже рядом")
    assert s["ask"] == "regularWhy"
    s = turn(s, "Здесь услуга обычная, скорость не важна")
    assert s["ask"] == "done"
    assert (
        run("в заказе быстрая", "да", "проверю даты, потому что доставка обычная")["ask"] == "done"
    )


def test_other_exception_and_correction_back():
    s = run("В этом заказе Доставка по клику", "Да")
    assert s["fact"] == "click" and "click" in s["lines"]
    assert turn(s, "Что если нет кнопки?")["ask"] == "regularCase"
    assert run("В заказе быстрая", "да", "Я ошибся, там обычная", "да")["fact"] == "regular"


def test_no_intervention_also_leads_to_transfer():
    s = run("В заказах, данные доставки")
    assert s["ask"] == "fastCase"
    s = turn(s, "Нельзя")
    assert s["ask"] == "fastWhy"
    assert turn(s, "Это название услуги")["ask"] == "done"
