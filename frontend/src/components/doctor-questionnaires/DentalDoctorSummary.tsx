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
 * кровь и аллергию до лечения, не читая всю анкету. Вариант `sp12` (вкладыш
 * 043/у) показывается разделами официальной анкеты; старая вёрстка не меняется.
 */
export const DentalDoctorSummary = ({
  structured,
}: {
  structured: DoctorQuestionnaireStructured;
}) => {
  if (structured.sp12) return <Sp12CardBody structured={structured} />;
  return (
    <>
      <Block title="Самое важное">
        <DentalImportant important={structured.important ?? []} />
      </Block>
      <Block title="Здоровье">
        <DentalHealth health={structured.health ?? []} />
      </Block>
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
