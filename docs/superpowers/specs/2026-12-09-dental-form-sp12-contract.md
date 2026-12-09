# Контракт реализации: вариант анкеты `sp12` (СП № 12, ф. 043/у)

Дата: 09.12.2026. Обязателен для backend и frontend. Согласованные решения и экраны — в
[2026-12-09-dental-form-sp12-design.md](2026-12-09-dental-form-sp12-design.md).

## 0. Что делаем

- У клиники появляется выбор варианта стоматологической анкеты: `standard` (текущая, по
  умолчанию) или `sp12` (новая, «Анкета о состоянии здоровья пациента», вкладыш в ф. 043/у).
- Реализуется **только 1-я страница файла** (анкета пациента). 2-я страница («Оценка рисков»)
  печатается пустой — врач заполняет ручкой. Цифровой экран оценки рисков — позже.
- Печать — дословно как в файле: 2 страницы A5 (альбомная), шапка «ГАУЗ СО «СП № 12»»,
  без брендинга клиники.
- Дополнительных вопросов сверх файла нет. Технические добавки только: «Ничего из этого нет»
  в разделах 7 и «Не лечился(ась)» в п. 3.
- Настройку меняет только супер-админ (как «Направления клиники»). Владелец клиники её не видит.
- Блок «Женщинам» показывается всем.
- В протокол переносится всё (см. §11).
- ИИ-уточнений у `sp12` нет.

## 1. Имена и значения

| Понятие | Значение |
|---|---|
| Параметр клиники | `clinic.dental_form` |
| Снимок в анкете | `questionnaire.dental_form` |
| Тип в TypeScript | `DentalForm = 'standard' \| 'sp12'` |
| Префикс шагов | `sp12_*` |
| `step_type` шагов пациента | `sp12_form` (последний шаг — `done`/`completed`) |
| Ключ сводки для карточки | `structured.sp12` |
| Ключ печатных данных | `structured.sp12_paper_form` |
| Поле ответа | `fields` в `QuestionnaireAnswerRequest` |

Старые анкеты: `dental_form = NULL` трактуется как `standard`.

## 2. База данных

Миграция `backend/alembic/versions/0022_clinic_dental_form.py`, `down_revision = "0021_patient_links"`.

```sql
ALTER TABLE clinic ADD COLUMN dental_form VARCHAR(20) NOT NULL DEFAULT 'standard';
ALTER TABLE clinic ADD CONSTRAINT ck_clinic_dental_form
  CHECK (dental_form IN ('standard', 'sp12'));
ALTER TABLE questionnaire ADD COLUMN dental_form VARCHAR(20);
ALTER TABLE questionnaire ADD CONSTRAINT ck_questionnaire_dental_form
  CHECK (dental_form IS NULL OR dental_form IN ('standard', 'sp12'));
```

Downgrade — по образцу `0016`/`0020`: отказ, если в `clinic` есть `sp12` или в
`questionnaire` есть заполненные `sp12`.

Модели:

- `backend/app/models/clinic.py` — `dental_form: Mapped[str]` рядом с `questionnaire_kind`,
  default `"standard"`, server_default `"standard"`.
- `backend/app/models/questionnaire.py` — `dental_form: Mapped[Optional[str]]` рядом с `kind`.

## 3. Схемы и API настроек

`backend/app/schemas/clinic.py`:

```python
DentalForm = Literal["standard", "sp12"]

class ClinicCreate(BaseModel):
    dental_form: DentalForm = Field(default="standard", description=...)

class ClinicPatch(BaseModel):
    dental_form: Optional[DentalForm] = None

class ClinicRead(BaseModel):
    dental_form: DentalForm
```

`backend/app/schemas/clinic_admin.py` — `MyClinicRead.dental_form: DentalForm` (нужно
регистратуре, чтобы требовать дату рождения и знать, какую ссылку создаёт).

`backend/app/services/clinic_access.py::clinic_to_read_fields` — добавить `dental_form`.

`backend/app/routers/super_admin/clinics.py`:
- create: пробросить `payload.dental_form` в `Clinic(...)`;
- `PATCH /{id}`: generic setattr уже подхватит поле; добавить guard как у
  `questionnaire_kind`: `dental_form is None` в теле → 400. Pydantic проверит значение.
