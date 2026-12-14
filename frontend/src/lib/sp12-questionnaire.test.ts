import { describe, expect, it } from 'vitest';
import type { QuestionnaireStep, Sp12Field } from '@/api';
import {
  EMPTY_SP12_DRAFT,
  buildSp12Answer,
  chooseSp12Single,
  draftForSp12Step,
  isSp12FieldVisible,
  normalizeSp12Draft,
  parseSp12Fields,
  setSp12Date,
  setSp12Number,
  setSp12Text,
  sp12CanGoBack,
  sp12CanSubmit,
  sp12ConsistencyProblems,
  sp12DraftBaseline,
  sp12FieldProblem,
  sp12FormatDate,
  sp12Patient,
  sp12PatientName,
  sp12ScreenFor,
  sp12StepFields,
  sp12SubmitFields,
  sp12SubmitLabel,
  toggleSp12Multi,
  visibleSp12Details,
  type Sp12Draft,
} from './sp12-questionnaire';

// ---------------------------------------------------------------------------
// Данные шага по контракту §5–§6

const step = (
  fields: Sp12Field[],
  patch: Partial<QuestionnaireStep> = {},
): QuestionnaireStep => ({
  step_key: 'sp12_allergy',
  step_type: 'sp12_form',
  title: 'Аллергия',
  text: null,
  required: true,
  allow_skip: false,
  allow_none: false,
  choices: [],
  options: [],
  date_min: null,
  date_max: null,
  code: null,
  completed: false,
  truncated: false,
  ai_unavailable: false,
  fields,
  dental: {
    revision: 3,
    answers: { health: null, health_unknown: [], groups: {}, fields: {} },
    editable_steps: ['sp12_about', 'sp12_exam_year'],
    progress: { current: 3, total: 13, label: 'Аллергия' },
  },
  ...patch,
});

const allergyField: Sp12Field = {
  key: 'allergy',
  kind: 'single',
  label: 'Есть ли у вас аллергия?',
  required: true,
  options: [
    { value: 'no', label: 'Нет' },
    { value: 'yes', label: 'Да' },
    { value: 'unknown', label: 'Не знаю' },
  ],
};

const sourcesField: Sp12Field = {
  key: 'allergy_sources',
  kind: 'multi',
  label: 'На что была аллергия?',
  required: false,
  visible_if: { key: 'allergy', in: ['yes', 'unknown'] },
  options: [
    { value: 'penicillins', label: 'Пенициллины (амоксициллин, амоксиклав)' },
    {
      value: 'other_drugs',
      label: 'Другие лекарства',
      detail: {
        kind: 'text',
        key: 'allergy_other_drugs',
        placeholder: 'Какие лекарства',
      },
    },
    { value: 'latex', label: 'Латекс' },
  ],
};

const heartField: Sp12Field = {
  key: 'heart',
  kind: 'multi',
  label: 'Заболевания: сердце и сосуды',
  required: true,
  options: [
    { value: 'high_pressure', label: 'Повышенное давление' },
    {
      value: 'heart_attack',
      label: 'Инфаркт',
      detail: { kind: 'text', key: 'heart_attack_when', placeholder: 'Когда' },
    },
    { value: 'none', label: 'Ничего из этого нет', exclusive: true },
  ],
};

const weightField: Sp12Field = {
  key: 'child_weight',
  kind: 'number',
  label: 'Масса тела ребёнка, кг',
  required: true,
  numeric: { min: 1, max: 200, decimals: true, unit: 'кг' },
};

const weeksField: Sp12Field = {
  key: 'pregnancy_weeks',
  kind: 'number',
  label: 'Срок, недель',
  required: true,
  numeric: { min: 1, max: 42, unit: 'нед.' },
  visible_if: { key: 'pregnancy', in: ['yes'] },
};

const dateField: Sp12Field = {
  key: 'child_weight_date',
  kind: 'date',
  label: 'Дата измерения массы тела',
  required: true,
};

