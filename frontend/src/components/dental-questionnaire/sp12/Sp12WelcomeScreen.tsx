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
 * Приветствие общей ссылки СП12: тот же фон с фотографией, что у общей
 * анкеты, но заголовок, официальный текст и кнопка — под стоматологический
 * вкладыш.
 */
export const Sp12WelcomeScreen = ({
  clinic,
  isStarting,
  error,
  onStart,
}: Props) => (
  <div
    className="q-screen flex flex-col bg-cover bg-center bg-no-repeat"
    style={{ backgroundImage: "url('/welcome-bg.webp')" }}
  >
    <header
      className="flex items-center justify-center px-4 py-2"
      style={{
        backgroundColor: 'var(--q-logo-bg)',
        color: 'var(--q-logo-contrast)',
      }}
    >
      <ClinicLogo url={clinic.logo_url} clinicName={clinic.name} />
    </header>
    <div className="flex flex-1 flex-col bg-gradient-to-b from-[rgba(28,28,28,0)] via-[rgba(18,18,18,0.44)] to-[#000000]">
      <div className="mt-auto flex flex-col px-[15px] pt-[36px]">
        <p className="text-[length:var(--ui-font-size-13)] font-semibold tracking-[0.08em] text-white/75 uppercase">
          Вкладыш в ф. № 043/у
        </p>
        <h1 className="mt-2 text-[34px] leading-tight font-bold text-white">
          Анкета о состоянии здоровья
        </h1>
        <p className="mt-[20px] text-[18px] leading-relaxed text-white">
          {SP12_WELCOME_TEXT}
        </p>
        <p className="mt-3 text-sm leading-snug text-white/80">
          Фамилию, имя и дату рождения попросим в конце — для бланка.
        </p>
      </div>

      <div className="px-4 pt-[32px] pb-[calc(env(safe-area-inset-bottom)+56px)]">
        {error ? (
          <p role="alert" className="mb-4 text-sm text-[#FFD1D8]">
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
    </div>
  </div>
);
