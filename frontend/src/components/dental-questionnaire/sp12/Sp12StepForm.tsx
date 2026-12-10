'use client';

import type { QuestionnaireStep, QuestionnaireStepAnswer } from '@/api';
import {
  buildSp12Answer,
  isSp12FieldVisible,
  sp12CanSubmit,
  sp12FieldProblem,
  sp12FormatDate,
  sp12Patient,
  sp12PatientName,
  sp12StepFields,
  sp12SubmitLabel,
} from '@/lib/sp12-questionnaire';
import { useSp12Draft } from '@/hooks/useSp12Draft';
import { DentalButton, DentalError } from '../DentalShell';
import { Sp12FieldControl } from './Sp12Field';
import { Sp12ExamYear } from './Sp12ExamYear';
import { Sp12Lifestyle } from './Sp12Lifestyle';
import { Sp12MedsStart } from './Sp12MedsStart';

interface Props {
  step: QuestionnaireStep;
  questionnaireId: string;
  isSubmitting: boolean;
  error: string | null;
  onSubmit: (answer: QuestionnaireStepAnswer) => void;
  renderShell: (
    body: React.ReactNode,
    footer: React.ReactNode,
  ) => React.ReactNode;
}

/**
 * Шаг варианта `sp12`: поля приходят с сервера, ответ уходит плоской картой
 * `fields`. «Далее» неактивна, пока не заполнены обязательные видимые поля.
 */
export const Sp12StepForm = ({
  step,
  questionnaireId,
  isSubmitting,
  error,
  onSubmit,
  renderShell,
}: Props) => {
  const fields = sp12StepFields(step);
  const { draft, setDraft, restored } = useSp12Draft(questionnaireId, step);
  const visible = fields.filter((field) => isSp12FieldVisible(field, draft));
  const canSubmit = sp12CanSubmit(fields, draft);
  const label = sp12SubmitLabel(step);
  const patient = sp12Patient(step);
  const patientName = patient ? sp12PatientName(patient) : '';
  const hasPatientCard = Boolean(
    patient && (patientName || patient.birth_date),
  );

  const handleNext = () => {
    if (!restored || !canSubmit || isSubmitting) return;
    onSubmit(buildSp12Answer(step.step_key, fields, draft));
  };

  const body = (
    <>
      {step.text ? (
        <p className="text-base leading-snug whitespace-pre-line">
          {step.text}
        </p>
      ) : null}
      {/* Карточка пациента из ссылки: ФИО и дата рождения не редактируются. */}
      {step.step_key === 'sp12_about' && patient && hasPatientCard ? (
        <div className="rounded-2xl bg-[var(--q-surface)] px-4 py-3 text-sm">
          <p className="font-medium">{patientName}</p>
          {patient.birth_date ? (
            <p className="mt-1 text-[var(--q-muted)]">
              Дата рождения: {sp12FormatDate(patient.birth_date)}
            </p>
          ) : null}
        </div>
      ) : null}
      {step.step_key === 'sp12_exam_year' ? (
        <Sp12ExamYear
          fields={fields}
          draft={draft}
          setDraft={setDraft}
          disabled={isSubmitting || !restored}
        />
      ) : step.step_key === 'sp12_meds_1' ? (
        <Sp12MedsStart
          fields={fields}
          draft={draft}
          setDraft={setDraft}
          disabled={isSubmitting || !restored}
        />
      ) : step.step_key === 'sp12_lifestyle' ? (
        <Sp12Lifestyle
          step={step}
          draft={draft}
          setDraft={setDraft}
          disabled={isSubmitting || !restored}
        />
      ) : (
        visible.map((field) => {
          const problem = sp12FieldProblem(field, draft);
          return (
            // Пустые обязательные поля не ругаются заранее: кнопка «Далее»
            // просто неактивна. Показываем только неверные значения (число, дата).
            <Sp12FieldControl
              key={field.key}
              field={field}
              draft={draft}
              problem={problem && problem.kind !== 'empty' ? problem : null}
              disabled={isSubmitting || !restored}
              setDraft={setDraft}
            />
          );
        })
      )}
    </>
  );

  const footer = (
    <>
      <DentalError message={error} />
      <DentalButton
        onClick={handleNext}
        isBusy={isSubmitting || !restored}
        disabled={!canSubmit}
      >
        {label}
      </DentalButton>
    </>
  );

  return <>{renderShell(body, footer)}</>;
};
