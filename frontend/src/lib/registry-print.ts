// Лист для подписи пациента. Два вида:
// - `standard` — бланк «Анкета о здоровье» (МК Дент) на A4, как раньше;
// - `sp12` — вкладыш в ф. № 043/у (СП № 12) на двух страницах A5, дословно
//   как в бумажном файле клиники.
//
// Формулировки, строки бланка и ответы собирает сервер (`paper_form` и
// `sp12_paper_form`): здесь только имя пациента и разложение длинных ответов
// на лист продолжения. Пациент подписывает свои ответы, поэтому ни «Самого
// важного», ни подсказок врачу на листе нет.

import type {
  DentalPaperForm,
  RegistryQuestionnaireDetail,
  Sp12PaperForm,
} from '@/api';

export interface StandardSheet {
  kind: 'standard';
  lastName: string;
  /** «Ольга Сергеевна». */
  firstMiddle: string;
  form: DentalPaperForm;
  continuation: { label: string; text: string }[];
}

export interface Sp12Sheet {
  kind: 'sp12';
  form: Sp12PaperForm;
  continuation: { label: string; text: string }[];
}

export type PrintSheet = StandardSheet | Sp12Sheet;

// Ограничиваем только представление на основном листе. Полный ответ
// сохраняется на подписываемом продолжении, исходные данные не меняются.
const INLINE_NOTE_LIMIT = 150;
const INLINE_MORE_LIMIT = 260;
const CONTINUED = 'См. лист продолжения';

const joinName = (...parts: (string | null)[]): string =>
  parts
    .map((part) => part?.trim() ?? '')
    .filter(Boolean)
    .join(' ');

/** «1980-02-03» → «03.02.1980»; всё остальное — как пришло. */
export const formatPaperDate = (value: string): string => {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value.trim());
  return match ? `${match[3]}.${match[2]}.${match[1]}` : value;
};

/** Полное имя пациента для листа продолжения. */
export const sp12PatientName = (form: Sp12PaperForm): string =>
  joinName(
    form.patient.last_name,
    form.patient.first_name,
    form.patient.middle_name,
  );

const withContinuation = (form: DentalPaperForm) => {
  const continuation: StandardSheet['continuation'] = [];
  const place = (text: string, label: string, limit: number): string => {
    if (text.length <= limit && text.split('\n').length < 4) return text;
    continuation.push({ label, text });
    return CONTINUED;
  };
  const rows = form.rows.map((row) => ({
    ...row,
    note: place(
      row.note,
      `Пункт ${row.number}. ${row.note_label ?? row.text}`,
      INLINE_NOTE_LIMIT,
    ),
    subs: row.subs.map((sub) => ({
      ...sub,
      note: place(
        sub.note,
        `Пункт ${row.number}. ${sub.text}`,
        INLINE_NOTE_LIMIT,
      ),
    })),
  }));
  const more = place(
    form.more,
    'Дополнительные сведения пациента',
    INLINE_MORE_LIMIT,
  );
  return { form: { ...form, rows, more }, continuation };
};

/**
 * Вкладыш 043/у: длинные вписанные ответы уходят на лист продолжения, чтобы
 * не обрезать сведения и не разорвать страницу A5. Вписанное заменяется
 * пометкой «См. лист продолжения», полный текст печатается отдельно.
 */
const withSp12Continuation = (form: Sp12PaperForm) => {
  const continuation: Sp12Sheet['continuation'] = [];
  const place = (text: string, label: string): string => {
    if (!text) return '';
    if (text.length <= INLINE_NOTE_LIMIT && text.split('\n').length < 4)
      return text;
    continuation.push({ label, text });
    return CONTINUED;
  };
  const itemLabel = (section: string, text: string): string =>
    `${section}: ${text.replace(/:\s*$/, '')}`;
  const items = <T extends { text: string; detail: string }>(
    section: string,
    list: T[],
  ): T[] =>
    list.map((item) => ({
      ...item,
      detail: place(item.detail, itemLabel(section, item.text)),
    }));
  const { blocks } = form;
  return {
    form: {
      ...form,
      blocks: {
        ...blocks,
        exam_year: {
          ...blocks.exam_year,
          detail: place(blocks.exam_year.detail, 'Пункт 1. Наблюдение у врача'),
        },
        allergy: {
          ...blocks.allergy,
          sources: items('Пункт 2. Аллергия', blocks.allergy.sources),
        },
        dental_history: {
          ...blocks.dental_history,
          detail: place(
            blocks.dental_history.detail,
            'Пункт 3. Лечение у стоматолога',
          ),
        },
        medications: {
          ...blocks.medications,
          other: items('Пункт 6. Лекарства', blocks.medications.other),
          dose: place(
            blocks.medications.dose,
            'Пункт 6. Препарат, доза, последний приём',
          ),
        },
        heart: {
          items: items('Пункт 7. Сердце, сосуды', blocks.heart.items),
        },
        blood: {
          items: items('Пункт 7. Кровь, обмен веществ', blocks.blood.items),
        },
        other: {
          ...blocks.other,
          breathing: items('Пункт 7. Дыхание', blocks.other.breathing),
          other_text: place(blocks.other.other_text, 'Пункт 7. Другое'),
        },
      },
    },
    continuation,
  };
};

/**
 * Null — анкета заполнена до бланка: печатать нечего. Анкета `sp12`
 * печатается своим листом, стандартная — прежним бланком A4.
 */
export const printSheet = (
  detail: RegistryQuestionnaireDetail,
): PrintSheet | null => {
  const sp12 = detail.structured?.sp12_paper_form;
  if (sp12) return { kind: 'sp12', ...withSp12Continuation(sp12) };
  const form = detail.structured?.paper_form;
  if (!form) return null;
  return {
    kind: 'standard',
    lastName: detail.patient_last_name?.trim() ?? '',
    firstMiddle: joinName(
      detail.patient_first_name,
      detail.patient_middle_name,
    ),
    ...withContinuation(form),
  };
};

/** Последняя строка левого столбца — как конец первой страницы бумажного бланка. */
export const FIRST_COLUMN_LAST_ROW = 25;
