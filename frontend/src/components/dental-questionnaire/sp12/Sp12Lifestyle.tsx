'use client';

import { useEffect } from 'react';
import type { QuestionnaireStep } from '@/api';
import type { Sp12Draft, Sp12Value } from '@/lib/sp12-questionnaire';
import { DentalCheckbox } from '../DentalCheckbox';
import type { Sp12DraftWriter } from './Sp12Field';

interface Props {
  step: QuestionnaireStep;
  draft: Sp12Draft;
  setDraft: Sp12DraftWriter;
  disabled: boolean;
}

const flag = (draft: Sp12Draft, key: string): string =>
  typeof draft[key] === 'string' ? (draft[key] as string) : '';

/**
 * Образ жизни: не три вопроса «да/нет», а список привычек — пациент отмечает,
 * что у него есть. Пусто = ничего из перечисленного. Для наркотиков сохранён
 * вариант «Не хочу отвечать», как в бумажном бланке.
 */
export const Sp12Lifestyle = ({ draft, setDraft, disabled }: Props) => {
  const smoking = flag(draft, 'smoking');
  const alcohol = flag(draft, 'alcohol');
  const drugs = flag(draft, 'drugs');

  useEffect(() => {
    // Пустые чекбоксы означают «нет»: без этого кнопка «Далее» осталась бы
    // неактивной, пока пациент не отметит хотя бы одну строку.
    const missing: Record<string, Sp12Value> = {};
    for (const key of ['smoking', 'alcohol', 'drugs']) {
      if (!flag(draft, key)) missing[key] = 'no';
    }
    if (Object.keys(missing).length > 0) setDraft(missing);
  }, [draft, setDraft]);

  const toggle = (key: string, on: string, off = 'no') =>
    setDraft({ [key]: flag(draft, key) === on ? off : on });

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-[var(--q-muted)]">
        Отметьте, что относится к вам. Если ничего из этого нет — оставьте пусто.
      </p>
      <div className="overflow-hidden rounded-2xl bg-white">
        <div className="border-t border-[var(--ui-color-alabaster-500)] first:border-t-0">
          <DentalCheckbox
            checked={smoking === 'yes'}
            disabled={disabled}
            onChange={() => toggle('smoking', 'yes')}
          >
            Курите
          </DentalCheckbox>
        </div>
        <div className="border-t border-[var(--ui-color-alabaster-500)]">
          <DentalCheckbox
            checked={alcohol === 'yes'}
            disabled={disabled}
            onChange={() => toggle('alcohol', 'yes')}
          >
            Алкоголь регулярно
          </DentalCheckbox>
        </div>
        <div className="border-t border-[var(--ui-color-alabaster-500)]">
          <DentalCheckbox
            checked={drugs === 'yes'}
            disabled={disabled}
            onChange={() => toggle('drugs', 'yes', 'no')}
          >
            Наркотические средства
          </DentalCheckbox>
        </div>
        <div className="border-t border-[var(--ui-color-alabaster-500)]">
          <DentalCheckbox
            checked={drugs === 'refuse'}
            disabled={disabled}
            onChange={() => toggle('drugs', 'refuse', 'no')}
          >
            Не хочу отвечать про наркотические средства
          </DentalCheckbox>
        </div>
      </div>
    </div>
  );
};