- Ограничение «только для dental/mixed» не вводим: поле хранится всегда, UI показывает
  его только для стоматологических направлений.

`backend/app/routers/clinic_admin.py` — `GET /me/clinic` отдаёт `dental_form`.

Владелец клиники (`ClinicAdminPatch`) поле не получает.

## 4. Публичная ссылка и дескриптор шага

`backend/app/schemas/questionnaire.py`:

```python
class PublicInviteResponse(BaseModel):
    ...
    dental_form: DentalForm = "standard"

class StepDescriptorResponse(BaseModel):
    ...
    fields: list[dict[str, Any]] = Field(default_factory=list)
    dental_form: Optional[DentalForm] = None
```

`backend/app/services/questionnaire_step.py::StepDescriptor` — добавить `fields` и
`dental_form`.

`GET /public/invites/{token}` — `dental_form=questionnaire.dental_form or "standard"`, и
`step.dental_form` тоже. Старые ссылки получают `standard`, новые — `sp12`.

Дескриптор шага `sp12` (пример):

```json
{
  "step_key": "sp12_allergy",
  "step_type": "sp12_form",
  "title": "Аллергия",
  "text": null,
  "required": true,
  "allow_skip": false,
  "allow_none": false,
  "choices": [],
  "options": [],
  "groups": [],
  "fields": [ ... ],
  "dental_form": "sp12",
  "completed": false,
  "dental": {
    "form": "sp12",
    "revision": 3,
    "completed_steps": ["sp12_about", "sp12_exam_year"],
    "editable_steps": ["sp12_about", "sp12_exam_year"],
    "navigation": [{"step_key": "sp12_about", "label": "Кто заполняет"}],
    "progress": {"current": 3, "total": 13, "label": "Аллергия"},
    "patient": {
      "last_name": "Иванова", "first_name": "Ольга", "middle_name": "Сергеевна",
      "birth_date": "1980-02-03"
    },
    "answers": {"fields": {}, "completed_steps": []}
  }
}
```

Последний шаг: `step_key="done"`, `step_type="done"`, `completed=true`,
`title="Спасибо, анкета у врача"`, `dental_form="sp12"`.

## 5. Контракт полей (`fields`)

```ts
interface Sp12Field {
  key: string;
  kind: 'single' | 'multi' | 'text' | 'number' | 'date';
  label: string;
  hint?: string | null;
  required: boolean;
  /** single/multi */
  options?: Sp12Option[];
  /** text */
  text?: { placeholder?: string; multiline?: boolean; max_length?: number } | null;
  /** number */
  numeric?: { min?: number; max?: number; unit?: string; decimals?: boolean } | null;
  /** Показывать только при условии по другому полю */
  visible_if?: { key: string; in: string[] } | null;
}

interface Sp12Option {
  value: string;
  label: string;
  /** При выборе снимает остальные (для «Ничего из этого нет»). */
  exclusive?: boolean;
  /** Вложенное уточнение; видно только при выбранной опции. */
  detail?: Sp12Detail | null;
}

interface Sp12Detail {
  kind: 'text' | 'single' | 'multi';
  key: string;
  label?: string | null;
  placeholder?: string | null;
  options?: { value: string; label: string }[];
}
```

Правила:

- `visible_if` проверяется по плоской карте ответов (`fields`), условие — значение поля
  входит в `in`; вложенность глубже одного уровня запрещена.
- У `multi` опция `exclusive` взаимоисключающая; сервер отклоняет `none` вместе с другими
  значениями. Фронт при выборе `exclusive` снимает остальные, при выборе обычной — снимает
  `exclusive`.
- Вложенное уточнение (`detail`) пишет ответ в **свой** ключ (`detail.key`), в той же плоской
  карте `fields`. Уточнения только одного уровня, `visible_if` у вложенных нет.
- Строки до 2000 символов, многострочные — до 2000; числа — строкой (валидируются сервером);
  дата — `YYYY-MM-DD`.
- `required=true` проверяется только для видимых полей (по `visible_if`). `multi` без
  выбора = пустой ответ, если нет `required`.

