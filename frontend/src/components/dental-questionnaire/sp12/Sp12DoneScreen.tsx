'use client';

import type { ClinicBranding } from '@/lib/questionnaire';

interface Props {
  clinic: ClinicBranding;
}

/**
 * Анкета варианта `sp12` отправлена: администратор распечатает бланк
 * вкладыша 043/у, пациент подпишет его перед приёмом.
 */
export const Sp12DoneScreen = ({ clinic }: Props) => (
  <div className="q-screen flex flex-col px-4 pt-[calc(env(safe-area-inset-top)+24px)]">
    <h1 className="text-[length:var(--ui-font-size-26)] font-bold">
      Спасибо! Анкета передана врачу.
    </h1>
    <p className="mt-3 text-[var(--q-muted)]">
      Покажитесь администратору: он распечатает бланк, подпишите его.
    </p>
    {clinic.phone ? (
      <p className="mt-8 text-center text-sm text-[var(--q-muted)]">
        Если что-то изменится — позвоните в клинику: {clinic.phone}
      </p>
    ) : null}
  </div>
);
