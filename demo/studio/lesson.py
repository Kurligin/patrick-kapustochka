"""One course release. No model is allowed to change a fact, a grade or a quote."""

import re
from copy import deepcopy

from .script import PROMPTS


def start():
    return dict(
        fact="regular",
        route="button",
        ask="buttonCase",
        branch=None,
        pending=None,
        intent=None,
        changes=[],
        history=[],
        errors=[],
        passed=[],
        lines=["intro", "propose", "button", "doubt", "dates", "buttonCase"],
    )


def normalize(text):
    return " ".join(re.sub("[^а-яa-z0-9 ]", " ", text.lower().replace("ё", "е")).split())


def respond(s, *lines, ask=None):
    if ask:
        if ask in ("confirm", "clarify", "return"):
            if s["ask"] not in ("confirm", "clarify", "return"):
                s["resumeAsk"] = s["ask"]
        else:
            s.pop("resumeAsk", None)
        s["ask"] = ask
    s["lines"] = list(lines)
    if s["ask"] != "done" and (not lines or lines[-1] != s["ask"]):
        s["lines"].append(s["ask"])
    return s


def current_rule(s):
    if not s["branch"]:
        if s["ask"] in ("fastCase", "fastWhy"):
            return "fast"
        if s["ask"] in ("regularCase", "regularWhy"):
            return "button"
    fact = s["branch"] or s["fact"]
    if fact != "regular":
        return fact
    return "missing" if s["route"] == "missing" else "button"


def resume(s, *prefix):
    s.update(pending=None, branch=None, intent=None)
    checkpoint = s.pop("resumeAsk", s["ask"])
    if checkpoint in ("fastCase", "fastWhy", "regularWhy"):
        return respond(
            s,
            *prefix,
            "retry" if checkpoint.endswith("Why") else "repeat",
            "fast" if checkpoint.startswith("fast") else "button",
            ask=checkpoint,
        )
    if s["fact"] != "regular":
        return respond(s, *prefix, "backSpecial", s["fact"], ask="regularCase")
    missing = s["route"] == "missing"
    return respond(
        s, *prefix, "back", current_rule(s), ask="missingCase" if missing else "buttonCase"
    )


def apply(s, fact):
    previous = s["fact"]
    if fact == previous:
        return resume(s)
    s["changes"].append([previous, fact])
    s.update(fact=fact, pending=None, branch=None, intent=None, passed=[])
    if fact == "regular":
        s["route"] = "button"
        return respond(s, "restore", "button", "dates", ask="buttonCase")
    s["route"] = "contrast"
    lead = "retract" if previous == "regular" else "correct"
    return respond(s, lead, fact, "distinguish", ask="regularCase")


def propose(s, fact, hypothetical):
    s.update(pending=None, branch=None, intent=None)
    if fact == s["fact"]:
        if s.get("resumeAsk") in ("fastCase", "fastWhy", "regularWhy"):
            return resume(s)
        if fact == "regular":
            return respond(
                s,
                "speed",
                current_rule(s),
                ask="missingCase" if s["route"] == "missing" else "buttonCase",
            )
        return respond(s, "already", fact, ask="regularCase")
    if hypothetical:
        s["branch"] = fact
        return respond(s, "hypothesis", "button" if fact == "regular" else fact, ask="return")
    s["pending"] = fact
    return respond(s, ask="confirm")