// ---------------------------------------------------------------------------

describe('parseSp12Fields', () => {
  it('разбирает поля и пропускает битые записи, не роняя шаг', () => {
    const parsed = parseSp12Fields([
      { key: 'allergy', kind: 'single', label: 'Аллергия', required: true,
        options: [{ value: 'yes', label: 'Да' }] },
      { key: 'broken', kind: 'unknown_kind', label: 'X', required: true },
      { kind: 'text', label: 'Без ключа' },
      null,
      'мусор',
    ]);
    expect(parsed.map((field) => field.key)).toEqual(['allergy']);
    expect(parsed[0].options).toEqual([{ value: 'yes', label: 'Да' }]);
  });

  it('сохраняет visible_if, вложенное уточнение и ограничения числа', () => {
    const [field] = parseSp12Fields([sourcesField]);
    expect(field.visible_if).toEqual({ key: 'allergy', in: ['yes', 'unknown'] });
    expect(field.options?.[1].detail).toMatchObject({
      kind: 'text',
      key: 'allergy_other_drugs',
    });
    const [numeric] = parseSp12Fields([weightField]);
    expect(numeric.numeric).toEqual({
      min: 1,
      max: 200,
      unit: 'кг',
      decimals: true,
    });
  });

  it('битый visible_if без значений не скрывает поле навсегда', () => {
    const [field] = parseSp12Fields([
      { key: 'a', kind: 'text', label: 'A', required: false,
        visible_if: { key: 'b', in: [] } },
    ]);
    expect(field.visible_if).toBeNull();
    expect(isSp12FieldVisible(field, EMPTY_SP12_DRAFT)).toBe(true);
  });

  it('предел текста не превышает 2000 символов', () => {
    const [field] = parseSp12Fields([
      { key: 't', kind: 'text', label: 'T', required: false,
        text: { max_length: 5000 } },
    ]);
    expect(field.text?.max_length).toBe(2000);
  });
});

describe('экран, прогресс и переходы', () => {
  it('форма, готово и неизвестный шаг', () => {
    expect(sp12ScreenFor(step([]))).toBe('form');
    expect(sp12ScreenFor(step([], { completed: true }))).toBe('done');
    expect(sp12ScreenFor(step([], { step_type: 'done', completed: true }))).toBe(
      'done',
    );
    expect(sp12ScreenFor(step([], { step_type: 'chip_groups' }))).toBe(
      'unknown',
    );
  });

  it('«Назад» доступен только на шагах с исправимыми ответами', () => {
    expect(sp12CanGoBack(step([]))).toBe(true);
    expect(
      sp12CanGoBack(
        step([], {
          dental: {
            revision: 1,
            answers: { health: null, health_unknown: [], groups: {} },
            editable_steps: [],
          },
        }),
      ),
    ).toBe(false);
    expect(sp12CanGoBack(step([], { completed: true }))).toBe(false);
  });

  it('последний шаг отправляет анкету', () => {
    expect(sp12SubmitLabel(step([]))).toBe('Далее');
    expect(sp12SubmitLabel(step([], { step_key: 'sp12_confirm' }))).toBe(
      'Отправить анкету',
    );
  });
});

describe('видимость по visible_if', () => {
  it('блок «На что» виден при «Да» и «Не знаю»', () => {
    const draft: Sp12Draft = { allergy: 'no' };
    expect(isSp12FieldVisible(sourcesField, draft)).toBe(false);
    expect(isSp12FieldVisible(sourcesField, { allergy: 'yes' })).toBe(true);
    expect(isSp12FieldVisible(sourcesField, { allergy: 'unknown' })).toBe(true);
  });

  it('без visible_if поле видно всегда', () => {
    expect(isSp12FieldVisible(allergyField, EMPTY_SP12_DRAFT)).toBe(true);
  });
});

