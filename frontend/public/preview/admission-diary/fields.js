'use strict';

const yesNo = ['Да', 'Нет'];
const present = ['Есть', 'Нет'];
const side = ['Справа', 'Слева', 'С двух сторон'];
const area = ['Верхние отделы', 'Нижние отделы'];
const discharge = ['Серозно-геморрагическое', 'Геморрагическое', 'Серозное', 'Гнойное', 'Ликвор'];
const wetDressings = [
  'Промокают серозно-геморрагическим отделяемым', 'Промокают геморрагическим отделяемым',
  'Промокают серозным отделяемым', 'Промокают гнойным отделяемым', 'Промокают ликвором',
];
const drainLocations = [['pleural', 'Плевральные'], ['abdominal', 'Брюшная полость']];
const other = 'Другое';

const choices = (id, label, options, when) => ({ id, label, options, when, type: 'radio' });
const select = (id, label, options, when) => ({ id, label, options, when, type: 'select' });
const multiple = (id, label, options, when) => ({ id, label, options, when, type: 'checkbox' });
const checklist = (id, label, options) => ({ ...multiple(id, label, options), checklist: true });
const number = (id, label, when) => ({ id, label, when, type: 'number' });
const text = (id, label, when) => ({ id, label, when, type: 'text' });
const notes = (id, label, when, hint) => ({ id, label, when, hint, type: 'textarea' });
const external = (id, label, source, when) => ({ id, label, source, when, type: 'external' });
const monitor = (id, label, when) => ({ id, label, when, type: 'monitor' });
const scale = (id, label, when) => external(id, label, 'Калькулятор', when);
const diagnosis = (id, label, multiple, hint) => ({ id, label, multiple, hint, type: 'diagnosis' });

const ventilated = ['ventilation', 'Да'];
const notVentilated = ['ventilation', 'Нет'];
const oxygenOptions = ['Назальные канюли', 'Простая лицевая маска', 'Маска Вентури', 'Высокопоточная кислородотерапия'];
const ventilators = ['HAMILTON-C1', 'HAMILTON-C3', 'HAMILTON-C6', 'Dräger Evita V300', 'Dräger Savina 300', 'Getinge Servo-u', other];
const ventilatorModes = ['CMV', 'SIMV/VC', 'SIMV/PC', 'CPAP+PS', 'iSv BiPAP', 'НИВЛ', other];
const soreLocations = [
  ['sacrum', 'Крестец'], ['occiput', 'Затылок'], ['heels', 'Пятки'], ['hips', 'Бёдра'],
];
const venousCatheters = [
  ['peripheral', 'Периферический венозный'], ['jugular', 'Яремный венозный'], ['femoral', 'Бедренный венозный'],
];
const admissionDiagnoses = [
  'ОРДС', 'ЧМТ', 'Политравма', 'Перитонит', 'Панкреонекроз', 'ТЭЛА', 'Сепсис', 'Септический шок',
  'Внебольничная пневмония', 'Госпитальная пневмония', 'Отравление', 'ОНМК', 'ОИМ',
  'Бронхиальная астма', 'ХОБЛ', 'Декомпенсация сахарного диабета', 'Анафилактический шок',
];
const sampleDepartments = ['Приёмное отделение', 'Терапевтическое отделение', 'Хирургическое отделение', 'Неврологическое отделение'];
const vasopressors = [
  ['dopamine', 'Дофамин'], ['epinephrine', 'Эпинефрин'],
  ['norepinephrine', 'Норэпинефрин'], ['phenylephrine', 'Фенилэфрин'],
];

