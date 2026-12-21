// Чистая логика стоматологической анкеты варианта `sp12` — официального
// вкладыша в ф. № 043/у (СП № 12). Всё, что можно проверить без браузера.
//
// Сценарий ведёт backend (`services/dental_sp12/flow.py`): он отдаёт шаг
// `step_type=sp12_form` с полями `step.fields` (контракт §5) и текущим
// прогрессом `step.dental.progress`. Здесь — разбор полей, видимость по
// `visible_if`, черновик ответа пациента и перевод черновика в тело запроса.
// Формы данных с сервера не принимаются на веру: всё сужается проверками.
//
// Контракт: docs/superpowers/specs/2026-12-09-dental-form-sp12-contract.md.

import type {
  DentalForm,
  QuestionnaireStep,
  QuestionnaireStepAnswer,
  Sp12Detail,
  Sp12Field,
  Sp12FieldNumeric,
  Sp12FieldText,
  Sp12Option,
} from '@/api';

/** Значение `dental_form` варианта вкладыша. */
export const SP12_FORM: DentalForm = 'sp12';

/** Предел строки и многострочного текста — контракт §5. */
export const SP12_TEXT_MAX_LENGTH = 2000;

/** Служебный предел ввода числа: сервер всё равно валидирует значение. */
const SP12_NUMBER_MAX_LENGTH = 32;

const FIELD_KINDS = ['single', 'multi', 'text', 'number', 'date'] as const;
type Sp12FieldKind = (typeof FIELD_KINDS)[number];

const DETAIL_KINDS = ['text', 'single', 'multi'] as const;
type Sp12DetailKind = (typeof DETAIL_KINDS)[number];

/** Значение поля в плоской карте ответов: строка или список строк. */
export type Sp12Value = string | string[];

/** Черновик шага: плоская карта «ключ поля → ответ». */
export type Sp12Draft = Readonly<Record<string, Sp12Value>>;

export const EMPTY_SP12_DRAFT: Sp12Draft = Object.freeze({});

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

const stringOrNull = (value: unknown): string | null =>
  typeof value === 'string' ? value : null;

const stringList = (value: unknown): string[] =>
  Array.isArray(value)
    ? value.filter((item): item is string => typeof item === 'string')
    : [];

/** Строки ответа: у `single`/`text` — одна, у `multi` — сколько отмечено. */
export const sp12ValueStrings = (
  draft: Sp12Draft,
  key: string,
): string[] => {
  const value = draft[key];
  if (typeof value === 'string') return value ? [value] : [];
  return Array.isArray(value) ? [...value] : [];
};

/** Текст ответа (text/number/date): пустая строка, если ответа нет. */
export const sp12ValueText = (draft: Sp12Draft, key: string): string => {
  const value = draft[key];
  return typeof value === 'string' ? value : '';
};

// ---------------------------------------------------------------------------
// Разбор полей с сервера

const parseText = (raw: unknown): Sp12FieldText | null => {
  if (!isRecord(raw)) return null;
  const maxLength = raw.max_length;
  return {
    placeholder: stringOrNull(raw.placeholder),
    multiline: raw.multiline === true,
    max_length:
      typeof maxLength === 'number' && Number.isFinite(maxLength)
        ? Math.min(SP12_TEXT_MAX_LENGTH, Math.max(1, Math.floor(maxLength)))
        : null,
  };
};

const parseNumeric = (raw: unknown): Sp12FieldNumeric | null => {
  if (!isRecord(raw)) return null;
  const numberOrNull = (value: unknown): number | null =>
    typeof value === 'number' && Number.isFinite(value) ? value : null;
  return {
    min: numberOrNull(raw.min),
    max: numberOrNull(raw.max),
    unit: stringOrNull(raw.unit),
    decimals: raw.decimals === true,
  };
};

