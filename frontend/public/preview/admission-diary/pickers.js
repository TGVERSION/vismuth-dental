'use strict';

const pickerDesktop = window.matchMedia('(min-width: 768px)');
const padTime = value => String(value).padStart(2, '0');
const localDate = date => `${date.getFullYear()}-${padTime(date.getMonth() + 1)}-${padTime(date.getDate())}`;
const displayDate = date => date.split('-').reverse().join('.');
const spokenDate = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'long' });
const calendarMonth = new Intl.DateTimeFormat('ru-RU', { month: 'long', year: 'numeric' });
const iconPaths = {
  select: 'm6 9 6 6 6-6',
  date: 'M5 4h14a1 1 0 0 1 1 1v15H4V5a1 1 0 0 1 1-1Zm-1 5h16M8 2v4m8-4v4',
  time: 'M12 7v5l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  close: 'm7 7 10 10M17 7 7 17',
  previous: 'm15 6-6 6 6 6',
  next: 'm9 6 6 6-6 6',
};

function pickerIcon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', iconPaths[name]);
  svg.append(path);
  return svg;
}

function pickerButton(text, className, onClick) {
  const button = element('button', text, className);
  button.type = 'button';
  button.addEventListener('click', onClick);
  return button;
}

function pickerIconButton(icon, label, onClick) {
  const button = pickerButton(null, 'picker-icon-button', onClick);
  button.setAttribute('aria-label', label);
  button.append(pickerIcon(icon));
  return button;
}

function buildPickerField({ id, label, type, options, multiple, hint }) {
  const item = element('div', null, 'field');
  const caption = element('label', label);
  caption.htmlFor = id;
  const value = element('span');
  const refresh = () => {
    const answer = answers.get(id);
    const hasAnswer = multiple ? Boolean(answer?.length) : Boolean(answer);
    const placeholder = type === 'diagnosis' ? 'Найти диагноз' : 'Выберите отделение';
    value.textContent = hasAnswer ? pickerLabel(type, answer) : placeholder;
    value.classList.toggle('picker-placeholder', !hasAnswer);
    button.setAttribute('aria-label', `${label}: ${value.textContent}`);
  };
  const button = pickerButton(null, 'q-field picker-field', () => {
    openPicker(button, { label, type, options, multiple }, answers.get(id), selected => {
      answers.set(id, selected);
      refresh();
      updateVisibility();
    });
  });
  button.id = id;
  button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-expanded', 'false');
  button.append(value, pickerIcon(type === 'diagnosis' ? 'select' : type));
  refresh();
  item.append(caption, button);
  if (hint) {
    const detail = element('p', hint, 'hint');
    detail.id = `${id}-hint`;
    button.setAttribute('aria-describedby', detail.id);
    item.append(detail);
  }
  return item;
}

function pickerLabel(type, value) {
  if (type === 'date') return displayDate(value);
  if (Array.isArray(value)) return value.length === 1 ? value[0] : `Выбрано: ${value.length}`;
  return value;
}

function positionPicker(dialog, trigger) {
  dialog.style.maxHeight = '';
  if (!pickerDesktop.matches) {
    dialog.style.left = dialog.style.top = dialog.style.width = '';
    return;
  }
  const rect = trigger.getBoundingClientRect();
  const above = rect.top - 16;
  const below = innerHeight - rect.bottom - 16;
  const flip = below < dialog.offsetHeight && above > below;
  const maxHeight = flip ? above : below;
  dialog.style.left = `${rect.left}px`;
  dialog.style.width = `${rect.width}px`;
  dialog.style.maxHeight = `${maxHeight}px`;
  dialog.style.top = flip ? `${rect.top - 8 - dialog.offsetHeight}px` : `${rect.bottom + 8}px`;
}