## 6. Шаги, поля и ключи

Полные формулировки и варианты — в дизайн-документе, раздел 4. Ключи и структура:

### `sp12_about` — «Кто заполняет анкету»

| key | kind | required | options / детали |
|---|---|---|---|
| `filled_by` | single | да | `patient` — «Пациент», `representative` — «Законный представитель» |
| `representative_kind` | single | да | `child_under_15` «Ребёнок до 15 лет», `incapacitated` «Недееспособный пациент»; виден при `filled_by=representative` |
| `representative_name` | text | да | «ФИО законного представителя»; виден при `filled_by=representative` |
| `representative_relation` | text | да | «Кем приходится»; виден при `filled_by=representative` |
| `child_weight` | number | да | «Масса тела, кг», min 1, max 200, decimals; виден при `representative_kind=child_under_15` |
| `child_weight_date` | date | да | «Дата измерения»; виден при `representative_kind=child_under_15` |

### `sp12_exam_year` — п. 1

| key | kind | required | options |
|---|---|---|---|
| `exam_year` | single | да | `no` «Нет», `yes` «Да» |
| `exam_year_detail` | text | нет | «У какого врача наблюдаетесь или где лечились»; виден при `exam_year=yes` |

### `sp12_allergy` — п. 2, часть 1

| key | kind | required | options |
|---|---|---|---|
| `allergy` | single | да | `no` «Нет», `yes` «Да», `unknown` «Не знаю» |
| `allergy_sources` | multi | нет | виден при `allergy in [yes, unknown]`; опции ниже |

Опции `allergy_sources` (в порядке файла):

| value | label | detail |
|---|---|---|
| `penicillins` | Пенициллины (амоксициллин, амоксиклав) | — |
| `other_drugs` | Другие лекарства | text `allergy_other_drugs`, placeholder «Какие лекарства» |
| `dental_anesthesia` | Анестезия у стоматолога | text `allergy_anesthesia`, placeholder «Какая анестезия, что было» |
| `latex` | Латекс | — |
| `antiseptic` | Антисептик | text `allergy_antiseptic`, placeholder «Какой антисептик» |
| `sulfites` | Сульфиты (консерванты в вине, сухофруктах) | — |
| `products_other` | Продукты, другое | text `allergy_products`, placeholder «Что именно» |

### `sp12_allergy_reaction` — п. 2, часть 2 (виден при `allergy in [yes, unknown]`)

| key | kind | required | options |
|---|---|---|---|
| `allergy_reaction` | multi | нет | `rash_itch` «Сыпь, зуд», `face_swelling` «Отёк лица, губ», `breathing` «Затруднение дыхания», `pressure_faint` «Падение давления, обморок» |

### `sp12_dental_history` — п. 3

| key | kind | required | options |
|---|---|---|---|
| `dental_history` | single | да | `none` «Не лечился(ась)», `no_complications` «Без осложнений», `complications` «Осложнения» |
| `dental_history_detail` | text | да | «Какие осложнения»; виден при `dental_history=complications` |

### `sp12_lifestyle` — п. 4

| key | kind | required | options |
|---|---|---|---|
| `smoking` | single | да | `no` «Нет», `yes` «Да» |
| `alcohol` | single | да | `no` «Нет», `yes` «Да» |
| `drugs` | single | да | `no` «Нет», `yes` «Да», `refuse` «Не хочу отвечать» |

### `sp12_women` — п. 5 (показывается всем)

| key | kind | required | options |
|---|---|---|---|
| `pregnancy` | single | да | `no` «Нет», `yes` «Да», `unknown` «Не знаю» |
| `pregnancy_weeks` | number | да | «Срок, недель», min 1, max 42, unit «нед.»; виден при `pregnancy=yes` |
| `breastfeeding` | single | да | `no` «Нет», `yes` «Да» |

### `sp12_meds_1` — п. 6, часть 1

| key | kind | required | options |
|---|---|---|---|
| `takes_meds` | single | да | `no` «Нет», `yes` «Да» |
| `meds_blood_bones` | multi | нет | виден при `takes_meds=yes`; опции ниже |
| `meds_dose` | text | нет | «Препарат, доза, последний приём», многострочный; виден при `takes_meds=yes` |

