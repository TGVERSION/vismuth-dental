"""Маршрут `sp12`, проверка ответов, ветки и завершение анкеты."""

import pytest

from app.services.dental_sp12.flow import (
    Sp12AnswerError,
    Sp12ConflictError,
    apply_sp12_answer,
    build_sp12_descriptor,
    editable_steps,
    sp12_answers,
    sp12_patient,
    sp12_route,
)
from app.services.dental_sp12.questions import CURRENT_VERSION, FIRST_STEP
from sp12_helpers import MINIMAL_FIELDS, RICH_ANSWERS, questionnaire, submit, walk


# --- маршрут ---------------------------------------------------------------


def current_questionnaire():
    q = questionnaire()
    q.dental_answers = {**q.dental_answers, "version": CURRENT_VERSION}
    return q


def test_current_route_submits_last_screen_and_stores_combined_medications():
    q = current_questionnaire()
    assert [field["key"] for field in build_sp12_descriptor(q).fields] == ["filled_by"]
    steps = {
        **MINIMAL_FIELDS,
        "sp12_meds_1": {"takes_meds": "yes", "meds_other": ["antidepressants"]},
    }
    seen = []
    while q.current_step != "done":
        descriptor = build_sp12_descriptor(q)
        step = descriptor.step_key
        seen.append(step)
        assert descriptor.dental["final_step"] is (step == "sp12_other")
        if step == "sp12_meds_1":
            assert "meds_other" in {field["key"] for field in descriptor.fields}
            with pytest.raises(Sp12AnswerError, match="название антидепрессанта"):
                submit(q, step, steps[step])
            steps[step]["meds_antidepressants_name"] = "сертралин"
        submit(q, step, steps[step])

    assert "sp12_meds_2" not in seen
    assert "sp12_confirm" not in seen
    assert q.status == "completed"
    assert q.dental_answers["fields"]["meds_antidepressants_name"] == "сертралин"
    assert any("сертралин" in row["value"] for section in q.structured["sp12"]["sections"] for row in section["rows"])


def test_current_route_opens_representative_details_and_clears_them_when_role_changes():
    q = current_questionnaire()
    submit(q, "sp12_about", {"filled_by": "representative"})
    assert q.current_step == "sp12_representative"
    submit(q, "sp12_representative", {
        "representative_kind": "incapacitated",
        "representative_name": "Анна Иванова",
        "representative_relation": "опекун",
    })
    assert q.current_step == "sp12_exam_year"
    submit(q, "sp12_exam_year", choice="form:back")
    submit(q, "sp12_representative", choice="form:back")
    submit(q, "sp12_about", {"filled_by": "patient"})
    assert q.current_step == "sp12_exam_year"
    assert "representative_name" not in sp12_answers(q).fields


def test_current_options_match_paper_allergy_sources_and_hide_removed_choices():
    q = current_questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    allergy, sources = build_sp12_descriptor(q).fields
    assert [option["value"] for option in allergy["options"]] == ["no", "yes"]
    assert [option["value"] for option in sources["options"]] == [
        "penicillins", "other_drugs", "dental_anesthesia", "latex",
        "antiseptic", "sulfites", "products_other",
    ]
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_allergy", {"allergy": "unknown"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    drugs = build_sp12_descriptor(q).fields[-1]
    assert [option["value"] for option in drugs["options"]] == ["no", "yes"]


def test_initial_route_is_minimal_eleven_steps():
    route = sp12_route(sp12_answers(questionnaire()))

    assert route == [
        "sp12_about", "sp12_exam_year", "sp12_allergy", "sp12_dental_history",
        "sp12_lifestyle", "sp12_women", "sp12_meds_1", "sp12_heart",
        "sp12_blood", "sp12_other", "sp12_confirm",
    ]
    assert len(route) == 11


@pytest.mark.parametrize("answer,has_reaction", [
    ("yes", True), ("unknown", True), ("no", False),
])
def test_allergy_branch_adds_reaction_step(answer, has_reaction):
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    payload = {"allergy": answer}
    if answer == "yes":
        payload["allergy_sources"] = ["penicillins"]
    submit(q, "sp12_allergy", payload)

    route = sp12_route(sp12_answers(q))
    assert ("sp12_allergy_reaction" in route) is has_reaction
    assert len(route) == (12 if has_reaction else 11)


