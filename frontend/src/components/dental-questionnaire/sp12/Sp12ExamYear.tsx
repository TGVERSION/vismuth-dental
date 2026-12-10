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
 * Наблюдение у врача: один чекбокс вместо пары «да/нет». Не отмечен — значит
 * не наблюдался и не лечился; отмечен — можно сразу вписать, где и у кого.
 */
export const Sp12ExamYear = ({ fields, draft, setDraft, disabled }: Props) => {
  const checked = draft.exam_year === 'yes';
  const detail = fields.find((field) => field.key === 'exam_year_detail');

  useEffect(() => {
    if (draft.exam_year !== 'yes' && draft.exam_year !== 'no')
      setDraft({ exam_year: 'no' });
  }, [draft.exam_year, setDraft]);

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-hidden rounded-2xl bg-white">
        <DentalCheckbox
          checked={checked}
          disabled={disabled}
          onChange={() => setDraft({ exam_year: checked ? 'no' : 'yes' })}
        >
          Наблюдаюсь у врача или лечился в больнице за последний год
        </DentalCheckbox>
      </div>
      {checked && detail ? (
        <Sp12FieldControl
          field={detail}
          draft={draft}
          problem={null}
          disabled={disabled}
          setDraft={setDraft}
        />
      ) : null}
    </div>
  );
};