Опции `meds_blood_bones`:

| value | label |
|---|---|
| `anticoagulants` | Антикоагулянты: варфарин, ксарелто, эликвис, прадакса |
| `antiaggregants` | Антиагреганты: аспирин (кардиомагнил), клопидогрел |
| `bones` | Для костей — сейчас или раньше: алендронат, золедроновая кислота, пролиа |
| `hormones` | Гормоны (преднизолон и др.) |
| `pressure_heart` | От давления, для сердца |

### `sp12_meds_2` — п. 6, часть 2 (виден при `takes_meds=yes`)

| key | kind | required | options |
|---|---|---|---|
| `meds_other` | multi | нет | опции ниже |

| value | label | detail |
|---|---|---|
| `beta_blockers` | Бета-блокаторы: анаприлин (пропранолол), бисопролол, метопролол | — |
| `antidepressants` | Антидепрессанты, в т. ч. отменённые за 2 недели | text `meds_antidepressants_name`, placeholder «Название» |
| `diabetes_meds` | Инсулин, таблетки от диабета | — |
| `chemotherapy` | Химиотерапия | — |

### `sp12_heart` — п. 7, сердце и сосуды

| key | kind | required | options |
|---|---|---|---|
| `heart` | multi | да | опции ниже + `none` «Ничего из этого нет» (exclusive) |

| value | label | detail |
|---|---|---|
| `high_pressure` | Повышенное давление | — |
| `low_pressure` | Пониженное | — |
| `angina` | Стенокардия, ИБС | — |
| `arrhythmia` | Аритмия, приступы сердцебиения | — |
| `heart_attack` | Инфаркт | text `heart_attack_when`, placeholder «Когда» |
| `stroke` | Инсульт | text `stroke_when`, placeholder «Когда» |
| `heart_surgery` | Операция на сердце (шунтирование, стенты) | text `heart_surgery_when`, placeholder «Когда» |
| `heart_failure` | Сердечная недостаточность | — |
| `valve_disease` | Порок сердца | — |
| `artificial_valve` | Искусственный клапан сердца | — |
| `endocarditis` | Эндокардит в прошлом | — |
| `pacemaker` | Кардиостимулятор, дефибриллятор | — |

### `sp12_blood` — п. 7, кровь и обмен веществ

| key | kind | required | options |
|---|---|---|---|
| `blood` | multi | да | опции ниже + `none` |

| value | label | detail |
|---|---|---|
| `clotting` | Плохая свёртываемость крови | — |
| `bleeding_after_extraction` | Долгое кровотечение после удаления зуба | — |
| `anemia` | Анемия | multi `anemia_b12`: `b12` «B12-дефицитная» |
| `methemoglobinemia` | Метгемоглобинемия | — |
| `transfusion` | Переливание крови | — |
| `diabetes` | Сахарный диабет | — |
| `thyroid` | Щитовидная железа | multi `thyroid_hyper`: `hyperthyroidism` «Гипертиреоз» |
| `pheochromocytoma` | Опухоль надпочечника (феохромоцитома) | — |
| `osteoporosis` | Остеопороз | — |

### `sp12_other` — п. 7, дыхание и другое

| key | kind | required | options |
|---|---|---|---|
| `breathing` | multi | да | `asthma` «Астма», `copd` «ХОБЛ», `tuberculosis` «Туберкулёз (сейчас / в прошлом)» + detail single `tuberculosis_when` (`now` «Сейчас», `past` «В прошлом»), `none` exclusive |
| `other_diseases` | multi | да | опции ниже + `none` |
| `other_disease_text` | text | нет | «Другое»; виден при выбранной опции `other` |

| value | label |
|---|---|
| `epilepsy` | Эпилепсия, судороги |
| `fainting` | Обмороки |
| `mental` | Психическое заболевание |
| `glaucoma` | Глаукома |
| `kidneys` | Заболевания почек |
| `liver` | Заболевания печени |
| `hepatitis` | Гепатит B, C |
| `hiv` | ВИЧ-инфекция |
| `oncology` | Онкологическое заболевание |
| `head_neck_radiation` | Лучевая терапия головы и шеи |
| `joint_prosthesis` | Эндопротез сустава |
| `herpes` | Частый герпес на губах |
| `other` | Другое |

