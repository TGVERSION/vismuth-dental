'use client';

import type { DoctorQuestionnaireStructured } from '@/api';
import {
  DentalBlock as Block,
  DentalClarifications,
  DentalHealth,
  DentalImportant,
} from '@/components/dental-card/DentalCardParts';
import { gapQuestions } from '@/lib/doctor-questionnaires';
import { Sp12CardBody } from './Sp12CardBody';

interface DentalCardBodyProps {
  structured: DoctorQuestionnaireStructured;
  gaps: unknown[] | null;
}

/**
 * Карточка стоматологической анкеты у регистратуры. Собрана правилами на
 * backend — здесь только показ, разделами того же вида, что у врача.
 * Вариант `sp12` (вкладыш 043/у) показывается своим составом разделов;
 * стандартная вёрстка не меняется.
 */
export const DentalCardBody = ({ structured, gaps }: DentalCardBodyProps) => {
  if (structured.sp12) return <Sp12CardBody structured={structured} />;
  const questions = gapQuestions(gaps);
  return (
    <div className="flex flex-col gap-9">
      <Block title="Самое важное">
        <DentalImportant important={structured.important ?? []} />
      </Block>
      <Block title="С чем пришёл">
        <p>{structured.complaints || '—'}</p>
      </Block>
      {structured.clarifications && structured.clarifications.length > 0 ? (
        <Block title="Уточнения">
          <DentalClarifications items={structured.clarifications} />
        </Block>
      ) : null}
      <Block title="Здоровье">
        <DentalHealth health={structured.health ?? []} />
      </Block>
      {structured.about ? (
        <Block title="О пациенте">
          <p>{structured.about}</p>
        </Block>
      ) : null}
      <Block title="Препараты">
        <p>{structured.medications || '—'}</p>
      </Block>
      <Block title="Аллергия">
        <p>{structured.allergy_anamnesis || '—'}</p>
      </Block>
      {/* «Что доспросить» — как подсказка под разделом анкеты у врача. */}
      {questions.length > 0 ? (
        <div className="ml-8 w-fit max-w-full rounded-2xl bg-[var(--ui-color-slate-100)] px-3 py-[var(--ui-space-10)]">
          <p className="text-[length:var(--ui-font-size-14)] font-medium text-[var(--ui-color-blue-600)]">
            Что доспросить
          </p>
          <ul className="mt-1 list-disc pl-5 text-[length:var(--ui-font-size-13)] text-[var(--ui-color-alabaster-950)] marker:text-[var(--ui-color-alabaster-950)]">
            {questions.map((question) => (
              <li key={question}>{question}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
};
