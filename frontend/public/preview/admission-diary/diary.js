'use strict';

const form = document.querySelector('#diary');
const review = document.querySelector('#review');
const main = document.querySelector('main');
const content = document.querySelector('.step-content');
const shell = document.querySelector('.q-shell');
const scrollHint = document.querySelector('#scroll-hint');
const done = document.querySelector('#done');
const title = document.querySelector('#step-title');
const next = document.querySelector('#next');
const back = document.querySelector('#back');
const progress = document.querySelector('#progress');
const percentage = document.querySelector('#percentage');
const fields = new Map(diarySections.flatMap(({ fields }) => fields.filter(({ id }) => id).map(field => [field.id, field])));
const openedAt = new Date();
const answers = new Map([
  ['date', localDate(openedAt)],
  ['time', `${padTime(openedAt.getHours())}:${padTime(openedAt.getMinutes())}`],
]);
const reviewStep = diarySections.length;
const steps = [...diarySections, { title: 'Проверка записи' }];
let currentStep = 0;

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function isVisible({ id, when }) {
  if (!when) return true;
  if (id === 'spontaneous' && answers.get('mode') === other) {
    const mode = answers.get('mode-detail')?.trim();
    if (!mode || /CPAP|НИВЛ|\bNIV\b/i.test(mode)) return false;
  }
  const [dependency, ...options] = when;
  if (dependency === 'diagnosis-selection') return matchesDiagnosis(options[0]);
  const answer = answers.get(dependency);
  const selected = Array.isArray(answer) ? answer : [answer];
  return selected.some(value => options.includes(value)) && isVisible(fields.get(dependency));
}

function matchesDiagnosis(label) {
  const diagnoses = [answers.get('primary'), ...(answers.get('diagnoses') ?? [])];
  const match = normalizeDiagnosis(label);
  return diagnoses.some(value => value && normalizeDiagnosis(value.split(' — ').at(-1)).startsWith(match));
}

function buildChoices(field) {
  const { id, label, options, type, checklist } = field;
  const container = element('fieldset');
  const choices = element('div', null, checklist ? 'checklist' : 'choices');
  const answer = answers.get(id);
  container.append(element('legend', label), choices);
  for (const option of options) {
    const item = element('label', null, checklist ? 'check-row' : 'choice');
    const input = element('input');
    input.type = type;
    input.name = id;
    input.value = option;
    input.checked = Array.isArray(answer) ? answer.includes(option) : answer === option;
    const mark = element('span', '✓', 'choice-mark');
    mark.setAttribute('aria-hidden', 'true');
    item.append(input, mark, element('span', option));
    choices.append(item);
  }
  return container;
}

function buildField(field) {
  const { type, id } = field;
  const item = type === 'radio' || type === 'checkbox'
    ? buildChoices(field)
    : buildValueField(field);
  item.dataset.field = id;
  return item;
}

function buildValueField(field) {
  if (['select', 'date', 'time', 'diagnosis'].includes(field.type)) return buildPickerField(field);
  if (field.type === 'monitor') {
    const row = element('div', null, 'monitor-row');
    row.id = field.id;
    row.textContent = field.label;
    return row;
  }
  if (field.type !== 'score') return buildInput(field);
  const item = element('div', null, 'score-result');
  const caption = element('span', field.label);
  caption.id = `${field.id}-label`;
  const output = element('output');
  output.id = field.id;
  output.setAttribute('aria-labelledby', caption.id);
  item.append(caption, output);
  return item;
}

function buildInput({ type, id, label, min, max, hint }) {
  const item = element('div', null, 'field');
  const caption = element('label', label);
  const tag = type === 'textarea' ? type : 'input';
  const input = element(tag, null, 'q-field');
  input.id = id;
  input.name = id;
  caption.htmlFor = id;
  if (tag === 'textarea') {
    input.rows = 1;
    input.maxLength = 3000;
  } else {
    input.type = type;
    if (type === 'number') {
      input.step = 'any';
      if (min !== undefined) input.min = String(min);
      if (max !== undefined) input.max = String(max);
    }
    if (type === 'text') input.maxLength = 300;
  }
  input.value = answers.get(id) ?? '';
  item.append(caption, input);
  if (hint) {
    const detail = element('p', hint, 'hint');
    detail.id = `${id}-hint`;
    input.setAttribute('aria-describedby', detail.id);
    item.append(detail);
  }
  return item;
}

