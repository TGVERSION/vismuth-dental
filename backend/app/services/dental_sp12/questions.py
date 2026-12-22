"""Контент анкеты «вкладыш в ф. № 043/у» (СП № 12).

Единственное место, где живут формулировки нового варианта стоматологической
анкеты. Сценарий (`flow.py`), карточка врача (`summary.py`) и печатный лист
(`paper_form.py`) читают этот файл и своих текстов для пациента не держат.

Формулировки и варианты перенесены из файла
«Анкета_состояние_здоровья_А5_СП12.pdf» дословно. Технические добавки цифровой
версии согласованы отдельно: «Ничего из этого нет» в разделах 7 и
«Не лечился(ась)» в п. 3.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

SP12 = "sp12"
CURRENT_VERSION = 2

STEP_ABOUT = "sp12_about"
STEP_REPRESENTATIVE = "sp12_representative"
STEP_PATIENT = "sp12_patient"
STEP_SEX = "sp12_sex"
STEP_EXAM_YEAR = "sp12_exam_year"
STEP_ALLERGY = "sp12_allergy"
STEP_ALLERGY_REACTION = "sp12_allergy_reaction"
STEP_DENTAL_HISTORY = "sp12_dental_history"
STEP_LIFESTYLE = "sp12_lifestyle"
STEP_WOMEN = "sp12_women"
STEP_MEDS_1 = "sp12_meds_1"
STEP_MEDS_2 = "sp12_meds_2"
STEP_HEART = "sp12_heart"
STEP_BLOOD = "sp12_blood"
STEP_OTHER = "sp12_other"
STEP_CONFIRM = "sp12_confirm"
STEP_DONE = "done"

FIRST_STEP = STEP_ABOUT

# Шапка бумажного листа (печатается дословно, без брендинга клиники).
PAPER_CLINIC = "ГАУЗ СО «СП № 12»"
PAPER_TITLE = "АНКЕТА О СОСТОЯНИИ ЗДОРОВЬЯ ПАЦИЕНТА"
PAPER_SUBTITLE = "вкладыш в ф. № 043/у"

INTRO_TEXT = (
    "Отметьте нужное. Сведения нужны для безопасного лечения и составляют "
    "врачебную тайну. Анкета обновляется не реже 1 раза в год и при изменении "
    "здоровья или лекарств."
)
CONSENT_TEXT = (
    "Я сообщил(а) известные мне сведения о состоянии здоровья и принимаемых "
    "лекарствах. Обязуюсь сообщать врачу об их изменениях."
)

EXAM_YEAR_QUESTION = "Наблюдаетесь у врача, лечились в больнице за последний год?"
ALLERGY_QUESTION = "Есть ли у вас аллергия?"
ALLERGY_PAPER_QUESTION = "Была ли аллергия?"
ALLERGY_SOURCES_QUESTION = "На что была аллергия?"
ALLERGY_REACTION_QUESTION = "Как проявлялась аллергическая реакция?"
DENTAL_HISTORY_TEXT = "Лечение у стоматолога раньше"
MEDS_QUESTION = "Принимаете лекарства постоянно или курсами?"
MEDS_DOSE_LABEL = "Препарат, доза, последний приём"
MEDS_DOSE_HINT = (
    "Например: эликвис 5 мг, 2 раза в день, последний приём утром 09.12.2026"
)
EXAM_YEAR_DETAIL_HINT = "Например: кардиолог, ГКБ № 2"

# Ключ, в котором хранится дата рождения пациента (из персональной ссылки).
BIRTH_DATE_KEY = "birth_date"

SlotKind = Literal["single", "multi", "text", "number", "date"]


@dataclass(frozen=True)
class Detail:
    """Вложенное уточнение у варианта: пишет ответ в свой ключ."""

    kind: Literal["text", "single", "multi"]
    key: str
    label: str | None = None
    placeholder: str | None = None
    options: tuple[tuple[str, str], ...] = ()  # (value, label)


@dataclass(frozen=True)
class Option:
    value: str
    label: str
    exclusive: bool = False
    detail: Detail | None = None


@dataclass(frozen=True)
class Field:
    key: str
    kind: SlotKind
    label: str
    required: bool = False
    hint: str | None = None
    options: tuple[Option, ...] = ()
    placeholder: str | None = None
    multiline: bool = False
    max_length: int = 2000
    min: int | float | None = None
    max: int | float | None = None
    unit: str | None = None
    decimals: bool = False
    visible_if: tuple[str, tuple[str, ...]] | None = None


@dataclass(frozen=True)
class Step:
    key: str
    title: str
    fields: tuple[Field, ...]
    text: str | None = None


def _options(*items: tuple) -> tuple[Option, ...]:
    """(value, label) или (value, label, detail)."""
    out = []
    for item in items:
        if len(item) == 3:
            out.append(Option(item[0], item[1], detail=item[2]))
        else:
            out.append(Option(item[0], item[1]))
    return tuple(out)


def _text(key: str, label: str, *, placeholder: str | None = None, required: bool = False,
          multiline: bool = False, visible_if: tuple[str, tuple[str, ...]] | None = None) -> Field:
    return Field(key, "text", label, required=required, placeholder=placeholder,
                 multiline=multiline, visible_if=visible_if)


NONE_OPTION = Option("none", "Ничего из этого нет", exclusive=True)

PATIENT_STEP = Step(
    key=STEP_PATIENT,
    title="Данные пациента",
    text="Заполните данные для анкеты — они попадут в бланк, который вы подпишете.",
    fields=(
        Field(
            "patient_last_name", "text", "Фамилия", required=True,
            placeholder="Иванова",
        ),
        Field(
            "patient_first_name", "text", "Имя", required=True,
            placeholder="Ольга",
        ),
        Field(
            "patient_middle_name", "text", "Отчество (необязательно)",
            placeholder="Сергеевна",
        ),
        Field(
            BIRTH_DATE_KEY, "date", "Дата рождения", required=True,
        ),
    ),
)

ABOUT_STEP = Step(
    key=STEP_ABOUT,
    title="Кто заполняет анкету",
    fields=(
        Field(
            "filled_by", "single", "Заполняет", required=True,
            options=_options(
                ("patient", "Пациент"),
                ("representative", "Законный представитель"),
            ),
        ),
        Field(
            "representative_kind", "single", "Кто представитель", required=True,
            options=_options(
                ("child_under_15", "Ребёнок до 15 лет"),
                ("incapacitated", "Недееспособный пациент"),
            ),
            visible_if=("filled_by", ("representative",)),
        ),
        _text(
            "representative_name", "ФИО законного представителя", required=True,
            visible_if=("filled_by", ("representative",)),
        ),
        _text(
            "representative_relation", "Кем приходится", required=True,
            visible_if=("filled_by", ("representative",)),
        ),
        Field(
            "child_weight", "number", "Масса тела ребёнка, кг", required=True,
            min=1, max=200, decimals=True,
            visible_if=("representative_kind", ("child_under_15",)),
        ),
        Field(
            "child_weight_date", "date", "Дата измерения массы тела", required=True,
            visible_if=("representative_kind", ("child_under_15",)),
        ),
    ),
)

REPRESENTATIVE_STEP = Step(
    key=STEP_REPRESENTATIVE,
    title="Данные законного представителя",
    fields=ABOUT_STEP.fields[1:],
)

EXAM_YEAR_STEP = Step(
    key=STEP_EXAM_YEAR,
    title="Наблюдение у врача",
    fields=(
        Field(
            "exam_year", "single", EXAM_YEAR_QUESTION, required=True,
            options=_options(("no", "Нет"), ("yes", "Да")),
        ),
        _text(
            "exam_year_detail", "У какого врача наблюдаетесь или где лечились",
            placeholder=EXAM_YEAR_DETAIL_HINT,
            visible_if=("exam_year", ("yes",)),
        ),
    ),
)

ALLERGY_STEP = Step(
    key=STEP_ALLERGY,
    title="Аллергия",
    fields=(
        Field(
            "allergy", "single", ALLERGY_QUESTION, required=True,
            options=_options(
                ("no", "Нет"),
                ("yes", "Да"),
                ("unknown", "Не знаю"),
            ),
        ),
        Field(
            "allergy_sources", "multi", ALLERGY_SOURCES_QUESTION,
            options=_options(
                ("penicillins", "Пенициллины (амоксициллин, амоксиклав)"),
                ("other_drugs", "Другие лекарства", Detail(
                    "text", "allergy_other_drugs", placeholder="Какие лекарства")),
                ("dental_anesthesia", "Анестезия у стоматолога", Detail(
                    "text", "allergy_anesthesia", placeholder="Какая анестезия, что было")),
                ("latex", "Латекс"),
                ("antiseptic", "Антисептик", Detail(
                    "text", "allergy_antiseptic", placeholder="Какой антисептик")),
                ("sulfites", "Сульфиты (консерванты в вине, сухофруктах)"),
                ("products_other", "Продукты, другое", Detail(
                    "text", "allergy_products", placeholder="Что именно")),
            ),
            visible_if=("allergy", ("yes", "unknown")),
        ),
    ),
)

ALLERGY_REACTION_STEP = Step(
    key=STEP_ALLERGY_REACTION,
    title="Как проявлялась аллергия",
    fields=(
        Field(
            "allergy_reaction", "multi", ALLERGY_REACTION_QUESTION,
            options=_options(
                ("rash_itch", "Сыпь, зуд"),
                ("face_swelling", "Отёк лица, губ"),
                ("breathing", "Затруднение дыхания"),
                ("pressure_faint", "Падение давления, обморок"),
            ),
        ),
    ),
)

DENTAL_HISTORY_STEP = Step(
    key=STEP_DENTAL_HISTORY,
    title="Лечение у стоматолога раньше",
    fields=(
        Field(
            "dental_history", "single", DENTAL_HISTORY_TEXT, required=True,
            options=_options(
                ("none", "Не лечился(ась)"),
                ("no_complications", "Без осложнений"),
                ("complications", "Осложнения"),
            ),
        ),
        _text(
            "dental_history_detail", "Какие осложнения", required=True,
            visible_if=("dental_history", ("complications",)),
        ),
    ),
)

LIFESTYLE_STEP = Step(
    key=STEP_LIFESTYLE,
    title="Образ жизни",
    fields=(
        Field("smoking", "single", "Курите", required=True,
              options=_options(("no", "Нет"), ("yes", "Да"))),
        Field("alcohol", "single", "Алкоголь регулярно", required=True,
              options=_options(("no", "Нет"), ("yes", "Да"))),
        Field("drugs", "single", "Наркотические средства", required=True,
              options=_options(("no", "Нет"), ("yes", "Да"),
                               ("refuse", "Не хочу отвечать"))),
    ),
)

SEX_STEP = Step(
    key=STEP_SEX,
    title="Уточните пол",
    text="Укажите пол пациента — от него зависит, какие вопросы мы покажем.",
    fields=(
        Field(
            "patient_sex", "single", "Пол пациента", required=True,
            options=_options(("male", "Мужской"), ("female", "Женский")),
        ),
    ),
)

WOMEN_STEP = Step(
    key=STEP_WOMEN,
    title="Женщинам",
    fields=(
        Field("pregnancy", "single", "Беременность", required=True,
              options=_options(("no", "Нет"), ("yes", "Да"), ("unknown", "Не знаю"))),
        Field("pregnancy_weeks", "number", "Срок, недель", required=True,
              min=1, max=42, unit="нед.",
              visible_if=("pregnancy", ("yes",))),
        Field("breastfeeding", "single", "Кормление грудью", required=True,
              options=_options(("no", "Нет"), ("yes", "Да"))),
    ),
)

MEDS_1_STEP = Step(
    key=STEP_MEDS_1,
    title="Лекарства",
    fields=(
        Field("takes_meds", "single", MEDS_QUESTION, required=True,
              options=_options(("no", "Нет"), ("yes", "Да"))),
        Field(
            "meds_blood_bones", "multi", "Отметьте, что принимаете",
            options=_options(
                ("anticoagulants", "Антикоагулянты: варфарин, ксарелто, эликвис, прадакса"),
                ("antiaggregants", "Антиагреганты: аспирин (кардиомагнил), клопидогрел"),
                ("bones", "Для костей — сейчас или раньше: алендронат, золедроновая кислота, пролиа"),
                ("hormones", "Гормоны (преднизолон и др.)"),
                ("pressure_heart", "От давления, для сердца"),
            ),
            visible_if=("takes_meds", ("yes",)),
        ),
        _text(
            "meds_dose", MEDS_DOSE_LABEL,
            placeholder=MEDS_DOSE_HINT, multiline=True,
            visible_if=("takes_meds", ("yes",)),
        ),
    ),
)

MEDS_2_STEP = Step(
    key=STEP_MEDS_2,
    title="Другие лекарства",
    fields=(
        Field(
            "meds_other", "multi", "Отметьте, что принимаете",
            options=_options(
                ("beta_blockers", "Бета-блокаторы: анаприлин (пропранолол), бисопролол, метопролол"),
                ("antidepressants", "Антидепрессанты, в т. ч. отменённые за 2 недели", Detail(
                    "text", "meds_antidepressants_name", placeholder="Название")),
                ("diabetes_meds", "Инсулин, таблетки от диабета"),
                ("chemotherapy", "Химиотерапия"),
            ),
        ),
    ),
)

HEART_STEP = Step(
    key=STEP_HEART,
    title="Заболевания: сердце и сосуды",
    fields=(
        Field(
            "heart", "multi", "Сердце и сосуды", required=True,
            options=(
                *_options(
                    ("high_pressure", "Повышенное давление"),
                    ("low_pressure", "Пониженное давление"),
                    ("angina", "Стенокардия, ИБС"),
                    ("arrhythmia", "Аритмия, приступы сердцебиения"),
                    ("heart_attack", "Инфаркт", Detail(
                        "text", "heart_attack_when", placeholder="Когда")),
                    ("stroke", "Инсульт", Detail(
                        "text", "stroke_when", placeholder="Когда")),
                    ("heart_surgery", "Операция на сердце (шунтирование, стенты)", Detail(
                        "text", "heart_surgery_when", placeholder="Когда")),
                    ("heart_failure", "Сердечная недостаточность"),
                    ("valve_disease", "Порок сердца"),
                    ("artificial_valve", "Искусственный клапан сердца"),
                    ("endocarditis", "Эндокардит в прошлом"),
                    ("pacemaker", "Кардиостимулятор, дефибриллятор"),
                ),
                NONE_OPTION,
            ),
        ),
    ),
)

BLOOD_STEP = Step(
    key=STEP_BLOOD,
    title="Заболевания: кровь и обмен веществ",
    fields=(
        Field(
            "blood", "multi", "Кровь и обмен веществ", required=True,
            options=(
                *_options(
                    ("clotting", "Плохая свёртываемость крови"),
                    ("bleeding_after_extraction", "Долгое кровотечение после удаления зуба"),
                    ("anemia", "Анемия", Detail(
                        "multi", "anemia_b12",
                        options=(("b12", "B12-дефицитная"),))),
                    ("methemoglobinemia", "Метгемоглобинемия"),
                    ("transfusion", "Переливание крови"),
                    ("diabetes", "Сахарный диабет"),
                    ("thyroid", "Щитовидная железа", Detail(
                        "multi", "thyroid_hyper",
                        options=(("hyperthyroidism", "Гипертиреоз"),))),
                    ("pheochromocytoma", "Опухоль надпочечника (феохромоцитома)"),
                    ("osteoporosis", "Остеопороз"),
                ),
                NONE_OPTION,
            ),
        ),
    ),
)

OTHER_STEP = Step(
    key=STEP_OTHER,
    title="Заболевания: дыхание и другое",
    fields=(
        Field(
            "breathing", "multi", "Дыхание", required=True,
            options=(
                *_options(
                    ("asthma", "Астма"),
                    ("copd", "ХОБЛ"),
                    ("tuberculosis", "Туберкулёз (сейчас / в прошлом)", Detail(
                        "single", "tuberculosis_when",
                        options=(("now", "Сейчас"), ("past", "В прошлом")))),
                ),
                NONE_OPTION,
            ),
        ),
        Field(
            "other_diseases", "multi", "Другое", required=True,
            options=(
                *_options(
                    ("epilepsy", "Эпилепсия, судороги"),
                    ("fainting", "Обмороки"),
                    ("mental", "Психическое заболевание"),
                    ("glaucoma", "Глаукома"),
                    ("kidneys", "Заболевания почек"),
                    ("liver", "Заболевания печени"),
                    ("hepatitis", "Гепатит B, C"),
                    ("hiv", "ВИЧ-инфекция"),
                    ("oncology", "Онкологическое заболевание"),
                    ("head_neck_radiation", "Лучевая терапия головы и шеи"),
                    ("joint_prosthesis", "Эндопротез сустава"),
                    ("herpes", "Частый герпес на губах"),
                    ("other", "Другое", Detail(
                        "text", "other_disease_text", placeholder="Что ещё")),
                ),
                NONE_OPTION,
            ),
        ),
    ),
)

CONFIRM_STEP = Step(
    key=STEP_CONFIRM,
    title="Проверьте и подтвердите",
    text=CONSENT_TEXT,
    fields=(
        Field(
            "confirm", "single", "Подтверждение", required=True,
            options=_options(("yes", "Подтверждаю, что сведения верны")),
        ),
    ),
)

# Стабильный порядок шагов и их названия (для маршрута и подписей прогресса).
ALL_STEPS: tuple[Step, ...] = (
    PATIENT_STEP,
    ABOUT_STEP,
    REPRESENTATIVE_STEP,
    EXAM_YEAR_STEP,
    ALLERGY_STEP,
    ALLERGY_REACTION_STEP,
    DENTAL_HISTORY_STEP,
    LIFESTYLE_STEP,
    SEX_STEP,
    WOMEN_STEP,
    MEDS_1_STEP,
    MEDS_2_STEP,
    HEART_STEP,
    BLOOD_STEP,
    OTHER_STEP,
    CONFIRM_STEP,
)

STEPS: dict[str, Step] = {step.key: step for step in ALL_STEPS}

CURRENT_STEPS = {
    **STEPS,
    STEP_ABOUT: replace(ABOUT_STEP, fields=ABOUT_STEP.fields[:1]),
    STEP_ALLERGY: replace(ALLERGY_STEP, fields=(
        replace(ALLERGY_STEP.fields[0], options=_options(("no", "Нет"), ("yes", "Да"))),
        replace(ALLERGY_STEP.fields[1], visible_if=("allergy", ("yes",))),
    )),
    STEP_LIFESTYLE: replace(LIFESTYLE_STEP, fields=(
        *LIFESTYLE_STEP.fields[:2],
        replace(LIFESTYLE_STEP.fields[2], options=_options(("no", "Нет"), ("yes", "Да"))),
    )),
    STEP_MEDS_1: replace(MEDS_1_STEP, fields=(
        *MEDS_1_STEP.fields,
        replace(MEDS_2_STEP.fields[0], label="Другие лекарства", visible_if=("takes_meds", ("yes",))),
    )),
}

# Все поля (и вложенные уточнения) по ключу — для проверок и подписей.
FIELDS: dict[str, Field] = {}
DETAILS: dict[str, Detail] = {}
for _step in ALL_STEPS:
    for _field in _step.fields:
        FIELDS[_field.key] = _field
        for _option in _field.options:
            if _option.detail is not None:
                DETAILS[_option.detail.key] = _option.detail


def step_title(step_key: str) -> str:
    if step_key == STEP_DONE:
        return "Готово"
    step = STEPS.get(step_key)
    return step.title if step else "Анкета"


def field_label(field_key: str) -> str:
    field = FIELDS.get(field_key)
    if field is not None:
        return field.label
    detail = DETAILS.get(field_key)
    if detail is not None and detail.label:
        return detail.label
    return field_key


def option_label(field_key: str, value: str) -> str:
    field = FIELDS.get(field_key)
    if field is not None:
        for option in field.options:
            if option.value == value:
                return option.label
    detail = DETAILS.get(field_key)
    if detail is not None:
        for option_value, label in detail.options:
            if option_value == value:
                return label
    return value


def step_field_keys(step: Step) -> tuple[str, ...]:
    """Ключи, которые принадлежат шагу: его поля и их вложенные уточнения."""
    keys: list[str] = []
    for field in step.fields:
        keys.append(field.key)
        keys.extend(
            option.detail.key
            for option in field.options
            if option.detail is not None
        )
    return tuple(keys)