function openPicker(trigger, { label, type, options, multiple }, initial, onApply) {
  const dialog = element('dialog', null, `picker-dialog picker-${type}${multiple ? ' picker-confirm' : ''}`);
  const close = () => dialog.close();
  const apply = value => { onApply(value); close(); };
  let draft = multiple ? initial ?? [] : initial;
  const change = value => {
    draft = value;
    if (!pickerDesktop.matches || multiple) return;
    if (type === 'time') onApply(value);
    else apply(value);
  };
  const header = element('header', null, 'picker-header');
  const title = element('h2', label);
  title.id = 'picker-title';
  dialog.setAttribute('aria-labelledby', title.id);
  header.append(title, pickerIconButton('close', 'Закрыть', close));
  const panel = element('div', null, 'picker-content');
  if (type === 'select') panel.append(buildOptionList(label, options, draft, change));
  else if (type === 'diagnosis') panel.append(buildDiagnoses(draft, multiple, change));
  else if (type === 'date') panel.append(buildCalendar(draft, change));
  else panel.append(buildTimeWheels(draft, change));
  const footer = element('footer', null, 'picker-footer');
  footer.append(pickerButton('Готово', 'q-button', () => {
    if (draft) apply(draft);
    else close();
  }));
  dialog.append(header, panel, footer);
  const reposition = () => positionPicker(dialog, trigger);
  dialog.addEventListener('click', event => {
    if (event.target === dialog) {
      const bounds = dialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) close();
    }
  });
  dialog.addEventListener('close', () => {
    window.removeEventListener('resize', reposition);
    dialog.remove();
    trigger.setAttribute('aria-expanded', 'false');
    trigger.focus({ preventScroll: true });
  }, { once: true });
  document.body.append(dialog);
  trigger.setAttribute('aria-expanded', 'true');
  dialog.showModal();
  reposition();
  window.addEventListener('resize', reposition);
  for (const list of panel.querySelectorAll('.time-wheel')) {
    const selected = list.querySelector('[aria-selected="true"]');
    list.scrollTop = selected.offsetTop - (list.clientHeight - selected.offsetHeight) / 2;
  }
}

function normalizeDiagnosis(value) {
  return value.toLowerCase().replaceAll('ё', 'е').trim();
}

function availableDiagnoses() {
  const catalog = typeof mkbDiagnoses === 'undefined' ? [] : mkbDiagnoses;
  return [...new Set([...admissionDiagnoses, ...catalog])];
}

function buildDiagnoses(initial, multiple, change) {
  const container = element('div', null, 'diagnosis-picker');
  const search = element('input', null, 'q-field diagnosis-search');
  search.type = 'search';
  search.placeholder = 'Название или код МКБ-10';
  search.setAttribute('aria-label', 'Поиск диагноза');
  search.autofocus = true;
  search.maxLength = 120;
  const list = element('ul', null, 'picker-options diagnosis-options');
  const options = availableDiagnoses().map(label => ({ label, key: normalizeDiagnosis(label) }));
  let selected = multiple ? [...initial] : initial ? [initial] : [];
  let visibleCount = 20;

  function choose(option, button) {
    if (!multiple) {
      change(option);
      list.querySelector('[aria-checked="true"]')?.setAttribute('aria-checked', 'false');
      button.setAttribute('aria-checked', 'true');
      selected = [option];
      return;
    }
    const exists = selected.includes(option);
    selected = exists ? selected.filter(value => value !== option) : [...selected, option];
    button.setAttribute('aria-checked', String(!exists));
    change(selected);
  }

  function render(firstNew) {
    const terms = normalizeDiagnosis(search.value).split(/\s+/).filter(Boolean);
    const matches = terms.length
      ? options.filter(({ key }) => terms.every(term => key.includes(term))).map(({ label }) => label)
      : [...new Set([...selected, ...admissionDiagnoses])];
    list.replaceChildren();
    if (!matches.length) list.append(element('li', 'Ничего не найдено', 'diagnosis-empty'));
    for (const option of matches.slice(0, visibleCount)) {
      const row = element('li');
      const button = pickerButton(option, 'picker-option', () => choose(option, button));
      button.setAttribute('role', multiple ? 'checkbox' : 'radio');
      button.setAttribute('aria-checked', String(selected.includes(option)));
      button.append(element('span', null, 'picker-radio'));
      row.append(button);
      list.append(row);
    }
    if (matches.length > visibleCount) {
      const tail = element('li');
      tail.append(pickerButton('Показать ещё', 'picker-option', () => {
        const previous = visibleCount;
        visibleCount += 20;
        render(previous);
      }));
      list.append(tail);
    }
    if (firstNew !== undefined) list.querySelectorAll('[role]')[firstNew]?.focus();
  }

  list.setAttribute('role', multiple ? 'group' : 'radiogroup');
  list.setAttribute('aria-label', 'Результаты поиска');
  search.addEventListener('input', () => { visibleCount = 20; render(); list.scrollTop = 0; });
  search.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      list.querySelector('button')?.focus();
    }
  });
  container.append(search, list);
  render();
  return container;
}

