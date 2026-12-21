'use client';

import type { Sp12Field } from '@/api';
import type { Sp12ConsistencyProblems, Sp12Draft } from '@/lib/sp12-questionnaire';
import { DentalCheckbox } from '../DentalCheckbox';
import { Sp12FieldControl, type Sp12DraftWriter } from './Sp12Field';

interface Props {
  fields: readonly Sp12Field[];
  draft: Sp12Draft;
  setDraft: Sp12DraftWriter;
  disabled: boolean;
  detailProblems?: Sp12ConsistencyProblems['detail'];
}

/**
 * Лекарства: один чекбокс «принимаю» вместо пары «да/нет». Отмечен — пациент
 * видит список групп препаратов и поле дозы; не отмечен — шаг про препараты
 * пропускается.
 */
export const Sp12MedsStart = ({ fields, draft, setDraft, disabled, detailProblems }: Props) => {
  const checked = draft.takes_meds === 'yes';
  const details = fields.filter((field) => field.key !== 'takes_meds');

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-hidden rounded-2xl bg-white">
        <DentalCheckbox
          checked={checked}
          disabled={disabled}
          onChange={() =>
            setDraft((current) => ({
              ...current,
              takes_meds: current.takes_meds === 'yes' ? 'no' : 'yes',
            }))
          }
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
              detailProblems={detailProblems}
            />
          ))
        : null}
    </div>
  );
};
