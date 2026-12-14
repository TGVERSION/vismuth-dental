"""Дескриптор шага `sp12`: поля, видимость, прогресс, навигация и `done`."""

import pytest

from app.services.dental_sp12.flow import build_sp12_descriptor, sp12_answers
from app.services.dental_sp12.questions import (
    ALLERGY_REACTION_QUESTION,
    CONSENT_TEXT,
    DISEASES_INTRO,
    EXAM_YEAR_QUESTION,
    FIELDS,
)
from sp12_helpers import MINIMAL_FIELDS, questionnaire, submit, walk


def field_map(descriptor):
    return {field["key"]: field for field in descriptor.fields}


def test_about_descriptor_matches_contract_fields():
    descriptor = build_sp12_descriptor(questionnaire())

    assert descriptor.step_key == "sp12_about"
    assert descriptor.step_type == "sp12_form"
    assert descriptor.title == "Кто заполняет анкету"
    assert descriptor.dental_form == "sp12"
    assert descriptor.completed is False
    assert descriptor.allow_skip is False
    assert descriptor.allow_none is False
    fields = field_map(descriptor)
    assert list(fields) == [
        "filled_by", "representative_kind", "representative_name",
        "representative_relation", "child_weight", "child_weight_date",
    ]
    filled_by = fields["filled_by"]
    assert filled_by["kind"] == "single"
    assert filled_by["required"] is True
    assert filled_by["options"] == [
        {"value": "patient", "label": "Пациент"},
        {"value": "representative", "label": "Законный представитель"},
    ]
    assert fields["representative_kind"]["visible_if"] == {
        "key": "filled_by", "in": ["representative"],
    }
    assert fields["representative_name"]["text"] == {
        "placeholder": None, "multiline": False, "max_length": 2000,
    }
    assert fields["child_weight"]["numeric"] == {"min": 1, "max": 200, "decimals": True}
    assert fields["child_weight_date"]["kind"] == "date"
    assert fields["child_weight_date"]["visible_if"] == {
        "key": "representative_kind", "in": ["child_under_15"],
    }


def test_exam_year_descriptor_has_hint_and_conditional_detail():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    descriptor = build_sp12_descriptor(q)
    fields = field_map(descriptor)

    assert descriptor.step_key == "sp12_exam_year"
    assert fields["exam_year"]["label"] == EXAM_YEAR_QUESTION
    assert fields["exam_year_detail"]["required"] is False
    assert fields["exam_year_detail"]["text"]["placeholder"].startswith("Например: кардиолог")
    assert fields["exam_year_detail"]["visible_if"] == {"key": "exam_year", "in": ["yes"]}


def test_allergy_sources_descriptor_has_seven_options_with_details():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    fields = field_map(build_sp12_descriptor(q))
    sources = fields["allergy_sources"]

    assert sources["kind"] == "multi"
    assert sources["required"] is False
    assert sources["visible_if"] == {"key": "allergy", "in": ["yes", "unknown"]}
    assert [option["value"] for option in sources["options"]] == [
        "penicillins", "other_drugs", "dental_anesthesia", "latex",
        "antiseptic", "sulfites", "products_other",
    ]
    details = {option["value"]: option.get("detail") for option in sources["options"]}
    assert details["other_drugs"] == {
        "kind": "text", "key": "allergy_other_drugs", "placeholder": "Какие лекарства",
    }
    assert details["dental_anesthesia"]["key"] == "allergy_anesthesia"
    assert details["antiseptic"]["placeholder"] == "Какой антисептик"
    assert details["products_other"]["placeholder"] == "Что именно"
    assert details["penicillins"] is None


def test_allergy_reaction_step_appears_only_for_yes_or_unknown():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "yes", "allergy_sources": ["penicillins"]})
    descriptor = build_sp12_descriptor(q)

    assert descriptor.step_key == "sp12_allergy_reaction"
    assert descriptor.title == "Как проявлялась аллергия"
    assert field_map(descriptor)["allergy_reaction"]["label"] == ALLERGY_REACTION_QUESTION
    assert field_map(descriptor)["allergy_reaction"]["required"] is False


@pytest.mark.parametrize("step_key", ["sp12_heart", "sp12_blood"])
def test_disease_step_has_none_option_and_required_multi(step_key):
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "no"})
    while q.current_step != step_key:
        submit(q, q.current_step, MINIMAL_FIELDS[q.current_step])
    fields = field_map(build_sp12_descriptor(q))
    diseases = fields[step_key.replace("sp12_", "")]
    option_values = [option["value"] for option in diseases["options"]]

    assert diseases["required"] is True
    assert option_values[-1] == "none"
    assert diseases["options"][-1]["exclusive"] is True


def test_heart_options_carry_when_details():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "no"})
    fields = field_map(build_sp12_descriptor(q))
    options = {option["value"]: option for option in fields["heart"]["options"]}

    assert options["heart_attack"]["detail"]["key"] == "heart_attack_when"
    assert options["heart_attack"]["detail"]["placeholder"] == "Когда"
    assert options["stroke"]["detail"]["placeholder"] == "Когда"
    assert options["heart_surgery"]["detail"]["placeholder"] == "Когда"
    assert "detail" not in options["high_pressure"]