function buildOptionList(label, options, initial, change) {
  const list = element('ul', null, 'picker-options');
  list.setAttribute('role', 'radiogroup');
  list.setAttribute('aria-label', label);
  for (const option of options) {
    const row = element('li');
    const button = pickerButton(option, 'picker-option', () => {
      for (const peer of list.querySelectorAll('[role="radio"]')) peer.setAttribute('aria-checked', String(peer === button));
      change(option);
    });
    button.setAttribute('role', 'radio');
    button.setAttribute('aria-checked', String(option === initial));
    button.append(element('span', null, 'picker-radio'));
    row.append(button);
    list.append(row);
  }
  return list;
}

function buildCalendar(initial, change) {
  const container = element('div', null, 'picker-calendar');
  const bar = element('div', null, 'calendar-bar');
  const monthTitle = element('p');
  monthTitle.setAttribute('aria-live', 'polite');
  const month = new Date(`${initial.slice(0, 7)}-01T12:00:00`);
  const move = offset => { month.setMonth(month.getMonth() + offset); render(); };
  bar.append(
    pickerIconButton('previous', 'Предыдущий месяц', () => move(-1)),
    monthTitle,
    pickerIconButton('next', 'Следующий месяц', () => move(1)),
  );
  const weekdays = element('div', null, 'calendar-grid calendar-weekdays');
  weekdays.setAttribute('aria-hidden', 'true');
  weekdays.append(...['пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс'].map(day => element('span', day)));
  const grid = element('div', null, 'calendar-grid');
  container.append(bar, weekdays, grid);
  let selected = initial;
  function render() {
    monthTitle.textContent = calendarMonth.format(month);
    grid.replaceChildren();
    const lead = (month.getDay() + 6) % 7;
    const total = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
    const prefix = localDate(month).slice(0, 8);
    for (let slot = 0; slot < lead; slot++) grid.append(element('span'));
    for (let day = 1; day <= total; day++) {
      const date = prefix + padTime(day);
      const button = pickerButton(String(day), 'calendar-day', () => {
        selected = date;
        grid.querySelector('[aria-pressed="true"]')?.setAttribute('aria-pressed', 'false');
        button.setAttribute('aria-pressed', 'true');
        change(date);
      });
      button.setAttribute('aria-label', spokenDate.format(new Date(`${date}T12:00:00`)));
      button.setAttribute('aria-pressed', String(selected === date));
      grid.append(button);
    }
  }
  render();
  return container;
}

function buildTimeWheels(initial, change) {
  const container = element('div', null, 'picker-wheels');
  const draft = initial.split(':');
  for (const [index, label, count] of [[0, 'Часы', 24], [1, 'Минуты', 60]]) {
    const column = element('div', null, 'wheel-column');
    const list = element('div', null, 'time-wheel');
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', label);
    const select = button => {
      list.querySelector('[aria-selected="true"]')?.setAttribute('aria-selected', 'false');
      button.setAttribute('aria-selected', 'true');
      for (const item of list.children) item.tabIndex = item === button ? 0 : -1;
      draft[index] = button.textContent;
      change(draft.join(':'));
    };
    for (let value = 0; value < count; value++) {
      const text = padTime(value);
      const button = pickerButton(text, 'wheel-option', () => select(button));
      button.setAttribute('role', 'option');
      button.setAttribute('aria-selected', String(text === draft[index]));
      button.tabIndex = text === draft[index] ? 0 : -1;
      list.append(button);
    }
    list.addEventListener('keydown', event => {
      const current = event.target;
      const target = { ArrowUp: current.previousElementSibling, ArrowDown: current.nextElementSibling, Home: list.firstElementChild, End: list.lastElementChild }[event.key];
      if (!target) return;
      event.preventDefault();
      target.focus();
      select(target);
    });
    column.append(element('p', label, 'hint'), list);
    container.append(column);
  }
  return container;
}