describe('обязательные поля и «Далее»', () => {
  it('нельзя отправить пустой обязательный шаг', () => {
    const fields = [allergyField];
    expect(sp12CanSubmit(fields, EMPTY_SP12_DRAFT)).toBe(false);
    const draft = chooseSp12Single(EMPTY_SP12_DRAFT, allergyField, 'no');
    expect(sp12CanSubmit(fields, draft)).toBe(true);
  });

  it('скрытое поле не блокирует шаг', () => {
    const fields = [allergyField, sourcesField];
    const draft = chooseSp12Single(EMPTY_SP12_DRAFT, allergyField, 'no');
    expect(sp12CanSubmit(fields, draft)).toBe(true);
  });

  it('текст обязателен, если виден', () => {
    const field: Sp12Field = {
      key: 'dental_history_detail',
      kind: 'text',
      label: 'Какие осложнения',
      required: true,
      visible_if: { key: 'dental_history', in: ['complications'] },
    };
    const visible = { dental_history: 'complications' };
    expect(sp12FieldProblem(field, visible)).toEqual({
      kind: 'empty',
      message: 'Заполните поле',
    });
    expect(sp12CanSubmit([field], { ...visible, dental_history_detail: ' ' })).toBe(
      false,
    );
    expect(
      sp12CanSubmit([field], {
        ...visible,
        dental_history_detail: 'кровотечение',
      }),
    ).toBe(true);
  });
});

describe('множественный выбор и «Ничего из этого нет»', () => {
  it('выбор «none» снимает остальные, обычный выбор снимает «none»', () => {
    let draft = toggleSp12Multi(EMPTY_SP12_DRAFT, heartField, 'high_pressure');
    draft = toggleSp12Multi(draft, heartField, 'heart_attack');
    expect(draft.heart).toEqual(['high_pressure', 'heart_attack']);
    draft = toggleSp12Multi(draft, heartField, 'none');
    expect(draft.heart).toEqual(['none']);
    draft = toggleSp12Multi(draft, heartField, 'high_pressure');
    expect(draft.heart).toEqual(['high_pressure']);
  });

  it('повторное нажатие снимает обычный вариант, «none» — тоже', () => {
    let draft = toggleSp12Multi(EMPTY_SP12_DRAFT, heartField, 'none');
    draft = toggleSp12Multi(draft, heartField, 'none');
    expect(draft.heart).toEqual([]);
  });

  it('пустой множественный обязательный — проблема', () => {
    expect(sp12FieldProblem(heartField, { heart: [] })).toEqual({
      kind: 'empty',
      message: 'Отметьте хотя бы один пункт',
    });
  });
});

describe('вложенные уточнения', () => {
  it('уточнение видно только у выбранной опции и уходит в свой ключ', () => {
    const draft: Sp12Draft = { heart: ['heart_attack'] };
    expect(visibleSp12Details(heartField, draft).map((d) => d.key)).toEqual([
      'heart_attack_when',
    ]);
    const filled: Sp12Draft = { ...draft, heart_attack_when: '2025' };
    expect(sp12SubmitFields([heartField], filled)).toEqual({
      heart: ['heart_attack'],
      heart_attack_when: '2025',
    });
  });

  it('текст скрытого уточнения не отправляется', () => {
    const draft: Sp12Draft = { allergy: 'yes', allergy_sources: ['other_drugs'],
      allergy_other_drugs: 'пенициллин' };
    expect(sp12SubmitFields([allergyField, sourcesField], draft)).toEqual({
      allergy: 'yes',
      allergy_sources: ['other_drugs'],
      allergy_other_drugs: 'пенициллин',
    });
    const deselected: Sp12Draft = { ...draft, allergy_sources: [] };
    expect(sp12SubmitFields([allergyField, sourcesField], deselected)).toEqual({
      allergy: 'yes',
    });
  });
});