@pytest.mark.parametrize("answer,has_second", [("yes", True), ("no", False)])
def test_meds_branch_adds_second_meds_step(answer, has_second):
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": answer})

    route = sp12_route(sp12_answers(q))
    assert ("sp12_meds_2" in route) is has_second
    assert q.current_step == ("sp12_meds_2" if has_second else "sp12_heart")


def test_questionnaire_starts_at_about_step():
    assert FIRST_STEP == "sp12_about"


# --- успешное прохождение ---------------------------------------------------


def test_full_route_with_all_branches_completes_and_preserves_answers():
    q = walk(questionnaire(), RICH_ANSWERS)
    answers = sp12_answers(q)

    assert q.status == "completed"
    assert q.current_step == "done"
    assert answers.revision == 12
    assert len(answers.completed_steps) == 12
    assert q.completed_at is not None
    assert q.processing_status == "done"
    assert answers.fields["birth_date"] == "1980-02-03"
    assert answers.fields["child_weight"] == "24.5"
    assert answers.fields["exam_year"] == "yes"
    assert len(answers.fields["heart"]) == 12
    assert "heart_attack" in answers.fields["heart"]
    assert q.structured["complaints"] == ""
    assert q.structured["sp12"]["sections"]
    assert q.structured["sp12_paper_form"]["variant"] == "sp12"


def test_minimal_route_completes_with_eleven_steps():
    q = walk(questionnaire())

    assert q.status == "completed"
    assert q.dental_answers["revision"] == 11
    assert len(q.dental_answers["completed_steps"]) == 11


def test_completed_questionnaire_accepts_no_more_answers():
    q = walk(questionnaire())

    with pytest.raises(Sp12ConflictError):
        submit(q, "done", {})


# --- шаг «Кто заполняет» ----------------------------------------------------


def test_representative_fields_are_required():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="представител"):
        submit(q, "sp12_about", {"filled_by": "representative"})


def test_child_requires_weight_and_measurement_date():
    q = questionnaire()
    fields = {
        "filled_by": "representative",
        "representative_kind": "child_under_15",
        "representative_name": "Иванова Анна",
        "representative_relation": "мать",
    }

    with pytest.raises(Sp12AnswerError, match="Масса тела"):
        submit(q, "sp12_about", fields)
    fields["child_weight"] = "24"
    with pytest.raises(Sp12AnswerError, match="Дата измерения"):
        submit(q, "sp12_about", fields)
    fields["child_weight_date"] = "2026-11-01"
    submit(q, "sp12_about", fields)

    saved = sp12_answers(q).fields
    assert saved["child_weight"] == "24"
    assert saved["child_weight_date"] == "2026-11-01"


def test_incapacitated_representative_does_not_require_child_fields():
    q = questionnaire()
    submit(q, "sp12_about", {
        "filled_by": "representative",
        "representative_kind": "incapacitated",
        "representative_name": "Петров Пётр",
        "representative_relation": "опекун",
    })

    saved = sp12_answers(q).fields
    assert saved["representative_kind"] == "incapacitated"
    assert "child_weight" not in saved


@pytest.mark.parametrize("value", ["0", "201", "-5", "abc", "24.5.1"])
def test_child_weight_is_validated(value):
    q = questionnaire()
    fields = {
        "filled_by": "representative",
        "representative_kind": "child_under_15",
        "representative_name": "Иванова Анна",
        "representative_relation": "мать",
        "child_weight": value,
        "child_weight_date": "2026-11-01",
    }

    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_about", fields)


@pytest.mark.parametrize(("typed", "saved"), [("24,5", "24.5"), ("24.0", "24"), ("7", "7")])
def test_child_weight_normalizes_decimal_comma(typed, saved):
    q = questionnaire()
    submit(q, "sp12_about", {
        "filled_by": "representative",
        "representative_kind": "child_under_15",
        "representative_name": "Иванова Анна",
        "representative_relation": "мать",
        "child_weight": typed,
        "child_weight_date": "2026-11-01",
    })

    assert sp12_answers(q).fields["child_weight"] == saved


def test_child_measurement_date_in_future_is_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="в будущем"):
        submit(q, "sp12_about", {
            "filled_by": "representative",
            "representative_kind": "child_under_15",
            "representative_name": "Иванова Анна",
            "representative_relation": "мать",
            "child_weight": "24",
            "child_weight_date": "2999-01-01",
        })


