import { describe, expect, it } from 'vitest';
import type {
  DentalPaperForm,
  RegistryQuestionnaireDetail,
  Sp12PaperForm,
} from '@/api';
import { formatPaperDate, printSheet, sp12PatientName } from './registry-print';

const FORM: DentalPaperForm = {
  birth_date: '14.03.1985',
  visit_year: '2024',
  visit_clinic: 'Улыбка',
  more: '',
  problems: [{ letter: 'а', text: 'лечение зубов', selected: true }],
  rows: [
    {
      number: 1,
      text: 'Вирусный гепатит',
      answer: false,
      note_label: 'Если да, то какого типа и когда',
      note: '',
      underline: [],
      subs: [],
    },
  ],
};

const SP12: Sp12PaperForm = {
  variant: 'sp12',
  header: {
    clinic: 'ГАУЗ СО «СП № 12»',
    title: 'АНКЕТА О СОСТОЯНИИ ЗДОРОВЬЯ ПАЦИЕНТА',
    subtitle: 'вкладыш в ф. № 043/у',
  },
  patient: {
    last_name: 'Белова',
    first_name: 'Ольга',
    middle_name: 'Сергеевна',
    birth_date: '1985-03-14',
    filled_by: 'patient',
    representative_kind: null,
    representative_name: '',
    representative_relation: '',
    child_weight: '',
    child_weight_date: '',
  },
  blocks: {
    exam_year: {
      text: 'Наблюдаетесь у врача, лечились в больнице за последний год?',
      answer: 'yes',
      detail: 'кардиолог, ГБ № 2',
    },
    allergy: {
      answer: 'yes',
      sources: [
        { value: 'penicillins', text: 'Пенициллины', selected: true, detail: '' },
        { value: 'other_drugs', text: 'Другие лекарства:', selected: true, detail: 'Аспирин' },
      ],
      reactions: [
        { value: 'rash_itch', text: 'Сыпь, зуд', selected: true },
        { value: 'breathing', text: 'Затруднение дыхания', selected: false },
      ],
    },
    dental_history: {
      text: 'Лечение у стоматолога раньше',
      answer: 'complications',
      detail: 'долго заживало',
    },
    lifestyle: {
      rows: [
        { value: 'smoking', text: 'Курите', answer: 'no' },
        { value: 'alcohol', text: 'Алкоголь регулярно', answer: 'no' },
        { value: 'drugs', text: 'Наркотические средства', answer: 'refuse' },
      ],
    },
    women: { pregnancy: 'no', weeks: '', breastfeeding: 'no' },
    medications: {
      takes: 'yes',
      items: [
        { value: 'anticoagulants', text: 'Антикоагулянты:', selected: true },
        { value: 'antiaggregants', text: 'Антиагреганты:', selected: false },
      ],
      other: [
        { value: 'beta_blockers', text: 'Бета-блокаторы:', selected: false, detail: '' },
        {
          value: 'antidepressants',
          text: 'Антидепрессанты, в т. ч. отменённые за 2 недели:',
          selected: true,
          detail: 'Сертралин',
        },
      ],
      dose: 'эликвис 5 мг, 2 раза в день',
    },
    heart: {
      items: [
        { value: 'high_pressure', text: 'Повышенное давление', selected: true, detail: '' },
        { value: 'heart_attack', text: 'Инфаркт:', selected: true, detail: '2019' },
      ],
    },
    blood: {
      items: [
        { value: 'anemia', text: 'Анемия', selected: true, detail: 'B12-дефицитная' },
        { value: 'thyroid', text: 'Щитовидная железа', selected: false, detail: '' },
      ],
    },
    other: {
      breathing: [
        { value: 'asthma', text: 'Астма', selected: false, detail: '' },
        { value: 'tuberculosis', text: 'Туберкулёз', selected: false, detail: '' },
      ],
      diseases: [
        { value: 'epilepsy', text: 'Эпилепсия, судороги', selected: false },
      ],
      other_text: '',
    },
    consent: {
      text: 'Я сообщил(а) известные мне сведения о состоянии здоровья и принимаемых лекарствах.',
      date: '2026-12-09',
    },
  },
};

const detail = (
  patch: Partial<RegistryQuestionnaireDetail> = {},
): RegistryQuestionnaireDetail => ({
  id: 'q1',
  status: 'completed',
  patient_last_name: ' Белова ',
  patient_first_name: 'Ольга',
  patient_middle_name: 'Сергеевна',
  created_at: '2026-10-12T10:00:00Z',
  completed_at: '2026-10-12T15:41:00Z',
  printed_at: null,
  signed_at: null,
  invite_expires_at: '2026-10-19T10:00:00Z',
  structured: {
    important: ['Принимает Эликвис: риск кровотечения при удалении и хирургии'],
    paper_form: FORM,
  },
  gaps: [],
  ...patch,
});

