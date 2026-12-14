"""Определение пола пациента по ФИО для варианта `sp12`.

Используется готовая морфологическая библиотека pymorphy3: у имён в словаре
есть граммема `Name` и род (`masc`/`femn`). Отчество надёжнее имени, поэтому
сначала проверяются его окончания (`-вич`/`-ич` — мужчина, `-вна`/`-чна` —
женщина). Если пол определить нельзя (например, «Саша» без отчества),
возвращается `None` — вопросы «Женщинам» остаются, чтобы не скрыть их
ошибочно.
"""

from __future__ import annotations

from functools import lru_cache

try:
    import pymorphy3
except ImportError:  # pragma: no cover - библиотека есть в requirements
    pymorphy3 = None


@lru_cache(maxsize=1)
def _analyzer():
    return pymorphy3.MorphAnalyzer() if pymorphy3 is not None else None


def _patronymic_sex(middle_name: str | None) -> str | None:
    value = (middle_name or "").strip().lower().replace("ё", "е")
    if not value:
        return None
    if value.endswith(("вич", "ич")):
        return "male"
    if value.endswith(("вна", "чна")):
        return "female"
    return None


def _first_name_sex(first_name: str | None) -> str | None:
    value = (first_name or "").strip().lower().replace("ё", "е")
    analyzer = _analyzer()
    if not value or analyzer is None:
        return None
    parses = analyzer.parse(value)
    # Сначала именительный падеж единственного числа: у «Александра» без
    # этого можно взять родительный падеж «Александр» и ошибиться.
    nominative = [
        parse
        for parse in parses
        if "Name" in parse.tag and "sing" in parse.tag and "nomn" in parse.tag
    ]
    for pool in (nominative, [parse for parse in parses if "Name" in parse.tag]):
        genders = {parse.tag.gender for parse in pool if parse.tag.gender in {"masc", "femn"}}
        if len(genders) == 1:
            return "male" if "masc" in genders else "female"
        if genders:
            # Имя может быть и мужским, и женским (например, «Валерия» —
            # женское, но словарь видит и мужской родительный) — не гадаем.
            return None
    # Словарь не знает часть новых имён («София»); окончание -ия/-ея надёжно
    # женское. Мужские исключения вроде «Илья» сюда не попадают.
    if value.endswith(("ия", "ея")):
        return "female"
    return None


def infer_patient_sex(
    first_name: str | None,
    middle_name: str | None = None,
) -> str | None:
    """`male` / `female` / `None`, если пол по ФИО не определяется."""
    return _patronymic_sex(middle_name) or _first_name_sex(first_name)