### `sp12_confirm` — подтверждение

- `text` шага: «Я сообщил(а) известные мне сведения о состоянии здоровья и принимаемых
  лекарствах. Обязуюсь сообщать врачу об их изменениях.»
- `fields`: `confirm` single, required: `yes` «Подтверждаю, что сведения верны».
- Отправка завершает анкету (`completed=true`).

## 7. Маршрут и прогресс

Маршрут (`sp12_route(answers)`):

```
sp12_about → sp12_exam_year → sp12_allergy
  → (allergy in {yes, unknown} ? sp12_allergy_reaction : —)
  → sp12_dental_history → sp12_lifestyle → sp12_women → sp12_meds_1
  → (takes_meds == yes ? sp12_meds_2 : —)
  → sp12_heart → sp12_blood → sp12_other → sp12_confirm → done
```

`progress = {current: индекс_текущего+1, total: len(route), label: название}`.

Ответ:

```json
POST /public/questionnaires/{id}/answer
{
  "step_key": "sp12_exam_year",
  "fields": {"exam_year": "yes", "exam_year_detail": "кардиолог, ГБ № 2"}
}
```

«Назад»:

```json
{"step_key": "sp12_heart", "choice": "form:back"}
```

Сервер отвечает дескриптором нового шага (как сейчас у `standard`). Повторная отправка
ответа на уже пройденный шаг даёт `409` — фронт перечитывает шаг.

Сохранение ответов — в `questionnaire.dental_answers` (JSONB), своя модель:

```json
{
  "variant": "sp12",
  "version": 1,
  "fields": {"allergy": "yes", "allergy_sources": ["penicillins"]},
  "completed_steps": ["sp12_about", "sp12_exam_year", "sp12_allergy"],
  "revision": 3
}
```

Валидация ответа: ключи только из полей текущего шага; значения `single` — из options;
`multi` — подмножество options, `exclusive` не смешивается; `number` — число в границах;
`date` — валидная дата; `text` — до 2000; обязательные видимые поля заполнены. Ошибка — 400
с русским текстом.

## 8. Диспетчеризация в существующем коде

`backend/app/services/questionnaire_flow.py`:
- `_build_step_descriptor`: `if questionnaire.kind == "dental" and questionnaire.dental_form == "sp12": return build_sp12_descriptor(questionnaire)` до вызова `build_dental_descriptor`.
- `apply_answer`: в ветке `kind == "dental"` — если `dental_form == "sp12"`, вызвать `apply_sp12_answer(...)` и вернуть `build_sp12_descriptor`, иначе текущий `apply_dental`.

`backend/app/services/questionnaire_invites.py::_build_invite`:
- `dental_form=clinic.dental_form`;
- `current_step = "sp12_about"` при `sp12`, иначе прежний `DENTAL_FIRST_STEP`;
- `dental_answers = {"variant": "sp12", "version": 1, "fields": {}, "completed_steps": [], "revision": 0}` при `sp12`;
- для `sp12` **обязательна дата рождения**: если `birth_date is None` → `InviteInputError("Укажите дату рождения")` (400).

`backend/app/services/questionnaire_process.py` и `_rebuild_dental_summary` — не должны
пересобирать `sp12` через старую сводку: пропускать вариант или вызывать `build_sp12_summary`.

`backend/app/services/dental_questionnaire.py` — не менять стандартный поток; `sp12`
обрабатывается своим модулем.

Новый пакет `backend/app/services/dental_sp12/`:

```
__init__.py
questions.py      # Step/Field/Option dataclasses + контент всех шагов
flow.py           # Sp12Answers, sp12_route, build_sp12_descriptor, apply_sp12_answer
summary.py        # build_sp12_summary -> structured
paper_form.py     # build_sp12_paper_form -> structured["sp12_paper_form"]
```

## 9. `structured` — карточка врача/регистратуры

`questionnaire.structured` при завершении:

