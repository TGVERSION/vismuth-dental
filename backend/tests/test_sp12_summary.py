"""Карточка врача и поля протокола для `sp12` (`structured`)."""

from datetime import date

import pytest

from app.services.dental_sp12.flow import sp12_answers, sp12_patient
from app.services.dental_sp12.paper_form import build_sp12_paper_form
from app.services.dental_sp12.summary import build_sp12_summary
from sp12_helpers import RICH_ANSWERS, questionnaire, walk

TODAY = date(2026, 12, 9)


def summarized():
    q = walk(questionnaire(), RICH_ANSWERS)
    answers = sp12_answers(q)
    return q, answers, q.structured


def summarized_adult():
    """Те же богатые ответы, но заполняет взрослая пациентка."""
    rich = {**RICH_ANSWERS, "sp12_about": {"filled_by": "patient"}}
    q = walk(questionnaire(), rich)
    answers = sp12_answers(q)
    return q, answers, q.structured


def test_structured_has_protocol_keys_and_sp12_card():
    q, _, structured = summarized()

    for key in (
        "important", "important_facts", "complaints", "life_anamnesis",
        "allergy_anamnesis", "medications", "about", "sp12", "sp12_paper_form",
    ):
        assert key in structured
    assert structured["complaints"] == ""
    assert q.gaps == []


def test_paper_form_and_summary_are_deterministic():
    q, answers, structured = summarized()
    patient = sp12_patient(q, answers)
    rebuilt, gaps = build_sp12_summary(answers, patient, today=q.completed_at.date())

    assert rebuilt == structured
    assert gaps == []


def test_sections_follow_file_order():
    _, _, structured = summarized_adult()

    assert [section["id"] for section in structured["sp12"]["sections"]] == [
        "about", "exam_year", "allergy", "dental_history", "lifestyle",
        "women", "medications", "heart", "blood", "other",
    ]
    titles = [section["title"] for section in structured["sp12"]["sections"]]
    assert titles[1] == "1. Наблюдение у врача"
    assert titles[-1] == "7. Дыхание и другое"


def test_about_section_describes_representative_and_child():
    _, _, structured = summarized()
    about = structured["sp12"]["sections"][0]
    rows = {row["label"]: row["value"] for row in about["rows"]}

    assert rows["ФИО"] == "Иванова Ольга Сергеевна"
    assert rows["Дата рождения"] == "03.02.1980"
    assert rows["Заполняет"] == "Законный представитель"
    assert rows["Кто представитель"] == "Ребёнок до 15 лет"
    assert rows["ФИО законного представителя"] == "Иванова Анна Алексеевна"
    assert rows["Кем приходится"] == "мать"
    assert rows["Масса тела ребёнка, кг"] == "24.5"
    assert rows["Дата измерения массы тела"] == "01.11.2026"
    assert "законный представитель" in structured["about"]
    assert "ребёнок " in structured["about"] and " лет" in structured["about"]
    assert "масса 24.5 кг" in structured["about"]


def test_exam_year_section_joins_answer_and_written_detail():
    _, _, structured = summarized()
    section = next(s for s in structured["sp12"]["sections"] if s["id"] == "exam_year")

    assert section["rows"] == [{
        "label": "Наблюдаетесь у врача, лечились в больнице за последний год?",
        "value": "Да — кардиолог, ГБ № 2",
    }]


def test_allergy_anamnesis_for_doctor_mentions_sources_and_reaction():
    _, _, structured = summarized()
    allergy = structured["allergy_anamnesis"]

    assert allergy.startswith("Аллергия: да.")
    assert "Другие лекарства — аспирин" in allergy
    assert "Пенициллины (амоксициллин, амоксиклав)" in allergy
    assert "Реакция:" in allergy
    assert "отёк лица, губ" in allergy


def test_medications_protocol_field_lists_thinners_and_dose():
    _, _, structured = summarized()
    medications = structured["medications"]

    assert "Антикоагулянты: варфарин, ксарелто, эликвис, прадакса" in medications
    assert "Антиагреганты" in medications
    assert "Препарат, доза, последний приём: эликвис 5 мг" in medications


def test_life_anamnesis_includes_all_sections_text():
    _, _, structured = summarized_adult()
    life = structured["life_anamnesis"]

    assert "Наблюдение у врача: да — кардиолог, ГБ № 2" in life
    assert "Образ жизни:" in life
    assert "Женщинам: беременность — да, 12 нед., кормление грудью — да" in life
    assert "Заболевания: сердце и сосуды" in life
    assert "кровь и обмен веществ" in life
    assert "дыхание" in life
    assert "другое" in life
    assert "Лечение у стоматолога раньше: осложнения — кровотечение" in life