const parseDetail = (raw: unknown): Sp12Detail | null => {
  if (!isRecord(raw)) return null;
  if (typeof raw.key !== 'string' || !raw.key) return null;
  if (!DETAIL_KINDS.includes(raw.kind as Sp12DetailKind)) return null;
  const options = Array.isArray(raw.options)
    ? raw.options
        .filter(isRecord)
        .filter(
          (option) =>
            typeof option.value === 'string' &&
            typeof option.label === 'string',
        )
        .map((option) => ({
          value: option.value as string,
          label: option.label as string,
        }))
    : [];
  return {
    kind: raw.kind as Sp12DetailKind,
    key: raw.key,
    label: stringOrNull(raw.label),
    placeholder: stringOrNull(raw.placeholder),
    ...(options.length > 0 ? { options } : {}),
  };
};

const parseOption = (raw: unknown): Sp12Option | null => {
  if (!isRecord(raw)) return null;
  if (typeof raw.value !== 'string' || !raw.value) return null;
  if (typeof raw.label !== 'string') return null;
  const detail = parseDetail(raw.detail);
  return {
    value: raw.value,
    label: raw.label,
    ...(raw.exclusive === true ? { exclusive: true } : {}),
    ...(detail ? { detail } : {}),
  };
};

const parseVisibleIf = (
  raw: unknown,
): { key: string; in: string[] } | null => {
  if (!isRecord(raw)) return null;
  if (typeof raw.key !== 'string' || !raw.key) return null;
  const values = stringList(raw.in).filter((item) => item !== '');
  return values.length > 0 ? { key: raw.key, in: values } : null;
};

/** Поля шага. Битые записи пропускаются, а не роняют экран. */
export const parseSp12Fields = (raw: unknown): Sp12Field[] => {
  if (!Array.isArray(raw)) return [];
  return raw
    .filter(isRecord)
    .filter(
      (field) =>
        typeof field.key === 'string' &&
        field.key !== '' &&
        FIELD_KINDS.includes(field.kind as Sp12FieldKind),
    )
    .map((field) => {
      const kind = field.kind as Sp12FieldKind;
      const options = Array.isArray(field.options)
        ? field.options
            .map(parseOption)
            .filter((option): option is Sp12Option => option !== null)
        : [];
      return {
        key: field.key as string,
        kind,
        label: stringOrNull(field.label) ?? '',
        hint: stringOrNull(field.hint),
        required: field.required === true,
        ...(options.length > 0 ? { options } : {}),
        text: parseText(field.text),
        numeric: parseNumeric(field.numeric),
        visible_if: parseVisibleIf(field.visible_if),
      } satisfies Sp12Field;
    });
};

/** Поля текущего шага: `step.fields` в проверенном виде. */
export const sp12StepFields = (step: QuestionnaireStep): Sp12Field[] =>
  parseSp12Fields(step.fields);

// ---------------------------------------------------------------------------
// Шаг, экран, прогресс

export type Sp12Screen = 'form' | 'done' | 'unknown';

export const sp12ScreenFor = (step: QuestionnaireStep): Sp12Screen => {
  if (step.completed || step.step_type === 'done') return 'done';
  if (step.step_type === 'sp12_form') return 'form';
  return 'unknown';
};

export interface Sp12Progress {
  current: number;
  total: number;
  label: string;
}

/** «Шаг N из M»: числа приходят с сервера по фактическому маршруту. */
export const sp12Progress = (step: QuestionnaireStep): Sp12Progress | null => {
  const progress = step.dental?.progress;
  return progress && progress.total > 0 ? progress : null;
};

/** Заголовок раздела: подпись шага, иначе подпись из прогресса. */
export const sp12Title = (step: QuestionnaireStep): string =>
  step.title?.trim() || step.dental?.progress?.label || 'Анкета о состоянии здоровья';

/** Пациент из ссылки: ФИО и дата рождения — только для чтения. */
export interface Sp12Patient {
  last_name: string;
  first_name: string;
  middle_name: string | null;
  /** `YYYY-MM-DD`; у старой ссылки может не быть. */
  birth_date: string | null;
}

/** Пациент шага: на `sp12_about` показывается карточкой без правки. */
export const sp12Patient = (step: QuestionnaireStep): Sp12Patient | null =>
  step.dental?.patient ?? null;