```json
{
  "important": ["Аллергия: пенициллины (сыпь, зуд)", "Принимает антикоагулянты"],
  "important_facts": ["..."],
  "complaints": "",
  "life_anamnesis": "Наблюдение у врача: да — кардиолог...\nОбраз жизни: ...\nЗаболевания: ...",
  "allergy_anamnesis": "Аллергия: да. Пенициллины... Реакция: сыпь, зуд",
  "medications": "Антикоагулянты: варфарин...\nПрепарат, доза, последний приём: ...",
  "about": "Заполняет: законный представитель — Иванова А. А., мать; ребёнок 7 лет, масса 24 кг",
  "sp12": {
    "sections": [
      {
        "id": "exam_year",
        "title": "1. Наблюдение у врача",
        "rows": [{"label": "Наблюдаетесь у врача, лечились в больнице за последний год?", "value": "Да — кардиолог, ГБ № 2"}]
      }
    ]
  },
  "sp12_paper_form": { ... }
}
```

`important` — красные флаги: аллергия (и категории/реакция), антикоагулянты/антиагреганты,
плохая свёртываемость, беременность/лактация, эпилепсия/обмороки, кардиостимулятор/клапан/
эндокардит, остеопороз/антирезорбтивная терапия/лучевая терапия головы и шеи, онкология,
ВИЧ/гепатиты, глаукома/гипертиреоз/феохромоцитома (анестезия), недавние инфаркт/инсульт
(показываем «когда»).

`complaints` — пустая строка (жалоб в анкете нет).
`life_anamnesis` — все разделы текстом, включая образ жизни, женщин, заболевания, лечение у
стоматолога, наблюдение.
`allergy_anamnesis`, `medications`, `about` — как выше. `_map_structured_to_fields` в
`routers/questionnaires.py` уже переносит эти ключи — **менять его не нужно**, если ключи
заполнены (это и есть «переносим всё»).

## 10. `sp12_paper_form` — данные для печати

Печать рендерит frontend из этого объекта. Все подписи (включая варианты) приходят с сервера,
frontend только расставляет их по макету файла.

```ts
interface Sp12PaperForm {
  variant: 'sp12';
  header: {
    clinic: 'ГАУЗ СО «СП № 12»';
    title: 'АНКЕТА О СОСТОЯНИИ ЗДОРОВЬЯ ПАЦИЕНТА';
    subtitle: 'вкладыш в ф. № 043/у';
  };
  patient: {
    last_name: string; first_name: string; middle_name: string | null;
    birth_date: string;                 // YYYY-MM-DD, для печати форматируется
    filled_by: 'patient' | 'representative';
    representative_kind: 'child_under_15' | 'incapacitated' | null;
    representative_name: string;
    representative_relation: string;
    child_weight: string;
    child_weight_date: string;          // YYYY-MM-DD
  };
  blocks: {
    exam_year: { text: string; answer: 'no' | 'yes'; detail: string };
    allergy: {
      answer: 'no' | 'yes' | 'unknown';
      sources: { value: string; text: string; selected: boolean; detail: string }[];
      reactions: { value: string; text: string; selected: boolean }[];
    };
    dental_history: { text: string; answer: 'none' | 'no_complications' | 'complications'; detail: string };
    lifestyle: {
      rows: { value: 'smoking' | 'alcohol' | 'drugs'; text: string; answer: 'no' | 'yes' | 'refuse' }[];
    };
    women: { pregnancy: 'no' | 'yes' | 'unknown'; weeks: string; breastfeeding: 'no' | 'yes' };
    medications: {
      takes: 'no' | 'yes';
      items: { value: string; text: string; selected: boolean }[];
      other: { value: string; text: string; selected: boolean; detail: string }[];
      dose: string;
    };
    heart: { items: { value: string; text: string; selected: boolean; detail: string }[] };
    blood: { items: { value: string; text: string; selected: boolean; detail: string }[] };
    other: {
      breathing: { value: string; text: string; selected: boolean; detail: string }[];
      diseases: { value: string; text: string; selected: boolean }[];
      other_text: string;
    };
    consent: { text: string; date: string };
  };
}
```

