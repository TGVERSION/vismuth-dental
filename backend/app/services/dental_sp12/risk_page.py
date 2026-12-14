"""Предзаполнение страницы 2 «Оценка рисков» по ответам анкеты СП 12.

Заполняется только то, что однозначно следует из анкеты:
- графа «Основание» у рисков;
- расчёт дозы анестетика, если известен вес;
- флаги противопоказаний к артикаину с эпинефрином.

Измерения (АД, ЧСС, глюкоза, МНО), итоговые оценки «есть/нет», меры и
заключение остаются врачу: он дописывает их после печати. Спорные случаи
(только год вместо даты, группа препаратов без конкретного названия,
«глаукома» без формы) попадают в список «уточнить», а не в «есть».
"""

from __future__ import annotations

from datetime import date
from typing import Any

from .questions import FIELDS

_TUBERCULOSIS_WHEN = {"now": "Сейчас", "past": "В прошлом"}

RISK_ROWS: tuple[tuple[str, str], ...] = (
    ("allergic", "Аллергический"),
    ("bleeding", "Кровотечение"),
    ("pressure", "АД"),
    ("heart", "Сердце/сосуды"),
    ("pacemaker", "Кардиостимулятор/дефибриллятор (ЭКС/ИКД)"),
    ("endocarditis", "Эндокардит"),
    ("osteonecrosis", "Остеонекроз"),
    ("metabolic", "Обменный"),
    ("immunity", "Иммунитет, инфекции"),
    ("pregnancy", "Беременность, лактация"),
    ("neuro", "Неврологический"),
)

_CARTRIDGE_MG = 68.0
_MAX_MG = 500.0


def _text(fields: dict[str, Any], key: str) -> str:
    value = fields.get(key)
    if isinstance(value, str):
        return value.strip()
    return ""


def _selected(fields: dict[str, Any], key: str, value: str) -> bool:
    stored = fields.get(key)
    return isinstance(stored, list) and value in stored


def _labels(key: str, values: list[str] | None = None) -> list[str]:
    field = FIELDS[key]
    chosen = values if values is not None else []
    return [
        option.label
        for option in field.options
        if option.value in chosen and not option.exclusive
    ]


def _label(key: str, value: str) -> str:
    for option in FIELDS[key].options:
        if option.value == value:
            return option.label
    return value


# Короткие подписи для графы «Основание»: полные тексты из бланка не
# помещаются в таблицу рисков, а смысл тот же.
_SHORT = {
    "allergy_sources": {
        "penicillins": "пенициллины",
        "other_drugs": "другие лекарства",
        "dental_anesthesia": "анестезия у стоматолога",
        "latex": "латекс",
        "antiseptic": "антисептик",
        "sulfites": "сульфиты",
        "products_other": "продукты/другое",
    },
    "meds_blood_bones": {
        "anticoagulants": "антикоагулянты",
        "antiaggregants": "антиагреганты",
        "bones": "препараты для костей",
        "hormones": "гормоны",
        "pressure_heart": "от давления/для сердца",
    },
    "meds_other": {
        "beta_blockers": "бета-блокаторы",
        "antidepressants": "антидепрессанты",
        "diabetes_meds": "препараты от диабета",
        "chemotherapy": "химиотерапия",
    },
    "heart": {
        "high_pressure": "повышенное давление",
        "low_pressure": "пониженное давление",
        "angina": "стенокардия/ИБС",
        "arrhythmia": "аритмия",
        "heart_attack": "инфаркт",
        "stroke": "инсульт",
        "heart_surgery": "операция на сердце",
        "heart_failure": "сердечная недостаточность",
        "valve_disease": "порок сердца",
        "artificial_valve": "искусственный клапан",
        "endocarditis": "эндокардит в прошлом",
        "pacemaker": "кардиостимулятор/дефибриллятор",
    },
    "blood": {
        "clotting": "нарушение свёртываемости",
        "bleeding_after_extraction": "кровотечение после удаления",
        "anemia": "анемия",
        "methemoglobinemia": "метгемоглобинемия",
        "diabetes": "сахарный диабет",
        "thyroid": "щитовидная железа",
        "pheochromocytoma": "феохромоцитома",
        "osteoporosis": "остеопороз",
    },
    "other_diseases": {
        "hiv": "ВИЧ",
        "epilepsy": "эпилепсия",
        "fainting": "обмороки",
        "glaucoma": "глаукома",
        "head_neck_radiation": "лучевая терапия головы/шеи",
    },
}


