'use client';

import type { Sp12Detail, Sp12Field } from '@/api';
import {
  SP12_TEXT_MAX_LENGTH,
  chooseSp12DetailSingle,
  chooseSp12Single,
  setSp12Date,
  setSp12DetailText,
  setSp12Number,
  setSp12Text,
  sp12ValueStrings,
  sp12ValueText,
  toggleSp12DetailMulti,
  toggleSp12Multi,
  type Sp12Draft,
  type Sp12Problem,
} from '@/lib/sp12-questionnaire';
import { toDateInputValue } from '@/lib/questionnaire';
import { maskDateNumericInput } from '@/lib/calendar';
import { Sp12OptionList } from './Sp12OptionList';

/** Запись черновика: значение или функция от текущего черновика. */
export type Sp12DraftWriter = (
  change: Sp12Draft | ((current: Sp12Draft) => Sp12Draft),
) => void;

interface FieldProps {
  field: Sp12Field;
  draft: Sp12Draft;
  /** Ошибка поля, если её нужно показать (пустые обязательные — по кнопке). */
  problem: Sp12Problem | null;
  disabled: boolean;
  setDraft: Sp12DraftWriter;
  /** Пункт «Ничего из этого нет» уже вынесен в нижнюю кнопку. */
  hideExclusive?: boolean;
  /** Ошибки вложенных уточнений по их ключам. */
  detailProblems?: Record<string, string>;
}

const FIELD_INPUT_CLASS = 'q-field w-full';

/** Вложенное уточнение: свой ключ ответа в той же плоской карте. */
const Sp12DetailField = ({
  detail,
  draft,
  disabled,
  setDraft,
  problem = null,
}: {
  detail: Sp12Detail;
  draft: Sp12Draft;
  disabled: boolean;
  setDraft: Sp12DraftWriter;
  problem?: string | null;
}) => {
  const text = sp12ValueText(draft, detail.key);
  const selected = sp12ValueStrings(draft, detail.key);
  const label = detail.label ?? detail.placeholder ?? 'Уточнение';
  const isDateDetail = detail.kind === 'text' && detail.key.endsWith('_when');

  return (
    <div className="ml-4 flex min-w-0 flex-col gap-2 border-l-2 border-[var(--ui-color-alabaster-500)] pb-3 pl-3">
      {detail.label ? (
        <p className="text-sm text-[var(--q-muted)]">{detail.label}</p>
      ) : null}
      {detail.kind === 'text' ? (
        <input
          type="text"
          inputMode={isDateDetail ? 'numeric' : undefined}
          value={text}
          disabled={disabled}
          aria-label={label}
          placeholder={isDateDetail ? 'ДД.ММ.ГГГГ' : (detail.placeholder ?? '')}
          maxLength={isDateDetail ? undefined : SP12_TEXT_MAX_LENGTH}
          onChange={(event) => {
            const input = event.currentTarget;
            if (isDateDetail) {
              const { text: masked, cursor } = maskDateNumericInput(
                input.value,
                input.selectionStart ?? input.value.length,
                (event.nativeEvent as InputEvent).inputType === 'deleteContentForward',
              );
              if (input.value !== masked) {
                input.value = masked;
                input.setSelectionRange(cursor, cursor);
              }
            }
            const value = input.value;
            setDraft((current) =>
              setSp12DetailText(current, detail, value),
            );
          }}
          className={FIELD_INPUT_CLASS}
        />
      ) : (
        <Sp12OptionList
          options={detail.options ?? []}
          selected={selected}
          multiple={detail.kind === 'multi'}
          disabled={disabled}
          name={`sp12-detail-${detail.key}`}
          onChange={(value) =>
            setDraft((current) =>
              detail.kind === 'multi'
                ? toggleSp12DetailMulti(current, detail, value)
                : chooseSp12DetailSingle(current, detail, value),
            )
          }
          flat
        />
      )}
      {problem ? (
        <p role="alert" className="text-sm text-[var(--ui-color-red-700)]">
          {problem}
        </p>
      ) : null}
    </div>
  );
};

/**
 * Одно поле шага `sp12_form`: одиночный/множественный выбор, текст, число,
 * дата и вложенные уточнения выбранных вариантов. Видимость по `visible_if`
 * решает форма шага, сюда скрытые поля не попадают.
 */
