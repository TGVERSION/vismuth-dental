// Данные демонстрационного сценария; рабочий чат получает вопросы от backend.
export interface GastroChatFollowup {
  text: string;
  next: string;
  heading: string;
  section: string;
  negative_label?: string;
  negative_text?: string;
  choices?: { value: string; label: string }[];
  next_by_choice?: Record<string, string>;
  choice_only?: boolean;
  max_len?: number;
}

const historyDetail = (text: string, heading: string, next: string): GastroChatFollowup => ({
  text,
  heading,
  section: 'life_anamnesis',
  choices: [
    { value: 'unknown', label: 'Не знаю' },
    { value: 'prefer_not', label: 'Предпочитаю не отвечать' },
  ],
  next,
});

const historyScreen = (
  text: string, heading: string, detail: string, next: string,
): GastroChatFollowup => {
  const question = historyDetail(text, heading, detail);
  return {
    ...question,
    choices: [
      { value: 'yes', label: 'Да' },
      { value: 'no', label: 'Нет' },
      ...(question.choices ?? []),
    ],
    choice_only: true,
    next_by_choice: { no: next, unknown: next, prefer_not: next },
  };
};

export const GASTRO_CHAT_FOLLOWUPS: Record<
  | 'pressure'
  | 'pressure_meds'
  | 'diabetes'
  | 'diabetes_duration'
  | 'diabetes_meds'
  | 'diabetes_details'
  | 'thyroid'
  | 'thyroid_disease'
  | 'thyroid_meds'
  | 'thyroid_details'
  | 'meal_frequency'
  | 'food_intolerance'
  | 'food_intolerance_details'
  | 'alcohol_use'
  | 'alcohol_frequency'
  | 'smoking'
  | 'smoking_frequency'
  | 'substance_use'
  | 'substance_frequency'
  | 'blood_transfusion'
  | 'blood_transfusion_date'
  | 'viral_hepatitis'
  | 'viral_hepatitis_type'
  | 'surgery_trauma'
  | 'pregnancy_now'
  | 'medications_doses'
  | 'allergy_reaction'
  | 'stool_frequency'
  | 'stool_form'
  | 'stool_recent_changes'
  | 'stool_change_onset'
  | 'stool_impurities'
  | 'stool_changes'
  | 'weight_changes'
  | 'weight_details'
  | 'family_history'
  | 'family_details',
  GastroChatFollowup
