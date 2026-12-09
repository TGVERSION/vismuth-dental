import type { DentalForm, QuestionnaireStep } from '@/api';
import type { DentalDraft } from './dental-questionnaire';
import type { Sp12Draft } from './sp12-questionnaire';
import {
  draftForDentalStep,
  parseChecklist,
  parseGroups,
  scopedChecklistValues,
} from './dental-questionnaire';
import { normalizeSp12Draft } from './sp12-questionnaire';
import type { StorageLike } from './questionnaire-storage';

export const DENTAL_DRAFT_TTL_MS = 2 * 60 * 60 * 1000;

/**
 * Ключ различает варианты анкеты: `standard` и `sp12` — разные формы, их
 * черновики не должны смешиваться даже при совпадении id.
 */
const keyFor = (id: string, form: DentalForm) =>
  `vismuth.dental.draft.${form}.${id}`;

interface SavedDraft<T> {
  expires: number;
  steps: Record<
    string,
    { revision: number; draft: T; baseline?: string }
  >;
}

/** Только исходные данные текущего шага: исправление другого шага их не меняет. */
export const dentalDraftBaseline = (step: QuestionnaireStep): string =>
  step.step_type === 'checklist'
    ? JSON.stringify([
        step.choices,
        step.dental?.answers.health_comments?.[step.step_key] ?? '',
        scopedChecklistValues(step, draftForDentalStep(step)),
        step.dental?.answers.health_answered
          ? parseChecklist(step)
              .map((item) => item.value)
              .filter((value) =>
                step.dental?.answers.health_answered?.includes(value),
              )
          : step.dental?.answers.health == null
            ? null
            : 'answered',
      ])
    : JSON.stringify(
        parseGroups(step).map((group) => [
          group.key,
          group.options,
          group.required,
          group.text?.show,
          step.dental?.answers.groups?.[group.key] ?? null,
        ]),
      );

const load = <T>(
  storage: StorageLike | null,
  id: string,
  form: DentalForm,
  now: number,
): SavedDraft<T> | null => {
  try {
    const raw = storage?.getItem(keyFor(id, form));
    if (!raw) return null;
    const saved = JSON.parse(raw) as SavedDraft<T>;
    if (
      !saved ||
      typeof saved.expires !== 'number' ||
      saved.expires <= now ||
      saved.expires > now + DENTAL_DRAFT_TTL_MS ||
      typeof saved.steps !== 'object' ||
      !saved.steps
    ) {
      storage?.removeItem(keyFor(id, form));
      return null;
    }
    return saved;
  } catch {
    try {
      storage?.removeItem(keyFor(id, form));
    } catch {}
    return null;
  }
};

const store = <T>(
  storage: StorageLike | null,
  id: string,
  form: DentalForm,
  step: string,
  revision: number,
  draft: T,
  now: number,
  baseline?: string,
): void => {
  try {
    const saved = load<T>(storage, id, form, now) ?? {
      expires: now + DENTAL_DRAFT_TTL_MS,
      steps: {},
    };
    saved.steps[step] = { revision, draft, baseline };
    storage?.setItem(keyFor(id, form), JSON.stringify(saved));
  } catch {
    /* Storage denied or full: the live form still works. */
  }
};

export const readDentalDraft = (
  storage: StorageLike | null,
  id: string,
  step: string,
  revision: number,
  now = Date.now(),
  baseline?: string,
  form: DentalForm = 'standard',
): DentalDraft | null => {
  const entry = load<DentalDraft>(storage, id, form, now)?.steps[step];
  if (
    !entry ||
    (entry.revision !== revision && (!baseline || entry.baseline !== baseline))
  )
    return null;
  const draft = entry.draft;
  if (
    !draft ||
    typeof draft.texts !== 'object' ||
    !draft.texts ||
    typeof draft.selections !== 'object' ||
    !draft.selections ||
    !Object.values(draft.texts).every(
      (x) => typeof x === 'string' && x.length <= 20000,
    ) ||
    !Object.values(draft.selections).every(
      (x) => Array.isArray(x) && x.every((v) => typeof v === 'string'),
    )
  )
    return null;
  return draft;
};

export const saveDentalDraft = (
  storage: StorageLike | null,
  id: string,
  step: string,
  revision: number,
  draft: DentalDraft,
  now = Date.now(),
  baseline?: string,
  form: DentalForm = 'standard',
): void => {
  store(storage, id, form, step, revision, draft, now, baseline);
};

export const clearDentalDraft = (
  storage: StorageLike | null,
  id: string,
  form: DentalForm = 'standard',
): void => {
  try {
    storage?.removeItem(keyFor(id, form));
  } catch {}
};

// ---------------------------------------------------------------------------
// Вариант `sp12`: черновик — плоская карта ответов по ключам полей.

export const readSp12Draft = (
  storage: StorageLike | null,
  id: string,
  step: string,
  revision: number,
  now = Date.now(),
  baseline?: string,
): Sp12Draft | null => {
  const entry = load<unknown>(storage, id, 'sp12', now)?.steps[step];
  if (
    !entry ||
    (entry.revision !== revision && (!baseline || entry.baseline !== baseline))
  )
    return null;
  const draft = normalizeSp12Draft(entry.draft);
  return Object.keys(draft).length > 0 ? draft : null;
};

export const saveSp12Draft = (
  storage: StorageLike | null,
  id: string,
  step: string,
  revision: number,
  draft: Sp12Draft,
  now = Date.now(),
  baseline?: string,
): void => {
  store(storage, id, 'sp12', step, revision, draft, now, baseline);
};

export const clearSp12Draft = (
  storage: StorageLike | null,
  id: string,
): void => clearDentalDraft(storage, id, 'sp12');