/** «Фамилия Имя Отчество» без пустых частей. */
export const sp12PatientName = (patient: Sp12Patient): string =>
  [patient.last_name, patient.first_name, patient.middle_name]
    .map((part) => part?.trim() ?? '')
    .filter(Boolean)
    .join(' ');

/** `YYYY-MM-DD` → `ДД.ММ.ГГГГ`; нераспознанное значение — как есть. */
export const sp12FormatDate = (value: string): string => {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim());
  return match ? `${match[3]}.${match[2]}.${match[1]}` : value;
};

/** «Назад» разрешён, когда сервер перечислил исправимые шаги. */
export const sp12CanGoBack = (step: QuestionnaireStep): boolean =>
  !step.completed && (step.dental?.editable_steps?.length ?? 0) > 0;

/** «Назад»: тот же шаг с выбором `form:back` (контракт §7). */
export const sp12BackAnswer = (stepKey: string): QuestionnaireStepAnswer => ({
  step_key: stepKey,
  choice: 'form:back',
});

/** Последний шаг формы отправляет анкету, остальные ведут дальше. */
export const sp12SubmitLabel = (step: QuestionnaireStep, skipping = false): string => {
  const finalStep = step.dental?.final_step || step.step_key === 'sp12_confirm';
  if (skipping) return finalStep ? 'Пропустить и отправить' : 'Пропустить';
  return finalStep ? 'Отправить анкету' : 'Далее';
};

// ---------------------------------------------------------------------------
// Черновик

/** Ответы, уже принятые сервером для текущего шага. */
export const draftForSp12Step = (step: QuestionnaireStep): Sp12Draft => {
  const raw = step.dental?.answers?.fields;
  if (!isRecord(raw)) return EMPTY_SP12_DRAFT;
  const draft: Record<string, Sp12Value> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (typeof value === 'string') draft[key] = value;
    else if (Array.isArray(value))
      draft[key] = value.filter(
        (item): item is string => typeof item === 'string',
      );
  }
  return draft;
};

/** Локальный черновик из sessionStorage: только строки разумной длины. */
export const normalizeSp12Draft = (raw: unknown): Sp12Draft => {
  if (!isRecord(raw)) return EMPTY_SP12_DRAFT;
  const draft: Record<string, Sp12Value> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (typeof value === 'string') {
      if (value.length <= SP12_TEXT_MAX_LENGTH) draft[key] = value;
      continue;
    }
    if (!Array.isArray(value)) continue;
    const values = value
      .filter((item): item is string => typeof item === 'string')
      .filter((item) => item.length <= SP12_TEXT_MAX_LENGTH)
      .slice(0, 100);
    if (values.length > 0) draft[key] = values;
  }
  return draft;
};

/**
 * Исходные данные шага: по ним решается, можно ли восстановить локальный
 * черновик. Правка другого шага эти данные не меняет.
 */
export const sp12DraftBaseline = (step: QuestionnaireStep): string =>
  JSON.stringify([
    sp12StepFields(step).map((field) => [
      field.key,
      field.kind,
      field.options?.map((option) => option.value) ?? [],
      field.visible_if ?? null,
    ]),
    step.dental?.answers?.fields ?? null,
  ]);

// ---------------------------------------------------------------------------
// Видимость

/** Виден ли ответ поля: `visible_if` проверяется по плоской карте ответов. */
export const isSp12FieldVisible = (
  field: Sp12Field,
  draft: Sp12Draft,
): boolean => {
  const rule = field.visible_if;
  if (!rule) return true;
  const values = sp12ValueStrings(draft, rule.key);
  return values.some((value) => rule.in.includes(value));
};

export const visibleSp12Fields = (
  fields: readonly Sp12Field[],
  draft: Sp12Draft,
): Sp12Field[] => fields.filter((field) => isSp12FieldVisible(field, draft));