def test_blood_nested_details_are_multi_with_labels():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "no"})
    submit(q, "sp12_heart", {"heart": ["none"]})
    fields = field_map(build_sp12_descriptor(q))
    options = {option["value"]: option for option in fields["blood"]["options"]}

    assert options["anemia"]["detail"] == {
        "kind": "multi", "key": "anemia_b12",
        "options": [{"value": "b12", "label": "B12-дефицитная"}],
    }
    assert options["thyroid"]["detail"]["key"] == "thyroid_hyper"
    assert options["thyroid"]["detail"]["options"] == [
        {"value": "hyperthyroidism", "label": "Гипертиреоз"},
    ]


def test_other_step_has_disease_text_visible_on_other_option():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "no"})
    submit(q, "sp12_heart", {"heart": ["none"]})
    submit(q, "sp12_blood", {"blood": ["none"]})
    fields = field_map(build_sp12_descriptor(q))
    diseases = {option["value"]: option for option in fields["other_diseases"]["options"]}
    tuberculosis = {
        option["value"]: option for option in fields["breathing"]["options"]
    }["tuberculosis"]

    assert tuberculosis["detail"]["kind"] == "single"
    assert tuberculosis["detail"]["options"] == [
        {"value": "now", "label": "Сейчас"}, {"value": "past", "label": "В прошлом"},
    ]
    assert "other" in diseases
    assert diseases["other"]["detail"]["key"] == "other_disease_text"
    assert diseases["other"]["detail"]["placeholder"] == "Что ещё"
    assert "other_disease_text" not in fields


def test_confirm_step_carries_consent_text():
    q = walk_until_confirm()
    descriptor = build_sp12_descriptor(q)

    assert descriptor.step_key == "sp12_confirm"
    assert descriptor.text == CONSENT_TEXT
    assert field_map(descriptor)["confirm"]["required"] is True


def test_heart_step_carries_diseases_intro_text():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "no"})
    descriptor = build_sp12_descriptor(q)

    assert descriptor.text == DISEASES_INTRO


def test_dental_metadata_matches_contract_example():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    descriptor = build_sp12_descriptor(q)
    dental = descriptor.dental

    assert dental["form"] == "sp12"
    assert dental["revision"] == 3
    assert dental["completed_steps"] == [
        "sp12_about", "sp12_exam_year", "sp12_allergy",
    ]
    assert dental["progress"] == {
        "current": 4, "total": 11, "label": "Лечение у стоматолога раньше",
    }
    assert dental["patient"] == {
        "last_name": "Иванова", "first_name": "Ольга",
        "middle_name": "Сергеевна", "birth_date": "1980-02-03",
    }
    assert dental["answers"]["fields"]["exam_year"] == "no"
    assert dental["answers"]["completed_steps"] == dental["completed_steps"]


def test_confirm_descriptor_contains_review_for_checking_answers():
    q = questionnaire()
    while q.current_step != "sp12_confirm":
        submit(q, q.current_step, MINIMAL_FIELDS[q.current_step])
    descriptor = build_sp12_descriptor(q)
    assert descriptor.step_key == "sp12_confirm"
    review = descriptor.dental["sp12_review"]
    assert any(section["id"] == "about" for section in review)
    assert any(section["id"] == "medications" for section in review)


def test_done_descriptor_finalizes_questionnaire():
    q = walk(questionnaire(), {"sp12_meds_1": {"takes_meds": "yes"}})
    descriptor = build_sp12_descriptor(q)

    assert descriptor.step_key == "done"
    assert descriptor.step_type == "done"
    assert descriptor.completed is True
    assert descriptor.title == "Спасибо, анкета у врача"
    assert descriptor.dental_form == "sp12"
    assert descriptor.fields == []
    assert descriptor.dental["progress"] == {"current": 12, "total": 12, "label": "Готово"}


def test_back_navigation_lists_completed_previous_sections():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", choice="form:back")
    descriptor = build_sp12_descriptor(q)

    assert descriptor.step_key == "sp12_exam_year"
    assert descriptor.dental["editable_steps"] == ["sp12_about"]
    assert descriptor.dental["navigation"] == [
        {"step_key": "sp12_about", "label": "Кто заполняет анкету"},
    ]


def test_stale_current_step_is_restored_to_first_unanswered():
    q = questionnaire()
    q.current_step = "legacy_step"

    descriptor = build_sp12_descriptor(q)

    assert descriptor.step_key == "sp12_about"
    assert q.current_step == "sp12_about"


def test_descriptor_uses_snapshot_revision_not_client_data():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    first = build_sp12_descriptor(q)

    submit(q, "sp12_allergy", choice="form:back")
    second = build_sp12_descriptor(q)

    assert first.dental["revision"] == 2
    assert second.dental["revision"] == 3
    assert second.step_key == "sp12_exam_year"


def walk_until_confirm():
    q = questionnaire()
    while q.current_step != "sp12_confirm":
        submit(q, q.current_step, MINIMAL_FIELDS[q.current_step])
    return q