export const Sp12FieldControl = ({
  field,
  draft,
  problem,
  disabled,
  setDraft,
  hideExclusive = false,
  detailProblems,
}: FieldProps) => {
  const titleId = `sp12-field-${field.key}`;
  const errorId = `sp12-problem-${field.key}`;
  const valueText = sp12ValueText(draft, field.key);
  const selected = sp12ValueStrings(draft, field.key);
  const maxLength = Math.min(
    SP12_TEXT_MAX_LENGTH,
    field.text?.max_length ?? SP12_TEXT_MAX_LENGTH,
  );
  const numeric = field.numeric;
  const describedBy = problem ? errorId : undefined;

  /** Вложенное уточнение — сразу под своим вариантом, а не в конце списка. */
  const renderDetail = (value: string) => {
    if (!selected.includes(value)) return null;
    const option = (field.options ?? []).find((item) => item.value === value);
    if (!option?.detail) return null;
    return (
      <Sp12DetailField
        key={option.detail.key}
        detail={option.detail}
        draft={draft}
        disabled={disabled}
        setDraft={setDraft}
        problem={detailProblems?.[option.detail.key] ?? null}
      />
    );
  };

  return (
    <fieldset
      className="flex min-w-0 flex-col gap-3"
      aria-labelledby={titleId}
      aria-describedby={describedBy}
    >
      <h2 id={titleId} className="text-base leading-snug font-medium">
        {field.label}
        {field.required ? (
          <span aria-label="обязательное поле"> *</span>
        ) : null}
      </h2>
      {field.hint ? (
        <p className="text-sm text-[var(--q-muted)]">{field.hint}</p>
      ) : null}

      {field.kind === 'single' || field.kind === 'multi' ? (
        <Sp12OptionList
          options={field.options ?? []}
          selected={selected}
          multiple={field.kind === 'multi'}
          disabled={disabled}
          name={`sp12-${field.key}`}
          onChange={(value) =>
            setDraft((current) =>
              field.kind === 'multi'
                ? toggleSp12Multi(current, field, value)
                : chooseSp12Single(current, field, value),
            )
          }
          hideExclusive={hideExclusive}
          renderDetail={renderDetail}
        />
      ) : null}

      {field.kind === 'text' ? (
        field.text?.multiline ? (
          <textarea
            rows={3}
            disabled={disabled}
            value={valueText}
            aria-labelledby={titleId}
            aria-invalid={Boolean(problem)}
            aria-describedby={describedBy}
            placeholder={field.text.placeholder ?? ''}
            maxLength={maxLength}
            onChange={(event) =>
              setDraft((current) =>
                setSp12Text(current, field, event.target.value),
              )
            }
            className={`${FIELD_INPUT_CLASS} resize-none py-3`}
          />
        ) : (
          <input
            type="text"
            disabled={disabled}
            value={valueText}
            aria-labelledby={titleId}
            aria-invalid={Boolean(problem)}
            aria-describedby={describedBy}
            placeholder={field.text?.placeholder ?? ''}
            maxLength={maxLength}
            onChange={(event) =>
              setDraft((current) =>
                setSp12Text(current, field, event.target.value),
              )
            }
            className={FIELD_INPUT_CLASS}
          />
        )
      ) : null}

      {field.kind === 'number' ? (
        <div className="flex min-w-0 items-center gap-2">
          <input
            type="text"
            inputMode={numeric?.decimals ? 'decimal' : 'numeric'}
            disabled={disabled}
            value={valueText}
            aria-labelledby={titleId}
            aria-invalid={Boolean(problem)}
            aria-describedby={describedBy}
            onChange={(event) =>
              setDraft((current) =>
                setSp12Number(current, field, event.target.value),
              )
            }
            className={FIELD_INPUT_CLASS}
          />
          {numeric?.unit ? (
            <span className="shrink-0 text-sm text-[var(--q-muted)]">
              {numeric.unit}
            </span>
          ) : null}
        </div>
      ) : null}

      {field.kind === 'date' ? (
        <input
          type="date"
          disabled={disabled}
          value={valueText}
          aria-labelledby={titleId}
          aria-invalid={Boolean(problem)}
          aria-describedby={describedBy}
          max={
            field.key === 'birth_date' || field.key === 'child_weight_date'
              ? toDateInputValue(new Date())
              : undefined
          }
          onChange={(event) =>
            setDraft((current) =>
              setSp12Date(current, field, event.target.value),
            )
          }
          className={FIELD_INPUT_CLASS}
        />
      ) : null}

      {problem ? (
        <p
          id={errorId}
          role="alert"
          className="text-sm text-[var(--ui-color-red-700)]"
        >
          {problem.message}
        </p>
      ) : null}
    </fieldset>
  );
};