describe('printSheet', () => {
  it('puts the patient name over the filled paper form', () => {
    expect(printSheet(detail())).toEqual({
      kind: 'standard',
      lastName: 'Белова',
      firstMiddle: 'Ольга Сергеевна',
      form: FORM,
      continuation: [],
    });
  });

  it('drops an empty patronymic', () => {
    const sheet = printSheet(detail({ patient_middle_name: null }));
    expect(sheet?.kind).toBe('standard');
    if (sheet?.kind !== 'standard') throw new Error('ожидался лист standard');
    expect(sheet.firstMiddle).toBe('Ольга');
  });

  it('has nothing to print without the form', () => {
    expect(printSheet(detail({ structured: { important: [] } }))).toBeNull();
    expect(printSheet(detail({ structured: null }))).toBeNull();
  });

  it('does not put doctor warnings on the sheet the patient signs', () => {
    expect(JSON.stringify(printSheet(detail()))).not.toContain(
      'риск кровотечения',
    );
  });

  it('keeps a long answer complete on a labelled continuation without changing stored data', () => {
    const longAnswer = 'Пациент сообщил точные сведения. '.repeat(40);
    const original = {
      ...FORM,
      more: longAnswer,
      rows: [{ ...FORM.rows[0], answer: true, note: longAnswer }],
    };
    const result = printSheet(detail({ structured: { paper_form: original } }));
    if (result?.kind !== 'standard') throw new Error('ожидался лист standard');
    expect(result.continuation).toEqual([
      { label: 'Пункт 1. Если да, то какого типа и когда', text: longAnswer },
      { label: 'Дополнительные сведения пациента', text: longAnswer },
    ]);
    expect(result.form.rows[0].note).toContain('продолжени');
    expect(result.form.more).toContain('продолжени');
    expect(original.more).toBe(longAnswer);
    expect(original.rows[0].note).toBe(longAnswer);
  });

  it('moves long named allergen notes to a continuation, retaining their category', () => {
    const note = 'Подробное описание реакции '.repeat(30);
    const form = {
      ...FORM,
      rows: [
        {
          ...FORM.rows[0],
          number: 41,
          note_label: null,
          subs: [{ text: 'антибиотики', answer: true, note }],
        },
      ],
    };
    const result = printSheet(detail({ structured: { paper_form: form } }));
    expect(result?.continuation[0]).toEqual({
      label: 'Пункт 41. антибиотики',
      text: note,
    });
    if (result?.kind !== 'standard') throw new Error('ожидался лист standard');
    expect(result.form.rows[0].subs[0].answer).toBe(true);
  });

  it('preserves an unknown answer as a blank mark rather than a negative', () => {
    const form = { ...FORM, rows: [{ ...FORM.rows[0], answer: null }] };
    const result = printSheet(detail({ structured: { paper_form: form } }));
    if (result?.kind !== 'standard') throw new Error('ожидался лист standard');
    expect(result.form.rows[0].answer).toBeNull();
  });
});

describe('printSheet: вкладыш 043/у (sp12)', () => {
  it('prints the sp12 sheet when the paper form is present', () => {
    const result = printSheet(
      detail({ structured: { sp12_paper_form: SP12 } }),
    );
    expect(result).toEqual({ kind: 'sp12', form: SP12, continuation: [] });
  });

  it('prefers sp12 over the standard paper form', () => {
    const result = printSheet(
      detail({ structured: { paper_form: FORM, sp12_paper_form: SP12 } }),
    );
    expect(result?.kind).toBe('sp12');
  });

  it('moves long written-in answers to a continuation and keeps the markup input', () => {
    const longText = 'Долгий ответ пациента на вписанную строку. '.repeat(20);
    const form = {
      ...SP12,
      blocks: {
        ...SP12.blocks,
        heart: {
          items: [
            {
              value: 'heart_attack',
              text: 'Инфаркт:',
              selected: true,
              detail: longText,
            },
          ],
        },
      },
    };
    const result = printSheet(
      detail({ structured: { sp12_paper_form: form } }),
    );
    expect(result?.kind).toBe('sp12');
    expect(result?.continuation).toEqual([
      { label: 'Пункт 7. Сердце, сосуды: Инфаркт', text: longText },
    ]);
    // Исходные данные не меняются, на листе — пометка о продолжении.
    if (result?.kind !== 'sp12') throw new Error('ожидался лист sp12');
    expect(result.form.blocks.heart.items[0].detail).toContain('продолжени');
    expect(form.blocks.heart.items[0].detail).toBe(longText);
  });

  it('does not move short answers or the patient header', () => {
    const result = printSheet(
      detail({ structured: { sp12_paper_form: SP12 } }),
    );
    if (result?.kind !== 'sp12') throw new Error('ожидался лист sp12');
    expect(result.form.patient.last_name).toBe('Белова');
    expect(result.form.blocks.heart.items[1].detail).toBe('2019');
    expect(result.form.blocks.allergy.sources[1].detail).toBe('Аспирин');
  });
});

describe('formatPaperDate', () => {
  it('formats an ISO date the way the paper form is written', () => {
    expect(formatPaperDate('1985-03-14')).toBe('14.03.1985');
    expect(formatPaperDate('2026-12-09')).toBe('09.12.2026');
  });

  it('keeps an unexpected value as is', () => {
    expect(formatPaperDate('')).toBe('');
    expect(formatPaperDate('14.03.1985')).toBe('14.03.1985');
  });
});

describe('sp12PatientName', () => {
  it('joins the name and drops an empty patronymic', () => {
    expect(sp12PatientName(SP12)).toBe('Белова Ольга Сергеевна');
    expect(
      sp12PatientName({
        ...SP12,
        patient: { ...SP12.patient, middle_name: null },
      }),
    ).toBe('Белова Ольга');
  });
});