def practice(s, text, action):
    """Return None if the utterance cannot be safely scored (it may be a question)."""
    ask = s["ask"]

    def has(pattern):
        return bool(re.search(pattern, text))

    def wrong(line):
        s["errors"].append(line)
        return respond(s, line)

    def right():
        s["passed"].append(ask)

    def finish():
        right()
        return respond(s, "rightRegular" if regular else "rightFast", "close", ask="done")

    if ask in ("done", "confirm", "clarify", "return"):
        return None
    if action == "promise" or (
        has(r"обещ|точно привез|гарантир|привезем завтра")
        and not has(r"не .{0,8}обещ|не гаран|нельзя обещ|без гаран")
    ):
        return wrong("noPromise" if ask != "fastCase" else "wrongFast")
    if has(
        r"не (буду |надо |нужно |будем |хочу )?(провер|звон|откры|смотр|писать|обращ|жда|выбир)|не стоит .{0,14}поддерж"
    ):
        return respond(s, "partial")
    if ask == "missingCase":
        if action in ("support", "call") or has(
            r"поддерж|чат|телеграм|звонка|созвон|с курьером|когда позвонит"
        ):
            right()
            return respond(s, "rightMissing", ask="fastCase")
        return None
    deny = action == "deny" or has(
        r"нельзя|невозмож|не получится|откаж|отказ|не смож|не перенос|не меня|не удастся|недоступ"
    )
    if has("не откаж|не буду отказыв"):
        deny = False
    dates = action == "dates" or has(
        r"(провер|посмотр|уточн|доступн|свободн|выбр|выбер|откр|узна).{0,32}(дат|дн|ден|заказ|кноп|вариант)|дат.{0,15}(провер|доступ|посмотр)|наж[ам]|изменить дату можно"
    )
    if ask == "buttonCase":
        if action == "buttonRight" or has(
            "в заказ|откро.{0,9}заказ|данны.{0,6}доставк|раздел.{0,7}заказ|нажа.{0,6}изменить"
        ):
            right()
            return respond(s, "rightButton", ask="fastCase")
        if action == "profile" or has("профил") or deny:
            return wrong("wrongButton")
        if dates:
            return respond(s, "partial")
        return None
    regular = ask.startswith("regular")
    ordinary = action == "ordinary" or has(
        "обычн|скорость не|не (название|тип|влияет|услуга)|просто (быстр|едет)"
    )
    named = action == "named" or has(
        "названи|так написа|услуг|тип доставк|указан|тариф|исключен|это сервис|быстр.{1,4} доставк"
    )
    if has("не обычн|услуг.{0,15}ни при чем|тип.{0,12}не важен|название.{0,9}не важно"):
        return wrong("wrongWhy")
    reason = ordinary if regular else named and not ordinary
    if ask.endswith("Why"):
        if reason:
            return finish()
        if action or has("рядом|курьер|всегда|никогда|скорост|быстр") or named or ordinary:
            return wrong("wrongWhy")
        return None
    if deny and dates:
        return respond(s, "partial")
    if dates if regular else deny:
        if reason:
            return finish()
        right()
        return respond(s, ask="regularWhy" if regular else "fastWhy")
    if deny if regular else dates:
        return wrong("wrongRegular" if regular else "wrongFast")
    return None


OUTSIDE = r"возврат|верну.{0,9}(деньг|товар)|кита[йя]|из за рубеж|цен[ауые]|стоит|оплат|получател|самовывоз|штраф|компенсац|адрес|другой город|доставк.{0,10}раньше|на день раньше|срок хран|отмен.{0,10}заказ|скидк|промокод|погод|гаранти[яи]|пункт выдач|пвз|кредит|стоимост"


