'use client';

import type { DoctorQuestionnaireStructured } from '@/api';
import {
  DentalBlock as Block,
  DentalClarifications,
  DentalHealth,
  DentalImportant,
} from '@/components/dental-card/DentalCardParts';
import { Sp12CardBody } from '@/components/registry/Sp12CardBody';

/**
 * Стоматологическая анкета у врача: «Самое важное» и сводка здоровья над
 * привычными разделами. Риски — первыми: врач должен увидеть разжижающие
 * кровь и аллергию до лечения, не читая всю анкету.
 */
export const DentalDoctorSummary = ({
  structured,
}: {
  structured: DoctorQuestionnaireStructured;
}) => {
  // Вариант sp12 (вкладыш 043/у): свой состав разделов, старую вёрстку не трогаем.
  if (structured.sp12) return <Sp12CardBody structured={structured} />;
  return (
  <>
    <DentalImportant important={structured.important ?? []} />
    <DentalHealth health={structured.health ?? []} />
    {structured.about ? (
      <Block title="О пациенте">
        <p>{structured.about}</p>
      </Block>
    ) : null}
    {structured.clarifications && structured.clarifications.length > 0 ? (
      <Block title="Уточнения">
        <DentalClarifications items={structured.clarifications} />
      </Block>
    ) : null}
  </>
  );
};
