"""Данные печатного листа `sp12` — 2 страницы A5, дословно как в файле.

Объект собирается из ответов пациента и отдаётся фронтенду в
`structured["sp12_paper_form"]` при завершении анкеты. Все подписи и варианты
приходят отсюда, фронт только расставляет их по макету файла.

Конвенция для вложенных уточнений (согласована с печатью):

- если у пункта есть место для вписанного значения/линии — `text` заканчивается
  на `": "`, а вписанное лежит в `detail` (пустая строка, если не заполнено);
- вложенные галочки «анемия → B12-дефицитная», «щитовидная железа →
  гипертиреоз», «туберкулёз → сейчас/в прошлом»: `text` — короткая
  формулировка без вложенного пункта, `detail` — подпись выбранного вложения;
- поля страницы 2 («Оценка рисков»): в `risk_page` предзаполнены только
  основание, расчёт анестетика и флаги противопоказаний; измерения, оценки,
  меры и заключение врач дописывает после печати.

Своих слов модуль не добавляет: пациент подписывает то, что ответил сам.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from .flow import Sp12Answers
from .risk_page import build_sp12_risk_page
from .questions import (
    ALLERGY_PAPER_QUESTION,
    ALLERGY_REACTION_QUESTION,
    ALLERGY_SOURCES_QUESTION,
    CONSENT_TEXT,
    DENTAL_HISTORY_TEXT,
    EXAM_YEAR_QUESTION,
    FIELDS,
    PAPER_CLINIC,
    PAPER_SUBTITLE,
    PAPER_TITLE,
    SP12,
)

# Ключи вписанных уточнений у вариантов (detail-поля).
_SOURCE_DETAIL_KEYS: dict[str, str] = {
    "other_drugs": "allergy_other_drugs",
    "dental_anesthesia": "allergy_anesthesia",
    "antiseptic": "allergy_antiseptic",
    "products_other": "allergy_products",
}
_HEART_DETAIL_KEYS: dict[str, str] = {
    "heart_attack": "heart_attack_when",
    "stroke": "stroke_when",
    "heart_surgery": "heart_surgery_when",
}
_SOURCE_SHORT_TEXTS: dict[str, str] = {
    "other_drugs": "Другие лекарства",
    "dental_anesthesia": "Анестезия у стоматолога",
    "antiseptic": "Антисептик",
    "products_other": "Продукты, другое",
}
_HEART_SHORT_TEXTS: dict[str, str] = {
    "low_pressure": "Пониженное",
    "heart_attack": "Инфаркт",
    "stroke": "Инсульт",
    "heart_surgery": "Операция на сердце (шунтирование, стенты)",
}
_NESTED_TEXT: dict[str, str] = {
    "anemia": "Анемия",
    "thyroid": "Щитовидная железа",
    "tuberculosis": "Туберкулёз",
}
_TUBERCULOSIS_WHEN: dict[str, str] = {"now": "Сейчас", "past": "В прошлом"}


def _option_label(field_key: str, value: str) -> str:
    field = FIELDS[field_key]
    for option in field.options:
        if option.value == value:
            return option.label
    return value


def _field_value(fields: dict[str, Any], key: str, default: str = "") -> str:
    value = fields.get(key)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return default


def _selected(fields: dict[str, Any], key: str, value: str) -> bool:
    stored = fields.get(key)
    return isinstance(stored, list) and value in stored


def _with_blank(text: str) -> str:
    """Подпись пункта, после которой вписывается значение (заканчивается `:`)."""
    text = text.strip()
    return text if text.endswith(":") else text + ":"


def _detail_of(fields: dict[str, Any], detail_key: str, *, labels: dict[str, str] | None = None) -> str:
    value = _field_value(fields, detail_key)
    if labels is not None:
        return labels.get(value, value)
    return value


def _patient_block(patient: dict[str, Any], fields: dict[str, Any]) -> dict[str, Any]:
    filled_by = fields.get("filled_by")
    representative = filled_by == "representative"
    return {
        "last_name": patient.get("last_name") or "",
        "first_name": patient.get("first_name") or "",
        "middle_name": patient.get("middle_name"),
        "birth_date": patient.get("birth_date") or "",
        "filled_by": filled_by if filled_by in {"patient", "representative"} else "patient",
        "representative_kind": (
            fields.get("representative_kind")
            if representative and fields.get("representative_kind") in {
                "child_under_15", "incapacitated",
            }
            else None
        ),
        "representative_name": _field_value(fields, "representative_name") if representative else "",
        "representative_relation": _field_value(fields, "representative_relation") if representative else "",
        "child_weight": (
            _field_value(fields, "child_weight")
            if representative and fields.get("representative_kind") == "child_under_15"
            else ""
        ),
        "child_weight_date": (
            _field_value(fields, "child_weight_date")
            if representative and fields.get("representative_kind") == "child_under_15"
            else ""
        ),
    }


def _allergy_block(fields: dict[str, Any]) -> dict[str, Any]:
    sources = []
    for value in _SOURCE_DETAIL_KEYS:
        detail_key = _SOURCE_DETAIL_KEYS[value]
        sources.append({
            "value": value,
            "text": _with_blank(_SOURCE_SHORT_TEXTS[value]),
            "selected": _selected(fields, "allergy_sources", value),
            "detail": _field_value(fields, detail_key),
        })
    sources.extend([
        {
            "value": "penicillins",
            "text": _option_label("allergy_sources", "penicillins"),
            "selected": _selected(fields, "allergy_sources", "penicillins"),
            "detail": "",
        },
        {
            "value": "latex",
            "text": _option_label("allergy_sources", "latex"),
            "selected": _selected(fields, "allergy_sources", "latex"),
            "detail": "",
        },
        {
            "value": "sulfites",
            "text": _option_label("allergy_sources", "sulfites"),
            "selected": _selected(fields, "allergy_sources", "sulfites"),
            "detail": "",
        },
    ])
    order = [option.value for option in FIELDS["allergy_sources"].options]
    sources.sort(key=lambda item: order.index(item["value"]))
    reactions = [
        {
            "value": option.value,
            "text": option.label,
            "selected": _selected(fields, "allergy_reaction", option.value),
        }
        for option in FIELDS["allergy_reaction"].options
    ]
    return {
        "question": ALLERGY_PAPER_QUESTION,
        "sources_question": ALLERGY_SOURCES_QUESTION,
        "reaction_question": ALLERGY_REACTION_QUESTION,
        "answer": _field_value(fields, "allergy"),
        "sources": sources,
        "reactions": reactions,
    }


def _medications_block(fields: dict[str, Any]) -> dict[str, Any]:
    items = [
        {
            "value": option.value,
            "text": option.label,
            "selected": _selected(fields, "meds_blood_bones", option.value),
        }
        for option in FIELDS["meds_blood_bones"].options
    ]
    other = []
    for option in FIELDS["meds_other"].options:
        detail_key = option.detail.key if option.detail is not None else None
        text = option.label
        detail = ""
        if detail_key is not None:
            text = _with_blank(text)
            detail = _field_value(fields, detail_key)
        other.append({
            "value": option.value,
            "text": text,
            "selected": _selected(fields, "meds_other", option.value),
            "detail": detail,
        })
    return {
        "takes": _field_value(fields, "takes_meds"),
        "items": items,
        "other": other,
        "dose": _field_value(fields, "meds_dose"),
    }


def _heart_block(fields: dict[str, Any]) -> dict[str, Any]:
    items = []
    for option in FIELDS["heart"].options:
        if option.exclusive:
            continue
        detail_key = _HEART_DETAIL_KEYS.get(option.value)
        if detail_key is not None:
            items.append({
                "value": option.value,
                "text": _with_blank(_HEART_SHORT_TEXTS[option.value]),
                "selected": _selected(fields, "heart", option.value),
                "detail": _field_value(fields, detail_key),
            })
        else:
            items.append({
                "value": option.value,
                "text": _HEART_SHORT_TEXTS.get(option.value, option.label),
                "selected": _selected(fields, "heart", option.value),
                "detail": "",
            })
    none = next(option for option in FIELDS["heart"].options if option.exclusive)
    return {
        "items": items,
        "none": {
            "value": none.value,
            "text": none.label,
            "selected": _selected(fields, "heart", none.value),
        },
    }


def _blood_block(fields: dict[str, Any]) -> dict[str, Any]:
    items = []
    for option in FIELDS["blood"].options:
        if option.exclusive:
            continue
        detail = ""
        text = _NESTED_TEXT.get(option.value, option.label)
        if option.detail is not None:
            detail_value = _field_value(fields, option.detail.key)
            labels = {value: label for value, label in option.detail.options}
            detail = labels.get(detail_value, detail_value)
        items.append({
            "value": option.value,
            "text": text,
            "selected": _selected(fields, "blood", option.value),
            "detail": detail,
        })
    none = next(option for option in FIELDS["blood"].options if option.exclusive)
    return {
        "items": items,
        "none": {
            "value": none.value,
            "text": none.label,
            "selected": _selected(fields, "blood", none.value),
        },
    }


def _other_block(fields: dict[str, Any]) -> dict[str, Any]:
    breathing = []
    for option in FIELDS["breathing"].options:
        if option.exclusive:
            continue
        detail = ""
        if option.detail is not None:
            detail = _TUBERCULOSIS_WHEN.get(
                _field_value(fields, option.detail.key),
                _field_value(fields, option.detail.key),
            )
        breathing.append({
            "value": option.value,
            "text": _NESTED_TEXT.get(option.value, option.label),
            "selected": _selected(fields, "breathing", option.value),
            "detail": detail,
        })
    diseases = [
        {
            "value": option.value,
            "text": option.label,
            "selected": _selected(fields, "other_diseases", option.value),
        }
        for option in FIELDS["other_diseases"].options
        if not option.exclusive
    ]
    none = next(option for option in FIELDS["breathing"].options if option.exclusive)
    none_diseases = next(
        option for option in FIELDS["other_diseases"].options if option.exclusive
    )
    return {
        "breathing": breathing,
        "breathing_none": {
            "value": none.value,
            "text": none.label,
            "selected": _selected(fields, "breathing", none.value),
        },
        "diseases": diseases,
        "diseases_none": {
            "value": none_diseases.value,
            "text": none_diseases.label,
            "selected": _selected(fields, "other_diseases", none_diseases.value),
        },
        "other_text": _field_value(fields, "other_disease_text"),
    }


def build_sp12_paper_form(
    answers: Sp12Answers,
    patient: dict[str, Any],
    *,
    today: date | None = None,
) -> dict[str, Any]:
    """Печатный лист (страница 1) по ответам пациента; страница 2 — статическая."""
    fields = answers.fields
    consent_date = (today or date.today()).isoformat()
    return {
        "variant": SP12,
        "header": {
            "clinic": PAPER_CLINIC,
            "title": PAPER_TITLE,
            "subtitle": PAPER_SUBTITLE,
        },
        "patient": _patient_block(patient, fields),
        "blocks": {
            "exam_year": {
                "text": EXAM_YEAR_QUESTION,
                "answer": _field_value(fields, "exam_year"),
                "detail": _field_value(fields, "exam_year_detail"),
            },
            "allergy": _allergy_block(fields),
            "dental_history": {
                "text": DENTAL_HISTORY_TEXT,
                "answer": _field_value(fields, "dental_history"),
                "detail": _field_value(fields, "dental_history_detail"),
            },
            "lifestyle": {
                "rows": [
                    {
                        "value": "smoking",
                        "text": "Курите",
                        "answer": _field_value(fields, "smoking"),
                    },
                    {
                        "value": "alcohol",
                        "text": "Алкоголь регулярно",
                        "answer": _field_value(fields, "alcohol"),
                    },
                    {
                        "value": "drugs",
                        "text": "Наркотические средства",
                        "answer": _field_value(fields, "drugs"),
                    },
                ],
            },
            "women": {
                "pregnancy": _field_value(fields, "pregnancy"),
                "weeks": _field_value(fields, "pregnancy_weeks"),
                "breastfeeding": _field_value(fields, "breastfeeding"),
            },
            "medications": _medications_block(fields),
            "heart": _heart_block(fields),
            "blood": _blood_block(fields),
            "other": _other_block(fields),
            "consent": {"text": CONSENT_TEXT, "date": consent_date},
            "risk_page": build_sp12_risk_page(answers, patient, today=today),
        },
    }