function updateVisibility() {
  for (const item of form.querySelectorAll('[data-field]')) {
    const field = fields.get(item.dataset.field);
    const result = field.type === 'score' && field.calculate(answers);
    item.hidden = !isVisible(field) || (field.type === 'score' && !result);
    if (field.type === 'score') {
      const output = item.querySelector('output');
      if (output.value !== result) output.value = result || '';
    }
    for (const control of item.querySelectorAll('input, textarea, button')) control.disabled = item.hidden;
  }
}

function renderReview() {
  review.replaceChildren(element('h2', 'Проверьте ответы'));
  for (const section of diarySections) {
    const block = element('section', null, 'review-block');
    const entries = element('dl');
    for (const field of section.fields) {
      if (field.type === 'external' || field.type === 'monitor') continue;
      const answer = field.type === 'score' ? field.calculate(answers) : answers.get(field.id);
      const value = Array.isArray(answer) ? answer.join(', ') : answer?.trim();
      if (!value || !isVisible(field)) continue;
      const row = element('div');
      row.append(element('dt', `${field.label}: `), element('dd', field.type === 'date' ? displayDate(value) : value));
      entries.append(row);
    }
    block.append(element('h3', section.title), entries.childNodes.length ? entries : element('p', 'Раздел не заполнен', 'hint'));
    review.append(block);
  }
}

function showStep(index, focus = true) {
  currentStep = index;
  const step = steps[index];
  const isReview = index === reviewStep;
  title.textContent = step.title;
  progress.value = Math.round(index / reviewStep * 100);
  percentage.textContent = `${progress.value}%`;
  back.hidden = index === 0;
  next.textContent = isReview ? 'Всё верно, завершить' : 'Далее';
  form.hidden = isReview;
  review.hidden = !isReview;
  form.replaceChildren(...(step.fields ?? []).filter(field => field.type !== 'external').map(buildField));
  if (isReview) renderReview();
  else {
    review.replaceChildren();
    updateVisibility();
    for (const input of form.querySelectorAll('textarea')) fitTextarea(input);
  }
  main.scrollTop = 0;
  updateScrollHint();
  if (focus) title.focus({ preventScroll: true });
}

function fitTextarea(input) {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight + 2, 144)}px`;
}

function finish() {
  for (const part of [main, next.parentElement, progress.parentElement, scrollHint]) part.hidden = true;
  done.hidden = false;
  done.querySelector('h1').focus();
}

function updateScrollHint() {
  if (!done.hidden) return;
  const mainBottom = main.getBoundingClientRect().bottom;
  const contentBottom = content.getBoundingClientRect().bottom;
  scrollHint.hidden = contentBottom <= mainBottom + 2;
}

function fitViewport() {
  const viewport = window.visualViewport;
  const atDefaultScale = viewport && Math.abs(viewport.scale - 1) <= 0.01;
  const fitsKeyboard = atDefaultScale && !window.matchMedia('(min-width: 768px)').matches;
  shell.style.height = fitsKeyboard ? `${viewport.height}px` : '';
  shell.style.transform = fitsKeyboard ? `translateY(${viewport.offsetTop}px)` : '';
  if (atDefaultScale) revealField(document.activeElement);
}

function revealField(input) {
  if (main.contains(input) && input.matches('.q-field')) input.scrollIntoView({ block: 'nearest' });
}

form.addEventListener('input', ({ target }) => {
  const field = fields.get(target.name);
  if (!field) return;
  const value = field.type === 'checkbox'
    ? [...target.closest('fieldset').querySelectorAll(':checked')].map(input => input.value)
    : target.value;
  answers.set(field.id, value);
  if (field.options || field.id === 'mode-detail') updateVisibility();
  if (field.type === 'textarea') fitTextarea(target);
  updateScrollHint();
});
form.addEventListener('submit', event => event.preventDefault());
back.addEventListener('click', () => showStep(currentStep - 1));
next.addEventListener('click', () => {
  if (currentStep === reviewStep) finish();
  else if (form.reportValidity()) showStep(currentStep + 1);
});

main.addEventListener('scroll', updateScrollHint, { passive: true });
main.addEventListener('focusin', ({ target }) => revealField(target));
new ResizeObserver(updateScrollHint).observe(content);
window.visualViewport?.addEventListener('resize', fitViewport);
window.visualViewport?.addEventListener('scroll', fitViewport);
window.addEventListener('resize', fitViewport);
fitViewport();
showStep(0, false);
next.disabled = false;
