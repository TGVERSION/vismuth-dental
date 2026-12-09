"""Вариант стоматологической анкеты `sp12` — вкладыш в ф. № 043/у (СП № 12).

Отдельный пакет рядом с `services/dental/`: старый вариант не рефакторится,
поэтому его маршрут, карточка и печать остаются прежними. Выбор варианта
хранится в `questionnaire.dental_form` (снимок в момент создания ссылки).
"""

from .flow import (
    Sp12AnswerError,
    Sp12Answers,
    Sp12ConflictError,
    apply_sp12_answer,
    build_sp12_descriptor,
    editable_steps,
    sp12_answers,
    sp12_patient,
    sp12_route,
)
from .paper_form import build_sp12_paper_form
from .questions import FIRST_STEP, SP12, STEP_DONE
from .summary import build_sp12_summary

__all__ = [
    "FIRST_STEP",
    "SP12",
    "STEP_DONE",
    "Sp12AnswerError",
    "Sp12Answers",
    "Sp12ConflictError",
    "apply_sp12_answer",
    "build_sp12_descriptor",
    "build_sp12_paper_form",
    "build_sp12_summary",
    "editable_steps",
    "sp12_answers",
    "sp12_patient",
    "sp12_route",
]
