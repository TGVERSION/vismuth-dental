'use client';

import type { ReactNode } from 'react';
import { DentalCheckbox } from '../DentalCheckbox';

export interface Sp12ListOption {
  value: string;
  label: string;
  /** «Ничего из этого нет»: снимает остальные, обычный выбор снимает его. */
  exclusive?: boolean;
}

interface Props {
  options: readonly Sp12ListOption[];
  selected: readonly string[];
  multiple: boolean;
  disabled: boolean;
  /** Имя группы для нативных radio одного шага. */
  name: string;
  onChange: (value: string) => void;
  /** Вложенное уточнение: без белой карточки, с отступом под вариантом. */
  flat?: boolean;
  /** Пункт «Ничего из этого нет» уже вынесен в нижнюю кнопку — не дублировать. */
  hideExclusive?: boolean;
  /** Уточнение прямо под выбранным вариантом (а не в конце списка). */
  renderDetail?: (value: string) => ReactNode;
}

/**
 * Варианты ответа: одиночный выбор — радио в списке, множественный — чекбоксы.
 * Длинные подписи из бланка (например, «Антикоагулянты: варфарин, ксарелто…»)
 * переносятся внутри строки, кнопки не обрезаются.
 */
export const Sp12OptionList = ({
  options,
  selected,
  multiple,
  disabled,
  name,
  onChange,
  flat = false,
  hideExclusive = false,
  renderDetail,
}: Props) => {
  const shown = hideExclusive
    ? options.filter((option) => !option.exclusive)
    : options;
  if (shown.length === 0) return null;

  if (multiple)
    return (
      <div className={flat ? 'flex flex-col' : 'overflow-hidden rounded-2xl bg-white'}>
        {shown.map((option) => (
          <div
            key={option.value}
            className="border-t border-[var(--ui-color-alabaster-500)] first:border-t-0"
          >
            <DentalCheckbox
              checked={selected.includes(option.value)}
              disabled={disabled}
              onChange={() => onChange(option.value)}
            >
              {option.label}
            </DentalCheckbox>
            {renderDetail?.(option.value)}
          </div>
        ))}
      </div>
    );

  return (
    <div className={flat ? 'flex flex-col' : 'overflow-hidden rounded-2xl bg-white'}>
      {shown.map((option) => {
        const checked = selected.includes(option.value);
        return (
          <div
            key={option.value}
            className="border-t border-[var(--ui-color-alabaster-500)] first:border-t-0"
          >
            <label className="flex min-h-[var(--ui-size-btn-m)] min-w-0 cursor-pointer items-center gap-3 px-4 py-3 has-[:disabled]:cursor-not-allowed">
              <span className="relative flex shrink-0 items-center justify-center">
                <input
                  type="radio"
                  name={name}
                  checked={checked}
                  disabled={disabled}
                  onChange={() => onChange(option.value)}
                  className="peer sr-only"
                />
                <span
                  aria-hidden="true"
                  className="m-[var(--ui-space-2)] flex h-[var(--ui-size-checkbox-m)] w-[var(--ui-size-checkbox-m)] items-center justify-center rounded-full border-2 border-[var(--ui-color-alabaster-500)] bg-white transition-colors peer-checked:border-[var(--q-brand)] peer-checked:bg-[var(--q-brand)] peer-focus-visible:shadow-[var(--ui-focus-ring)] peer-disabled:border-[var(--ui-color-alabaster-700)]"
                >
                  {checked ? (
                    <span className="h-1.5 w-1.5 rounded-full bg-[var(--q-brand-contrast)]" />
                  ) : null}
                </span>
              </span>
              <span className="min-w-0 flex-1 text-base leading-snug">
                {option.label}
              </span>
            </label>
            {renderDetail?.(option.value)}
          </div>
        );
      })}
    </div>
  );
};
