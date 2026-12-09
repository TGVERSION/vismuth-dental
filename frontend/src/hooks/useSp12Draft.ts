'use client';

import { useCallback, useEffect, useState } from 'react';
import type { QuestionnaireStep } from '@/api';
import {
  draftForSp12Step,
  normalizeSp12Draft,
  sp12DraftBaseline,
  type Sp12Draft,
} from '@/lib/sp12-questionnaire';
import { readSp12Draft, saveSp12Draft } from '@/lib/dental-draft-storage';
import { browserStorage } from '@/lib/questionnaire-storage';

/**
 * Черновик шага варианта `sp12` — как у текущей анкеты (`useDentalDraft`):
 * нажатые варианты и тексты переживают закрытие вкладки, а серверные ответы
 * остаются источником правды для исправлений.
 */
export const useSp12Draft = (id: string, step: QuestionnaireStep) => {
  const [draft, setDraft] = useState<Sp12Draft>(() =>
    draftForSp12Step(step),
  );
  const [restored, setRestored] = useState(false);
  const [owner, setOwner] = useState(step.step_key);
  // Форма остаётся смонтированной между шагами: буфер переключается на новый
  // шаг до отрисовки его полей.
  if (owner !== step.step_key) {
    setOwner(step.step_key);
    setDraft(draftForSp12Step(step));
    setRestored(false);
  }
  const revision = step.dental?.revision ?? 0;
  const baseline = sp12DraftBaseline(step);
  useEffect(() => {
    const saved = readSp12Draft(
      browserStorage('session'),
      id,
      step.step_key,
      revision,
      Date.now(),
      baseline,
    );
    // Restore once after hydration; the keyed step component owns this buffer.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (saved) setDraft(normalizeSp12Draft(saved));
    setRestored(true);
  }, [id, step.step_key, revision, baseline]);
  const updateDraft = useCallback(
    (change: Sp12Draft | ((current: Sp12Draft) => Sp12Draft)) => {
      setDraft((current) => {
        const next = typeof change === 'function' ? change(current) : change;
        saveSp12Draft(
          browserStorage('session'),
          id,
          step.step_key,
          revision,
          next,
          Date.now(),
          baseline,
        );
        return next;
      });
    },
    [id, step.step_key, revision, baseline],
  );
  return { draft, setDraft: updateDraft, restored };
};
