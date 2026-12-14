"""Печатный лист `sp12`: все 44 элемента файла и согласованная конвенция.

Элементы 1–32 (страница 1) приходят в `sp12_paper_form`; элементы 33–44
(страница 2, «Оценка рисков») приходят в `blocks.risk_page`: основание,
расчёт анестетика и флаги противопоказаний. Измерения и решения врача
остаются пустыми — их дописывают после печати.
"""

from datetime import date

from app.services.dental_sp12.flow import sp12_answers, sp12_patient
from app.services.dental_sp12.paper_form import build_sp12_paper_form
from app.services.dental_sp12.questions import (
    CONSENT_TEXT,
    DENTAL_HISTORY_TEXT,
    DISEASES_INTRO,
    EXAM_YEAR_QUESTION,
    PAPER_CLINIC,
    PAPER_SUBTITLE,
    PAPER_TITLE,
)
from sp12_helpers import RICH_ANSWERS, questionnaire, walk

TODAY = date(2026, 12, 9)
PATIENT = {
    "last_name": "Иванова",
    "first_name": "Ольга",
    "middle_name": "Сергеевна",
    "birth_date": "1980-02-03",
}


def form(answers=None, today=TODAY):
    if answers is None:
        q = walk(questionnaire(), RICH_ANSWERS)
        answers = sp12_answers(q)
    return build_sp12_paper_form(answers, sp12_patient(questionnaire(), answers), today=today)


def form_adult(answers=None, today=TODAY):
    """Богатые ответы взрослого пациента: блок «Женщинам» применим."""
    if answers is None:
        rich = {**RICH_ANSWERS, "sp12_about": {"filled_by": "patient"}}
        q = walk(questionnaire(), rich)
        answers = sp12_answers(q)
    return build_sp12_paper_form(answers, sp12_patient(questionnaire(), answers), today=today)


def item_map(items):
    return {item["value"]: item for item in items}


# --- элементы 1–32 ---------------------------------------------------------


def test_element_1_header_is_printed_verbatim_without_clinic_branding():
    data = form()

    assert data["variant"] == "sp12"
    assert data["header"] == {
        "clinic": PAPER_CLINIC,
        "title": PAPER_TITLE,
        "subtitle": PAPER_SUBTITLE,
    }
    assert data["header"]["clinic"] == "ГАУЗ СО «СП № 12»"
    assert data["header"]["subtitle"] == "вкладыш в ф. № 043/у"


def test_elements_2_3_patient_name_and_birth_date_from_link():
    patient = form()["patient"]

    assert patient["last_name"] == "Иванова"
    assert patient["first_name"] == "Ольга"
    assert patient["middle_name"] == "Сергеевна"
    assert patient["birth_date"] == "1980-02-03"


def test_elements_4_5_6_7_filled_by_representative_and_child_data():
    patient = form()["patient"]

    assert patient["filled_by"] == "representative"
    assert patient["representative_kind"] == "child_under_15"
    assert patient["representative_name"] == "Иванова Анна Алексеевна"
    assert patient["representative_relation"] == "мать"
    assert patient["child_weight"] == "24.5"
    assert patient["child_weight_date"] == "2026-11-01"


def test_element_8_intro_text_is_available_for_welcome_screen():
    from app.services.dental_sp12.questions import INTRO_TEXT

    assert INTRO_TEXT.startswith("Отметьте нужное.")
    assert "врачебную тайну" in INTRO_TEXT


def test_element_9_exam_year_with_written_doctor_and_clinic():
    exam = form()["blocks"]["exam_year"]

    assert exam == {
        "text": EXAM_YEAR_QUESTION,
        "answer": "yes",
        "detail": "кардиолог, ГБ № 2",
    }


