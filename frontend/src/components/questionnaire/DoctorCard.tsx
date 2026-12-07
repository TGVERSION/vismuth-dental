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
      className="flex min-h-[88px] w-full items-stretch overflow-hidden rounded-2xl bg-[var(--q-surface)] p-0 text-left disabled:opacity-60 sm:min-h-[104px]"
    >
      {/* Фото вплотную к левому, верхнему и нижнему краю карточки. */}
      <span className="relative block w-24 shrink-0 self-stretch sm:w-28">
        <SafeImage
          src={doctor.photo_url}
          alt=""
          width={160}
          height={160}
          className="absolute inset-0 h-full w-full object-cover"
          fallback={
            <span
              aria-hidden="true"
              className="absolute inset-0 flex items-center justify-center bg-[var(--q-brand)] text-xl font-medium text-[var(--q-brand-contrast)] sm:text-2xl"
            >
              {initials(fullName)}
            </span>
          }
        />
      </span>

      <span className="flex min-w-0 flex-1 flex-col justify-center py-3 pr-3 pl-3 sm:py-4 sm:pr-4 sm:pl-4">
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
          className="mr-3 h-5 w-5 shrink-0 self-center animate-spin rounded-full border-2 border-[var(--q-accent)] border-t-transparent sm:mr-4"
        />
      ) : null}
    </button>
  );
};