`text` — дословные формулировки из файла (например, «антикоагулянты: варфарин, ксарелто,
эликвис, прадакса»). `detail` — вписанное уточнение (когда, какие, название, B12, гипертиреоз,
сейчас/в прошлом). Поля страницы 2 в объекте отсутствуют — frontend печатает её статически.

## 11. Frontend — обязательные изменения

### 11.1. Типы (`frontend/src/api/index.ts`, владелец — frontend-core)

```ts
export type DentalForm = 'standard' | 'sp12';
export interface ClinicRead { dental_form: DentalForm; ... }
export interface ClinicCreate { dental_form?: DentalForm; ... }
export interface MyClinicRead { dental_form: DentalForm; ... }
export interface PublicInvite { dental_form: DentalForm; ... }
export interface QuestionnaireStep {
  dental_form?: DentalForm;
  fields?: Sp12Field[];
  ...
}
export interface QuestionnaireStepAnswer { fields?: Record<string, string | string[]> }
```

Типы `Sp12Field`/`Sp12Option`/`Sp12Detail`/`Sp12PaperForm` — в `api/index.ts` или в
`lib/sp12.ts` (реэкспорт из api). `DoctorQuestionnaireStructured` дополняется:

```ts
sp12?: { sections: { id: string; title: string; rows: { label: string; value: string }[] }[] };
sp12_paper_form?: Sp12PaperForm;
```

### 11.2. Настройки (`lib/clinics.ts`, `ClinicCard.tsx`)

- `QUESTIONNAIRE_KIND_OPTIONS` не трогать; добавить `DENTAL_FORM_OPTIONS`:
  `[{value:'standard',label:'Наша анкета'},{value:'sp12',label:'Официальный вкладыш 043/у (СП № 12)'}]`.
- `ClinicDraft`, `EMPTY_CLINIC_DRAFT`, `clinicToDraft`, `validateClinicField`, `toApiValue`,
  `buildClinicCreate` — явные ветки для `dental_form` (иначе поле молча не сохранится).
- `ClinicCard`: `FieldRow label="Стоматологическая анкета"` + `CustomDropdown` сразу под
  «Направления клиники», видим только при `draft.questionnaire_kind !== 'general'`;
  `onChange={(value) => card.setAndCommit('dental_form', value)}`; подсказка:
  «Меняет вопросы для новых персональных ссылок. Уже созданные ссылки и заполненные анкеты
  сохраняют свою анкету».

### 11.3. Экран пациента

- `/q/i/[token]` → `DentalQuestionnaireApp`. Диспетчер по `invite.dental_form`
  (fallback `standard`): `sp12` → новый `Sp12QuestionnaireApp`, иначе текущий `InviteFlow`.
- Новые компоненты: `frontend/src/components/dental-questionnaire/sp12/`
  (`Sp12QuestionnaireApp.tsx`, `Sp12FormShell.tsx`, `Sp12Field.tsx`, `Sp12OptionList.tsx`,
  `Sp12DoneScreen.tsx`).
- Чистая логика: `frontend/src/lib/sp12-questionnaire.ts` (парсинг `fields`, видимость,
  черновик, сборка `fields` для ответа, валидация, экран/прогресс). Тесты —
  `frontend/src/lib/sp12-questionnaire.test.ts` (env node, без DOM).
- Отправка: `QuestionnaireStepAnswer.fields`; хук можно переиспользовать/расширить
  (`hooks/useDentalQuestionnaire.ts`), ошибки 409/400 — как сейчас (перечитать шаг).
- Черновики — `lib/dental-draft-storage.ts` с ключом, включающим `sp12` (не смешивать с
  `standard`).
- Шапка: логотип/название клиники и брендинг — как у текущей анкеты (это не печать).
- Прогресс — из `step.dental.progress`.
- «Назад» — `choice: 'form:back'`, кнопка на шагах с непустым `editable_steps`.

### 11.4. Регистратура: дата рождения для sp12

`RegistryScreen`/`NewLinkModal` берут `dental_form` из `MyClinicRead`; при `sp12` поле
«Дата рождения» обязательное, без неё — ошибка до запроса. Backend всё равно проверяет (400).

