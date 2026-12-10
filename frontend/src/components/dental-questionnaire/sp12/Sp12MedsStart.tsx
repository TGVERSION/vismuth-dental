'use client';

import { useEffect } from 'react';
import type { Sp12Field } from '@/api';
import type { Sp12Draft } from '@/lib/sp12-questionnaire';
import { DentalCheckbox } from '../DentalCheckbox';
import { Sp12FieldControl, type Sp12DraftWriter } from './Sp12Field';

interface Props {
  fields: readonly Sp12Field[];
  draft: Sp12Draft;
  setDraft: Sp12DraftWriter;
  disabled: boolean;
}

/**
 * Лекарства: один чекбокс «принимаю» вместо пары «да/нет». Отмечен — пациент
 * видит список групп препаратов и поле дозы; не отмечен — шаг про препараты
 * пропускается.
 */
export const Sp12MedsStart = ({ fields, draft, setDraft, disabled }: Props) => {
  const checked = draft.takes_meds === 'yes';
  const details = fields.filter((field) => field.key !== 'takes_meds');

  useEffect(() => {
    if (draft.takes_meds !== 'yes' && draft.takes_meds !== 'no')
      setDraft({ takes_meds: 'no' });
  }, [draft.takes_meds, setDraft]);

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-hidden rounded-2xl bg-white">
        <DentalCheckbox
          checked={checked}
          disabled={disabled}
          onChange={() => setDraft({ takes_meds: checked ? 'no' : 'yes' })}
        >
          Принимаю лекарства постоянно или курсами
        </DentalCheckbox>
      </div>
      {checked
        ? details.map((field) => (
            <Sp12FieldControl
              key={field.key}
              field={field}
              draft={draft}
              problem={null}
              disabled={disabled}
              setDraft={setDraft}
            />
          ))
        : null}
    </div>
  );
};
