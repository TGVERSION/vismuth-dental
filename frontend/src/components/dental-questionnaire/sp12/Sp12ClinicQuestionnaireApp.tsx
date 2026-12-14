'use client';

import type { PublicInvite, PublicLink } from '@/api';
import { useQuestionnaireFlow } from '@/hooks/useQuestionnaireFlow';
import { brandStyle } from '@/lib/branding';
import { clinicBranding } from '@/lib/questionnaire';
import { QuestionnaireStub } from '@/components/questionnaire/QuestionnaireStub';
import { QuestionnaireThemeProvider } from '@/components/questionnaire/QuestionnaireTheme';
import { Sp12QuestionnaireApp } from './Sp12QuestionnaireApp';
import { Sp12WelcomeScreen } from './Sp12WelcomeScreen';

/**
 * Общая ссылка стоматологической анкеты sp12 (`/q/d.{slug}`).
 * Пациент видит приветствие СП12, проходит вкладыш; ФИО и дата рождения
 * вводятся в конце, перед подтверждением, а для мужчин/детей блок
 * «Женщинам» не показывается.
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
            <Sp12WelcomeScreen
              clinic={clinic}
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