def test_elements_10_11_allergy_question_and_all_seven_sources():
    allergy = form()["blocks"]["allergy"]
    sources = item_map(allergy["sources"])

    assert allergy["question"] == "Была ли аллергия?"
    assert allergy["answer"] == "yes"
    assert list(sources) == [
        "penicillins", "other_drugs", "dental_anesthesia", "latex",
        "antiseptic", "sulfites", "products_other",
    ]
    # Пункты с местом для вписанного значения заканчиваются ':' — в detail ответ.
    assert sources["other_drugs"] == {
        "value": "other_drugs", "text": "Другие лекарства:",
        "selected": True, "detail": "аспирин",
    }
    assert sources["dental_anesthesia"]["text"] == "Анестезия у стоматолога:"
    assert sources["dental_anesthesia"]["detail"] == "лидокаин, обморок"
    assert sources["antiseptic"]["detail"] == "хлоргексидин"
    assert sources["products_other"]["detail"] == "орехи"
    assert sources["penicillins"]["text"] == "Пенициллины (амоксициллин, амоксиклав)"
    assert sources["penicillins"]["detail"] == ""
    assert sources["latex"]["text"] == "Латекс"
    assert sources["sulfites"]["text"] == "Сульфиты (консерванты в вине, сухофруктах)"


def test_element_12_allergy_reaction_four_options():
    reactions = item_map(form()["blocks"]["allergy"]["reactions"])

    assert list(reactions) == ["rash_itch", "face_swelling", "breathing", "pressure_faint"]
    assert [item["text"] for item in reactions.values()] == [
        "Сыпь, зуд", "Отёк лица, губ", "Затруднение дыхания", "Падение давления, обморок",
    ]
    assert all(item["selected"] is True for item in reactions.values())
    assert all("detail" not in item for item in reactions.values())


def test_element_13_dental_history_with_complications_text():
    history = form()["blocks"]["dental_history"]

    assert history["text"] == DENTAL_HISTORY_TEXT
    assert history["answer"] == "complications"
    assert history["detail"] == "кровотечение"


def test_element_14_lifestyle_three_rows_with_exact_labels():
    rows = form()["blocks"]["lifestyle"]["rows"]

    assert rows == [
        {"value": "smoking", "text": "Курите", "answer": "yes"},
        {"value": "alcohol", "text": "Алкоголь регулярно", "answer": "no"},
        {"value": "drugs", "text": "Наркотические средства", "answer": "refuse"},
    ]


def test_element_15_women_pregnancy_weeks_and_breastfeeding():
    women = form_adult()["blocks"]["women"]

    assert women == {"pregnancy": "yes", "weeks": "12", "breastfeeding": "yes"}


def test_elements_16_26_medications_full_block():
    medications = form()["blocks"]["medications"]
    items = item_map(medications["items"])
    other = item_map(medications["other"])

    assert medications["takes"] == "yes"
    assert [item["text"] for item in items.values()] == [
        "Антикоагулянты: варфарин, ксарелто, эликвис, прадакса",
        "Антиагреганты: аспирин (кардиомагнил), клопидогрел",
        "Для костей — сейчас или раньше: алендронат, золедроновая кислота, пролиа",
        "Гормоны (преднизолон и др.)",
        "От давления, для сердца",
    ]
    assert all(item["selected"] is True for item in items.values())
    assert [item["text"] for item in other.values()] == [
        "Бета-блокаторы: анаприлин (пропранолол), бисопролол, метопролол",
        "Антидепрессанты, в т. ч. отменённые за 2 недели:",
        "Инсулин, таблетки от диабета",
        "Химиотерапия",
    ]
    assert other["antidepressants"]["detail"] == "сертралин"
    assert other["beta_blockers"]["detail"] == ""
    assert medications["dose"].startswith("эликвис 5 мг")


def test_element_27_heart_twelve_items_plus_none():
    heart = form()["blocks"]["heart"]
    items = item_map(heart["items"])

    assert len(items) == 12
    assert list(items) == [
        "high_pressure", "low_pressure", "angina", "arrhythmia", "heart_attack",
        "stroke", "heart_surgery", "heart_failure", "valve_disease",
        "artificial_valve", "endocarditis", "pacemaker",
    ]
    assert items["heart_attack"] == {
        "value": "heart_attack", "text": "Инфаркт:", "selected": True, "detail": "2019",
    }
    assert items["stroke"]["text"] == "Инсульт:"
    assert items["stroke"]["detail"] == "2021"
    assert items["heart_surgery"]["detail"] == "2022"
    assert items["high_pressure"]["detail"] == ""
    assert items["pacemaker"]["text"] == "Кардиостимулятор, дефибриллятор"
    assert heart["none"] == {
        "value": "none", "text": "Ничего из этого нет", "selected": False,
    }