/** Вложенные уточнения видимы только при выбранной опции. */
export const visibleSp12Details = (
  field: Sp12Field,
  draft: Sp12Draft,
): Sp12Detail[] => {
  const selected = new Set(sp12ValueStrings(draft, field.key));
  return (field.options ?? [])
    .filter((option) => option.detail && selected.has(option.value))
    .map((option) => option.detail as Sp12Detail);
};

export const isSp12DetailVisible = (
  detail: Sp12Detail,
  field: Sp12Field,
  draft: Sp12Draft,
): boolean => visibleSp12Details(field, draft).includes(detail);

// ---------------------------------------------------------------------------
// Ответы пациента

const withValue = (draft: Sp12Draft, key: string, value: Sp12Value): Sp12Draft => ({
  ...draft,
  [key]: value,
});

/** Один вариант: новое значение заменяет прежнее. */
export const chooseSp12Single = (
  draft: Sp12Draft,
  field: Sp12Field,
  value: string,
): Sp12Draft => withValue(draft, field.key, value);

/** Несколько вариантов: `exclusive` снимает остальные и снимается обычным. */
export const toggleSp12Multi = (
  draft: Sp12Draft,
  field: Sp12Field,
  value: string,
): Sp12Draft => {
  const current = sp12ValueStrings(draft, field.key);
  const exclusiveValues = (field.options ?? [])
    .filter((option) => option.exclusive)
    .map((option) => option.value);
  const option = (field.options ?? []).find((item) => item.value === value);

  if (option?.exclusive) {
    return withValue(
      draft,
      field.key,
      current.includes(value) ? [] : [value],
    );
  }

  const withoutExclusive = current.filter(
    (item) => !exclusiveValues.includes(item),
  );
  return withValue(
    draft,
    field.key,
    withoutExclusive.includes(value)
      ? withoutExclusive.filter((item) => item !== value)
      : [...withoutExclusive, value],
  );
};

/** Текст: предел из поля, но не больше общего (контракт §5). */
export const setSp12Text = (
  draft: Sp12Draft,
  field: Sp12Field,
  text: string,
): Sp12Draft => {
  const max = Math.min(
    SP12_TEXT_MAX_LENGTH,
    field.text?.max_length ?? SP12_TEXT_MAX_LENGTH,
  );
  return withValue(draft, field.key, text.slice(0, max));
};

/** Числа приходят с сервера строкой; запятая — десятичный разделитель. */
export const setSp12Number = (
  draft: Sp12Draft,
  field: Sp12Field,
  text: string,
): Sp12Draft =>
  withValue(
    draft,
    field.key,
    text.replace(',', '.').slice(0, SP12_NUMBER_MAX_LENGTH),
  );

/** Дата — строка `YYYY-MM-DD` из нативного поля. */
export const setSp12Date = (
  draft: Sp12Draft,
  field: Sp12Field,
  value: string,
): Sp12Draft => withValue(draft, field.key, value);

/** Вложенное уточнение пишет ответ в свой ключ той же плоской карты. */
export const chooseSp12DetailSingle = (
  draft: Sp12Draft,
  detail: Sp12Detail,
  value: string,
): Sp12Draft => withValue(draft, detail.key, value);

export const toggleSp12DetailMulti = (
  draft: Sp12Draft,
  detail: Sp12Detail,
  value: string,
): Sp12Draft => {
  const current = sp12ValueStrings(draft, detail.key);
  return withValue(
    draft,
    detail.key,
    current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value],
  );
};

export const setSp12DetailText = (
  draft: Sp12Draft,
  detail: Sp12Detail,
  text: string,
): Sp12Draft =>
  withValue(draft, detail.key, text.slice(0, SP12_TEXT_MAX_LENGTH));

// ---------------------------------------------------------------------------
// Проверка ответа

export type Sp12ProblemKind = 'empty' | 'number' | 'date';

export interface Sp12Problem {
  kind: Sp12ProblemKind;
  /** Текст под полем — по-русски, как на остальных экранах анкеты. */
  message: string;
}

// Третья часть после точки может быть пустой: пока пациент набирает «24.»,
// это ещё не ошибка — точка допишется следующей цифрой.
const DECIMAL_RE = /^-?\d+(?:\.\d*)?$/;

