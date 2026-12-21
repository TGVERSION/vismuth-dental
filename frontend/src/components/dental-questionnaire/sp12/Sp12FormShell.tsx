'use client';

import { useEffect, useRef } from 'react';
import type { QuestionnaireStep } from '@/api';
import type { ClinicBranding } from '@/lib/questionnaire';
import { sp12Progress, sp12Title } from '@/lib/sp12-questionnaire';
import { ChatProgress } from '@/components/questionnaire/ChatProgress';
import { ClinicLogo } from '@/components/questionnaire/ClinicLogo';
import { BackIcon } from '@/components/questionnaire/icons';
import { useIsDesktop } from '@/hooks/useIsDesktop';
import { useVisualViewport } from '@/hooks/useVisualViewport';
import { DentalFormScrollHint } from '../DentalFormShell';

interface Props {
  clinic: ClinicBranding;
  step: QuestionnaireStep;
  children: React.ReactNode;
  footer: React.ReactNode;
  onBack?: () => void;
  busy: boolean;
}

/**
 * Оболочка шага варианта `sp12`: брендинг клиники, «Шаг N из M», название
 * раздела, одна прокручиваемая область и кнопки внизу. Как у текущей анкеты:
 * на телефоне экран закреплён под видимую область (клавиатура не должна
 * прятать поле), на десктопе — карточка по центру.
 */
export const Sp12FormShell = ({
  clinic,
  step,
  children,
  footer,
  onBack,
  busy,
}: Props) => {
  const shellRef = useRef<HTMLDivElement>(null);
  const mainRef = useRef<HTMLElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const viewport = useVisualViewport();
  const isDesktop = useIsDesktop();
  const fit = isDesktop ? null : viewport;
  const progress = sp12Progress(step);
  const percent = progress
    ? Math.min(100, Math.round((progress.current / progress.total) * 100))
    : null;

  // Новый шаг начинается сверху, заголовок получает фокус для скринридера.
  useEffect(() => {
    const main = mainRef.current;
    if (!main) return;
    main.scrollTop = 0;
    headingRef.current?.focus({ preventScroll: true });
  }, [step.step_key]);

  // Поле в фокусе не должно оказаться под краем закреплённого экрана.
  useEffect(() => {
    const shell = shellRef.current;
    const main = mainRef.current;
    if (!shell || !main) return;
    const revealFocused = () => {
      const field = document.activeElement;
      if (
        !(field instanceof HTMLElement) ||
        !main.contains(field) ||
        !field.matches('input:not([type="checkbox"]):not([type="radio"]), textarea')
      )
        return;
      const bounds = main.getBoundingClientRect();
      const rect = field.getBoundingClientRect();
      if (rect.bottom > bounds.bottom - 12)
        main.scrollTop += rect.bottom - bounds.bottom + 12;
      else if (rect.top < bounds.top + 12)
        main.scrollTop += rect.top - bounds.top - 12;
    };
    const observer = new ResizeObserver(revealFocused);
    // Подсказка прокрутки меняет высоту списка. Автопрокрутка нужна при
    // изменении высоты всего экрана, например при открытии клавиатуры.
    observer.observe(shell);
    main.addEventListener('focusin', revealFocused);
    return () => {
      observer.disconnect();
      main.removeEventListener('focusin', revealFocused);
    };
  }, [step.step_key]);

  return (
    <div
      ref={shellRef}
      className="q-screen-fixed flex min-w-0 flex-col bg-[var(--q-bg)]"
      style={
        fit
          ? {
              height: `${fit.height}px`,
              transform: `translateY(${fit.offsetTop}px)`,
            }
          : undefined
      }
    >
      <header className="flex shrink-0 flex-col gap-2 border-b border-[var(--q-surface)] px-4 pt-[calc(env(safe-area-inset-top)+8px)] pb-3">
        {clinic.logo_url || clinic.name ? (
          <div
            className="flex min-w-0 justify-end rounded-xl px-3 py-1.5 text-sm"
            style={{
              backgroundColor: 'var(--q-logo-bg)',
              color: 'var(--q-logo-contrast)',
            }}
          >
            {clinic.logo_url ? (
              <ClinicLogo url={clinic.logo_url} clinicName={clinic.name} />
            ) : (
              <span className="truncate">{clinic.name}</span>
            )}
          </div>
        ) : null}
        <div className="flex min-h-11 items-center gap-2">
          {onBack ? (
            <button
              type="button"
              aria-label="Назад"
              title="Назад"
              disabled={busy}
              onClick={onBack}
              className="q-icon-button flex shrink-0 items-center justify-center text-[var(--q-text)]"
            >
              <BackIcon className="h-6 w-6" />
            </button>
          ) : null}
          {percent !== null ? <ChatProgress value={percent / 100} /> : null}
        </div>
      </header>

      <main
        ref={mainRef}
        aria-label="Раздел анкеты"
        className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-[calc(env(safe-area-inset-bottom)+24px)]"
      >
        <div ref={contentRef} className="flex min-w-0 flex-col gap-5 pt-3">
          <h1
            ref={headingRef}
            tabIndex={-1}
            className="text-2xl leading-tight font-semibold outline-none"
          >
            {sp12Title(step)}
          </h1>
          {children}
        </div>
      </main>

      <DentalFormScrollHint mainRef={mainRef} contentRef={contentRef} />
      <div className="flex shrink-0 flex-col gap-2 border-t border-[var(--q-surface)] bg-[var(--q-bg)] px-4 pt-3 pb-[calc(env(safe-area-inset-bottom)+12px)]">
        {footer}
      </div>
    </div>
  );
};