> = {
  meal_frequency: historyDetail(
    'Сколько раз в день вы обычно едите? Можно указать число или описать свой режим питания.',
    'Частота приёмов пищи', 'food_intolerance',
  ),
  food_intolerance: historyScreen(
    'Есть ли продукты, которые вы плохо переносите?',
    'Пищевая непереносимость', 'food_intolerance_details', 'alcohol_use',
  ),
  food_intolerance_details: historyDetail(
    'Какие продукты вы плохо переносите и как это проявляется?',
    'Продукты и проявления', 'alcohol_use',
  ),
  alcohol_use: historyScreen(
    'Употребляете ли вы алкоголь?', 'Употребление алкоголя', 'alcohol_frequency', 'smoking',
  ),
  alcohol_frequency: historyDetail(
    'Как часто вы употребляете алкоголь?', 'Частота употребления алкоголя', 'smoking',
  ),
  smoking: historyScreen('Курите ли вы сейчас?', 'Курение', 'smoking_frequency', 'substance_use'),
  smoking_frequency: historyDetail('Как часто вы курите?', 'Частота курения', 'substance_use'),
  substance_use: historyScreen(
    'Употребляете ли вы психоактивные вещества, кроме алкоголя, никотина и лекарств по назначению врача?',
    'Употребление психоактивных веществ', 'substance_frequency', 'blood_transfusion',
  ),
  substance_frequency: historyDetail(
    'Как часто вы употребляете эти вещества?',
    'Частота употребления психоактивных веществ', 'blood_transfusion',
  ),
  blood_transfusion: historyScreen(
    'Делали ли вам когда-либо переливание крови или её компонентов?',
    'Переливания крови', 'blood_transfusion_date', 'viral_hepatitis',
  ),
  blood_transfusion_date: historyDetail(
    'Когда вам делали переливание? Укажите примерный год или ваш возраст на тот момент.',
    'Когда было переливание', 'viral_hepatitis',
  ),
  viral_hepatitis: historyScreen(
    'Диагностировали ли у вас когда-либо вирусный гепатит?',
    'Вирусный гепатит в анамнезе', 'viral_hepatitis_type', 'surgery_trauma',
  ),
  viral_hepatitis_type: historyDetail(
    'Какой вирусный гепатит у вас диагностировали?', 'Тип вирусного гепатита', 'surgery_trauma',
  ),
  pressure: {
    text: 'Бывает ли у вас повышенное давление?\n\nЕсли вы принимаете таблетки от давления — ответьте «Да, бывает».',
    choices: [
      { value: 'yes', label: 'Да, бывает' },
      { value: 'no', label: 'Нет' },
      { value: 'unknown', label: 'Не знаю' },
    ],
    choice_only: true,
    heading: 'Повышенное давление',
    section: 'chronic_conditions',
    next: 'pressure_meds',
    next_by_choice: {
      no: 'diabetes',
      unknown: 'diabetes',
    },
  },
  pressure_meds: {
    text: 'Какие препараты вы принимаете от давления? Напишите название и дозировку.',
    choices: [
      { value: 'none', label: 'Ничего не принимаю' },
    ],
    negative_text: 'Препаратов от давления не принимает',
    heading: 'Препараты от давления',
    section: 'chronic_conditions',
    next: 'diabetes',
  },
  diabetes: {
    text: 'Есть ли у вас сахарный диабет?',
    choices: [
      { value: 'yes', label: 'Да' },
      { value: 'no', label: 'Нет' },
      { value: 'unknown', label: 'Не знаю' },
    ],
    choice_only: true,
    heading: 'Сахарный диабет',
    section: 'chronic_conditions',
    next: 'diabetes_duration',
    next_by_choice: {
      no: 'thyroid',
      unknown: 'thyroid',
    },
  },
  diabetes_duration: {
    text: 'Как давно у вас диабет?',
    choices: [],
    heading: 'Диабет: давность',
    section: 'chronic_conditions',
    next: 'diabetes_meds',
  },
  diabetes_meds: {
    text: 'Какие препараты или инсулин вы принимаете? С дозировкой.',
    choices: [],
    heading: 'Диабет: лечение',
    section: 'chronic_conditions',
    next: 'thyroid',
  },
  diabetes_details: {
    text: 'Как давно у вас диабет и какие препараты вы принимаете?',
    choices: [],
    heading: 'Диабет: давность и лечение',
    section: 'chronic_conditions',
    next: 'thyroid',
  },
  thyroid: {
    text: 'Есть ли у вас заболевания щитовидной железы?',
    choices: [
      { value: 'yes', label: 'Да' },
      { value: 'no', label: 'Нет' },
      { value: 'unknown', label: 'Не знаю' },
    ],
    choice_only: true,
    heading: 'Заболевания щитовидной железы',
    section: 'chronic_conditions',
    next: 'thyroid_disease',
    next_by_choice: {
      no: 'chronic',
      unknown: 'chronic',
    },
  },
  thyroid_disease: {
    text: 'Какое заболевание щитовидной железы?',
    choices: [],
    heading: 'Щитовидная железа: заболевание',
    section: 'chronic_conditions',
    next: 'thyroid_meds',
  },
  thyroid_meds: {
    text: 'Какие препараты вы принимаете? С дозировкой.',
    choices: [
      { value: 'no_meds', label: 'Препараты не принимаю' },
    ],
    heading: 'Щитовидная железа: лечение',
    section: 'chronic_conditions',
    next: 'chronic',
  },
  thyroid_details: {
    text: 'Какое заболевание щитовидной железы и какие препараты вы принимаете?\n\nС дозой, если знаете.',
    choices: [
      { value: 'no_meds', label: 'Препараты не принимаю' },
    ],
    heading: 'Щитовидная железа: болезнь и лечение',
    section: 'chronic_conditions',
    next: 'chronic',
  },
  surgery_trauma: {
    text: 'Были ли у вас операции или травмы?\n\nНапишите, какие и примерно когда.',
    choices: [
      { value: 'none', label: 'Не было' },
      { value: 'unknown', label: 'Не знаю' },
    ],
    negative_text: 'Операций и травм не было',
    heading: 'Операции и травмы',
    section: 'surgical_anamnesis',
    next: 'pregnancy_now',
    max_len: 2000,
  },
  pregnancy_now: {
    text: 'Есть ли сейчас беременность или она возможна?\n\nЭто важно для обследований и назначений.',
    choices: [
      { value: 'pregnant', label: 'Беременность есть' },
      { value: 'possible', label: 'Возможна' },
      { value: 'no', label: 'Нет' },
    ],
    choice_only: true,
    heading: 'Беременность',
    section: 'pregnancy',
    next: 'medications',
  },
  allergy_reaction: {
    text: 'Как проявилась аллергия? Если не помните, так и напишите.',
    choices: [],
    heading: 'Проявление аллергии',
    section: 'allergy_anamnesis',
    next: 'stool_frequency',
  },
  stool_frequency: {
    text: 'Как часто у вас обычно бывает стул?',
    choices: [
      {
        value: 'less_daily',
        label: 'Не каждый день',
      },
      {
        value: 'daily',
        label: 'Раз в день',
      },
      {
        value: 'two_three',
        label: '2–3 раза в день',
      },
      {
        value: 'four_more',
        label: '4 раза в день и чаще',
      },
      {
        value: 'unknown',
        label: 'Не знаю',
      },
    ],
    heading: 'Частота стула',
    section: 'complaints',
    next: 'stool_form',
  },
  stool_form: {
    text: 'Какой стул бывает у вас обычно?\n\nМожно выбрать вариант или описать своими словами. Если бывает по-разному, расскажите об этом.',
    choices: [
      {
        value: 'hard',
        label: 'Твёрдый, комочками',
      },
      {
        value: 'formed',
        label: 'Оформленный',
      },
      {
        value: 'mushy',
        label: 'Кашицеобразный',
      },
      {
        value: 'watery',
        label: 'Водянистый',
      },
      {
        value: 'alternating',
        label: 'Бывает по-разному',
      },
      {
        value: 'unknown',
        label: 'Не знаю',
      },
    ],
    heading: 'Вид стула',
    section: 'complaints',
    next: 'stool_recent_changes',
  },
  stool_recent_changes: {
    text: 'Менялся ли ваш привычный стул в последнее время?\n\nНапример, стал чаще или реже, твёрже или более жидким.',
    choices: [
      {
        value: 'yes',
        label: 'Да, изменился',
      },
      {
        value: 'none',
        label: 'Без изменений',
      },
      {
        value: 'unknown',
        label: 'Не знаю',
      },
    ],
    negative_text: 'Недавних изменений привычного стула не отмечает',
    heading: 'Недавние изменения стула',
    section: 'complaints',
    next: 'stool_change_onset',
    next_by_choice: {
      none: 'stool_impurities',
      unknown: 'stool_impurities',
    },
  },
  stool_change_onset: {
    text: 'Когда вы заметили изменения стула?\n\nВыберите примерный срок или напишите свою дату или период.',
    choices: [
      {
        value: 'days',
        label: 'В течение последней недели',
      },
      {
        value: 'weeks',
        label: 'От недели до месяца назад',
      },
      {
        value: 'months',
        label: 'От месяца до полугода назад',
      },
      {
        value: 'longer',
        label: 'Более полугода назад',
      },
      {
        value: 'unknown',
        label: 'Не помню',
      },
    ],
    heading: 'Начало изменений стула',
    section: 'complaints',
    next: 'stool_impurities',
  },
  stool_changes: {
    text: 'Изменился ли стул: как часто вы ходите в туалет и каким он стал? Если да — как давно?',
    negative_label: 'Без изменений',
    negative_text: 'Изменений стула не отмечает',
    heading: 'Изменения стула',
    section: 'complaints',
    next: 'stool_impurities',
  },
  stool_impurities: {
    text: 'Замечали ли вы примеси в кале? Например, кровь, слизь или непереваренные кусочки пищи. Если да, напишите, что именно заметили.',
    choices: [{ value: 'none', label: 'Не замечал(а)' }],
    negative_text: 'Примесей в кале не замечал(а)',
    heading: 'Примеси в кале',
    section: 'complaints',
    next: 'weight_changes',
  },
  weight_changes: {
    text: 'Менялся ли вес за последние 6 месяцев без намерения его менять? Если да — на сколько килограммов и за какой срок?',
    negative_label: 'Без изменений',
    negative_text: 'Непреднамеренного изменения веса не отмечает',
    heading: 'Изменение веса',
    section: 'complaints',
    next: 'family_history',
  },
  family_history: {
    text: 'Известны ли у ваших кровных родственников — родителей, братьев и сестёр, детей — какие-либо из этих болезней: онкологические заболевания, инфаркт или инсульт, повышенное давление, диабет, болезни щитовидной железы, рак желудка или кишечника, полипы, болезнь Крона, язвенный колит, целиакия?',
    choices: [
      { value: 'none', label: 'Нет' },
      { value: 'unknown', label: 'Не знаю' },
    ],
    negative_text: 'Такие заболевания у родственников не известны',
    heading: 'Наследственность',
    section: 'family_anamnesis',
    next: 'patient_info',
  },
  medications_doses: {
    text: 'Уточните дозировки: напишите для каждого препарата название и дозировку — через запятую, в формате «название — дозировка». Так дозировка не перепутается с другим лекарством. Если не помните — так и напишите.',
    choices: [],
    heading: 'Дозировки препаратов',
    section: 'medications',
    next: 'allergy',
  },
  weight_details: {
    text: 'На сколько килограммов изменился вес и за какой срок?',
    choices: [],
    heading: 'Изменение веса: подробности',
    section: 'complaints',
    next: 'family_history',
  },
  family_details: {
    text: 'У кого из родственников и какое заболевание?',
    choices: [],
    heading: 'Наследственность: подробности',
    section: 'family_anamnesis',
    next: 'patient_info',
  },
};
export const gastroFollowupChoices = (question: GastroChatFollowup) =>
  question.choices ?? [
    { value: 'none', label: question.negative_label ?? 'Нет' },
    { value: 'unknown', label: 'Не знаю' },
  ];

export const normalizeGastroReply = (answer: string) =>
  (answer.toLowerCase().replaceAll('ё', 'е').match(/[\p{L}\p{N}_]+/gu) ?? []).join(' ');

export const needsAllergyReaction = (answer: string) => {
  const text = normalizeGastroReply(answer);
  return Boolean(text) &&
    !/^(?:нет|не было|нет аллергии(?: на лекарства)?|аллергии(?: на лекарства)? (?:нет|не было)|не знаю|не помню|не уверен[а]?|не известно|неизвестно|без аллергии)$/.test(text) &&
    !/(?:^| )(?:сып\p{L}*|высып\p{L}*|зуд\p{L}*|чесал\p{L}*|отек\p{L}*|опух\p{L}*|крапивниц\p{L}*|покрасн\p{L}*|задых\p{L}*|удуш\p{L}*|анафила\p{L}*|тошн\p{L}*|рвот\p{L}*|волдыр\p{L}*|не помню|не знаю|не уверен[а]?)(?: |$)/u.test(text);
};
