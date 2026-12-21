"""Сценарий анкеты `sp12` без базы данных: маршрут, проверка ответов, шаг.

Модуль чистый, как и `services/dental/flow.py`: получает прежние ответы и ответ
на шаг, возвращает обновлённые ответы и следующий шаг. Сохранение и коммит —
в `services/questionnaire_flow.py`.

Ответы хранятся в `questionnaire.dental_answers` плоской картой `fields`:

    {"variant": "sp12", "version": 1, "fields": {...},
     "completed_steps": [...], "revision": 0}

Ключи `fields` — только из полей маршрутных шагов (и их вложенных уточнений)
плюс `birth_date` из персональной ссылки, который пациент не заполняет.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import BaseModel, ConfigDict, Field as PydanticField, ValidationError

from ..questionnaire_step import StepDescriptor
from .gender import infer_patient_sex
from .questions import (
    BIRTH_DATE_KEY,
    CURRENT_STEPS,
    CURRENT_VERSION,
    FIRST_STEP,
    SP12,
    STEP_ABOUT,
    STEP_ALLERGY,
    STEP_CONFIRM,
    STEP_DONE,
    STEP_PATIENT,
    STEP_REPRESENTATIVE,
    STEP_SEX,
    STEPS,
    Detail,
    Field,
    Step,
    step_field_keys,
    step_title,
)

DEFAULT_MAX_TEXT_LEN = 2000

_DATE_FORMAT = "%Y-%m-%d"


class Sp12AnswerError(ValueError):
    """Ответ не подходит к шагу: текст уходит клиенту как 400."""

    status_code = 400


class Sp12ConflictError(Sp12AnswerError):
    """Шаг/ревизия устарели: клиент перечитывает шаг (409)."""

    status_code = 409


class Sp12Answers(BaseModel):
    """Ответы варианта `sp12`; хранятся в `questionnaire.dental_answers`."""

    model_config = ConfigDict(frozen=True)

    variant: str = SP12
    version: int = 1
    fields: dict[str, Any] = PydanticField(default_factory=dict)
    completed_steps: list[str] = PydanticField(default_factory=list)
    revision: int = 0
    patient_name_known: bool = True
    patient_sex: str | None = None
    general_link: bool = False


def sp12_answers(questionnaire: Any) -> Sp12Answers:
    """Разбирает сохранённый JSON; повреждённые значения не роняют анкету."""
    raw = questionnaire.dental_answers or {}
    if not isinstance(raw, dict):
        return Sp12Answers()
    try:
        answers = Sp12Answers.model_validate({**raw, "variant": SP12})
    except ValidationError:
        fields = {
            key: value
            for key, value in (raw.get("fields") or {}).items()
            if isinstance(value, (str, list))
        }
        completed = [key for key in (raw.get("completed_steps") or []) if isinstance(key, str)]
        try:
            revision = int(raw.get("revision") or 0)
        except (TypeError, ValueError):
            revision = 0
        answers = Sp12Answers(
            fields=fields, completed_steps=completed, revision=revision,
            version=CURRENT_VERSION if raw.get("version") == CURRENT_VERSION else 1,
            patient_name_known=bool(raw.get("patient_name_known", True)),
            patient_sex=raw.get("patient_sex") if raw.get("patient_sex") in {"male", "female"} else None,
            general_link=bool(raw.get("general_link", False)),
        )
    if answers.patient_sex is None:
        # Старые ссылки и общая ссылка: пол могли не сохранить в JSON — тогда
        # определяем по ФИО из шапки анкеты (если оно уже известно).
        inferred = infer_patient_sex(
            getattr(questionnaire, "patient_first_name", None),
            getattr(questionnaire, "patient_middle_name", None),
        )
        if inferred is not None:
            answers = answers.model_copy(update={"patient_sex": inferred})
    return answers


def _is_child_under_15(answers: Sp12Answers) -> bool:
    """Анкету заполняет законный представитель ребёнка до 15 лет."""
    return (
        answers.fields.get("filled_by") == "representative"
        and answers.fields.get("representative_kind") == "child_under_15"
    )


def _women_applicable(answers: Sp12Answers) -> bool:
    """Блок «Женщинам» не нужен мужчинам и детям до 15 лет."""
    return answers.patient_sex != "male" and not _is_child_under_15(answers)


def sp12_route(answers: Sp12Answers) -> list[str]:
    """Фактический маршрут по уже данным ответам (11–15 шагов).

    У общей ссылки ФИО и дата рождения пациента не спрашиваются; пол
    неизвестен, поэтому перед блоком «Женщинам» задаётся короткий вопрос о
    поле (если это не ребёнок). Шаг `sp12_sex` остаётся в маршруте и после
    ответа, чтобы к нему можно было вернуться и исправить пол. ФИО и дату
    рождения для печати врач/регистратура берут из медкарты (персональная
    ссылка) или вписывают в бланк вручную (общая ссылка).
    """
    route = [STEP_ABOUT]
    if answers.version >= CURRENT_VERSION and answers.fields.get("filled_by") == "representative":
        route.append(STEP_REPRESENTATIVE)
    route.extend(["sp12_exam_year", STEP_ALLERGY])
    # Ветка «аллергия» проверяется по ключу поля, а не по ключу шага.
    if answers.fields.get("allergy") in {"yes", "unknown"}:
        route.append("sp12_allergy_reaction")
    route.extend([
        "sp12_dental_history",
        "sp12_lifestyle",
    ])
    if answers.general_link and not _is_child_under_15(answers):
        route.append(STEP_SEX)
    # Мужчинам и детям до 15 лет блок «Женщинам» не показываем.
    if _women_applicable(answers):
        route.append("sp12_women")
    route.append("sp12_meds_1")
    if answers.version < CURRENT_VERSION and answers.fields.get("takes_meds") == "yes":
        route.append("sp12_meds_2")
    route.extend([
        "sp12_heart",
        "sp12_blood",
        "sp12_other",
    ])
    # Общая ссылка: ФИО и дату рождения пациента не спрашиваем (только
    # «Уточните пол»). Шаг добавлен только для персональной ссылки, если
    # в карточке пациента почему-то нет имени.
    if not answers.general_link and not answers.patient_name_known:
        route.append(STEP_PATIENT)
    if answers.version < CURRENT_VERSION:
        route.append(STEP_CONFIRM)
    return route


def steps_for(answers: Sp12Answers) -> dict[str, Step]:
    return CURRENT_STEPS if answers.version >= CURRENT_VERSION else STEPS


def editable_steps(questionnaire: Any, answers: Sp12Answers, current: str | None = None) -> list[str]:
    """Пройденные разделы до текущего — по ним работает «Назад»/навигация."""
    step = current or questionnaire.current_step
    route = sp12_route(answers)
    completed = set(answers.completed_steps)
    if step not in route:
        return [key for key in route if key in completed]
    return [key for key in route[: route.index(step)] if key in completed]


def sp12_patient(questionnaire: Any, answers: Sp12Answers | None = None) -> dict[str, Any]:
    """Шапка пациента для карточки и печати: ФИО из ссылки, дата рождения из ответов."""
    stored = answers if answers is not None else sp12_answers(questionnaire)
    birth_date = stored.fields.get(BIRTH_DATE_KEY)
    return {
        "last_name": questionnaire.patient_last_name or "",
        "first_name": questionnaire.patient_first_name or "",
        "middle_name": questionnaire.patient_middle_name,
        "birth_date": birth_date if isinstance(birth_date, str) else "",
    }


# --- проверка ответа -------------------------------------------------------


def _option_values(field: Field) -> dict[str, str]:
    return {option.value: option.label for option in field.options}


def _detail(option: Any) -> Detail | None:
    return option.detail if option.detail is not None else None


def field_visible(field: Field, fields: dict[str, Any]) -> bool:
    """`visible_if` проверяется по плоской карте ответов; глубже уровня нет."""
    if field.visible_if is None:
        return True
    key, allowed = field.visible_if
    value = fields.get(key)
    if isinstance(value, list):
        return any(item in allowed for item in value)
    if isinstance(value, str):
        return value in allowed
    return False


def _has_value(field: Field, value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return bool(value)
    return True


def _clean_text(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise Sp12AnswerError(f"Поле «{label}»: ожидается текст")
    text = value.strip()
    if len(text) > DEFAULT_MAX_TEXT_LEN:
        raise Sp12AnswerError(
            f"Поле «{label}»: ответ слишком длинный, не более "
            f"{DEFAULT_MAX_TEXT_LEN} символов",
        )
    return text


def _parse_number(field: Field, value: Any) -> str:
    label = field.label
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise Sp12AnswerError(f"Поле «{label}»: введите число")
    raw = str(value).strip().replace(",", ".")
    try:
        number = Decimal(raw)
    except (InvalidOperation, ValueError):
        raise Sp12AnswerError(f"Поле «{label}»: введите число") from None
    if not number.is_finite():
        raise Sp12AnswerError(f"Поле «{label}»: введите число")
    if not field.decimals and number != number.to_integral_value():
        raise Sp12AnswerError(f"Поле «{label}»: введите целое число")
    if field.min is not None and number < Decimal(str(field.min)):
        raise Sp12AnswerError(f"Поле «{label}»: значение не меньше {field.min}")
    if field.max is not None and number > Decimal(str(field.max)):
        raise Sp12AnswerError(f"Поле «{label}»: значение не больше {field.max}")
    normalized = format(number.normalize(), "f")
    return normalized


def _parse_date(field: Field, value: Any, today: date) -> str:
    label = field.label
    if not isinstance(value, str):
        raise Sp12AnswerError(f"Поле «{label}»: дата в формате ГГГГ-ММ-ДД")
    raw = value.strip()
    try:
        parsed = datetime.strptime(raw, _DATE_FORMAT).date()
    except ValueError:
        raise Sp12AnswerError(
            f"Поле «{label}»: дата в формате ГГГГ-ММ-ДД",
        ) from None
    if parsed.strftime(_DATE_FORMAT) != raw:
        raise Sp12AnswerError(f"Поле «{label}»: дата в формате ГГГГ-ММ-ДД")
    if field.key in {"child_weight_date", BIRTH_DATE_KEY} and parsed > today:
        raise Sp12AnswerError(f"Поле «{label}»: дата не может быть в будущем")
    return raw


def _parse_value(field: Field, value: Any, today: date) -> Any:
    label = field.label
    if field.kind == "single":
        if not isinstance(value, str) or value not in _option_values(field):
            if not _has_value(field, value) and field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            if not _has_value(field, value):
                return None
            raise Sp12AnswerError(f"Выберите один из вариантов поля «{label}»")
        return value
    if field.kind == "multi":
        if value is None:
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise Sp12AnswerError(f"Поле «{label}»: ожидается список вариантов")
        allowed = set(_option_values(field))
        unknown = [item for item in value if item not in allowed]
        if unknown:
            raise Sp12AnswerError(
                f"Поле «{label}»: неизвестный вариант «{unknown[0]}»",
            )
        selected = list(dict.fromkeys(value))
        exclusive = {option.value for option in field.options if option.exclusive}
        chosen_exclusive = [item for item in selected if item in exclusive]
        if chosen_exclusive and len(selected) > 1:
            raise Sp12AnswerError(
                "«Ничего из этого нет» нельзя сочетать с другими вариантами",
            )
        if len(chosen_exclusive) > 1:
            raise Sp12AnswerError(
                "«Ничего из этого нет» нельзя сочетать с другими вариантами",
            )
        if not selected:
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        return selected
    if field.kind == "text":
        if value is None:
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        text = _clean_text(value, label)
        if not text:
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        if field.max_length is not None and len(text) > field.max_length:
            raise Sp12AnswerError(
                f"Поле «{label}»: ответ слишком длинный, не более "
                f"{field.max_length} символов",
            )
        return text
    if field.kind == "number":
        if value is None or (isinstance(value, str) and not value.strip()):
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        return _parse_number(field, value)
    if field.kind == "date":
        if value is None or (isinstance(value, str) and not value.strip()):
            if field.required:
                raise Sp12AnswerError(f"Заполните поле «{label}»")
            return None
        return _parse_date(field, value, today)
    raise Sp12AnswerError(f"Поле «{label}»: неподдерживаемый тип ответа")


def _parse_detail(detail: Detail, value: Any) -> Any:
    label = detail.label or detail.placeholder or detail.key
    if value is None:
        return None
    if detail.kind == "text":
        text = _clean_text(value, label)
        return text or None
    if detail.kind == "single":
        if not isinstance(value, str) or value not in {item[0] for item in detail.options}:
            raise Sp12AnswerError(f"Поле «{label}»: выберите вариант")
        return value
    if detail.kind == "multi":
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise Sp12AnswerError(f"Поле «{label}»: ожидается список вариантов")
        allowed = {item[0] for item in detail.options}
        unknown = [item for item in value if item not in allowed]
        if unknown:
            raise Sp12AnswerError(f"Поле «{label}»: неизвестный вариант «{unknown[0]}»")
        selected = list(dict.fromkeys(value))
        return selected or None
    raise Sp12AnswerError(f"Поле «{label}»: неподдерживаемый тип уточнения")


def _validate_step(
    step: Step,
    previous_fields: dict[str, Any],
    submitted: dict[str, Any],
    today: date,
) -> dict[str, Any]:
    """Проверяет ответ шага и возвращает нормализованные поля только этого шага."""
    allowed = set(step_field_keys(step))
    foreign = set(submitted) - allowed
    if foreign:
        raise Sp12AnswerError(
            f"Неизвестное поле для этого шага: {sorted(foreign)[0]}",
        )
    # Снимаем прежние вложенные уточнения этого шага: если пациент вернулся
    # назад и снял вариант, старый текст не должен остаться в ответах и на
    # печати. Заново вписанные уточнения добавятся ниже.
    merged = {
        **{key: value for key, value in previous_fields.items() if key not in allowed},
        **{key: value for key, value in submitted.items() if key in allowed},
    }
    parsed: dict[str, Any] = {}
    for field in step.fields:
        if not field_visible(field, merged):
            continue
        value = _parse_value(field, submitted.get(field.key), today)
        if value is not None:
            parsed[field.key] = value
    for field in step.fields:
        if field.kind not in {"single", "multi"} or not field_visible(field, merged):
            continue
        selected = parsed.get(field.key)
        chosen = [selected] if field.kind == "single" and selected else (selected or [])
        for option in field.options:
            detail = _detail(option)
            if detail is None or option.value not in chosen:
                continue
            value = _parse_detail(detail, submitted.get(detail.key))
            if value is not None:
                parsed[detail.key] = value
    _validate_consistency(step.key, previous_fields, parsed)
    return parsed


def _validate_consistency(
    step_key: str,
    previous_fields: dict[str, Any],
    parsed: dict[str, Any],
) -> None:
    """Связи между полями шага: выбранный пункт должен быть уточнён."""
    def text(value: Any) -> str:
        return value.strip() if isinstance(value, str) else ""

    if step_key == "sp12_allergy":
        allergy = parsed.get("allergy")
        sources = parsed.get("allergy_sources") or []
        if allergy == "yes" and not sources:
            raise Sp12AnswerError(
                "Выберите, на что была аллергия",
            )
        details = {
            "other_drugs": ("allergy_other_drugs", "Какие лекарства"),
            "dental_anesthesia": ("allergy_anesthesia", "Какая анестезия"),
            "antiseptic": ("allergy_antiseptic", "Какой антисептик"),
            "products_other": ("allergy_products", "Что именно"),
        }
        for option, (detail_key, label) in details.items():
            if option in sources and not text(parsed.get(detail_key)):
                raise Sp12AnswerError(f"Уточните: «{label}»")

    if step_key == "sp12_allergy_reaction":
        if previous_fields.get("allergy") == "yes" and not parsed.get("allergy_reaction"):
            raise Sp12AnswerError("Отметьте, как проявлялась аллергия")

    if step_key == "sp12_other":
        if "other" in (parsed.get("other_diseases") or []) and not text(
            parsed.get("other_disease_text"),
        ):
            raise Sp12AnswerError("Уточните, какие ещё заболевания")

    if step_key in {"sp12_meds_1", "sp12_meds_2"}:
        if "antidepressants" in (parsed.get("meds_other") or []) and not text(
            parsed.get("meds_antidepressants_name"),
        ):
            raise Sp12AnswerError("Укажите название антидепрессанта")


def _missing_required(answers: Sp12Answers) -> str | None:
    """Первое обязательное видимое поле без ответа — для финальной проверки."""
    fields = answers.fields
    steps = steps_for(answers)
    for step_key in sp12_route(answers):
        if step_key == STEP_SEX:
            # Пол хранится отдельно от плоской карты ответов и уже проверен.
            continue
        step = steps[step_key]
        for field in step.fields:
            if not field.required or not field_visible(field, fields):
                continue
            if not _has_value(field, fields.get(field.key)):
                return field.label
    return None


def _strip_hidden_fields(fields: dict[str, Any], route: list[str], steps: dict[str, Step]) -> dict[str, Any]:
    """Оставляет только ответы, которые видны в актуальном маршруте.

    При смене ветки (например, «аллергия: нет») уточнения и зависимые поля
    перестают быть видимыми и удаляются, а не остаются в сохранённых ответах.
    """
    kept: dict[str, Any] = {}
    if BIRTH_DATE_KEY in fields:
        kept[BIRTH_DATE_KEY] = fields[BIRTH_DATE_KEY]
    for step_key in route:
        step = steps[step_key]
        for field in step.fields:
            if not field_visible(field, fields):
                continue
            if field.key in fields:
                kept[field.key] = fields[field.key]
            if field.kind not in {"single", "multi"}:
                continue
            selected = fields.get(field.key)
            if field.kind == "single":
                chosen = [selected] if isinstance(selected, str) else []
            else:
                chosen = selected if isinstance(selected, list) else []
            for option in field.options:
                detail = _detail(option)
                if detail is not None and option.value in chosen:
                    if detail.key in fields:
                        kept[detail.key] = fields[detail.key]
    return kept


# --- запись ответа и завершение -------------------------------------------


def apply_sp12_answer(
    questionnaire: Any,
    *,
    step_key: str,
    fields: dict[str, Any] | None = None,
    choice: str | None = None,
    revision: int | None = None,
    skip: bool = False,
    now: datetime | None = None,
) -> Sp12Answers:
    """Проверяет ответ, сохраняет его в модель анкеты и ведёт по маршруту.

    После последнего ответа завершает анкету и собирает `structured`.
    Ошибки — `Sp12AnswerError` (400) и `Sp12ConflictError` (409).
    """
    submitted = dict(fields or {})
    moment = now or datetime.now(timezone.utc)
    today = moment.date()
    if questionnaire.status == "completed":
        raise Sp12ConflictError("Анкета уже заполнена")
    previous = sp12_answers(questionnaire)
    if revision is not None and revision != previous.revision:
        raise Sp12ConflictError(
            "Ответы изменились. Загрузите актуальный шаг и повторите действие.",
        )
    if step_key != questionnaire.current_step:
        raise Sp12ConflictError(f"Expected step {questionnaire.current_step}")

    route = sp12_route(previous)
    if step_key not in route:
        raise Sp12AnswerError("Неизвестный шаг анкеты")

    if choice == "form:back":
        if submitted:
            raise Sp12AnswerError("Возврат не должен содержать ответ")
        index = route.index(step_key)
        if index == 0:
            raise Sp12AnswerError("Предыдущий раздел недоступен")
        answers = previous.model_copy(update={"revision": previous.revision + 1})
        questionnaire.dental_answers = answers.model_dump()
        questionnaire.current_step = route[index - 1]
        return answers
    if skip:
        raise Sp12AnswerError("Пропуск недоступен на этом шаге")
    if choice:
        raise Sp12AnswerError("Действие недоступно на этом шаге")

    steps = steps_for(previous)
    step = steps[step_key]
    parsed = _validate_step(step, previous.fields, submitted, today)
    # Шаг заменяется целиком: снятый выбор не остаётся в ответах или на печати.
    owned_keys = set(step_field_keys(step))
    merged = {
        key: value
        for key, value in previous.fields.items()
        if key not in owned_keys
    }
    merged.update(parsed)
    name_known = previous.patient_name_known
    patient_sex = previous.patient_sex
    general_link = previous.general_link
    if step_key == STEP_SEX:
        chosen = parsed.get("patient_sex")
        if chosen in {"male", "female"}:
            patient_sex = chosen
        # Пол хранится в ответах отдельным полем, а не в плоской карте.
        merged.pop("patient_sex", None)
    if step_key == STEP_PATIENT:
        # Общая ссылка: ФИО и дата рождения вводятся пациентом один раз и
        # сохраняются в шапке анкеты; в плоской карте они больше не нужны.
        questionnaire.patient_last_name = str(parsed.get("patient_last_name") or "").strip() or None
        questionnaire.patient_first_name = str(parsed.get("patient_first_name") or "").strip() or None
        questionnaire.patient_middle_name = str(parsed.get("patient_middle_name") or "").strip() or None
        name_known = True
        # Пол определяем по введённому ФИО, только если его ещё не указали
        # явно (в общей ссылке вопрос о поле идёт раньше).
        if patient_sex is None:
            patient_sex = infer_patient_sex(
                questionnaire.patient_first_name,
                questionnaire.patient_middle_name,
            )
    new_route = sp12_route(Sp12Answers(
        version=previous.version,
        fields=merged,
        patient_name_known=name_known,
        patient_sex=patient_sex,
        general_link=general_link,
    ))
    completed_now = set(previous.completed_steps) | {step_key}
    completed_steps = [key for key in new_route if key in completed_now]
    answers = Sp12Answers(
        version=previous.version,
        fields=_strip_hidden_fields(merged, new_route, steps),
        completed_steps=completed_steps,
        revision=previous.revision + 1,
        patient_name_known=name_known,
        patient_sex=patient_sex,
        general_link=general_link,
    )

    if step_key in new_route:
        index = new_route.index(step_key)
        # При исправлении пройденного шага (пол, ФИО, предыдущий раздел)
        # перескакиваем уже заполненные разделы, а не проходим их заново.
        next_step = next(
            (key for key in new_route[index + 1:] if key not in completed_now),
            STEP_DONE,
        )
    else:
        # Шаг выполнил свою роль и больше не входит в маршрут: переходим к
        # первому незавершённому разделу.
        next_step = next(
            (key for key in new_route if key not in set(completed_steps)),
            STEP_DONE,
        )
    if next_step == STEP_DONE:
        next_step = next((key for key in new_route if key not in completed_now), STEP_DONE)
    if step_key == STEP_CONFIRM or next_step == STEP_DONE:
        missing = _missing_required(answers)
        if missing:
            raise Sp12AnswerError(f"Заполните обязательное поле «{missing}»")
        complete_sp12(questionnaire, answers, moment)
        return answers
    questionnaire.dental_answers = answers.model_dump()
    questionnaire.current_step = next_step
    return answers


def complete_sp12(questionnaire: Any, answers: Sp12Answers, now: datetime) -> None:
    """Завершает анкету: карточка врача и данные печати — по правилам."""
    from .summary import build_sp12_summary

    patient = sp12_patient(questionnaire, answers)
    structured, gaps = build_sp12_summary(answers, patient, today=now.date())
    questionnaire.dental_answers = answers.model_dump()
    questionnaire.structured = structured
    questionnaire.gaps = gaps
    questionnaire.processing_status = "done"
    questionnaire.status = "completed"
    questionnaire.current_step = STEP_DONE
    questionnaire.completed_at = now
    questionnaire.updated_at = now


# --- дескриптор шага -------------------------------------------------------


def _option_descriptor(option: Any) -> dict[str, Any]:
    data: dict[str, Any] = {"value": option.value, "label": option.label}
    if option.exclusive:
        data["exclusive"] = True
    detail = _detail(option)
    if detail is not None:
        detail_data: dict[str, Any] = {"kind": detail.kind, "key": detail.key}
        if detail.label:
            detail_data["label"] = detail.label
        if detail.placeholder:
            detail_data["placeholder"] = detail.placeholder
        if detail.options:
            detail_data["options"] = [
                {"value": value, "label": label} for value, label in detail.options
            ]
        data["detail"] = detail_data
    return data


def field_descriptor(field: Field) -> dict[str, Any]:
    data: dict[str, Any] = {
        "key": field.key,
        "kind": field.kind,
        "label": field.label,
        "required": field.required,
    }
    if field.hint:
        data["hint"] = field.hint
    if field.options:
        data["options"] = [_option_descriptor(option) for option in field.options]
    if field.kind == "text":
        data["text"] = {
            "placeholder": field.placeholder,
            "multiline": field.multiline,
            "max_length": field.max_length,
        }
    if field.kind == "number":
        numeric: dict[str, Any] = {
            "min": field.min,
            "max": field.max,
            "unit": field.unit,
            "decimals": field.decimals,
        }
        data["numeric"] = {key: value for key, value in numeric.items() if value is not None}
    if field.visible_if is not None:
        key, allowed = field.visible_if
        data["visible_if"] = {"key": key, "in": list(allowed)}
    return data


def step_fields(step: Step, answers: Sp12Answers) -> list[dict[str, Any]]:
    """Поля шага; видимость оставляем клиенту — там же, где черновик."""
    return [field_descriptor(field) for field in step.fields]


def _progress(step_key: str, route: list[str]) -> dict[str, Any]:
    if step_key == STEP_DONE:
        return {"current": len(route), "total": len(route), "label": step_title(STEP_DONE)}
    index = route.index(step_key) if step_key in route else 0
    return {
        "current": index + 1,
        "total": len(route),
        "label": step_title(step_key),
    }


def _dental_metadata(
    questionnaire: Any,
    answers: Sp12Answers,
    patient: dict[str, Any],
    route: list[str],
    current: str,
    editable: list[str],
    review: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    data = {
        "form": SP12,
        "revision": answers.revision,
        "completed_steps": list(answers.completed_steps),
        "editable_steps": editable,
        "navigation": [
            {"step_key": key, "label": step_title(key)} for key in editable
        ],
        "progress": _progress(current, route),
        "final_step": current == route[-1],
        "patient": patient,
        "answers": {
            "fields": answers.fields,
            "completed_steps": list(answers.completed_steps),
        },
    }
    if review is not None:
        data["sp12_review"] = review
    return data


def build_sp12_descriptor(questionnaire: Any) -> StepDescriptor:
    """Дескриптор текущего шага `sp12` (или финальный `done`)."""
    answers = sp12_answers(questionnaire)
    patient = sp12_patient(questionnaire, answers)
    route = sp12_route(answers)
    if questionnaire.status == "completed":
        metadata = _dental_metadata(
            questionnaire, answers, patient, route, STEP_DONE, [],
        )
        return StepDescriptor(
            step_key=STEP_DONE,
            step_type=STEP_DONE,
            title="Спасибо, анкета у врача",
            completed=True,
            dental_form=SP12,
            dental=metadata,
        )
    current = questionnaire.current_step
    if current not in route:
        missing = next(
            (key for key in route if key not in answers.completed_steps),
            route[-1] if route else FIRST_STEP,
        )
        questionnaire.current_step = missing
        current = missing
    step = steps_for(answers)[current]
    editable = editable_steps(questionnaire, answers, current)
    review = None
    if current == STEP_CONFIRM:
        # Сводка для проверки перед подтверждением — те же разделы, что
        # увидит врач; собираем по текущим ответам без завершения анкеты.
        from .summary import sp12_sections

        review = sp12_sections(
            answers.fields, patient, datetime.now(timezone.utc).date(),
        )
    metadata = _dental_metadata(
        questionnaire, answers, patient, route, current, editable,
        review=review,
    )
    return StepDescriptor(
        step_key=step.key,
        step_type="sp12_form",
        title=step.title,
        text=step.text,
        required=True,
        allow_skip=False,
        allow_none=False,
        fields=step_fields(step, answers),
        dental_form=SP12,
        dental=metadata,
    )
