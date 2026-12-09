'use client';

import type { PublicInvite } from '@/api';
import type { ClinicBranding } from '@/lib/questionnaire';
import { sp12BackAnswer, sp12CanGoBack, sp12ScreenFor } from '@/lib/sp12-questionnaire';
import { useDentalQuestionnaire } from '@/hooks/useDentalQuestionnaire';
import { QuestionnaireStub } from '@/components/questionnaire/QuestionnaireStub';
import { Sp12DoneScreen } from './Sp12DoneScreen';
import { Sp12FormShell } from './Sp12FormShell';
import { Sp12StepForm } from './Sp12StepForm';

const inviteBranding = (invite: PublicInvite): ClinicBranding => ({
  name: invite.clinic_name,
  phone: invite.phone,
  logo_url: invite.logo_url,
  brand_color: invite.brand_color,
  button_color: invite.button_color,
});

interface Props {
  invite: PublicInvite;
  token: string;
}

/**
 * Экран пациента варианта `sp12` — официальный вкладыш в ф. № 043/у.
 * Сценарий, маршрут и прогресс ведёт сервер: экран рендерит `step.fields` и
 * шлёт ответы в те же `/public/questionnaires/{id}/…`, что и текущая анкета.
 */
export const Sp12QuestionnaireApp = ({ invite, token }: Props) => {
  const clinic = inviteBranding(invite);
  const flow = useDentalQuestionnaire(invite, token);

  if (flow.block)
    return <QuestionnaireStub state={flow.block} clinic={clinic} />;

  const step = flow.step;
  if (!step)
    return <QuestionnaireStub state="subscription_expired" clinic={clinic} />;

  switch (sp12ScreenFor(step)) {
    case 'done':
      return <Sp12DoneScreen clinic={clinic} />;
    case 'form':
      return (
        <Sp12StepForm
          // Новый шаг — новая форма и новый черновик ответа.
          key={step.step_key}
          step={step}
          questionnaireId={invite.questionnaire_id}
          isSubmitting={flow.isSubmitting}
          error={flow.error}
          onSubmit={(answer) => void flow.submit(answer)}
          renderShell={(body, footer) => (
            <Sp12FormShell
              step={step}
              clinic={clinic}
              busy={flow.isSubmitting}
              onBack={
                sp12CanGoBack(step)
                  ? () => void flow.submit(sp12BackAnswer(step.step_key))
                  : undefined
              }
              footer={footer}
            >
              {body}
            </Sp12FormShell>
          )}
        />
      );
    case 'unknown':
      return <QuestionnaireStub state="subscription_expired" clinic={clinic} />;
  }
};