const parseDecimal = (value: string): number | null => {
  const normalized = value.trim().replace(',', '.');
  return DECIMAL_RE.test(normalized) ? Number(normalized) : null;
};

/** Реальная дата `YYYY-MM-DD`: 31 февраля не проходит. */
export const isSp12Date = (value: string): boolean => {  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim());
  if (!match) return false;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (month < 1 || month > 12 || day < 1 || day > 31) return false;
  const date = new Date(Date.UTC(year, month - 1, day));
  return (
    date.getUTCFullYear() === year &&
    date.getUTCMonth() === month - 1 &&
    date.getUTCDate() === day
  );
};

const rangeMessage = (
  number: number,
  numeric: Sp12FieldNumeric | null | undefined,
): string | null => {
  if (!numeric) return null;
  const unit = numeric.unit ? ` ${numeric.unit}` : '';
  if (typeof numeric.min === 'number' && number < numeric.min)
    return `Не меньше ${numeric.min}${unit}`;
  if (typeof numeric.max === 'number' && number > numeric.max)
    return `Не больше ${numeric.max}${unit}`;
  return null;
};

const numberProblem = (
  text: string,
  field: Sp12Field,
): Sp12Problem | null => {
  const number = parseDecimal(text);
  if (number === null) return { kind: 'number', message: 'Введите число' };
  if (field.numeric?.decimals !== true && !Number.isInteger(number))
    return { kind: 'number', message: 'Введите целое число' };
  const message = rangeMessage(number, field.numeric);
  return message === null ? null : { kind: 'number', message };
};

/**
 * Чего не хватает в видимом поле. Скрытые (`visible_if`) поля не проверяются:
 * пациент мог выбрать «Нет» и не заполнять уточнение.
 */
const localTodayIso = (): string => {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
};

export const sp12FieldProblem = (
  field: Sp12Field,
  draft: Sp12Draft,
): Sp12Problem | null => {
  if (!isSp12FieldVisible(field, draft)) return null;
  switch (field.kind) {
    case 'single': {
      const filled = sp12ValueStrings(draft, field.key).length > 0;
      return field.required && !filled
        ? { kind: 'empty', message: 'Выберите вариант' }
        : null;
    }
    case 'multi': {
      const filled = sp12ValueStrings(draft, field.key).length > 0;
      return field.required && !filled
        ? { kind: 'empty', message: 'Отметьте хотя бы один пункт' }
        : null;
    }
    case 'text': {
      const text = sp12ValueText(draft, field.key).trim();
      return field.required && !text
        ? { kind: 'empty', message: 'Заполните поле' }
        : null;
    }
    case 'number': {
      const text = sp12ValueText(draft, field.key).trim();
      if (!text)
        return field.required
          ? { kind: 'empty', message: 'Укажите число' }
          : null;
      return numberProblem(text, field);
    }
    case 'date': {
      const text = sp12ValueText(draft, field.key).trim();
      if (!text)
        return field.required
          ? { kind: 'empty', message: 'Укажите дату' }
          : null;
      if (!isSp12Date(text)) return { kind: 'date', message: 'Укажите дату' };
      if (
        (field.key === 'birth_date' || field.key === 'child_weight_date') &&
        text > localTodayIso()
      )
        return { kind: 'date', message: 'Дата не может быть в будущем' };
      return null;
    }
  }
};

/** Можно ли отправлять шаг: все видимые обязательные поля заполнены. */
export const sp12CanSubmit = (
  fields: readonly Sp12Field[],
  draft: Sp12Draft,
): boolean =>
  fields.every((field) => sp12FieldProblem(field, draft) === null);

export interface Sp12ConsistencyProblems {
  field: Record<string, Sp12Problem>;
  detail: Record<string, string>;
}

/**
 * Проверки связей, которые не видны отдельному полю: выбранный вариант
 * должен быть уточнён, аллергия «Да» — иметь источник и реакцию. Повторяют
 * серверные правила, чтобы ошибка была под полем, а не только над кнопкой.
 */