def turn(state, text, hint=None, at=None):
    s = deepcopy(state)
    raw = text.strip()
    if not raw:
        return s
    ask = s["ask"]
    # The next question is often queued but not yet heard. Only assess during the question.
    assessing = at is None or at == ask
    action = (
        next((key for key, label in PROMPTS[ask][1] if normalize(label) == normalize(raw)), None)
        if assessing
        else None
    )
    s["history"] = (s["history"] + [raw])[-40:]
    q = normalize(raw)

    def has(pattern):
        return bool(re.search(pattern, q))

    if action:
        answer = practice(s, q, action)
        if answer:
            return answer
    if has(OUTSIDE):
        return respond(s, "unknown")
    hypothetical = has(
        "а если|что если|а что будет|представ|предполож|допустим|гипот|для пример|друг(ой|ого|ая|ом) (пример|заказ|ситуац)|просто (спрос|пример)|только пример|просто интерес|отдельн.{0,6}пример"
    )
    correction = has(
        "на самом деле|ошиб|поправ|исправ|в этом|именно этот|наш заказ|перепут|не пример|по факту"
    )
    speed = has(
        r"\bобычн|не быстр|не услуга|не названи|\bскорост|едет|мчит|(?:курьер|водител).{0,23}(быстро|рядом|спеш|успел|под домом|тороп|примч|летит)|просто быстр"
    )
    service = has(
        "услуг|в заказе|в карточке|тариф|указан|так (и )?напис|назван|оформлен|тип доставк|подключ|написано|выбран"
    )
    fast = has("быстр")
    if fast and has("не обычн.{0,20}быстр|быстр.{0,12}а не обычн"):
        speed = False
        service = True
    click = has(r"по клику|по клик|доставк.{0,12}клик")
    unsure = has(
        "не знаю|неясно|не могу сказать|без понят|не уверен|не понятно|непонятно как|нет информац|неизвестно"
    )
    # A proposal is not permission. Speech recognition often drops the question mark.
    uncertain = "?" in raw or has(
        r"^(а )?(как|что|надо|нужно|зачем|почему|можно|где|стоит)\b|\bли\b|наверно|может быть"
    )
    denied = has(
        r"\bнет\b|\bне (?:хочу |нужно |следует |буду |будем |надо )?(?:исправ|примен|меня|замен|подтвер|наш|этот|в этом|верно)|неверно"
    )
    yes = not (uncertain or denied) and has(
        r"^да\b|исправ|примен|замен|меняем|в этом|наш заказ|у нас|^этот|\bверно\b|^так и есть|подтверж"
    )
    back = has(
        r"верн[иеу]|назад|\bостав|не меня|не исправ|отмен|как было|не надо|^нет$|продолж|к первому|к исходн"
    )
    # "Yes" means something different after "shall we return?" than after a correction.
    if ask in ("clarify", "confirm", "return") and (
        back or (denied and not (fast or click or speed or hypothetical))
    ):
        return resume(s)
    if ask in ("clarify", "confirm", "return") and unsure:
        return respond(s, "needType")
    if ask == "return" and yes and not (fast or click or speed):
        return apply(s, s["branch"]) if has("примен|исправ|замен|меняем|подтверж") else resume(s)
    if ask == "confirm" and not (
        speed or (click and s["pending"] != "click") or (fast and s["pending"] != "fast")
    ):
        if hypothetical and not correction:
            return propose(s, s["pending"], True)
        if yes:
            return apply(s, s["pending"])
    if (
        has("проще|попроще|для нович|простыми|не понял|не поняла|не понимаю|коротко|еще раз")
        or hint == "simple"
    ):
        return respond(s, "simple")
    if has("разниц|отлич|сравни|сопостав") and (fast or speed or service):
        return respond(s, "compare")
    if (
        has("пример|практике|проиллюстр|аналогию|покажи разницу")
        and not (fast or click or speed or ask == "clarify")
    ) or hint == "example":
        return respond(s, "example", "difference")
    if has(
        "кноп[ко].{0,10}нет|нет.{0,15}кноп|не вижу.{0,10}кноп|пропал.{0,6}кноп|отсутств.{0,8}кноп|без кноп|нет.{0,8}изменить"
    ):
        if s["branch"] or s["pending"] or ask == "clarify":
            return respond(s, current_rule(s) if s["branch"] else "needType")
        if s["fact"] != "regular":
            return respond(s, s["fact"])
        s["route"] = "missing"
        return respond(s, "missing", ask="missingCase")
    if (
        has(
            "почему|обоснуй|источник|откуда|докажи|основани|сомневаюсь|не соглас|справк|подробн|глубже|правило|ссылк|где написано|можно ли"
        )
        or hint == "proof"
    ):
        rule = "click" if click else "fast" if fast and not speed else current_rule(s)
        return respond(s, "proof", rule, "contrast")
    if ask == "clarify":
        if hypothetical and not correction:
            s["intent"] = "example"
        if correction:
            s["intent"] = "correct"
        if not (service or speed or click):
            return respond(s, "needType")
    if (
        unsure
        and (fast or speed or service or click or has("тип|информац"))
        or has("экспресс|срочн")
    ):
        s.update(pending=None, branch=None, intent=None)
        return respond(s, ask="clarify")
    is_question = has(
        r"^(а )?(где|как|куда|когда|можно|зачем|покажи|что делать|что делать если)\b"
    ) or raw.endswith("?")
    if not (is_question or correction or hypothetical or click or ask == "clarify"):
        explicit_answer = has(
            "нельзя|откаж|не получится|тип услуги|провер|посмотр|доступн|обещ|откр|кноп|невозмож|потому|так как"
        ) or ask.endswith("Why")
        if (not fast or explicit_answer) and (not speed or explicit_answer or ask == "missingCase"):
            answer = practice(s, q, None)
            if answer:
                if not assessing:
                    s["passed"], s["errors"] = list(state["passed"]), list(state["errors"])
                if not assessing and answer["ask"] != ask:
                    return respond(s, current_rule(state), ask=ask)
                return answer
    hypothetical = (hypothetical or s["intent"] == "example") and not correction
    if fast and not (service or speed) or hint == "clarify" or (speed and click):
        s.update(pending=None, branch=None, intent=None)
        return respond(s, ask="clarify")
    if speed or click or (service and (fast or ask == "clarify")):
        fact = "regular" if speed else "click" if click else "fast"
        return propose(s, fact, hypothetical)
    if has(
        "как перен|как помен|как измени|перенести дату|где кнопк|что делать|что ответить|как быть|покажи|что скаж|можно ли|как сказать|можно перен|что если завтра|когда можно"
    ) and has("дат|достав|заказ|кнопк|перен|клиент|что делать|как быть"):
        return respond(s, current_rule(s), *(["dates"] if current_rule(s) == "button" else []))
    if ask == "done" and has("повтор|заново"):
        return resume(s)
    return respond(s, "unknown")