describe('числа и даты', () => {
  it('число: обязательность, формат и границы', () => {
    expect(sp12FieldProblem(weightField, EMPTY_SP12_DRAFT)).toEqual({
      kind: 'empty',
      message: 'Укажите число',
    });
    const draft = setSp12Number(EMPTY_SP12_DRAFT, weightField, '24,5');
    expect(draft.child_weight).toBe('24.5');
    expect(sp12FieldProblem(weightField, draft)).toBeNull();
    expect(sp12FieldProblem(weightField, setSp12Number(EMPTY_SP12_DRAFT, weightField, 'abc'))).toEqual(
      { kind: 'number', message: 'Введите число' },
    );
    expect(
      sp12FieldProblem(weightField, setSp12Number(EMPTY_SP12_DRAFT, weightField, '0')),
    ).toEqual({ kind: 'number', message: 'Не меньше 1 кг' });
    expect(
      sp12FieldProblem(weightField, setSp12Number(EMPTY_SP12_DRAFT, weightField, '250')),
    ).toEqual({ kind: 'number', message: 'Не больше 200 кг' });
  });

  it('срок беременности — целое число недель', () => {
    const pregnant: Sp12Draft = { pregnancy: 'yes' };
    expect(
      sp12FieldProblem(
        weeksField,
        setSp12Number(pregnant, weeksField, '12.5'),
      ),
    ).toEqual({ kind: 'number', message: 'Введите целое число' });
    expect(
      sp12FieldProblem(
        weeksField,
        setSp12Number(pregnant, weeksField, '12'),
      ),
    ).toBeNull();
  });

  it('невидимое числовое поле не проверяется', () => {
    expect(sp12FieldProblem(weeksField, { pregnancy: 'no' })).toBeNull();
  });

  it('дата: обязательна и должна существовать', () => {
    expect(sp12FieldProblem(dateField, EMPTY_SP12_DRAFT)).toEqual({
      kind: 'empty',
      message: 'Укажите дату',
    });
    expect(
      sp12FieldProblem(dateField, setSp12Date(EMPTY_SP12_DRAFT, dateField, '2026-02-30')),
    ).toEqual({ kind: 'date', message: 'Укажите дату' });
    expect(
      sp12FieldProblem(dateField, setSp12Date(EMPTY_SP12_DRAFT, dateField, '2026-12-09')),
    ).toBeNull();
    expect(
      sp12FieldProblem(dateField, setSp12Date(EMPTY_SP12_DRAFT, dateField, '2999-01-01')),
    ).toEqual({ kind: 'date', message: 'Дата не может быть в будущем' });
  });

  it('незаконченное «24.» не ошибка ввода и уходит числом', () => {
    let draft = setSp12Number(EMPTY_SP12_DRAFT, weightField, '24.');
    expect(sp12FieldProblem(weightField, draft)).toBeNull();
    draft = setSp12Number(draft, weightField, '24.5');
    expect(sp12SubmitFields([weightField], draft)).toEqual({
      child_weight: '24.5',
    });
  });

  it('текст ограничен 2000 символами', () => {
    const field: Sp12Field = { key: 'meds_dose', kind: 'text', label: 'Доза', required: false };
    expect(setSp12Text(EMPTY_SP12_DRAFT, field, 'x'.repeat(2500)).meds_dose).toHaveLength(
      2000,
    );
  });
});

describe('серверные ответы и черновик', () => {
  it('черновик восстанавливается из принятых ответов', () => {
    const saved = step([allergyField, sourcesField], {
      dental: {
        revision: 4,
        answers: {
          health: null,
          health_unknown: [],
          groups: {},
          fields: { allergy: 'yes', allergy_sources: ['latex'] },
        },
        editable_steps: [],
      },
    });
    expect(draftForSp12Step(saved)).toEqual({
      allergy: 'yes',
      allergy_sources: ['latex'],
    });
    expect(sp12StepFields(saved)).toHaveLength(2);
  });

  it('битый черновик из хранилища отбрасывается', () => {
    expect(normalizeSp12Draft(null)).toEqual({});
    expect(
      normalizeSp12Draft({ a: 'ok', b: 42, c: ['x', 1], d: 'y'.repeat(2001) }),
    ).toEqual({ a: 'ok', c: ['x'] });
  });

  it('baseline меняется при изменении серверных ответов', () => {
    const base = step([allergyField]);
    const changed = step([allergyField], {
      dental: {
        revision: 5,
        answers: {
          health: null,
          health_unknown: [],
          groups: {},
          fields: { allergy: 'no' },
        },
      },
    });
    expect(sp12DraftBaseline(base)).not.toBe(sp12DraftBaseline(changed));
  });
});