def test_element_28_blood_nine_items_with_nested_checkboxes():
    blood = form()["blocks"]["blood"]
    items = item_map(blood["items"])

    assert len(items) == 9
    assert list(items) == [
        "clotting", "bleeding_after_extraction", "anemia", "methemoglobinemia",
        "transfusion", "diabetes", "thyroid", "pheochromocytoma", "osteoporosis",
    ]
    assert items["anemia"] == {
        "value": "anemia", "text": "Анемия", "selected": True,
        "detail": "B12-дефицитная",
    }
    assert items["thyroid"] == {
        "value": "thyroid", "text": "Щитовидная железа", "selected": True,
        "detail": "Гипертиреоз",
    }
    assert items["diabetes"]["detail"] == ""
    assert blood["none"]["selected"] is False


def test_elements_29_30_breathing_and_other_diseases():
    other = form()["blocks"]["other"]
    breathing = item_map(other["breathing"])
    diseases = item_map(other["diseases"])

    assert list(breathing) == ["asthma", "copd", "tuberculosis"]
    assert breathing["tuberculosis"] == {
        "value": "tuberculosis", "text": "Туберкулёз", "selected": True,
        "detail": "В прошлом",
    }
    assert other["breathing_none"]["selected"] is False
    assert len(diseases) == 13
    assert list(diseases) == [
        "epilepsy", "fainting", "mental", "glaucoma", "kidneys", "liver",
        "hepatitis", "hiv", "oncology", "head_neck_radiation",
        "joint_prosthesis", "herpes", "other",
    ]
    assert all(item["selected"] is True for item in diseases.values())
    assert other["diseases_none"]["selected"] is False
    assert other["other_text"] == "мигрень"


def test_elements_31_32_consent_and_signature_date():
    consent = form()["blocks"]["consent"]

    assert consent == {"text": CONSENT_TEXT, "date": "2026-12-09"}
    assert consent["text"].startswith("Я сообщил(а) известные мне сведения")
    # Линия подписи печатается статически — данных в объекте нет.
    assert "signature" not in consent


# --- элементы 33–44: страница 2 -------------------------------------------


def test_elements_33_44_risk_page_is_prefilled_but_measurements_left_blank():
    data = form()
    blocks = data["blocks"]
    assert "risk_page" in blocks
    risk = blocks["risk_page"]

    # Доза анестетика считается, если известен вес; мг/кг — по возрасту.
    assert risk["anesthetic"] == {
        "age": 46,
        "weight": "24.5",
        "mg_per_kg": "7",
        "max_mg": "171.5",
        "cartridges": "2",
    }
    # Однозначные противопоказания отмечены, спорные — в «уточнить».
    assert risk["contraindications"]["status"] == "yes"
    assert any("B12" in item for item in risk["contraindications"]["definite"])
    assert any("уточнить" in item for item in risk["contraindications"]["unknown"])

    rows = {row["id"]: row["basis"] for row in risk["risks"]}
    assessment = {row["id"]: row["assessment"] for row in risk["risks"]}
    assert len(rows) == 11
    assert "эликвис" in rows["bleeding"]
    assert "инфаркт (2019)" in rows["heart"]
    assert "B12" not in rows["allergic"]
    # У ребёнка до 15 лет блока «Женщинам» нет; у взрослой пациентки — есть.
    assert "беременность" not in rows["pregnancy"].lower()
    assert assessment["pregnancy"] == "no"
    adult_rows = {row["id"]: row for row in form_adult()["blocks"]["risk_page"]["risks"]}
    assert "беременность, 12 нед." in adult_rows["pregnancy"]["basis"]
    assert adult_rows["pregnancy"]["assessment"] == "yes"
    assert "эпилепсия" in rows["neuro"].lower()
    # «Есть/нет» тоже предзаполняются: врач только проверяет.
    assert assessment["allergic"] == "yes"
    assert assessment["heart"] == "yes"
    assert assessment["neuro"] == "yes"

    # Измерения и решения врача не заполняются автоматически.
    serialized = str(risk)
    for doctor_only in ("blood_pressure", "chss", "glucose", "inr",
                        "conclusion", "doctor_signature", "measures"):
        assert doctor_only not in serialized


