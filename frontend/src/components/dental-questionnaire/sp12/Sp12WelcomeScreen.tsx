'use client';

import type { ClinicBranding } from '@/lib/questionnaire';
import { ClinicLogo } from '@/components/questionnaire/ClinicLogo';
import { SpinnerButton } from '@/components/SpinnerButton';

/** Вступительный текст официального вкладыша СП12 (как на странице 1). */
export const SP12_WELCOME_TEXT =
  'Отметьте нужное. Сведения нужны для безопасного лечения и составляют ' +
  'врачебную тайну. Анкета обновляется не реже 1 раза в год и при изменении ' +
  'здоровья или лекарств.';

interface Props {
  clinic: ClinicBranding;
  isStarting: boolean;
  error: string | null;
  onStart: () => void;
}

/**
 * Приветствие общей ссылки СП12. В отличие от общей анкеты — без стокового
 * фото и текста «что вас беспокоит»: это официальный вкладыш о состоянии
 * здоровья, поэтому заголовок, текст и кнопка свои.
 */
export const Sp12WelcomeScreen = ({
  clinic,
  isStarting,
  error,
  onStart,
}: Props) => (
  <div className="q-screen flex flex-col bg-[var(--q-bg)]">
    <header
      className="flex items-center justify-center px-4 py-2"
      style={{
        backgroundColor: 'var(--q-logo-bg)',
        color: 'var(--q-logo-contrast)',
      }}
    >
      <ClinicLogo url={clinic.logo_url} clinicName={clinic.name} />
    </header>
    <main className="mx-auto flex w-full max-w-[480px] flex-1 flex-col px-5 pt-8 pb-[calc(env(safe-area-inset-bottom)+28px)]">
      <p className="text-[length:var(--ui-font-size-13)] font-semibold tracking-[0.08em] text-[var(--q-muted)] uppercase">
        Вкладыш в ф. № 043/у
      </p>
      <h1 className="mt-2 text-[32px] leading-[1.15] font-bold text-[var(--q-text)]">
        Анкета о состоянии здоровья
      </h1>
      <p className="mt-4 text-base leading-relaxed text-[var(--q-text)]">
        {SP12_WELCOME_TEXT}
      </p>
      <ul className="mt-5 flex flex-col gap-2 text-sm leading-relaxed text-[var(--q-muted)]">
        <li>• Отвечайте по своему состоянию здоровья — это займёт несколько минут.</li>
        <li>• В конце попросим фамилию, имя и дату рождения для бланка.</li>
      </ul>

      <div className="mt-auto pt-10">
        {error ? (
          <p role="alert" className="mb-4 text-sm text-[var(--ui-color-red-700)]">
            {error}
          </p>
        ) : null}
        <button
          type="button"
          onClick={onStart}
          disabled={isStarting}
          className="min-h-[52px] w-full rounded-xl bg-[var(--q-brand)] px-4 text-base font-medium text-[var(--q-brand-contrast)] disabled:opacity-60"
        >
          {isStarting ? <SpinnerButton /> : 'Заполнить анкету'}
        </button>
      </div>
    </main>
  </div>
);