def _short(key: str, value: str) -> str:
    return _SHORT.get(key, {}).get(value) or _label(key, value)


def _short_labels(key: str, values: list[str] | None = None) -> list[str]:
    return [_short(key, value) for value in values or [] if value]


def _cap(text: str, limit: int = 130) -> str:
    """Графа основания должна занимать 2–3 строки таблицы, не больше."""
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ;,")
    return cut + "…"


def _detail(fields: dict[str, Any], key: str) -> str:
    return _text(fields, key)


def _join(parts: list[str]) -> str:
    return "; ".join(part for part in parts if part)


def _with_detail(label: str, detail: str) -> str:
    return f"{label} ({detail})" if detail else label


def _parse_date(value: str) -> date | None:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d.%m.%y"):
        try:
            from datetime import datetime

            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _months_between(value: str, today: date) -> int | None:
    """Сколько месяцев назад; только если дата надёжно читается."""
    parsed = _parse_date(value)
    if parsed is None:
        return None
    months = (today.year - parsed.year) * 12 + today.month - parsed.month
    if today.day < parsed.day:
        months -= 1
    return max(0, months)


def _age(birth: str, today: date) -> int | None:
    parsed = _parse_date(birth)
    if parsed is None:
        return None
    years = today.year - parsed.year
    if (today.month, today.day) < (parsed.month, parsed.day):
        years -= 1
    return years


def _num(value: str) -> float | None:
    try:
        return float(value.replace(",", "."))
    except (TypeError, ValueError):
        return None


def _fmt(value: float) -> str:
    return f"{value:g}"


