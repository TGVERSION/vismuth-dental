'use client';

interface ReviewSection {
  id: string;
  title: string;
  rows: { label: string; value: string }[];
}

/**
 * Сводка ответов на шаге подтверждения: только заполненные разделы, в том же
 * порядке, что и в карточке врача. Нужна, чтобы «Проверьте и подтвердите»
 * действительно можно было проверить, не листая все шаги назад.
 */
export const Sp12Review = ({ sections }: { sections: ReviewSection[] }) => {
  const filled = sections.filter((section) => section.rows.length > 0);
  if (filled.length === 0) return null;
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm leading-snug text-[var(--q-muted)]">
        Проверьте ответы. Если что-то неверно — вернитесь назад и исправьте.
      </p>
      {filled.map((section) => (
        <section
          key={section.id}
          className="rounded-2xl bg-[var(--q-surface)] p-4 text-sm"
        >
          <h2 className="font-semibold">
            {section.title.replace(/^\d+\.\s*/, '')}
          </h2>
          <dl className="mt-2 flex flex-col gap-2">
            {section.rows.map((row) => (
              <div key={row.label} className="flex min-w-0 flex-col gap-0.5">
                <dt className="text-[var(--q-muted)]">{row.label}</dt>
                <dd className="min-w-0 break-words whitespace-pre-wrap">
                  {row.value}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  );
};
