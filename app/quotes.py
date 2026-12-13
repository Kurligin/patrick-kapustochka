"""Дословная проверка цитаты: с точностью до пробелов и регистра."""

import re

MIN_QUOTE_CHARS = 12  # короче — не доказательство, а случайное совпадение
WORD = re.compile(r"\w+")


def find_quote(text: str, quote: str) -> str | None:
    """Вернуть цитату так, как она стоит в тексте, или None."""
    words = quote.strip(" \t\r\n«»\"'“”„.,;:…").split()
    if len(" ".join(words)) < MIN_QUOTE_CHARS:
        return None
    pattern = r"(?<!\w)" + r"\s+".join(re.escape(word) for word in words) + r"(?!\w)[.!?]?"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(0) if match else None


def stems(text: str) -> set[str]:
    """Грубые основы слов: хватает, чтобы сравнить темы без словаря."""
    return {word[:5] for word in WORD.findall(text.lower()) if len(word) > 3}


def closest_sentence(text: str, sample: str) -> str:
    """Предложение раздела, которое ближе всего к образцу."""
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]
    target = stems(sample)
    return max(sentences, key=lambda s: len(stems(s) & target), default=text.strip())
