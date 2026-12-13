"""Сравнение сроков и чисел между разделами. Модель в числах ошибается, поэтому считает код."""

import re

from app.models import Section, Source
from app.quotes import WORD, stems

NUMBERS = [
    ("одиннадцат", 11),
    ("двенадцат", 12),
    ("тринадцат", 13),
    ("четырнадцат", 14),
    ("пятнадцат", 15),
    ("двадцат", 20),
    ("тридцат", 30),
    ("сорок", 40),
    ("шестьдесят", 60),
    ("девяност", 90),
    ("один", 1),
    ("одн", 1),
    ("дву", 2),
    ("два", 2),
    ("две", 2),
    ("тр", 3),
    ("четыр", 4),
    ("пят", 5),
    ("шест", 6),
    ("сем", 7),
    ("восем", 8),
    ("восьм", 8),
    ("девят", 9),
    ("десят", 10),
]
NUMBER_WORD = re.compile(
    r"^(одиннадцат|двенадцат|тринадцат|четырнадцат|пятнадцат|двадцат|тридцат|девяност)(ь|и|ью|о|а)$"
    r"|^(сорока?|шестьдесят|шестидесяти)$"
    r"|^(один|одного|одному|одним|одна|одной|одну|одно|два|две|двух|двум|двумя)$"
    r"|^(три|трёх|трех|трём|трем|тремя|четыре|четырёх|четырех|четырём|четырем)$"
    r"|^(пят|шест|сем|девят|десят)(ь|и|ью)$|^(восемь|восьми|восемью)$"
)
UNITS = ("дн", "ден", "недел", "месяц", "час", "минут", "год", "лет", "процент", "рубл", "раз")
SAME_UNIT = {"ден": "дн", "лет": "год"}
NOISE = {"рабоч", "кален", "поздн", "течен", "после"}


def _number(word: str) -> int | None:
    if word.isdigit():
        return int(word)
    if word == "шестидесяти":
        return 60
    if not NUMBER_WORD.match(word):
        return None
    return next(value for prefix, value in NUMBERS if word.startswith(prefix))


def amounts(text: str) -> set[tuple[int, str]]:
    """Числа с единицами: «за 14 календарных дней» -> {(14, "дн")}."""
    words = WORD.findall(text.lower())
    found: set[tuple[int, str]] = set()
    for index, word in enumerate(words):
        number = _number(word)
        if number is None:
            continue
        for near in words[index + 1 : index + 3]:
            unit = next((u for u in UNITS if near.startswith(u)), None)
            if unit:
                found.add((number, SAME_UNIT.get(unit, unit)))
                break
    return found


def amount_phrase(text: str) -> str | None:
    """Первый срок или число дословно: «за 14 календарных дней» -> «14 календарных дней»."""
    words = list(WORD.finditer(text))
    for index, word in enumerate(words):
        if _number(word.group().lower()) is None:
            continue
        for near in words[index + 1 : index + 3]:
            if near.group().lower().startswith(UNITS):
                return text[word.start() : near.end()]
    return None


def with_amount(sentence: str, amount: str) -> str | None:
    """Сменить в предложении только срок. None — если так испортится падеж."""
    old = amount_phrase(sentence)
    if not old:
        return None
    (number, *unit), (new_number, *new_unit) = old.split(), amount.split()
    if unit != new_unit or not (number.isdigit() and new_number.isdigit()):
        return None
    return sentence.replace(old, amount, 1)


def subject(text: str) -> set[str]:
    words = [w for w in WORD.findall(text.lower()) if _number(w) is None]
    return {s for s in stems(" ".join(words)) if s not in NOISE and not s.startswith(UNITS)}


def same_subject(first: str, second: str) -> bool:
    a, b = subject(first), subject(second)
    common = len(a & b)
    return common >= 2 and common >= 0.6 * min(len(a), len(b))


def amounts_differ(first: str, second: str) -> bool:
    """Единицы общие, а числа при них ни разу не совпали."""
    a, b = amounts(first), amounts(second)
    return bool({unit for _, unit in a} & {unit for _, unit in b}) and not a & b


def numeric_conflicts(sections: list[Section]) -> list[tuple[Source, Source]]:
    facts = [
        Source(section_id=section.id, title=section.title, quote=sentence.strip())
        for section in sections
        for sentence in re.split(r"(?<=[.!?;])\s+|\n+", section.text)
        if amounts(sentence)
    ]
    return [
        (first, second)
        for index, first in enumerate(facts)
        for second in facts[index + 1 :]
        if first.section_id != second.section_id
        and amounts_differ(first.quote, second.quote)
        and same_subject(first.quote, second.quote)
    ]
