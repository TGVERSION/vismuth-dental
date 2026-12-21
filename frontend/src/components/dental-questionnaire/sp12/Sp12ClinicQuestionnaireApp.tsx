'use client';

import type { PublicInvite, PublicLink } from '@/api';
import { useQuestionnaireFlow } from '@/hooks/useQuestionnaireFlow';
import { brandStyle } from '@/lib/branding';
import { clinicBranding } from '@/lib/questionnaire';
import { QuestionnaireStub } from '@/components/questionnaire/QuestionnaireStub';
import { QuestionnaireThemeProvider } from '@/components/questionnaire/QuestionnaireTheme';
import { WelcomeScreen } from '@/components/questionnaire/WelcomeScreen';
import { Sp12QuestionnaireApp } from './Sp12QuestionnaireApp';

/**
 * Общая ссылка стоматологической анкеты sp12 (`/q/d.{slug}`).
 * Приветствие — как у общей анкеты (фон, заголовок «На связи Ассистент врача»,
 * кнопка «Ответить»). Пациент заполняет анкету прямо перед приёмом.
 */
export function Sp12ClinicQuestionnaireApp({
  slug,
  link,
}: {
  slug: string;
  link: PublicLink | null;
}) {
  const flow = useQuestionnaireFlow(slug, link);
  const clinic = clinicBranding(link);
  const theme = brandStyle(clinic);
  const session = flow.questionnaire;

  return (
    <QuestionnaireThemeProvider value={theme}>
      <div data-questionnaire className="q-page" style={theme}>
        <div className="q-shell">
          {session && flow.step && clinic ? (
            <Sp12QuestionnaireApp
              key={session.id}
              invite={
                {
                  questionnaire_id: session.id,
                  step: flow.step,
                  blocked: false,
                  block_code: null,
                  block_message: null,
                  dental_form: 'sp12',
                } as PublicInvite
              }
              token={session.token}
            />
          ) : flow.block && !flow.isResuming ? (
            <QuestionnaireStub state={flow.block} clinic={clinic} />
          ) : clinic ? (
            <WelcomeScreen
              clinic={clinic}
              description="Заполните анкету на регистратуре перед приёмом. Ваши ответы помогут стоматологу оценить риски перед лечением."
              isStarting={flow.isStarting || flow.isResuming}
              error={flow.startError}
              onStart={() => void flow.start()}
            />
          ) : (
            <QuestionnaireStub state="invite_not_found" clinic={null} />
          )}
        </div>
      </div>
    </QuestionnaireThemeProvider>
  );
}