def test_minimal_answers_produce_blank_risk_page():
    q = walk(questionnaire())
    data = build_sp12_paper_form(
        sp12_answers(q), sp12_patient(questionnaire(), sp12_answers(q)), today=TODAY,
    )
    risk = data["blocks"]["risk_page"]

    assert risk["anesthetic"]["weight"] == ""
    assert risk["anesthetic"]["max_mg"] == ""
    assert risk["contraindications"] == {
        "status": "no", "definite": [], "unknown": [],
    }
    assert all(row["basis"] == "" for row in risk["risks"])
    assert all(row["assessment"] == "no" for row in risk["risks"])


def test_risk_page_marks_recent_heart_attack_and_year_only_as_unknown():
    from app.services.dental_sp12.flow import Sp12Answers
    from app.services.dental_sp12.risk_page import build_sp12_risk_page

    patient = {"birth_date": "1980-02-03"}
    recent = build_sp12_risk_page(
        Sp12Answers(fields={
            "heart": ["heart_attack"], "heart_attack_when": "2026-08-01",
        }),
        patient, today=TODAY,
    )
    assert recent["contraindications"]["status"] == "yes"
    assert any("менее 6 мес." in item for item in recent["contraindications"]["definite"])

    year_only = build_sp12_risk_page(
        Sp12Answers(fields={
            "heart": ["heart_attack"], "heart_attack_when": "2019",
        }),
        patient, today=TODAY,
    )
    assert year_only["contraindications"]["status"] == "unknown"
    assert any("уточнить дату" in item for item in year_only["contraindications"]["unknown"])


# --- минимальные ответы и конвенция пустых значений -----------------------


def test_minimal_answers_still_produce_every_item_unchecked():
    q = walk(questionnaire())
    data = build_sp12_paper_form(
        sp12_answers(q), sp12_patient(questionnaire(), sp12_answers(q)), today=TODAY,
    )
    blocks = data["blocks"]

    assert data["patient"]["filled_by"] == "patient"
    assert data["patient"]["representative_kind"] is None
    assert data["patient"]["representative_name"] == ""
    assert data["patient"]["child_weight"] == ""
    assert blocks["exam_year"] == {
        "text": EXAM_YEAR_QUESTION, "answer": "no", "detail": "",
    }
    assert blocks["allergy"]["answer"] == "no"
    assert all(item["selected"] is False for item in blocks["allergy"]["sources"])
    assert all(item["detail"] == "" for item in blocks["allergy"]["sources"])
    assert blocks["dental_history"]["answer"] == "none"
    assert item_map(blocks["heart"]["items"])["heart_attack"]["text"] == "Инфаркт:"
    assert blocks["heart"]["none"]["selected"] is True
    assert blocks["blood"]["none"]["selected"] is True
    assert blocks["other"]["breathing_none"]["selected"] is True
    assert blocks["other"]["diseases_none"]["selected"] is True
    assert blocks["other"]["other_text"] == ""
    assert blocks["consent"]["date"] == "2026-12-09"


def test_item_counts_cover_all_file_options():
    """60 пунктов-галочек файла на странице 1 плюс заголовки/пациент/согласие."""
    blocks = form()["blocks"]

    assert len(blocks["allergy"]["sources"]) == 7
    assert len(blocks["allergy"]["reactions"]) == 4
    assert len(blocks["lifestyle"]["rows"]) == 3
    assert len(blocks["medications"]["items"]) == 5
    assert len(blocks["medications"]["other"]) == 4
    assert len(blocks["heart"]["items"]) == 12
    assert len(blocks["blood"]["items"]) == 9
    assert len(blocks["other"]["breathing"]) == 3
    assert len(blocks["other"]["diseases"]) == 13
    assert 7 + 4 + 3 + 5 + 4 + 12 + 9 + 3 + 13 == 60


def test_diseases_intro_text_is_available_for_the_header_of_section_7():
    assert DISEASES_INTRO == "Заболевания (есть или были). Отметьте всё, что относится к вам."