@pytest.mark.parametrize("value", ["01.02.2020", "2020-13-01", "2020-02-30", "вчера"])
def test_child_measurement_date_format_is_validated(value):
    q = questionnaire()
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_about", {
            "filled_by": "representative",
            "representative_kind": "child_under_15",
            "representative_name": "Иванова Анна",
            "representative_relation": "мать",
            "child_weight": "24",
            "child_weight_date": value,
        })


def test_invisible_fields_are_dropped_instead_of_saved():
    q = questionnaire()
    submit(q, "sp12_about", {
        "filled_by": "patient",
        "representative_name": "Лишнее",
        "child_weight": "24",
    })

    saved = sp12_answers(q).fields
    assert saved["filled_by"] == "patient"
    assert "representative_name" not in saved
    assert "child_weight" not in saved


# --- остальные шаги --------------------------------------------------------


def test_allergy_yes_requires_a_source_and_unknown_sources_are_checked():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})

    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_allergy", {"allergy": "yes"})
    # «Не знаю» — источник можно не выбирать.
    submit(q, "sp12_allergy", {"allergy": "unknown"})
    assert sp12_answers(q).fields["allergy"] == "unknown"

    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_allergy", {"allergy": "yes", "allergy_sources": ["unknown"]})


def test_allergy_detail_is_saved_only_for_selected_option():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {
        "allergy": "yes",
        "allergy_sources": ["other_drugs"],
        "allergy_other_drugs": "аспирин",
        "allergy_products": "не выбран — не сохраняется",
    })

    saved = sp12_answers(q).fields
    assert saved["allergy_other_drugs"] == "аспирин"
    assert "allergy_products" not in saved


def test_exclusive_none_cannot_be_mixed_with_other_values():
    q = walk_until("sp12_heart")

    with pytest.raises(Sp12AnswerError, match="Ничего из этого нет"):
        submit(q, "sp12_heart", {"heart": ["none", "high_pressure"]})


def test_none_is_accepted_as_required_multi_answer():
    q = walk_until("sp12_heart")
    submit(q, "sp12_heart", {"heart": ["none"]})

    assert sp12_answers(q).fields["heart"] == ["none"]


@pytest.mark.parametrize("value", ["0", "43", "12.5"])
def test_pregnancy_weeks_are_integer_in_range(value):
    q = walk_until("sp12_women")

    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_women", {"pregnancy": "yes", "pregnancy_weeks": value,
                                 "breastfeeding": "no"})


def test_pregnancy_weeks_are_saved():
    q = walk_until("sp12_women")
    submit(q, "sp12_women", {"pregnancy": "yes", "pregnancy_weeks": "12",
                             "breastfeeding": "no"})

    assert sp12_answers(q).fields["pregnancy_weeks"] == "12"


def test_unknown_field_for_step_is_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="Неизвестное поле"):
        submit(q, "sp12_about", {"filled_by": "patient", "exam_year": "yes"})


def test_missing_required_single_is_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="Заполните поле"):
        submit(q, "sp12_about", {})


def test_invalid_single_value_is_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_about", {"filled_by": "self"})


def test_too_long_text_is_rejected_without_truncation():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="2000"):
        submit(q, "sp12_about", {
            "filled_by": "representative",
            "representative_kind": "incapacitated",
            "representative_name": "а" * 2001,
            "representative_relation": "опекун",
        })


def test_maximum_length_text_is_accepted():
    q = questionnaire()
    submit(q, "sp12_about", {
        "filled_by": "representative",
        "representative_kind": "incapacitated",
        "representative_name": "а" * 2000,
        "representative_relation": "опекун",
    })

    assert len(sp12_answers(q).fields["representative_name"]) == 2000


# --- ревизия, шаг и возврат -------------------------------------------------


def test_stale_revision_gives_conflict():
    q = questionnaire()

    with pytest.raises(Sp12ConflictError, match="Ответы изменились"):
        submit(q, "sp12_about", {"filled_by": "patient"}, revision=5)


def test_answer_for_wrong_step_gives_conflict():
    q = questionnaire()

    with pytest.raises(Sp12ConflictError, match="Expected step"):
        submit(q, "sp12_exam_year", {"exam_year": "no"})


