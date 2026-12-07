'use client';

import type { PublicLinkDoctor } from '@/api';
import { SafeImage } from '@/components/SafeImage';
import { doctorFullName, doctorSpecializationNames } from '@/lib/questionnaire';

interface DoctorCardProps {
  doctor: PublicLinkDoctor;
  onSelect: (doctor: PublicLinkDoctor) => void;
  disabled?: boolean;
  /** Выбор этого врача отправляется — на карточке спиннер. */
  isPending?: boolean;
}

const initials = (fullName: string): string =>
  fullName
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');

export const DoctorCard = ({
  doctor,
  onSelect,
  disabled = false,
  isPending = false,
}: DoctorCardProps) => {
  const fullName = doctorFullName(doctor);

  return (
    <button
      type="button"
      onClick={() => onSelect(doctor)}
      disabled={disabled}
      aria-busy={isPending || undefined}
      className="flex w-full items-center gap-3 rounded-2xl bg-[var(--q-surface)] p-3 text-left disabled:opacity-60 sm:gap-4 sm:p-4"
    >
      <SafeImage
        src={doctor.photo_url}
        alt=""
        width={96}
        height={96}
        className="h-20 w-20 shrink-0 rounded-2xl object-cover sm:h-24 sm:w-24"
        fallback={
          <span
            aria-hidden="true"
            className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-[var(--q-brand)] text-xl font-medium text-[var(--q-brand-contrast)] sm:h-24 sm:w-24 sm:text-2xl"
          >
            {initials(fullName)}
          </span>
        }
      />

      <span className="min-w-0 flex-1">
        <span className="block text-[15px] leading-snug font-medium sm:text-base">
          {fullName}
        </span>
        <span className="mt-1 block text-sm text-[var(--q-accent)]">
          {doctorSpecializationNames(doctor).join(', ')}
        </span>
      </span>

      {isPending ? (
        <span
          aria-hidden="true"
          className="h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-[var(--q-accent)] border-t-transparent"
        />
      ) : null}
    </button>
  );
};
