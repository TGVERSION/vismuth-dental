'use strict';

// Sessler et al., 2002, DOI 10.1164/rccm.2107138.
const rassLevels = new Map([
  ['Агрессивен, представляет непосредственную опасность для персонала', 4],
  ['Резко возбуждён: тянет или удаляет трубки и катетеры либо агрессивен к персоналу', 3],
  ['Частые нецеленаправленные движения или десинхронизация с ИВЛ', 2],
  ['Беспокоен, движения без агрессии и резкого возбуждения', 1],
  ['Бодрствует и спокоен', 0],
  ['На голос открывает глаза и устойчиво удерживает зрительный контакт более 10 секунд', -1],
  ['На голос открывает глаза, зрительный контакт менее 10 секунд', -2],
  ['На голос двигается или открывает глаза без зрительного контакта', -3],
  ['На голос реакции нет, на физический стимул двигается или открывает глаза', -4],
  ['Реакции на голос и физический стимул нет', -5],
]);
const notAssessable = 'Невозможно оценить';

// Glasgow Coma Scale Assessment Aid, Institute of Neurological Sciences.
const gcsComponents = [
  ['E', 'Открывание глаз', ['Спонтанно', 'На голос', 'На давление', 'Не открывает глаза']],
  ['V', 'Речевая реакция', ['Ориентирован', 'Разговаривает, но дезориентирован', 'Отдельные понятные слова', 'Только звуки', 'Речевой реакции нет']],
  ['M', 'Лучшая двигательная реакция', ['Выполняет команды', 'Локализует стимул', 'Нормальное сгибание', 'Патологическое сгибание', 'Разгибание', 'Двигательной реакции нет']],
];

// Bergeron et al., 2001, DOI 10.1007/s001340100909.
const icdscLevels = new Map([
  ['Нет реакции на стимуляцию', null],
  ['Реакция только на интенсивную повторную стимуляцию', null],
  ['Реакция на слабую или умеренную стимуляцию', 1],
  ['Обычное бодрствование', 0],
  ['Чрезмерная реакция на обычную стимуляцию', 1],
]);
const icdscItems = [
  ['attention', 'Нарушение внимания'],
  ['orientation', 'Дезориентация'],
  ['perception', 'Галлюцинации, бред или психоз'],
  ['movement', 'Психомоторное возбуждение или заторможенность'],
  ['speech', 'Неуместная речь или настроение'],
  ['sleep', 'Нарушение цикла сна и бодрствования'],
  ['fluctuation', 'Колебания выраженности симптомов'],
];

// Baker et al., 1974, DOI 10.1097/00005373-197403000-00001.
const issRegions = [
  ['head', 'Голова и шея'], ['face', 'Лицо'], ['chest', 'Грудная клетка'],
  ['abdomen', 'Живот и органы таза'], ['limbs', 'Конечности и кости таза'],
  ['external', 'Наружные повреждения'],
];

function injurySeverityFields() {
  const when = ['diagnosis-selection', 'Политравма'];
  const grades = ['0 — без повреждений', '1', '2', '3', '4', '5', '6'];
  return [
    ...issRegions.map(([id, label]) => choices(`iss-${id}`, `ISS · максимальный AIS · ${label.toLowerCase()}`, grades, when)),
    scoreField('iss', 'ISS', when, scoreIss),
  ];
}

function scoreIss(values) {
  const scores = issRegions.map(([id]) => values.get(`iss-${id}`));
  if (scores.includes('6')) return '75 баллов';
  if (scores.some(value => !value)) return '';
  const numeric = scores.map(value => Number.parseInt(value, 10)).sort((a, b) => b - a);
  if (!numeric[0]) return '';
  return `${numeric.slice(0, 3).reduce((sum, value) => sum + value ** 2, 0)} баллов`;
}

function consciousnessScaleFields() {
  const sedation = ['consciousness', 'Медикаментозная седация'];
  const glasgow = ['consciousness', 'Уровень сознания по Глазго'];
  const delirium = ['cognitive', 'Делирий'];
  const observed = ['icdsc-observation', 'Да'];
  const assessable = ['icdsc-level', ...[...icdscLevels].filter(([, value]) => value !== null).map(([label]) => label)];
  return [
    { ...choices('rass-response', 'RASS · наблюдаемая реакция', [...rassLevels.keys(), notAssessable], sedation), checklist: true },
    scoreField('rass', 'RASS', sedation, scoreRass),
    ...gcsComponents.map(([code, label, options]) => choices(`gcs-${code}`, label, [...options, notAssessable], glasgow)),
    scoreField('gcs', 'Шкала Глазго', glasgow, scoreGcs),
    choices('icdsc-observation', 'Есть данные наблюдения за период от 8 до 24 часов?', yesNo, delirium),
    { ...choices('icdsc-level', 'Уровень сознания за период наблюдения', [...icdscLevels.keys(), notAssessable], observed), checklist: true },
    ...icdscItems.map(([id, label]) => choices(`icdsc-${id}`, label, [...yesNo, notAssessable], assessable)),
    scoreField('icdsc', 'ICDSC', delirium, scoreIcdsc),
  ];
}

function scoreField(id, label, when, calculate) {
  return { id, label, when, calculate, type: 'score' };
}

function scoreRass(values) {
  const response = values.get('rass-response');
  if (!response) return '';
  if (response === notAssessable) return notAssessable;
  const value = rassLevels.get(response);
  return `${value > 0 ? '+' : ''}${value}`;
}

function scoreGcs(values) {
  const components = gcsComponents.map(([code, , types]) => {
    const answer = values.get(`gcs-${code}`);
    if (!answer) return null;
    return { code, value: answer === notAssessable ? 'NT' : types.length - types.indexOf(answer) };
  });
  if (components.some(component => component === null)) return '';
  const parts = components.map(({ code, value }) => `${code}${value}`).join(' · ');
  if (components.some(({ value }) => value === 'NT')) return `${parts}. Сумма недоступна`;
  const total = components.reduce((sum, { value }) => sum + value, 0);
  return `${total} из 15 · ${parts}`;
}

function scoreIcdsc(values) {
  const observation = values.get('icdsc-observation');
  if (!observation) return '';
  if (observation === 'Нет') return 'Недостаточно данных наблюдения';
  const response = values.get('icdsc-level');
  if (!response) return '';
  const level = icdscLevels.get(response);
  if (level === null || response === notAssessable) return 'Оценка невозможна при выбранном уровне сознания';
  const findings = icdscItems.map(([id]) => values.get(`icdsc-${id}`));
  if (findings.includes(notAssessable)) return 'Недостаточно данных для суммы';
  if (findings.some(answer => !answer)) return '';
  const total = level + findings.filter(answer => answer === 'Да').length;
  return total >= 4 ? `${total} из 8 · положительный скрининг` : `${total} из 8`;
}
