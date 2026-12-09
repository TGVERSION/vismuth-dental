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
      className="flex min-h-[116px] w-full items-stretch overflow-hidden rounded-2xl bg-[var(--q-surface)] p-0 text-left disabled:opacity-60 sm:min-h-[135px]"
    >
      {/*
        Фото вплотную к левому, верхнему и нижнему краю карточки.
        Пропорция колонки — как у карточек ЕМЦ (≈1:1,2), а не «высокий
        прямоугольник»: снимок любого формата заполняет колонку, лишнее
        обрезается снизу (object-top), голова остаётся в кадре.
      */}
      <span className="relative block w-24 shrink-0 self-stretch sm:w-28">
        <SafeImage
          src={doctor.photo_url}
          alt=""
          width={200}
          height={300}
          className="absolute inset-0 h-full w-full object-cover object-top"
          fallback={
            <span
              aria-hidden="true"
              className="absolute inset-0 flex items-center justify-center bg-[var(--q-brand)] text-2xl font-medium text-[var(--q-brand-contrast)] sm:text-3xl"
            >
              {initials(fullName)}
            </span>
          }
        />
      </span>

      <span className="flex min-w-0 flex-1 flex-col justify-center py-4 pr-4 pl-4">
        <span className="block text-base leading-snug font-medium sm:text-lg">
          {fullName}
        </span>
        <span className="mt-1 block text-sm text-[var(--q-accent)] sm:text-base">
          {doctorSpecializationNames(doctor).join(', ')}
        </span>
      </span>

      {isPending ? (
        <span
          aria-hidden="true"
          className="mr-4 h-5 w-5 shrink-0 self-center animate-spin rounded-full border-2 border-[var(--q-accent)] border-t-transparent"
        />
      ) : null}
    </button>
  );
};
