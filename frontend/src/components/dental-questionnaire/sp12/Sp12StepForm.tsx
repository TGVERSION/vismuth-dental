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
  const [showProblems, setShowProblems] = useState(false);
  const visible = fields.filter((field) => isSp12FieldVisible(field, draft));
  // Чекбоксные экраны: пустой чекбокс — это «нет», поэтому «Далее» доступна
  // сразу, без обязательного выбора.
  const checkboxStep = [
    'sp12_exam_year',
    'sp12_lifestyle',
    'sp12_meds_1',
  ].includes(step.step_key);
  const consistency = sp12ConsistencyProblems(step.step_key, draft);
  const hasConsistencyProblems =
    Object.keys(consistency.field).length > 0 ||
    Object.keys(consistency.detail).length > 0;
  const canSubmit =
    !hasConsistencyProblems &&
    (checkboxStep || sp12CanSubmit(fields, draft));
  // Длинные списки «Сердце», «Кровь», «Дыхание и другое»: пока ничего не
  // отмечено, главная кнопка сразу говорит «Ничего из этого нет» — не нужно
  // листать до конца списка и искать этот пункт.
  const noneFields = visible.filter(
    (field) =>
      field.kind === 'multi' &&
      (field.options ?? []).some((option) => option.exclusive),
  );
  const noSelections = noneFields.every((field) => {
    const selected = draft[field.key];
    return !Array.isArray(selected) || selected.length === 0;
  });
  const quickNone = noneFields.length > 0 && noSelections;
  const label = sp12SubmitLabel(step);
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
    const answer = buildSp12Answer(step.step_key, fields, draft);
    if (checkboxStep) {
      // Не отмечено = нет. Сервер ждёт явные yes/no на этих шагах.
      const values = { ...(answer.fields ?? {}) };
      if (step.step_key === 'sp12_exam_year' && !values.exam_year)
        values.exam_year = 'no';
      if (step.step_key === 'sp12_lifestyle') {
        for (const key of ['smoking', 'alcohol', 'drugs']) {
          if (!values[key]) values[key] = 'no';
        }
      }
      if (step.step_key === 'sp12_meds_1' && !values.takes_meds)
        values.takes_meds = 'no';
      answer.fields = values;
    }
    onSubmit(answer);
  };

  const handleQuickNone = () => {
    if (!restored || isSubmitting) return;
    const nextDraft = { ...draft };
    for (const field of noneFields) {
      const none = (field.options ?? []).find((option) => option.exclusive);
      if (none) nextDraft[field.key] = [none.value];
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
        />
      ) : step.step_key === 'sp12_lifestyle' ? (
        <Sp12Lifestyle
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
              problem={
                (showProblems ? consistency.field[field.key] : null) ??
                (problem && (problem.kind !== 'empty' || showProblems)
                  ? problem
                  : null)
              }
              disabled={isSubmitting || !restored}
              setDraft={setDraft}
              hideExclusive={
                quickNone && (field.options ?? []).some((option) => option.exclusive)
              }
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
      {quickNone ? (
        <DentalButton
          onClick={handleQuickNone}
          isBusy={isSubmitting || !restored}
        >
          Ничего из этого нет
        </DentalButton>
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
