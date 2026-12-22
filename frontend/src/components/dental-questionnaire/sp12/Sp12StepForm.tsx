'use client';

import { useState } from 'react';
import type { QuestionnaireStep, QuestionnaireStepAnswer } from '@/api';
import {
  buildSp12Answer,
  isSp12FieldVisible,
  sp12CanSubmit,
  sp12ConsistencyProblems,
  sp12FieldProblem,
  sp12FormatDate,
  sp12Patient,
  sp12PatientName,
  sp12StepFields,
  sp12SubmitLabel,
  sp12ValueStrings,
  sp12ValueText,
} from '@/lib/sp12-questionnaire';
import { useSp12Draft } from '@/hooks/useSp12Draft';
import { DentalButton, DentalError } from '../DentalShell';
import { Sp12FieldControl } from './Sp12Field';
import { Sp12ExamYear } from './Sp12ExamYear';
import { Sp12Lifestyle } from './Sp12Lifestyle';
import { Sp12MedsStart } from './Sp12MedsStart';
import { Sp12Review } from './Sp12Review';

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
 * `fields`. При незаполненных обязательных полях показываем ошибки на шаге.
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
  const [showProblems, setShowProblems] = useState(false);
  const visible = fields.filter((field) => isSp12FieldVisible(field, draft));
  const busy = isSubmitting || !restored;
  const roleField = fields.length === 1 && fields[0].key === 'filled_by' ? fields[0] : null;
  const checkboxKeys = step.step_key === 'sp12_exam_year' ? ['exam_year']
    : step.step_key === 'sp12_meds_1' ? ['takes_meds']
    : step.step_key === 'sp12_lifestyle' ? ['smoking', 'alcohol', 'drugs'] : [];
  const nextDraft = { ...draft };
  for (const key of checkboxKeys) {
    if (!nextDraft[key]) nextDraft[key] = 'no';
  }
  for (const field of visible) {
    const none = field.kind === 'multi' && field.options?.find((option) => option.exclusive);
    if (none && sp12ValueStrings(draft, field.key).length === 0) {
      nextDraft[field.key] = [none.value];
    }
  }
  const consistency = sp12ConsistencyProblems(step.step_key, nextDraft);
  const canSubmit = sp12CanSubmit(fields, nextDraft) &&
    Object.keys(consistency.field).length === 0 && Object.keys(consistency.detail).length === 0;
  const hasAnswer = visible.some((field) => {
    if (checkboxKeys.includes(field.key)) return draft[field.key] === 'yes';
    if (field.kind === 'multi') {
      const selected = sp12ValueStrings(draft, field.key);
      return field.options?.some((option) => !option.exclusive && selected.includes(option.value));
    }
    return sp12ValueText(draft, field.key).trim() !== '';
  });
  const skipping = canSubmit && !hasAnswer;
  const noneOption = skipping
    ? visible.flatMap((field) => field.options ?? []).find((option) => option.exclusive)
    : undefined;
  const label = noneOption?.label ?? sp12SubmitLabel(step, skipping);
  const patient = sp12Patient(step);
  const patientName = patient ? sp12PatientName(patient) : '';
  const hasPatientCard = Boolean(
    patient && (patientName || patient.birth_date),
  );

  const handleNext = () => {
    if (!restored || isSubmitting) return;
    if (!canSubmit) {
      // Кнопка теперь всегда нажимается: показываем, что именно не заполнено,
      // и прокручиваем к первой ошибке — иначе на длинном шаге непонятно,
      // почему «Далее» ничего не делает.
      setShowProblems(true);
      window.setTimeout(() => {
        document
          .querySelector<HTMLElement>('[role="alert"]')
          ?.scrollIntoView({ block: 'center' });
      }, 0);
      return;
    }
    onSubmit(buildSp12Answer(step.step_key, fields, nextDraft));
  };

  const body = (
    <>
      {step.step_key === 'sp12_confirm' && step.dental?.sp12_review ? (
        <Sp12Review sections={step.dental.sp12_review} />
      ) : null}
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
          detailProblems={showProblems ? consistency.detail : undefined}
        />
      ) : step.step_key === 'sp12_lifestyle' ? (
        <Sp12Lifestyle
          draft={draft}
          setDraft={setDraft}
          disabled={isSubmitting || !restored}
        />
      ) : (
        !roleField && visible.map((field) => {
          const problem = sp12FieldProblem(field, draft);
          return (
            <Sp12FieldControl
              key={field.key}
              field={field}
              draft={draft}
              problem={
                (showProblems ? consistency.field[field.key] : null) ??
                (problem && (problem.kind !== 'empty' || showProblems)
                  ? problem
                  : null)
              }
              disabled={isSubmitting || !restored}
              setDraft={setDraft}
              hideExclusive
              detailProblems={showProblems ? consistency.detail : undefined}
            />
          );
        })
      )}
    </>
  );

  const footer = (
    <>
      <DentalError message={error} />
      {noneOption && step.dental?.final_step ? (
        <p className="text-center text-sm text-[var(--q-muted)]">Анкета будет отправлена врачу</p>
      ) : null}
      {roleField ? (
        roleField.options?.map((option) => (
          <DentalButton
            key={option.value}
            onClick={() => {
              if (!busy) onSubmit(buildSp12Answer(step.step_key, fields, { filled_by: option.value }));
            }}
            isBusy={busy}
          >
            {option.label}
          </DentalButton>
        ))
      ) : (
        <DentalButton
          onClick={handleNext}
          isBusy={isSubmitting || !restored}
        >
          {label}
        </DentalButton>
      )}
    </>
  );

  return <>{renderShell(body, footer)}</>;
};