const diarySections = [
  {
    title: 'Дневник поступления в РАО',
    fields: [
      { id: 'date', label: 'Дата', type: 'date' },
      { id: 'time', label: 'Время', type: 'time' },
      external('age', 'Возраст, лет', 'Карта пациента'),
      external('height', 'Рост, см', 'Карта пациента'),
      external('weight', 'Вес, кг', 'Карта пациента'),
      choices('origin', 'Откуда доставлен пациент', ['Операционная', 'Противошоковая палата', 'Отделение']),
      select('department', 'Отделение', sampleDepartments, ['origin', 'Отделение']),
    ],
  },
  {
    title: 'Состояние при поступлении',
    fields: [
      choices('severity', 'Состояние при поступлении', ['Средней тяжести', 'Тяжёлое', 'Крайне тяжёлое', 'Клиническая смерть', 'Агональное']),
      checklist('causes', 'Чем обусловлена тяжесть', [
        'Травма или операция, требующая динамического наблюдения', 'Острая дыхательная недостаточность',
        'Острая сердечно-сосудистая недостаточность', 'Системная воспалительная реакция (сепсис)',
        'Острая почечная недостаточность', 'Острая печёночная недостаточность', 'Острая церебральная недостаточность',
        'Интестинальная недостаточность', 'Коагулопатия (в том числе тромбоцитопения)',
      ]),
    ],
  },
  {
    title: 'A. Дыхательные пути',
    fields: [
      choices('airway', 'Дыхательные пути', ['Естественные дыхательные пути', 'Интубационная трубка', 'Трахеостома', 'Воздуховод']),
      text('airway-notes', 'Уточнение по воздуховоду', ['airway', 'Воздуховод']),
    ],
  },
  {
    title: 'B. Дыхание',
    fields: [
      choices('ventilation', 'ИВЛ проводится?', yesNo),
      choices('breathing', 'Самостоятельное дыхание', ['Комнатный воздух', 'Кислородотерапия'], notVentilated),
      choices('oxygen', 'Способ подачи кислорода', oxygenOptions, ['breathing', 'Кислородотерапия']),
      { ...number('oxygen-flow', 'Поток кислорода, л/мин', ['oxygen', ...oxygenOptions]), min: 0 },
      { ...number('oxygen-fio2', 'FiO₂, %', ['oxygen', 'Высокопоточная кислородотерапия']), min: 0, max: 100 },
      choices('ventilator', 'Аппарат ИВЛ или НИВЛ', ventilators, ventilated),
      text('ventilator-detail', 'Название аппарата', ['ventilator', other]),
      choices('mode', 'Режим вентиляции', ventilatorModes, ventilated),
      text('mode-detail', 'Название режима', ['mode', other]),
      number('minute-volume', 'МОД, л/мин', ventilated),
      number('tidal-volume', 'ДО, мл', ventilated),
      number('respiratory-rate', 'ЧД, в мин', ventilated),
      { ...number('ventilator-fio2', 'FiO₂, %', ventilated), min: 0, max: 100 },
      number('peep', 'PEEP, см H₂O', ventilated),
      number('peak', 'Ppeak, см H₂O', ventilated),
      text('spontaneous', 'Спонтанный вклад', ['mode', 'CMV', 'SIMV/VC', 'SIMV/PC', 'iSv BiPAP', other]),
      { ...number('spo2', 'SpO₂, %', ventilated), min: 0, max: 100 },
      number('etco2', 'EtCO₂, мм рт. ст.', ventilated),
      number('pf', 'P/F', ventilated),
    ],
  },
  {
    title: 'B. Аускультация',
    fields: [
      choices('auscultation', 'Проведение дыхания', ['Равномерно по всем полям', 'Ослаблено']),
      choices('weak-side', 'Сторона ослабления', side, ['auscultation', 'Ослаблено']),
      multiple('weak-area', 'Зона ослабления', area, ['auscultation', 'Ослаблено']),
      choices('rales', 'Хрипы', present),
      multiple('rales-kind', 'Характер хрипов', ['Проводные', 'Влажные', 'Разнокалиберные', 'Сухие диссеминированные'], ['rales', 'Есть']),
      choices('rales-side', 'Сторона', side, ['rales', 'Есть']),
      multiple('rales-area', 'Зона', area, ['rales', 'Есть']),
      notes('respiratory-notes', 'Дополнительно: пальпация, перкуссия, эмфизема'),
    ],
  },
  {
    title: 'C. Гемодинамика',
    fields: [
      choices('hemodynamics', 'Гемодинамика', ['Стабильная', 'Нестабильная']),
      multiple('vasopressors', 'Адреномиметическая поддержка', vasopressors.map(([, label]) => label)),
      ...vasopressors.flatMap(([id, label]) => {
        const when = ['vasopressors', label];
        return [
          {
            ...number(id, `${label}, мг/ч`, when),
            min: 0,
            hint: 'Вводится вручную, если дозатор не передал данные.',
          },
          external(`${id}-by-weight`, `${label}, мкг/кг/мин`, 'Расчёт по скорости введения и массе пациента', when),
        ];
      }),
      choices('heart-tones', 'Тоны сердца', ['Ритмичные', 'Неритмичные']),
      monitor('bp-range', 'АД, мм рт. ст. (от–до)'),
      monitor('hr-range', 'ЧСС, в мин (от–до)'),
      choices('ecg', 'Ритм ЭКГ', ['Регулярный', 'Нерегулярный']),
      choices('qrs', 'Комплекс QRS', ['Узкий', 'Широкий (>0,12 с)']),
      choices('extrasystoles', 'Экстрасистолы', ['Желудочковые', 'Наджелудочковые']),
      monitor('extrasystoles-count', 'Количество экстрасистол, в мин', ['extrasystoles', 'Желудочковые', 'Наджелудочковые']),
    ],
  },
  {
    title: 'D. Сознание',
    fields: [
      choices('consciousness', 'Оценка сознания', ['Медикаментозная седация', 'Уровень сознания по Глазго', 'Качественные нарушения']),
      multiple('cognitive', 'Качественные нарушения', ['Энцефалопатия', 'Деменция', 'Ажитация', 'Делирий', 'Алкогольное или наркотическое опьянение'], ['consciousness', 'Качественные нарушения']),
      ...consciousnessScaleFields(),
      choices('aphasia', 'Афазия', ['Нет', 'Моторная', 'Сенсорная', 'Смешанная']),
      choices('pupils', 'Форма и размер зрачков', ['Нормальной формы и размера', 'Расширены', 'Сужены']),
      choices('pupils-ratio', 'Соотношение размеров зрачков', ['D = S', 'D > S', 'D < S']),
      notes('neuro-notes', 'Комментарий к оценке сознания и зрачков'),
    ],
  },
  {
    title: 'E. Кожные покровы',
    fields: [
      choices('skin', 'Окраска кожи', ['Физиологическая', 'Бледная', 'Иктеричная', 'Цианоз']),
      choices('microcirculation', 'Нарушения микроциркуляции', ['Нет', 'Умеренные', 'Выраженные']),
      number('refill', 'Симптом белого пятна, с'),
      choices('sores', 'Пролежни', present),
      multiple('sores-area', 'Локализация пролежней', soreLocations.map(([, label]) => label), ['sores', 'Есть']),
      ...soreLocations.map(([id, label]) =>
        choices(`sores-stage-${id}`, `Степень пролежня · ${label.toLowerCase()}`, ['1', '2', '3', '4'], ['sores-area', label])),
      notes('skin-notes', 'Комментарий к осмотру кожи'),
    ],
  },
  {
    title: 'E. Живот и диурез',
    fields: [
      multiple('abdomen', 'Живот при пальпации', ['Мягкий', 'Подвздут', 'Вздут', 'Напряжён']),
      choices('pain', 'Болезненность при пальпации', present),
      text('pain-detail', 'Локализация и реакция на пальпацию', ['pain', 'Есть']),
      choices('peristalsis', 'Перистальтические шумы', ['Звучные', 'Вялые', 'Отсутствуют']),
      choices('diuresis-method', 'Как оценён диурез', ['По уретральному катетеру', 'Со слов пациента']),
      choices('diuresis', 'Диурез', ['Сохранён', 'Отсутствует']),
      choices('urine-color', 'Характер мочи', ['Светлая', 'Концентрированная', 'Макрогематурия'], ['diuresis', 'Сохранён']),
      choices('urine-clarity', 'Прозрачность мочи', ['Прозрачная', 'Мутная'], ['diuresis', 'Сохранён']),
    ],
  },
  {
    title: 'E. Повязки и устройства',
    fields: [
      choices('dressings', 'Повязки', present),
      text('dressings-location', 'Локализация повязок', ['dressings', 'Есть']),
      multiple('dressings-condition', 'Состояние повязок', ['Сухие', ...wetDressings], ['dressings', 'Есть']),
      notes('dressings-notes', 'Уточнение по повязкам', ['dressings', 'Есть']),
      choices('drains', 'Дренажи', present),
      multiple('drains-location', 'Локализация дренажей', drainLocations.map(([, label]) => label), ['drains', 'Есть']),
      ...drainLocations.flatMap(([id, label]) => [
        choices(`drains-side-${id}`, `Сторона установки · ${label.toLowerCase()}`, side, ['drains-location', label]),
        multiple(`drains-output-${id}`, `Отделяемое · ${label.toLowerCase()}`, ['Сухие', ...discharge], ['drains-location', label]),
      ]),
      notes('drains-notes', 'Уточнение по дренажам', ['drains', 'Есть']),
      multiple('tubes', 'Зонды при поступлении', ['Назогастральный справа', 'Назогастральный слева', 'Орогастральный']),
      multiple('catheters', 'Катетеры при поступлении', [...venousCatheters.map(([, label]) => label), 'Уретральный']),
      ...venousCatheters.map(([id, label]) =>
        choices(`catheter-side-${id}`, `Сторона установки · ${label.toLowerCase()} катетер`, side, ['catheters', label])),
    ],
  },
  {
    title: 'Диагноз и анамнез',
    fields: [
      diagnosis('primary', 'Основной диагноз при поступлении в РАО', false, 'Диагноз для карточки койки.'),
      diagnosis('diagnoses', 'Значимые диагнозы', true),
      text('anaphylaxis', 'Препарат при анафилактическом шоке', ['diagnosis-selection', 'Анафилактический шок']),
      ...injurySeverityFields(),
      choices('complications', 'Осложнения терапии', yesNo),
      multiple('complications-types', 'Вид осложнения', ['ВАП', 'ВАТ', 'Мочевые пути', 'Кожа и мягкие ткани', 'Кровоток'], ['complications', 'Да']),
      notes('comorbidities', 'Сопутствующая патология'),
      notes('medications', 'Постоянный приём препаратов'),
      notes('allergies', 'Аллергия на препараты'),
      notes('surgeries', 'Тяжёлые травмы и операции в анамнезе'),
    ],
  },
  {
    title: 'Лечение',
    fields: [
      multiple('treatment', 'Лечение при поступлении', ['Начато лечение согласно листу назначений']),
      notes('treatment-notes', 'Комментарий к лечению'),
      scale('apache', 'APACHE II, баллы'), scale('sofa', 'SOFA, баллы'),
      external('lab', 'Лабораторные показатели вне референса', 'ЛИС'),
      external('doctor', 'Врач', 'Учётная запись при входе'),
    ],
  },
];
