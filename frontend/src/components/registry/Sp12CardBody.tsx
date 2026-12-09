'use client';

import type { DoctorQuestionnaireStructured } from '@/api';
import {
  DentalBlock as Block,
  DentalImportant,
} from '@/components/dental-card/DentalCardParts';

interface Sp12CardBodyProps {
  structured: DoctorQuestionnaireStructured;
}

/**
 * Карточка анкеты-вкладыша 043/у (вариант `sp12`) у регистратуры и врача.
 * Сводку собирает backend (`structured.sp12.sections`, контракт §9): здесь
 * только «Самое важное» и разделы в официальном порядке анкеты. Старая
 * вёрстка стандартной стоматологической анкеты не меняется.
 */
export const Sp12CardBody = ({ structured }: Sp12CardBodyProps) => {
  const sections = structured.sp12?.sections ?? [];
  return (
    <div className="flex flex-col gap-9">
      <Block title="Самое важное">
        <DentalImportant important={structured.important ?? []} />
      </Block>
      {sections.map((section) => (
        <Block key={section.id} title={section.title}>
          {section.rows.length > 0 ? (
            <dl className="flex flex-col gap-2">
              {section.rows.map((row) => (
                <div key={row.label}>
                  <dt className="text-[length:var(--ui-font-size-14)] text-[var(--ui-color-alabaster-950)]">
                    {row.label}
                  </dt>
                  <dd className="whitespace-pre-wrap [overflow-wrap:anywhere]">
                    {row.value || '—'}
                  </dd>
                </div>
              ))}
            </dl>
          ) : (
            <p>—</p>
          )}
        </Block>
      ))}
    </div>
  );
};