def test_back_moves_to_previous_step_and_keeps_answers():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "yes", "exam_year_detail": "кардиолог"})
    assert q.current_step == "sp12_allergy"

    submit(q, "sp12_allergy", choice="form:back")

    assert q.current_step == "sp12_exam_year"
    saved = sp12_answers(q)
    assert saved.fields["exam_year"] == "yes"
    assert saved.revision == 3


def test_back_on_first_step_is_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="Предыдущий раздел недоступен"):
        submit(q, "sp12_about", choice="form:back")


def test_back_with_payload_is_rejected():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})

    with pytest.raises(Sp12AnswerError, match="Возврат не должен содержать ответ"):
        submit(q, "sp12_exam_year", {"exam_year": "no"}, choice="form:back")


def test_skip_and_unknown_action_are_rejected():
    q = questionnaire()

    with pytest.raises(Sp12AnswerError, match="Пропуск недоступен"):
        apply_sp12_answer(q, step_key="sp12_about", fields={"filled_by": "patient"},
                          skip=True, revision=0)
    with pytest.raises(Sp12AnswerError, match="Действие недоступно"):
        submit(q, "sp12_about", {"filled_by": "patient"}, choice="form")


def test_editable_steps_are_previous_completed_steps():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})

    assert editable_steps(q, sp12_answers(q)) == ["sp12_about", "sp12_exam_year"]


# --- смена веток -----------------------------------------------------------


def test_switching_allergy_to_no_removes_reaction_answers_and_step():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {
        "allergy": "yes",
        "allergy_sources": ["penicillins"],
        "allergy_other_drugs": "лишнее",
    })
    submit(q, "sp12_allergy_reaction", {"allergy_reaction": ["rash_itch"]})
    # Возврат идёт от текущего шага: dental_history → reaction → allergy.
    submit(q, "sp12_dental_history", choice="form:back")
    submit(q, "sp12_allergy_reaction", choice="form:back")
    assert q.current_step == "sp12_allergy"

    submit(q, "sp12_allergy", {"allergy": "no"})

    saved = sp12_answers(q)
    assert saved.fields["allergy"] == "no"
    assert "allergy_sources" not in saved.fields
    assert "allergy_reaction" not in saved.fields
    assert "allergy_other_drugs" not in saved.fields
    assert "sp12_allergy_reaction" not in sp12_route(saved)
    assert "sp12_allergy_reaction" not in saved.completed_steps


def test_switching_meds_to_no_removes_second_meds_answers():
    q = walk_until("sp12_meds_2", {"sp12_meds_1": {"takes_meds": "yes"}})
    submit(q, "sp12_meds_2", {
        "meds_other": ["antidepressants"], "meds_antidepressants_name": "сертралин",
    })
    # Возврат идёт от текущего шага: heart → meds_2 → meds_1.
    submit(q, "sp12_heart", choice="form:back")
    submit(q, "sp12_meds_2", choice="form:back")
    assert q.current_step == "sp12_meds_1"

    submit(q, "sp12_meds_1", {"takes_meds": "no"})

    saved = sp12_answers(q)
    assert "meds_other" not in saved.fields
    assert "meds_antidepressants_name" not in saved.fields
    assert "sp12_meds_2" not in sp12_route(saved)
    assert q.current_step == "sp12_heart"


# --- финальная проверка ----------------------------------------------------


def test_confirm_without_required_answers_is_rejected():
    q = questionnaire()
    q.dental_answers = {
        "variant": "sp12", "version": 1, "revision": 2,
        "fields": {"birth_date": "1980-02-03", "filled_by": "patient", "allergy": "no"},
        "completed_steps": ["sp12_about", "sp12_allergy"],
    }
    q.current_step = "sp12_confirm"

    with pytest.raises(Sp12AnswerError, match="Заполните обязательное поле"):
        submit(q, "sp12_confirm", {"confirm": "yes"})


def test_confirm_requires_explicit_confirmation():
    q = walk_until("sp12_confirm")
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_confirm", {})


# --- разбор сохранённого JSON ---------------------------------------------


def test_corrupted_dental_answers_are_read_tolerantly():
    q = questionnaire(dental_answers={
        "variant": "sp12",
        "fields": {"exam_year": "no", "allergy": 123},
        "completed_steps": ["sp12_about", 5],
        "revision": "7",
    })

    answers = sp12_answers(q)

    assert answers.fields == {"exam_year": "no"}
    assert answers.completed_steps == ["sp12_about"]
    assert answers.revision == 7


