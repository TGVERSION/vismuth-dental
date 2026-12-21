"""Карточка врача по анкете `sp12` — только правила, без ML.

Пациент подписывает распечатку, поэтому здесь нет пересказа моделью: фразы
собираются из нажатых вариантов, свой текст пациента идёт как есть.

`structured` заполняется ключами, которые уже переносит протокол
(`complaints`, `life_anamnesis`, `allergy_anamnesis`, `medications`), плюс
`important` для красных флагов и `sp12`/`sp12_paper_form` для карточки и
печати.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from .flow import Sp12Answers
from .paper_form import build_sp12_paper_form
from .questions import (
    ALLERGY_QUESTION,
    ALLERGY_REACTION_QUESTION,
    ALLERGY_SOURCES_QUESTION,
    DENTAL_HISTORY_TEXT,
    EXAM_YEAR_QUESTION,
    FIELDS,
    MEDS_DOSE_LABEL,
    MEDS_QUESTION,
)


def _labels(field_key: str, value: Any) -> list[str]:
    """Подписи выбранных вариантов; «Ничего из этого нет» в текст не идёт."""
    if not isinstance(value, list):
        return []
    labels = {option.value: option.label for option in FIELDS[field_key].options}
    return [labels[item] for item in value if item in labels and item != "none"]


def _single_label(field_key: str, value: Any) -> str:
    if not isinstance(value, str):
        return ""
    for option in FIELDS[field_key].options:
        if option.value == value:
            return option.label
    return value


def _field_value(fields: dict[str, Any], key: str) -> str:
    value = fields.get(key)
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return ""


def _option_detail(field_key: str, option_value: str) -> str | None:
    for option in FIELDS[field_key].options:
        if option.value == option_value and option.detail is not None:
            return option.detail.key
    return None


def _with_details(fields: dict[str, Any], field_key: str) -> str:
    """Выбранные варианты строкой; у вложенного уточнения — « — значение»."""
    parts: list[str] = []
    for value in (fields.get(field_key) or []):
        if not isinstance(value, str) or value == "none":
            continue
        label = _single_label(field_key, value)
        detail_key = _option_detail(field_key, value)
        detail = _field_value(fields, detail_key) if detail_key else ""
        parts.append(f"{label} — {detail}" if detail else label)
    return "; ".join(parts)


def _join(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def _age(birth_date: str, today: date) -> int | None:
    try:
        born = date.fromisoformat(birth_date)
    except (TypeError, ValueError):
        return None
    years = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return years if 0 <= years <= 120 else None


# --- карточка по разделам -------------------------------------------------


def _human_date(value: Any) -> str:
    raw = str(value or "").strip()
    try:
        return date.fromisoformat(raw).strftime("%d.%m.%Y")
    except ValueError:
        return raw


def _about_rows(fields: dict[str, Any], patient: dict[str, Any], today: date) -> list[dict[str, str]]:
    rows = []
    name = " ".join(
        part for part in (
            patient.get("last_name"), patient.get("first_name"),
            patient.get("middle_name"),
        ) if part
    )
    if name:
        rows.append({"label": "ФИО", "value": name})
    birth = _human_date(patient.get("birth_date"))
    if birth:
        rows.append({"label": "Дата рождения", "value": birth})
    rows.append({"label": "Заполняет", "value": _single_label("filled_by", fields.get("filled_by"))})
    if fields.get("filled_by") == "representative":
        rows.append({
            "label": "Кто представитель",
            "value": _single_label("representative_kind", fields.get("representative_kind")),
        })
        rows.append({"label": "ФИО законного представителя",
                     "value": _field_value(fields, "representative_name")})
        rows.append({"label": "Кем приходится",
                     "value": _field_value(fields, "representative_relation")})
        if fields.get("representative_kind") == "child_under_15":
            rows.append({"label": "Масса тела ребёнка, кг",
                         "value": _field_value(fields, "child_weight")})
            rows.append({"label": "Дата измерения массы тела",
                         "value": _human_date(_field_value(fields, "child_weight_date"))})
    return [row for row in rows if row["value"]]


def _exam_year_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    answer = _single_label("exam_year", fields.get("exam_year"))
    if not answer:
        return []
    detail = _field_value(fields, "exam_year_detail")
    return [{
        "label": EXAM_YEAR_QUESTION,
        "value": f"{answer} — {detail}" if detail else answer,
    }]


def _allergy_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    answer = _single_label("allergy", fields.get("allergy"))
    if not answer:
        return []
    rows = [{"label": ALLERGY_QUESTION, "value": answer}]
    sources = _with_details(fields, "allergy_sources")
    if sources:
        rows.append({"label": ALLERGY_SOURCES_QUESTION, "value": sources})
    reactions = _join(_labels("allergy_reaction", fields.get("allergy_reaction")))
    if reactions:
        rows.append({"label": ALLERGY_REACTION_QUESTION, "value": reactions})
    return rows


def _dental_history_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    answer = _single_label("dental_history", fields.get("dental_history"))
    if not answer:
        return []
    detail = _field_value(fields, "dental_history_detail")
    return [{
        "label": "Ответ",
        "value": f"{answer} — {detail}" if detail else answer,
    }]


def _lifestyle_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    for key, label in (
        ("smoking", "Курите"),
        ("alcohol", "Алкоголь регулярно"),
        ("drugs", "Наркотические средства"),
    ):
        value = _single_label(key, fields.get(key))
        if value:
            rows.append({"label": label, "value": value})
    return rows


def _women_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    pregnancy = _single_label("pregnancy", fields.get("pregnancy"))
    if pregnancy:
        weeks = _field_value(fields, "pregnancy_weeks")
        if fields.get("pregnancy") == "yes" and weeks:
            pregnancy = f"Да, {weeks} нед."
        rows.append({"label": "Беременность", "value": pregnancy})
    breastfeeding = _single_label("breastfeeding", fields.get("breastfeeding"))
    if breastfeeding:
        rows.append({"label": "Кормление грудью", "value": breastfeeding})
    return rows


def _medications_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    takes = _single_label("takes_meds", fields.get("takes_meds"))
    if not takes:
        return []
    rows = [{"label": MEDS_QUESTION, "value": takes}]
    if fields.get("takes_meds") == "yes":
        items = _labels("meds_blood_bones", fields.get("meds_blood_bones"))
        items += [
            f"{_single_label('meds_other', value)} — {_field_value(fields, detail_key)}"
            if (detail_key := _option_detail("meds_other", value))
            else _single_label("meds_other", value)
            for value in (fields.get("meds_other") or [])
            if isinstance(value, str)
        ]
        if items:
            rows.append({"label": "Отметьте, что принимаете", "value": _join(items)})
        dose = _field_value(fields, "meds_dose")
        if dose:
            rows.append({"label": MEDS_DOSE_LABEL, "value": dose})
    return rows


def _diseases_value(fields: dict[str, Any], field_key: str) -> str:
    value = fields.get(field_key)
    if not isinstance(value, list) or not value:
        return ""
    parts = []
    for item in value:
        if not isinstance(item, str):
            continue
        if item == "none":
            continue
        label = _single_label(field_key, item)
        detail_key = _option_detail(field_key, item)
        detail = _field_value(fields, detail_key) if detail_key else ""
        if detail:
            detail_label = detail
            for option in FIELDS[field_key].options:
                if option.value == item and option.detail is not None:
                    detail_label = {
                        option_value: option_label
                        for option_value, option_label in option.detail.options
                    }.get(detail, detail)
            label = f"{label} — {detail_label}"
        parts.append(label)
    return _join(parts)


def _heart_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    value = _diseases_value(fields, "heart")
    if not value and "none" not in (fields.get("heart") or []):
        return []
    return [{"label": "Заболевания", "value": value or "Ничего из этого нет"}]


def _blood_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    value = _diseases_value(fields, "blood")
    if not value and "none" not in (fields.get("blood") or []):
        return []
    return [{"label": "Заболевания", "value": value or "Ничего из этого нет"}]


def _other_rows(fields: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    breathing = _diseases_value(fields, "breathing")
    if breathing:
        rows.append({"label": "Дыхание", "value": breathing})
    elif "none" in (fields.get("breathing") or []):
        rows.append({"label": "Дыхание", "value": "Ничего из этого нет"})
    diseases = _diseases_value(fields, "other_diseases")
    other_text = _field_value(fields, "other_disease_text")
    if diseases:
        rows.append({"label": "Другое", "value": diseases})
    elif other_text:
        rows.append({"label": "Другое", "value": other_text})
    elif "none" in (fields.get("other_diseases") or []):
        rows.append({"label": "Другое", "value": "Ничего из этого нет"})
    return rows


def sp12_sections(fields: dict[str, Any], patient: dict[str, Any], today: date) -> list[dict[str, Any]]:
    """Разделы карточки в порядке файла."""
    sections: list[dict[str, Any]] = []

    def add(section_id: str, title: str, rows: list[dict[str, str]]) -> None:
        if rows:
            sections.append({"id": section_id, "title": title, "rows": rows})

    about_rows = _about_rows(fields, patient, today)
    has_patient_rows = any(row["label"] in {"ФИО", "Дата рождения"} for row in about_rows)
    add("about", "Пациент" if has_patient_rows else "Кто заполняет анкету", about_rows)
    add("exam_year", "1. Наблюдение у врача", _exam_year_rows(fields))
    add("allergy", "2. Аллергия", _allergy_rows(fields))
    add("dental_history", "3. Лечение у стоматолога раньше", _dental_history_rows(fields))
    add("lifestyle", "4. Образ жизни", _lifestyle_rows(fields))
    add("women", "5. Женщинам", _women_rows(fields))
    add("medications", "6. Лекарства", _medications_rows(fields))
    add("heart", "7. Сердце и сосуды", _heart_rows(fields))
    add("blood", "7. Кровь и обмен веществ", _blood_rows(fields))
    add("other", "7. Дыхание и другое", _other_rows(fields))
    return sections


# --- красные флаги, анамнез и протокол -------------------------------------


def _heart_flag(fields: dict[str, Any], value: str, label: str, detail_key: str | None) -> str | None:
    if value not in (fields.get("heart") or []):
        return None
    detail = _field_value(fields, detail_key) if detail_key else ""
    return f"{label} — {detail}" if detail else label


def _important(fields: dict[str, Any]) -> list[str]:
    """Красные флаги для «Самого важного» — по списку контракта §9."""
    items: list[str] = []

    allergy = fields.get("allergy")
    if allergy in {"yes", "unknown"}:
        sources = _with_details(fields, "allergy_sources")
        reactions = _join(_labels("allergy_reaction", fields.get("allergy_reaction")))
        prefix = "Аллергия" if allergy == "yes" else "Аллергия (пациент не знает)"
        parts = [part for part in (sources, f"реакция: {reactions.lower()}" if reactions else "") if part]
        items.append(prefix + (": " + "; ".join(parts) if parts else ": не уточнено"))

    meds = fields.get("meds_blood_bones") or []
    thinners = [
        _single_label("meds_blood_bones", value)
        for value in meds
        if value in {"anticoagulants", "antiaggregants"}
    ]
    if thinners:
        dose = _field_value(fields, "meds_dose")
        labels = ", ".join(label.lower() for label in thinners)
        items.append("Принимает: " + labels + (f" ({dose})" if dose else ""))
    if "bones" in meds:
        items.append("Антирезорбтивная терапия для костей (алендронат, золедроновая кислота, пролиа)")
    if "hormones" in meds:
        items.append("Принимает гормоны (преднизолон и др.)")

    blood = fields.get("blood") or []
    if "clotting" in blood:
        items.append("Плохая свёртываемость крови")
    if "bleeding_after_extraction" in blood:
        items.append("Долгое кровотечение после удаления зуба")
    if "anemia" in blood:
        b12 = _field_value(fields, "anemia_b12")
        items.append("Анемия" + (" (B12-дефицитная)" if "b12" in (fields.get("anemia_b12") or []) else ""))
    if "methemoglobinemia" in blood:
        items.append("Метгемоглобинемия")
    if "diabetes" in blood:
        items.append("Сахарный диабет")
    if "thyroid" in blood and "hyperthyroidism" in (fields.get("thyroid_hyper") or []):
        items.append("Гипертиреоз щитовидной железы")
    if "pheochromocytoma" in blood:
        items.append("Феохромоцитома (опухоль надпочечника)")
    if "osteoporosis" in blood:
        items.append("Остеопороз")

    if fields.get("pregnancy") == "yes":
        weeks = _field_value(fields, "pregnancy_weeks")
        items.append("Беременность" + (f": {weeks} нед." if weeks else ""))
    elif fields.get("pregnancy") == "unknown":
        items.append("Возможна беременность (пациент не знает)")
    if fields.get("breastfeeding") == "yes":
        items.append("Кормление грудью")

    diseases = fields.get("other_diseases") or []
    for value, label in (
        ("epilepsy", "Эпилепсия, судороги"),
        ("fainting", "Обмороки"),
    ):
        if value in diseases:
            items.append(label)
    if "glaucoma" in diseases:
        items.append("Глаукома (осторожно с анестетиком)")
    if "hiv" in diseases:
        items.append("ВИЧ-инфекция")
    if "hepatitis" in diseases:
        items.append("Гепатит B, C")
    if "oncology" in diseases:
        items.append("Онкологическое заболевание")
    if "head_neck_radiation" in diseases:
        items.append("Лучевая терапия головы и шеи (риск остеонекроза)")

    breathing = fields.get("breathing") or []
    if "tuberculosis" in breathing:
        when = _field_value(fields, "tuberculosis_when")
        when_label = {"now": "сейчас", "past": "в прошлом"}.get(when.lower(), when.lower())
        items.append("Туберкулёз" + (f" — {when_label}" if when_label else ""))

    for value, label, detail_key in (
        ("pacemaker", "Кардиостимулятор/дефибриллятор", None),
        ("artificial_valve", "Искусственный клапан сердца", None),
        ("endocarditis", "Эндокардит в прошлом", None),
        ("heart_attack", "Инфаркт", "heart_attack_when"),
        ("stroke", "Инсульт", "stroke_when"),
        ("heart_surgery", "Операция на сердце", "heart_surgery_when"),
    ):
        flag = _heart_flag(fields, value, label, detail_key)
        if flag:
            items.append(flag)
    return items


def _allergy_anamnesis(fields: dict[str, Any]) -> str:
    answer = fields.get("allergy")
    if answer == "no":
        return "Аллергии нет."
    if answer == "unknown":
        text = "Не знает, есть ли аллергия."
    elif answer == "yes":
        text = "Аллергия: да."
    else:
        return "Не отвечено."
    sources = _with_details(fields, "allergy_sources")
    if sources:
        text += f" {sources}."
    reactions = _join(_labels("allergy_reaction", fields.get("allergy_reaction")))
    if reactions:
        text += f" Реакция: {reactions.lower()}."
    return text


def _medications(fields: dict[str, Any]) -> str:
    takes = fields.get("takes_meds")
    if takes == "no":
        return "Постоянно не принимает."
    if takes != "yes":
        return "Не отвечено."
    items = _labels("meds_blood_bones", fields.get("meds_blood_bones"))
    items += [
        _single_label("meds_other", value)
        for value in (fields.get("meds_other") or [])
        if isinstance(value, str)
    ]
    lines: list[str] = []
    if items:
        lines.append(_join(items) + ".")
    dose = _field_value(fields, "meds_dose")
    if dose:
        lines.append(f"{MEDS_DOSE_LABEL}: {dose}.")
    return "\n".join(lines) or "Принимает лекарства, состав не уточнён."


def _life_anamnesis(fields: dict[str, Any]) -> str:
    lines: list[str] = []
    exam_year = _single_label("exam_year", fields.get("exam_year"))
    if exam_year:
        detail = _field_value(fields, "exam_year_detail")
        lines.append(f"Наблюдение у врача: {exam_year.lower()}" + (f" — {detail}" if detail else ""))
    lifestyle = []
    for key, label in (
        ("smoking", "курение"),
        ("alcohol", "алкоголь"),
        ("drugs", "наркотические средства"),
    ):
        value = _single_label(key, fields.get(key))
        if value:
            lifestyle.append(f"{label} — {value.lower()}")
    if lifestyle:
        lines.append("Образ жизни: " + ", ".join(lifestyle))
    women = _women_rows(fields)
    if women:
        lines.append("Женщинам: " + ", ".join(
            f"{row['label'].lower()} — {row['value'].lower()}" for row in women
        ))
    diseases = []
    for field_key, label in (
        ("heart", "сердце и сосуды"),
        ("blood", "кровь и обмен веществ"),
        ("breathing", "дыхание"),
        ("other_diseases", "другое"),
    ):
        value = _diseases_value(fields, field_key)
        if value:
            diseases.append(f"{label} — {value.lower()}")
    if diseases:
        lines.append("Заболевания: " + "; ".join(diseases))
    dental_history = _single_label("dental_history", fields.get("dental_history"))
    if dental_history:
        detail = _field_value(fields, "dental_history_detail")
        lines.append(
            f"Лечение у стоматолога раньше: {dental_history.lower()}"
            + (f" — {detail}" if detail else ""),
        )
    return "\n".join(lines) or "Данных о состоянии здоровья нет."


def _about(fields: dict[str, Any], patient: dict[str, Any], today: date) -> str:
    filled_by = fields.get("filled_by")
    if filled_by == "representative":
        kind = _single_label("representative_kind", fields.get("representative_kind"))
        name = _field_value(fields, "representative_name")
        relation = _field_value(fields, "representative_relation")
        parts = ["Заполняет: законный представитель"]
        if kind:
            parts.append(f"({kind.lower()})")
        if name:
            parts.append(f"— {name}" + (f", {relation}" if relation else ""))
        text = " ".join(parts)
        if fields.get("representative_kind") == "child_under_15":
            age = _age(patient.get("birth_date") or "", today)
            weight = _field_value(fields, "child_weight")
            measured = _field_value(fields, "child_weight_date")
            details = []
            if age is not None:
                details.append(f"ребёнок {age} лет")
            if weight:
                details.append(f"масса {weight} кг")
            if measured:
                details.append(f"дата измерения {measured}")
            if details:
                text += "; " + ", ".join(details)
        return text + "."
    if filled_by == "patient":
        return "Заполняет: пациент."
    return ""


def build_sp12_summary(
    answers: Sp12Answers,
    patient: dict[str, Any],
    *,
    today: date | None = None,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Карточка врача и данные печати для `structured`."""
    moment = today or date.today()
    fields = answers.fields
    important = _important(fields)
    structured: dict[str, Any] = {
        "important": important,
        "important_facts": list(important),
        # Жалоб в этой анкете нет — ключ остаётся пустым для протокола.
        "complaints": "",
        "life_anamnesis": _life_anamnesis(fields),
        "allergy_anamnesis": _allergy_anamnesis(fields),
        "medications": _medications(fields),
        "about": _about(fields, patient, moment),
        "sp12": {"sections": sp12_sections(fields, patient, moment)},
        "sp12_paper_form": build_sp12_paper_form(answers, patient, today=moment),
    }
    return structured, []