describe('пациент из ссылки', () => {
  const patient = {
    last_name: ' Иванова ',
    first_name: 'Ольга',
    middle_name: 'Сергеевна',
    birth_date: '1980-02-03',
  };

  it('ФИО без пустых частей и дата в привычном виде', () => {
    expect(sp12PatientName(patient)).toBe('Иванова Ольга Сергеевна');
    expect(
      sp12PatientName({ ...patient, middle_name: null, first_name: ' ' }),
    ).toBe('Иванова');
    expect(sp12FormatDate('1980-02-03')).toBe('03.02.1980');
    expect(sp12FormatDate('03.02.1980')).toBe('03.02.1980');
  });

  it('карточка берётся из шага', () => {
    const about = step([allergyField], {
      step_key: 'sp12_about',
      dental: {
        revision: 1,
        answers: { health: null, health_unknown: [], groups: {} },
        patient,
      },
    });
    expect(sp12Patient(about)).toEqual(patient);
    expect(sp12Patient(step([]))).toBeNull();
  });
});

describe('ответ на шаг', () => {
  it('уходит только плоская карта видимых полей', () => {
    const fields = [allergyField, sourcesField];
    const draft: Sp12Draft = {
      allergy: 'yes',
      allergy_sources: ['penicillins', 'latex'],
    };
    expect(buildSp12Answer('sp12_allergy', fields, draft)).toEqual({
      step_key: 'sp12_allergy',
      fields: { allergy: 'yes', allergy_sources: ['penicillins', 'latex'] },
    });
  });

  it('ответ «Нет» не тащит скрытые категории', () => {
    const fields = [allergyField, sourcesField];
    const draft: Sp12Draft = { allergy: 'no', allergy_sources: ['latex'] };
    expect(buildSp12Answer('sp12_allergy', fields, draft).fields).toEqual({
      allergy: 'no',
    });
  });
});

describe('связи полей шага', () => {
  it('аллергия «Да» требует источник и уточнение выбранного варианта', () => {
    expect(sp12ConsistencyProblems('sp12_allergy', { allergy: 'yes' }).field)
      .toHaveProperty('allergy_sources');
    const problems = sp12ConsistencyProblems('sp12_allergy', {
      allergy: 'yes',
      allergy_sources: ['other_drugs'],
    });
    expect(problems.detail).toHaveProperty('allergy_other_drugs');
    expect(
      sp12ConsistencyProblems('sp12_allergy', {
        allergy: 'yes',
        allergy_sources: ['other_drugs'],
        allergy_other_drugs: 'Аспирин',
      }),
    ).toEqual({ field: {}, detail: {} });
  });

  it('реакция, «Другое» и антидепрессант требуют уточнения', () => {
    expect(
      sp12ConsistencyProblems('sp12_allergy_reaction', { allergy: 'yes' }).field,
    ).toHaveProperty('allergy_reaction');
    expect(
      sp12ConsistencyProblems('sp12_other', {
        other_diseases: ['other'],
      }).detail,
    ).toHaveProperty('other_disease_text');
    expect(
      sp12ConsistencyProblems('sp12_meds_2', {
        meds_other: ['antidepressants'],
      }).detail,
    ).toHaveProperty('meds_antidepressants_name');
  });
});