def test_patient_header_uses_snapshot_names_and_birth_date():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})

    assert sp12_patient(q, sp12_answers(q)) == {
        "last_name": "Иванова",
        "first_name": "Ольга",
        "middle_name": "Сергеевна",
        "birth_date": "1980-02-03",
    }


def test_birth_date_survives_all_steps():
    q = walk(questionnaire())

    assert sp12_answers(q).fields["birth_date"] == "1980-02-03"
    assert q.structured["sp12_paper_form"]["patient"]["birth_date"] == "1980-02-03"


# --- вспомогательные функции ----------------------------------------------


def walk_until(step_key, answers=None):
    """Проходит анкету до нужного шага минимальными ответами (или заданными)."""
    q = questionnaire()
    overrides = dict(answers or {})
    guard = 0
    while q.current_step != step_key:
        guard += 1
        if guard > 20:
            raise AssertionError(f"не дошли до {step_key}: {q.current_step}")
        current = q.current_step
        submit(q, current, overrides.get(current, MINIMAL_FIELDS[current]))
    return q


def test_removed_detail_is_cleared_from_answers_and_print():
    """Снятый вариант не оставляет прежнее уточнение в ответах и на печати."""
    q = walk_until("sp12_allergy", {"sp12_allergy": {
        "allergy": "yes", "allergy_sources": ["other_drugs"],
        "allergy_other_drugs": "сульфаниламиды",
    }})
    submit(q, "sp12_allergy", {
        "allergy": "yes", "allergy_sources": ["penicillins"],
    })
    saved = sp12_answers(q)
    assert "allergy_other_drugs" not in saved.fields

    walk(q)
    source = next(
        item for item in q.structured["sp12_paper_form"]["blocks"]["allergy"]["sources"]
        if item["value"] == "other_drugs"
    )
    assert source["detail"] == ""
    assert source["selected"] is False


def test_general_link_does_not_ask_patient_name_or_birth_date():
    """Общая ссылка СП12: ФИО и дата рождения пациента не запрашиваются."""
    q = questionnaire(
        patient_last_name=None,
        patient_first_name=None,
        patient_middle_name=None,
        dental_answers={
            "variant": "sp12", "version": 1, "fields": {}, "completed_steps": [],
            "revision": 0, "patient_name_known": False, "general_link": True,
        },
    )
    route = sp12_route(sp12_answers(q))
    assert route[0] == "sp12_about"
    assert "sp12_patient" not in route
    assert route[-1] == "sp12_confirm"

    walk(q)
    saved = sp12_answers(q)
    assert "birth_date" not in saved.fields
    assert q.patient_last_name is None
    patient = q.structured["sp12_paper_form"]["patient"]
    assert patient["last_name"] == ""
    assert patient["birth_date"] == ""
    about = q.structured["sp12"]["sections"][0]
    assert about["title"] == "Кто заполняет анкету"
    assert all(row["label"] not in {"ФИО", "Дата рождения"} for row in about["rows"])


def test_male_patient_skips_women_step():
    q = questionnaire(patient_first_name="Пётр", patient_middle_name="Иванович")
    assert "sp12_women" not in sp12_route(sp12_answers(q))

    walk(q)
    assert q.status == "completed"
    saved = sp12_answers(q)
    assert "pregnancy" not in saved.fields
    assert "breastfeeding" not in saved.fields


def test_female_and_unknown_name_keep_women_step():
    female = questionnaire(patient_first_name="Ольга", patient_middle_name="Сергеевна")
    assert "sp12_women" in sp12_route(sp12_answers(female))

    unknown = questionnaire(patient_first_name="Саша", patient_middle_name=None)
    assert "sp12_women" in sp12_route(sp12_answers(unknown))


def test_child_under_15_does_not_get_women_step():
    q = questionnaire()
    submit(q, "sp12_about", {
        "filled_by": "representative",
        "representative_kind": "child_under_15",
        "representative_name": "Иванова Анна",
        "representative_relation": "мать",
        "child_weight": "24",
        "child_weight_date": "2026-11-01",
    })
    assert "sp12_women" not in sp12_route(sp12_answers(q))