def test_other_section_does_not_duplicate_other_text():
    _, _, structured = summarized_adult()
    rows = {row["label"]: row["value"] for row in structured["sp12"]["sections"][-1]["rows"]}
    assert rows["Другое"].lower().count("мигрень") == 1
    assert "другое — мигрень" in rows["Другое"].lower()


def test_important_contains_red_flags_from_contract():
    _, _, structured = summarized_adult()
    important = structured["important"]

    assert structured["important_facts"] == important
    assert any("Аллергия" in item for item in important)
    assert any("антикоагулянты" in item.lower() for item in important)
    assert any("Антирезорбтивная терапия" in item for item in important)
    assert any("Анемия (B12-дефицитная)" in item for item in important)
    assert any("Беременность: 12 нед." in item for item in important)
    assert any("Кормление грудью" in item for item in important)
    assert any("Эпилепсия" in item for item in important)
    assert any("Обмороки" in item for item in important)
    assert any("Кардиостимулятор" in item for item in important)
    assert any("Искусственный клапан" in item for item in important)
    assert any("Эндокардит" in item for item in important)
    assert any("Инфаркт — 2019" in item for item in important)
    assert any("Инсульт — 2021" in item for item in important)
    assert any("Онкологическое заболевание" in item for item in important)
    assert any("Лучевая терапия головы и шеи" in item for item in important)
    assert any("Туберкулёз — в прошлом" in item for item in important)
    assert any("Гипертиреоз" in item for item in important)
    assert any("Феохромоцитома" in item for item in important)
    assert any("Глаукома" in item for item in important)
    assert any("ВИЧ-инфекция" in item for item in important)
    assert any("Гепатит" in item for item in important)


def test_minimal_answers_have_no_red_flags_and_negative_protocol_texts():
    q = walk(questionnaire())
    structured = q.structured

    assert structured["important"] == []
    assert structured["important_facts"] == []
    assert structured["allergy_anamnesis"] == "Аллергии нет."
    assert structured["medications"] == "Постоянно не принимает."
    assert structured["about"] == "Заполняет: пациент."
    assert "Наблюдение у врача: нет" in structured["life_anamnesis"]
    assert "Лечение у стоматолога раньше: не лечился(ась)" in structured["life_anamnesis"]
    assert structured["complaints"] == ""


def test_allergy_unknown_is_reported_without_asserting_absence():
    q = walk(questionnaire(), {
        "sp12_allergy": {"allergy": "unknown"},
        "sp12_allergy_reaction": {"allergy_reaction": ["rash_itch"]},
    })
    structured = q.structured

    assert structured["allergy_anamnesis"].startswith("Не знает, есть ли аллергия.")
    assert "Реакция: сыпь, зуд" in structured["allergy_anamnesis"]
    assert any("пациент не знает" in item for item in structured["important"])


def test_breastfeeding_alone_flags_lactation():
    q = walk(questionnaire(), {
        "sp12_women": {"pregnancy": "no", "breastfeeding": "yes"},
    })
    important = q.structured["important"]

    assert any("Кормление грудью" in item for item in important)
    assert not any("Беременность" in item for item in important)


def test_sections_show_none_marker_instead_of_condition_list():
    q = walk(questionnaire())
    sections = {section["id"]: section for section in q.structured["sp12"]["sections"]}

    assert sections["heart"]["rows"][0]["value"] == "Ничего из этого нет"
    assert sections["blood"]["rows"][0]["value"] == "Ничего из этого нет"
    assert sections["other"]["rows"] == [
        {"label": "Дыхание", "value": "Ничего из этого нет"},
        {"label": "Другое", "value": "Ничего из этого нет"},
    ]


def test_paper_form_lives_in_structured_for_printing():
    q, answers, structured = summarized()
    expected = build_sp12_paper_form(answers, sp12_patient(q, answers), today=TODAY)

    assert structured["sp12_paper_form"]["variant"] == "sp12"
    assert structured["sp12_paper_form"]["header"] == expected["header"]
    assert structured["sp12_paper_form"]["patient"] == expected["patient"]
    assert "risk_assessment" not in structured["sp12_paper_form"]