export const sp12ConsistencyProblems = (
  stepKey: string,
  draft: Sp12Draft,
): Sp12ConsistencyProblems => {
  const field: Record<string, Sp12Problem> = {};
  const detail: Record<string, string> = {};
  const text = (key: string) => sp12ValueText(draft, key).trim();
  const selected = (key: string) => sp12ValueStrings(draft, key);

  if (stepKey === 'sp12_allergy') {
    const sources = selected('allergy_sources');
    if (draft.allergy === 'yes' && sources.length === 0)
      field.allergy_sources = {
        kind: 'empty',
        message: 'Выберите, на что была аллергия',
      };
    const details: [string, string, string][] = [
      ['other_drugs', 'allergy_other_drugs', 'Какие лекарства'],
      ['dental_anesthesia', 'allergy_anesthesia', 'Какая анестезия'],
      ['antiseptic', 'allergy_antiseptic', 'Какой антисептик'],
      ['products_other', 'allergy_products', 'Что именно'],
    ];
    for (const [option, key, label] of details)
      if (sources.includes(option) && !text(key))
        detail[key] = `Уточните: «${label}»`;
  }

  if (
    stepKey === 'sp12_allergy_reaction' &&
    draft.allergy === 'yes' &&
    selected('allergy_reaction').length === 0
  )
    field.allergy_reaction = {
      kind: 'empty',
      message: 'Отметьте, как проявлялась аллергия',
    };

  if (
    stepKey === 'sp12_other' &&
    selected('other_diseases').includes('other') &&
    !text('other_disease_text')
  )
    detail.other_disease_text = 'Уточните, какие ещё заболевания';

  if (
    (stepKey === 'sp12_meds_2' || (stepKey === 'sp12_meds_1' && draft.takes_meds === 'yes')) &&
    selected('meds_other').includes('antidepressants') &&
    !text('meds_antidepressants_name')
  )
    detail.meds_antidepressants_name = 'Укажите название антидепрессанта';

  return { field, detail };
};

// ---------------------------------------------------------------------------
// Тело ответа

const detailValue = (
  detail: Sp12Detail,
  draft: Sp12Draft,
): string | string[] | null => {
  if (detail.kind === 'text') {
    const text = sp12ValueText(draft, detail.key).trim();
    return text ? text : null;
  }
  if (detail.kind === 'single') {
    const value = sp12ValueText(draft, detail.key);
    return value ? value : null;
  }
  const values = sp12ValueStrings(draft, detail.key);
  return values.length > 0 ? [...values] : null;
};

/**
 * Плоская карта ответов: только видимые поля и вписанные уточнения.
 * Текст скрытого поля не уходит — пациент мог стереть выбор, а текст остался.
 */
export const sp12SubmitFields = (
  fields: readonly Sp12Field[],
  draft: Sp12Draft,
): Record<string, string | string[]> => {
  const result: Record<string, string | string[]> = {};
  for (const field of fields) {
    if (!isSp12FieldVisible(field, draft)) continue;
    if (field.kind === 'single') {
      const value = sp12ValueText(draft, field.key);
      if (value) result[field.key] = value;
    } else if (field.kind === 'multi') {
      const values = sp12ValueStrings(draft, field.key);
      if (values.length > 0) result[field.key] = values;
    } else {
      const text = sp12ValueText(draft, field.key).trim();
      if (text) {
        // Незаконченное «24.» не отправляем: сервер ждёт число.
        result[field.key] =
          field.kind === 'number' ? text.replace(/\.$/, '') : text;
      }
    }
    for (const detail of visibleSp12Details(field, draft)) {
      const value = detailValue(detail, draft);
      if (value !== null) result[detail.key] = value;
    }
  }
  return result;
};

/** Ответ на шаг `sp12_form`: `{ step_key, fields }` (контракт §7). */
export const buildSp12Answer = (
  stepKey: string,
  fields: readonly Sp12Field[],
  draft: Sp12Draft,
): QuestionnaireStepAnswer => ({
  step_key: stepKey,
  fields: sp12SubmitFields(fields, draft),
});
