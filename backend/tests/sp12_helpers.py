"""Общие заготовки тестов варианта `sp12` (не собирается pytest как тесты)."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.models.questionnaire import Questionnaire
from app.services.dental_sp12.flow import apply_sp12_answer, sp12_answers
from app.services.dental_sp12.questions import FIRST_STEP

BIRTH_DATE = "1980-02-03"

# Минимальные обязательные ответы по шагам (ветки — «нет»).
MINIMAL_FIELDS: dict[str, dict[str, Any]] = {
    "sp12_about": {"filled_by": "patient"},
    "sp12_exam_year": {"exam_year": "no"},
    "sp12_allergy": {"allergy": "no"},
    "sp12_allergy_reaction": {"allergy_reaction": ["rash_itch"]},
    "sp12_dental_history": {"dental_history": "none"},
    "sp12_lifestyle": {"smoking": "no", "alcohol": "no", "drugs": "no"},
    "sp12_sex": {"patient_sex": "female"},
    "sp12_women": {"pregnancy": "no", "breastfeeding": "no"},
    "sp12_meds_1": {"takes_meds": "no"},
    "sp12_meds_2": {},
    "sp12_heart": {"heart": ["none"]},
    "sp12_blood": {"blood": ["none"]},
    "sp12_other": {"breathing": ["none"], "other_diseases": ["none"]},
    "sp12_confirm": {"confirm": "yes"},
}


def questionnaire(**overrides: Any) -> Questionnaire:
    base = {
        "kind": "dental",
        "dental_form": "sp12",
        "status": "in_progress",
        "current_step": FIRST_STEP,
        "dental_answers": {
            "variant": "sp12",
            "version": 1,
            "fields": {"birth_date": BIRTH_DATE},
            "completed_steps": [],
            "revision": 0,
        },
        "patient_last_name": "Иванова",
        "patient_first_name": "Ольга",
        "patient_middle_name": "Сергеевна",
    }
    base.update(overrides)
    return Questionnaire(**base)


def submit(
    q: Questionnaire,
    step_key: str,
    fields: dict[str, Any] | None = None,
    *,
    choice: str | None = None,
    revision: int | None = None,
) -> Any:
    """Отправляет ответ с актуальной ревизией (если не задана явно)."""
    current = sp12_answers(q).revision if revision is None else revision
    return apply_sp12_answer(
        q,
        step_key=step_key,
        fields=fields,
        choice=choice,
        revision=current,
    )


def walk(q: Questionnaire, answers: dict[str, dict[str, Any]] | None = None) -> Questionnaire:
    """Проходит анкету до завершения минимальными ответами (или заданными)."""
    overrides = answers or {}
    guard = 0
    while q.status != "completed":
        guard += 1
        if guard > 20:
            raise AssertionError(f"маршрут не завершился: {q.current_step}")
        step = q.current_step
        fields = overrides.get(step, MINIMAL_FIELDS[step])
        submit(q, step, fields)
    return q


# Полный набор ответов: обе ветки включены (13 шагов), заполнены все уточнения.
RICH_ANSWERS: dict[str, dict[str, Any]] = {
    "sp12_about": {
        "filled_by": "representative",
        "representative_kind": "child_under_15",
        "representative_name": "Иванова Анна Алексеевна",
        "representative_relation": "мать",
        "child_weight": "24,5",
        "child_weight_date": "2026-11-01",
    },
    "sp12_exam_year": {"exam_year": "yes", "exam_year_detail": "кардиолог, ГБ № 2"},
    "sp12_allergy": {
        "allergy": "yes",
        "allergy_sources": ["penicillins", "other_drugs", "dental_anesthesia", "latex",
                            "antiseptic", "sulfites", "products_other"],
        "allergy_other_drugs": "аспирин",
        "allergy_anesthesia": "лидокаин, обморок",
        "allergy_antiseptic": "хлоргексидин",
        "allergy_products": "орехи",
    },
    "sp12_allergy_reaction": {
        "allergy_reaction": ["rash_itch", "face_swelling", "breathing", "pressure_faint"],
    },
    "sp12_dental_history": {
        "dental_history": "complications", "dental_history_detail": "кровотечение",
    },
    "sp12_lifestyle": {"smoking": "yes", "alcohol": "no", "drugs": "refuse"},
    "sp12_women": {"pregnancy": "yes", "pregnancy_weeks": "12", "breastfeeding": "yes"},
    "sp12_meds_1": {
        "takes_meds": "yes",
        "meds_blood_bones": ["anticoagulants", "antiaggregants", "bones", "hormones",
                             "pressure_heart"],
        "meds_dose": "эликвис 5 мг, 2 раза в день, последний приём утром 09.12.2026",
    },
    "sp12_meds_2": {
        "meds_other": ["beta_blockers", "antidepressants", "diabetes_meds", "chemotherapy"],
        "meds_antidepressants_name": "сертралин",
    },
    "sp12_heart": {
        "heart": ["high_pressure", "low_pressure", "angina", "arrhythmia",
                  "heart_attack", "stroke", "heart_surgery", "heart_failure",
                  "valve_disease", "artificial_valve", "endocarditis", "pacemaker"],
        "heart_attack_when": "2019",
        "stroke_when": "2021",
        "heart_surgery_when": "2022",
    },
    "sp12_blood": {
        "blood": ["clotting", "bleeding_after_extraction", "anemia",
                  "methemoglobinemia", "transfusion", "diabetes", "thyroid",
                  "pheochromocytoma", "osteoporosis"],
        "anemia_b12": ["b12"],
        "thyroid_hyper": ["hyperthyroidism"],
    },
    "sp12_other": {
        "breathing": ["asthma", "copd", "tuberculosis"],
        "tuberculosis_when": "past",
        "other_diseases": ["epilepsy", "fainting", "mental", "glaucoma", "kidneys",
                           "liver", "hepatitis", "hiv", "oncology",
                           "head_neck_radiation", "joint_prosthesis", "herpes", "other"],
        "other_disease_text": "мигрень",
    },
    "sp12_confirm": {"confirm": "yes"},
}


def patient() -> dict[str, Any]:
    return {
        "last_name": "Иванова",
        "first_name": "Ольга",
        "middle_name": "Сергеевна",
        "birth_date": BIRTH_DATE,
    }