### 11.5. Печать (владелец — frontend-print)

- `lib/registry-print.ts`: `printSheet()` возвращает union:
  `{kind:'standard', ...текущее}` | `{kind:'sp12', form: Sp12PaperForm}`. Если в
  `detail.structured?.sp12_paper_form` есть данные — `sp12`.
- Новый компонент `components/registry/Sp12PrintSheet.tsx`: 2 страницы A5 landscape:
  - стр. 1 — дословная вёрстка файла: шапка «ГАУЗ СО «СП № 12»», заголовок, «вкладыш в
    ф. № 043/у», поля шапки, 3 колонки (1–5 / 6–7 сердце / 7 кровь+дыхание+другое), отметки
    ☑/☐, вписанные значения, согласие, дата, линия подписи;
  - стр. 2 — пустая «ОЦЕНКА РИСКОВ» дословно как в файле (таблица 11 рисков, сноски,
    заключение, линии для врача и даты).
  - стили печати — по образцу `AnketaPrintSheet` (`data-print-anketa-sheet`, портал в body,
    `data-print-mode="anketa"`); для A5 можно добавить `@page { size: A5 landscape; margin: 0 }`
    локальным `<style>` в компоненте.
- `RegistryDetail.tsx` и `CompletedDetail.tsx` — печатают нужный лист по `sheet.kind`.
- `DentalCardBody.tsx` и `DentalDoctorSummary.tsx` — если `structured.sp12` есть, показывают
  новый `Sp12CardBody` (блок «Самое важное» + разделы `sp12.sections`), иначе текущую вёрстку.
- `globals.css` — только если нужны новые правила печати; не ломать текущие `data-print-mode`.

## 12. Документация

Обновить в той же задаче: `docs/contracts/questionnaire-public.md`,
`docs/contracts/clinic-questionnaires.md`, `docs/contracts/clinic-admin.md`,
`docs/contracts/super-admin-clinics.md`.

## 13. Зоны записи (не пересекаться)

| Владелец | Файлы |
|---|---|
| backend | `backend/app/**`, `backend/alembic/versions/0022_*`, `backend/tests/**`, `docs/contracts/**` |
| frontend-core | `frontend/src/api/index.ts`, `frontend/src/lib/clinics.ts`, `frontend/src/lib/sp12-questionnaire.ts` (+тест), `frontend/src/lib/registry.ts`, `frontend/src/lib/dental-draft-storage.ts`, `frontend/src/hooks/useDentalQuestionnaire.ts`, `frontend/src/components/settings/clinics/ClinicCard.tsx`, `frontend/src/components/dental-questionnaire/**`, `frontend/src/components/registry/NewLinkModal.tsx`, `frontend/src/components/registry/RegistryScreen.tsx`, `frontend/src/app/(public)/q/i/**` |
| frontend-print | `frontend/src/lib/registry-print.ts` (+тест), `frontend/src/components/registry/Sp12PrintSheet.tsx`, `frontend/src/components/registry/Sp12CardBody.tsx`, `frontend/src/components/registry/DentalCardBody.tsx`, `frontend/src/components/registry/RegistryDetail.tsx`, `frontend/src/components/completed/CompletedDetail.tsx`, `frontend/src/components/doctor-questionnaires/DentalDoctorSummary.tsx`, `frontend/src/app/globals.css` |

`api/index.ts` пишет только frontend-core; frontend-print читает типы оттуда и не редактирует.

## 14. Проверка

- Backend: `cd gastro-questionnaire/backend && python -m pytest tests/test_sp12_*.py -q`
  (плюс существующие стоматологические тесты — не должны сломаться). На Windows, если
  async-тесты виснут, запускать синхронные/чистые тесты и отдельно smoke через приложение.
- Frontend: `cd gastro-questionnaire/frontend && npm test` и `npx tsc --noEmit`.
- Ручная проверка: создать клинику с `sp12`, выпустить персональную ссылку (с датой рождения),
  пройти все 13 шагов на ширине телефона, скачать/напечатать 2 страницы, проверить карточку
  врача и создание протокола (все поля перенесены).
- Существующая анкета `standard` и её печать не должны измениться.