def _anesthetic(fields: dict[str, Any], patient: dict[str, Any], today: date) -> dict[str, Any]:
    age = _age(patient.get("birth_date") or "", today)
    weight = _num(_text(fields, "child_weight"))
    rate: float | None = None
    if age is not None:
        rate = 7.0 if age >= 18 else (5.0 if age >= 4 else None)
    max_mg = weight * rate if weight is not None and rate is not None else None
    if max_mg is not None:
        max_mg = min(max_mg, _MAX_MG)
    cartridges = int(max_mg // _CARTRIDGE_MG) if max_mg is not None else None
    return {
        "age": age,
        "weight": _fmt(weight) if weight is not None else "",
        "mg_per_kg": _fmt(rate) if rate is not None else "",
        "max_mg": _fmt(max_mg) if max_mg is not None else "",
        "cartridges": str(cartridges) if cartridges is not None else "",
    }


def _contraindications(fields: dict[str, Any], patient: dict[str, Any], today: date) -> dict[str, Any]:
    definite: list[str] = []
    unknown: list[str] = []

    allergy_sources = fields.get("allergy_sources")
    if isinstance(allergy_sources, list) and fields.get("allergy") in {"yes", "unknown"}:
        if "dental_anesthesia" in allergy_sources:
            definite.append(
                _with_detail("аллергия на анестезию у стоматолога",
                             _detail(fields, "allergy_anesthesia"))
            )
        if "sulfites" in allergy_sources:
            definite.append("аллергия на сульфиты")

    age = _age(patient.get("birth_date") or "", today)
    if age is not None and age < 4:
        definite.append(f"возраст до 4 лет ({age} г.)")

    if _selected(fields, "other_diseases", "glaucoma"):
        unknown.append("глаукома — уточнить закрытоугольную форму")

    if _selected(fields, "blood", "anemia") and _selected(fields, "anemia_b12", "b12"):
        definite.append("B12-дефицитная анемия")
    if _selected(fields, "blood", "methemoglobinemia"):
        definite.append("метгемоглобинемия")
    if _selected(fields, "blood", "thyroid") and _selected(fields, "thyroid_hyper", "hyperthyroidism"):
        definite.append("гипертиреоз")
    if _selected(fields, "blood", "pheochromocytoma"):
        definite.append("феохромоцитома")

    if _selected(fields, "heart", "heart_failure"):
        unknown.append("сердечная недостаточность — уточнить декомпенсацию")
    if _selected(fields, "heart", "arrhythmia"):
        unknown.append("аритмия — уточнить пароксизмальную тахикардию/тахиаритмию")
    if _selected(fields, "heart", "high_pressure"):
        unknown.append("повышенное давление — измерить АД, уточнить тяжёлую АГ")

    attack = _months_between(_text(fields, "heart_attack_when"), today)
    if _selected(fields, "heart", "heart_attack"):
        if attack is None:
            unknown.append("инфаркт — уточнить дату (указан только год?)")
        elif attack < 6:
            definite.append(f"инфаркт менее 6 мес. назад ({attack} мес.)")

    surgery = _months_between(_text(fields, "heart_surgery_when"), today)
    if _selected(fields, "heart", "heart_surgery"):
        if surgery is None:
            unknown.append("операция на сердце — уточнить дату (АКШ до 3 мес.)")
        elif surgery < 3:
            definite.append(f"операция на сердце менее 3 мес. назад ({surgery} мес.)")

    if _selected(fields, "heart", "valve_disease"):
        unknown.append("порок сердца — уточнить врождённый порок")
    if _selected(fields, "meds_other", "beta_blockers"):
        unknown.append("бета-блокаторы — уточнить неселективный препарат")
    if _selected(fields, "meds_other", "antidepressants"):
        unknown.append("антидепрессанты — уточнить ТЦА/ИМАО")

    status = "yes" if definite else ("unknown" if unknown else "no")
    return {"status": status, "definite": definite, "unknown": unknown}


def _risk_bases(fields: dict[str, Any], patient: dict[str, Any], today: date) -> dict[str, str]:
    heart_attack = _text(fields, "heart_attack_when")
    stroke = _text(fields, "stroke_when")
    surgery = _text(fields, "heart_surgery_when")

    allergy_sources: list[str] = []
    for value in fields.get("allergy_sources") or []:
        if not isinstance(value, str):
            continue
        detail_key = {
            "other_drugs": "allergy_other_drugs",
            "dental_anesthesia": "allergy_anesthesia",
            "antiseptic": "allergy_antiseptic",
            "products_other": "allergy_products",
        }.get(value, "")
        label = _short("allergy_sources", value)
        detail = _detail(fields, detail_key) if detail_key else ""
        allergy_sources.append(_with_detail(label, detail))
    allergy_reactions = _labels(
        "allergy_reaction",
        [value for value in fields.get("allergy_reaction") or [] if isinstance(value, str)],
    )

    meds_blood = _short_labels(
        "meds_blood_bones",
        [value for value in fields.get("meds_blood_bones") or [] if isinstance(value, str)],
    )
    meds_other = _short_labels(
        "meds_other",
        [value for value in fields.get("meds_other") or [] if isinstance(value, str)],
    )
    meds_dose = _text(fields, "meds_dose")

    heart_parts: list[str] = []
    for value in ("angina", "arrhythmia", "heart_failure"):
        if _selected(fields, "heart", value):
            heart_parts.append(_short("heart", value))
    if _selected(fields, "heart", "heart_attack"):
        heart_parts.append(_with_detail("инфаркт", heart_attack))
    if _selected(fields, "heart", "stroke"):
        heart_parts.append(_with_detail("инсульт", stroke))
    if _selected(fields, "heart", "heart_surgery"):
        heart_parts.append(_with_detail("операция на сердце", surgery))
    heart_parts.extend(meds_other)

    endocarditis_parts: list[str] = []
    for value in ("valve_disease", "artificial_valve", "endocarditis"):
        if _selected(fields, "heart", value):
            endocarditis_parts.append(_short("heart", value))

    osteo_parts: list[str] = []
    if _selected(fields, "meds_blood_bones", "bones"):
        osteo_parts.append("препараты для костей")
    if _selected(fields, "blood", "osteoporosis"):
        osteo_parts.append(_short("blood", "osteoporosis"))
    if _selected(fields, "other_diseases", "head_neck_radiation"):
        osteo_parts.append(_short("other_diseases", "head_neck_radiation"))

    immunity_parts: list[str] = []
    if _selected(fields, "meds_other", "chemotherapy"):
        immunity_parts.append(_short("meds_other", "chemotherapy"))
    if _selected(fields, "meds_blood_bones", "hormones"):
        immunity_parts.append(_short("meds_blood_bones", "hormones"))
    if _selected(fields, "other_diseases", "hiv"):
        immunity_parts.append(_short("other_diseases", "hiv"))
    if _selected(fields, "breathing", "tuberculosis"):
        immunity_parts.append(
            _with_detail(
                "туберкулёз",
                _TUBERCULOSIS_WHEN.get(_text(fields, "tuberculosis_when"), ""),
            )
        )

    pregnancy_parts: list[str] = []
    pregnancy = _text(fields, "pregnancy")
    if pregnancy == "yes":
        weeks = _text(fields, "pregnancy_weeks")
        pregnancy_parts.append(
            f"беременность, {weeks} нед." if weeks else "беременность"
        )
    elif pregnancy == "unknown":
        pregnancy_parts.append("беременность (не знаю)")
    if _text(fields, "breastfeeding") == "yes":
        pregnancy_parts.append("кормление грудью")

    neuro_parts: list[str] = []
    for value in ("epilepsy", "fainting"):
        if _selected(fields, "other_diseases", value):
            neuro_parts.append(_short("other_diseases", value))

    pressure_parts: list[str] = []
    for value in ("high_pressure", "low_pressure"):
        if _selected(fields, "heart", value):
            pressure_parts.append(_short("heart", value))

    return {
        "allergic": _join([
            "аллергия" if _text(fields, "allergy") == "yes" else
            ("аллергия (не уточнено)" if _text(fields, "allergy") == "unknown" else ""),
            *allergy_sources,
            f"реакция: {_join(allergy_reactions)}" if allergy_reactions else "",
        ]),
        "bleeding": _join([
            f"доза: {meds_dose}" if meds_dose else "",
            *meds_blood,
            _short("blood", "clotting") if _selected(fields, "blood", "clotting") else "",
            _short("blood", "bleeding_after_extraction")
            if _selected(fields, "blood", "bleeding_after_extraction") else "",
        ]),
        "pressure": _join([*pressure_parts, "АД измерить" if pressure_parts else ""]),
        "heart": _join(heart_parts),
        "pacemaker": _short("heart", "pacemaker")
        if _selected(fields, "heart", "pacemaker") else "",
        "endocarditis": _join(endocarditis_parts),
        "osteonecrosis": _join(osteo_parts),
        "metabolic": _join([
            _short("blood", "diabetes") if _selected(fields, "blood", "diabetes") else "",
            _short("blood", "thyroid") if _selected(fields, "blood", "thyroid") else "",
        ]),
        "immunity": _join(immunity_parts),
        "pregnancy": _join(pregnancy_parts),
        "neuro": _join(neuro_parts),
    }


def build_sp12_risk_page(
    answers: Any,
    patient: dict[str, Any],
    *,
    today: date | None = None,
) -> dict[str, Any]:
    """Данные для печати 2-й страницы: то, что можно заполнить до врача."""
    moment = today or date.today()
    fields = answers.fields
    bases = _risk_bases(fields, patient, moment)
    return {
        "anesthetic": _anesthetic(fields, patient, moment),
        "contraindications": _contraindications(fields, patient, moment),
        "risks": [
            {
                "id": risk_id,
                "risk": risk,
                "basis": _cap(bases.get(risk_id, "")),
                # Черновая оценка: врач проверяет и при необходимости меняет.
                "assessment": "yes" if bases.get(risk_id) else "no",
            }
            for risk_id, risk in RISK_ROWS
        ],
    }