def test_general_link_asks_sex_before_women_and_skips_for_male():
    def anonymous():
        return questionnaire(
            patient_last_name=None,
            patient_first_name=None,
            patient_middle_name=None,
            dental_answers={
                "variant": "sp12", "version": 1,
                "fields": {"birth_date": "1990-01-01"},
                "completed_steps": [], "revision": 0,
                "patient_name_known": False,
                "general_link": True,
            },
        )

    q = anonymous()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    submit(q, "sp12_allergy", {"allergy": "no"})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    assert q.current_step == "sp12_sex"
    assert "sp12_women" in sp12_route(sp12_answers(q))

    submit(q, "sp12_sex", {"patient_sex": "male"})
    assert "sp12_women" not in sp12_route(sp12_answers(q))
    assert q.current_step == "sp12_meds_1"

    q = anonymous()
    for step, fields in [
        ("sp12_about", {"filled_by": "patient"}),
        ("sp12_exam_year", {"exam_year": "no"}),
        ("sp12_allergy", {"allergy": "no"}),
        ("sp12_dental_history", {"dental_history": "none"}),
        ("sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"}),
        ("sp12_sex", {"patient_sex": "female"}),
    ]:
        submit(q, step, fields)
    assert q.current_step == "sp12_women"


def test_future_birth_date_is_rejected():
    q = questionnaire(
        current_step="sp12_patient",
        dental_answers={
            "variant": "sp12", "version": 1, "fields": {},
            "completed_steps": [], "revision": 0,
            "patient_name_known": False,
        },
    )
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_patient", {
            "patient_last_name": "Петров", "patient_first_name": "Иван",
            "patient_middle_name": "Иванович", "birth_date": "2999-01-01",
        })


def test_general_link_can_edit_sex_via_back():
    def anonymous():
        return questionnaire(
            patient_last_name=None,
            patient_first_name=None,
            patient_middle_name=None,
            dental_answers={
                "variant": "sp12", "version": 1,
                "fields": {},
                "completed_steps": [], "revision": 0,
                "patient_name_known": False, "general_link": True,
            },
        )

    # Пол: после ответа шаг остаётся в маршруте, «Назад» с лекарств ведёт к полу.
    q = anonymous()
    while q.current_step != "sp12_sex":
        submit(q, q.current_step, MINIMAL_FIELDS[q.current_step])
    submit(q, "sp12_sex", {"patient_sex": "male"})
    assert q.current_step == "sp12_meds_1"
    submit(q, "sp12_meds_1", choice="form:back")
    assert q.current_step == "sp12_sex"
    submit(q, "sp12_sex", {"patient_sex": "female"})
    assert q.current_step == "sp12_women"

    # ФИО/дата рождения в общей ссылке не спрашиваются; «Назад» с подтверждения
    # ведёт к последнему разделу, а не к шагу данных пациента.
    assert "sp12_patient" not in sp12_route(sp12_answers(q))


def test_selected_details_must_be_filled():
    q = questionnaire()
    submit(q, "sp12_about", {"filled_by": "patient"})
    submit(q, "sp12_exam_year", {"exam_year": "no"})
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_allergy", {
            "allergy": "yes", "allergy_sources": ["other_drugs"],
        })
    submit(q, "sp12_allergy", {
        "allergy": "yes", "allergy_sources": ["other_drugs"],
        "allergy_other_drugs": "Аспирин",
    })
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_allergy_reaction", {})
    submit(q, "sp12_allergy_reaction", {"allergy_reaction": ["rash_itch"]})
    submit(q, "sp12_dental_history", {"dental_history": "none"})
    submit(q, "sp12_lifestyle", {"smoking": "no", "alcohol": "no", "drugs": "no"})
    submit(q, "sp12_women", {"pregnancy": "no", "breastfeeding": "no"})
    submit(q, "sp12_meds_1", {"takes_meds": "yes"})
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_meds_2", {"meds_other": ["antidepressants"]})
    submit(q, "sp12_meds_2", {
        "meds_other": ["antidepressants"], "meds_antidepressants_name": "Сертралин",
    })
    submit(q, "sp12_heart", {"heart": ["none"]})
    submit(q, "sp12_blood", {"blood": ["none"]})
    with pytest.raises(Sp12AnswerError):
        submit(q, "sp12_other", {
            "breathing": ["none"], "other_diseases": ["other"],
        })
