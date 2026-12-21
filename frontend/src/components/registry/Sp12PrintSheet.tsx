'use client';

import { Fragment } from 'react';
import { createPortal } from 'react-dom';
import type { Sp12PaperForm } from '@/api';
import {
  formatPaperDate,
  sp12PatientName,
  type Sp12Sheet,
} from '@/lib/registry-print';

/**
 * Печать вкладыша в ф. № 043/у (СП № 12): две страницы A5 landscape
 * дословно как бумажный файл. Стр. 1 — заполненная пациентом анкета,
 * стр. 2 — «Оценка рисков»: основание, доза анестетика и флаг
 * противопоказаний предзаполняются из анкеты, остальное врач дописывает
 * ручкой после печати.
 *
 * Все формулировки и отметки приходят с сервера (`structured.sp12_paper_form`,
 * контракт §10); здесь только раскладка по макету файла. Лист — прямой
 * потомок `body` (портал): на экране скрыт, при печати с
 * `data-print-mode="anketa"` остаётся единственным видимым элементом
 * (globals.css). Локальный `@page` даёт A5 landscape без полей: поля задаёт
 * сам лист, поэтому печать протокола и текущего A4-бланка не меняется.
 */

/** Стили листа: только внутри портала, к остальным экранам не применяются. */
export const SP12_SHEET_CSS = `
.sp12-page {
  box-sizing: border-box;
  width: 210mm;
  height: 148mm;
  padding: 6mm 5mm 3mm;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #fff;
  color: #000;
  font-family: 'PT Astra Serif', 'Times New Roman', 'Liberation Serif', serif;
  font-size: 8.3pt;
}
.sp12-page + .sp12-page { break-before: page; }
.sp12-page--flow { height: auto; min-height: 148mm; overflow: visible; }

.sp12-head {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: baseline;
  gap: 2mm;
  font-size: 8.6pt;
}
.sp12-head__title { font-size: 10.2pt; font-weight: 700; text-align: center; }
.sp12-head__right { text-align: right; }

.sp12-meta { width: 100%; border-collapse: collapse; margin-top: 1mm; table-layout: fixed; }
.sp12-meta td {
  border: 0.25mm solid #000;
  padding: 1mm 1.3mm;
  vertical-align: top;
  font-size: 8.2pt;
  line-height: 2.6mm;
}
.sp12-meta__name { width: 44%; }
.sp12-meta__birth { width: 22%; }

.sp12-intro { margin: 1mm 0 1.2mm; font-size: 7.6pt; font-style: italic; line-height: 2.5mm; }

.sp12-cols {
  display: grid;
  grid-template-columns: 1fr 1.1fr 0.94fr;
  border: 0.25mm solid #000;
  flex: 0 0 auto;
  min-height: 80mm;
}
.sp12-col { padding: 0.8mm 1.4mm 1mm; border-right: 0.25mm solid #000; line-height: 2.65mm; }
.sp12-col:last-child { border-right: none; }

.sp12-p { margin: 0; }
.sp12-flow { line-height: 2.65mm; }
.sp12-line { margin: 0; }
.sp12-sec { margin-top: 1.1mm; }
.sp12-h { font-weight: 700; }

.sp12-opt { white-space: normal; }
.sp12-item { white-space: normal; }
.sp12-box { font-family: 'Segoe UI Symbol', 'DejaVu Sans', sans-serif; font-size: 1.12em; }

.sp12-blank {
  display: inline-block;
  min-width: 12mm;
  height: 2.7mm;
  border-bottom: 0.25mm solid #000;
  vertical-align: -0.35mm;
}
.sp12-filled { font-weight: 700; border-bottom: 0.25mm solid #000; padding: 0 0.6mm; }

.sp12-consent { margin: 3mm 0 0; font-weight: 700; font-size: 8.4pt; line-height: 2.7mm; }
.sp12-sign { margin-top: 3mm; display: flex; align-items: flex-end; gap: 7mm; font-size: 8.2pt; }

.sp12-cont h2 { margin: 0; font-size: 12pt; font-weight: 700; }
.sp12-cont { font-size: 9.5pt; line-height: 1.4; }
.sp12-cont p { margin: 2mm 0 0; }
.sp12-cont h3 { margin: 4mm 0 0; font-size: 10pt; font-weight: 700; }

.sp12-p2-title { margin: 0 0 1.4mm; text-align: center; font-size: 9.6pt; font-weight: 700; }
.sp12-p2-p { margin: 0 0 0.4mm; font-size: 7.3pt; line-height: 2.45mm; }
.sp12-p2-just { text-align: justify; }
.sp12-p2-arrow { margin: 0.2mm 0 0.8mm; font-size: 7.3pt; line-height: 2.45mm; }

.sp12-risk { width: 100%; border-collapse: collapse; margin-top: 1mm; font-size: 6.9pt; line-height: 2.3mm; table-layout: fixed; }
.sp12-risk th, .sp12-risk td { border: 0.25mm solid #000; padding: 0.4mm 0.9mm; vertical-align: top; text-align: left; }
.sp12-risk th { background: #d0d0d0; text-align: center; font-weight: 700; font-size: 7.2pt; }
.sp12-risk td:first-child { font-weight: 700; }
.sp12-risk__nowrap { white-space: nowrap; }

.sp12-footnote { margin-top: 1mm; font-size: 6.3pt; line-height: 2.2mm; text-align: justify; }
.sp12-p2-foot { margin-top: 1.4mm; font-size: 7.3pt; line-height: 2.45mm; }
.sp12-p2-hint { display: block; margin-top: 0.3mm; font-size: 6.7pt; line-height: 2.1mm; }

@media print {
  html[data-print-mode='anketa'] [data-print-sp12-sheet] { padding: 0; }
}
@page { size: A5 landscape; margin: 0; }
`;

/** Пустое место бланка, куда пишут от руки. */
const Blank = ({ width = '14mm' }: { width?: string }) => (
  <span className="sp12-blank" style={{ minWidth: width }} />
);

/** Вписанный ответ пациента или пустое место под него. */
const Filled = ({ text, width }: { text: string; width?: string }) =>
  text ? <span className="sp12-filled">{text}</span> : <Blank width={width} />;

/** Квадрат бланка: отмеченный ☑ или пустой ☐. */
const Box = ({ on }: { on: boolean }) => (
  <span className="sp12-box">{on ? '☑' : '☐'}</span>
);

/** Вариант ответа с квадратом: «☑ да», «☐ нет». */
const Opt = ({
  on,
  children,
}: {
  on: boolean;
  children: React.ReactNode;
}) => (
  <span className="sp12-opt">
    <Box on={on} />
    {'\u00a0'}
    {children}
  </span>
);

interface CheckItem {
  value: string;
  text: string;
  selected: boolean;
  detail: string;
}

/**
 * Пункты с вложенной галочкой (контракт §6): сервер присылает короткую
 * формулировку, а выбранное вложение — в `detail`, поэтому квадрат рисуем мы.
 */
const NESTED_MARK: ReadonlySet<string> = new Set([
  'anemia',
  'thyroid',
  'tuberculosis',
]);

/**
 * Текст пункта с местом под вписанное. Формулировки дословные с сервера:
 * пункт с пропуском заканчивается двоеточием — туда вписывается значение;
 * вложенное уточнение (B12, гипертиреоз, когда) идёт в скобках.
 */
const ItemText = ({
  text,
  detail,
  value,
}: {
  text: string;
  detail: string;
  value: string;
}) => {
  const label = text.trimEnd();
  if (label.endsWith(':'))
    return (
      <>
        {label} {detail ? <Filled text={detail} /> : <Blank />}
      </>
    );
  if (detail && NESTED_MARK.has(value))
    return (
      <>
        {label} (<Box on /> {detail})
      </>
    );
  if (detail)
    return (
      <>
        {label} (<Filled text={detail} width="10mm" />)
      </>
    );
  return <>{label}</>;
};

/** Отмеченный пункт списка: «☑ пункт (уточнение)». */
const Check = ({ item }: { item: CheckItem }) => (
  <span className="sp12-item">
    <Box on={item.selected} />
    {'\u00a0'}
    <ItemText text={item.text} detail={item.detail} value={item.value} />
  </span>
);

/** Пункты бланка — по одному в строке, как в файле. */
const ItemLines = ({ items }: { items: CheckItem[] }) => (
  <>
    {items.map((item) => (
      <p key={item.value} className="sp12-line">
        <Check item={item} />
      </p>
    ))}
  </>
);

/** Короткие пункты в строку: браузер переносит их как в бумажном бланке. */
const spaced = (items: CheckItem[]): React.ReactNode[] =>
  items.flatMap((item, index) =>
    index === 0
      ? [<Check key={item.value} item={item} />]
      : [' ', <Check key={item.value} item={item} />],
  );

const plainChars = (item: { value: string; text: string; selected: boolean }) => ({
  ...item,
  detail: '',
});

/** Страница 1 — анкета пациента, заполненная его ответами. */
const Sp12PagePatient = ({ form }: { form: Sp12PaperForm }) => {
  const { patient, blocks, header } = form;
  const representative = patient.filled_by === 'representative';
  const isChild = patient.representative_kind === 'child_under_15';
  const firstLifestyle = blocks.lifestyle.rows[0];
  return (
    <section className="sp12-page">
      <div className="sp12-head">
        <div>{header.clinic}</div>
        <div className="sp12-head__title">{header.title}</div>
        <div className="sp12-head__right">{header.subtitle}</div>
      </div>

      <table className="sp12-meta">
        <tbody>
          <tr>
            <td className="sp12-meta__name">
              Ф.И.О.: <b>{sp12PatientName(form)}</b>
            </td>
            <td className="sp12-meta__birth">
              Дата рождения: <b>{formatPaperDate(patient.birth_date)}</b>
            </td>
            <td>
              Заполняет: <Opt on={!representative}>пациент</Opt>{' '}
              <Opt on={representative}>законный представитель</Opt>
            </td>
          </tr>
          <tr>
            <td colSpan={3}>
              Законный представитель (
              <Opt on={isChild}>ребёнок до 15 лет</Opt>{' '}
              <Opt on={patient.representative_kind === 'incapacitated'}>
                недееспособный пациент
              </Opt>
              ): Ф.И.О.{' '}
              <Filled text={patient.representative_name} width="48mm" />, кем
              приходится{' '}
              <Filled text={patient.representative_relation} width="30mm" />
            </td>
          </tr>
          <tr>
            <td colSpan={3}>
              <b>Детям:</b> масса тела{' '}
              <Filled text={patient.child_weight} width="12mm" /> кг, дата
              измерения{' '}
              <Filled
                text={formatPaperDate(patient.child_weight_date)}
                width="22mm"
              />
            </td>
          </tr>
        </tbody>
      </table>

      <p className="sp12-intro">
        Отметьте нужное. Сведения нужны для безопасного лечения и составляют
        врачебную тайну. Анкета обновляется не реже 1 раза в год и при изменении
        здоровья или лекарств.
      </p>

      <div className="sp12-cols">
        {/* 1–5: наблюдение, аллергия, стоматолог, образ жизни, женщинам. */}
        <div className="sp12-col">
          <p className="sp12-p">
            <span className="sp12-h">1.</span>{' '}
            <span className="sp12-h">{blocks.exam_year.text}</span>
          </p>
          <p className="sp12-p">
            <Opt on={blocks.exam_year.answer === 'no'}>нет</Opt>{' '}
            <Opt on={blocks.exam_year.answer === 'yes'}>да:</Opt>{' '}
            <Filled text={blocks.exam_year.detail} width="30mm" />
          </p>

          <div className="sp12-sec">
            <p className="sp12-p">
              <span className="sp12-h">2. Была ли аллергия?</span>{' '}
              <Opt on={blocks.allergy.answer === 'no'}>нет</Opt>{' '}
              <Opt on={blocks.allergy.answer === 'yes'}>да</Opt>{' '}
              <Opt on={blocks.allergy.answer === 'unknown'}>не знаю</Opt>
            </p>
            <div className="sp12-p">
              <ItemLines items={blocks.allergy.sources} />
            </div>
            <p className="sp12-p sp12-flow">
              Реакция: {spaced(blocks.allergy.reactions.map(plainChars))}
            </p>
          </div>

          <div className="sp12-sec">
            <p className="sp12-p">
              <span className="sp12-h">3. Лечение у стоматолога раньше:</span>
            </p>
            <p className="sp12-p sp12-flow">
              <Opt on={blocks.dental_history.answer === 'no_complications'}>
                без осложнений
              </Opt>{' '}
              <Opt on={blocks.dental_history.answer === 'complications'}>
                осложнения:
              </Opt>{' '}
              <Filled text={blocks.dental_history.detail} width="26mm" />
              {blocks.dental_history.answer === 'none' ? (
                <>
                  {' '}
                  <Opt on>не лечился(ась)</Opt>
                </>
              ) : null}
            </p>
          </div>

          <div className="sp12-sec">
            {blocks.lifestyle.rows.map((row) => (
              <p key={row.value} className="sp12-p sp12-flow">
                {row === firstLifestyle ? (
                  <span className="sp12-h">4. Образ жизни: </span>
                ) : null}
                {row.text} <Opt on={row.answer === 'no'}>нет</Opt>{' '}
                <Opt on={row.answer === 'yes'}>да</Opt>
                {row.value === 'drugs' ? (
                  <>
                    {' '}
                    <Opt on={row.answer === 'refuse'}>не хочу отвечать</Opt>
                  </>
                ) : null}
              </p>
            ))}
          </div>

          <div className="sp12-sec">
            <p className="sp12-p sp12-flow">
              <span className="sp12-h">5. Женщинам:</span> беременность{' '}
              <Opt on={blocks.women.pregnancy === 'no'}>нет</Opt>{' '}
              <Opt on={blocks.women.pregnancy === 'yes'}>да,</Opt>{' '}
              <Filled text={blocks.women.weeks} width="8mm" /> нед.{' '}
              <Opt on={blocks.women.pregnancy === 'unknown'}>не знаю</Opt>
            </p>
            <p className="sp12-p sp12-flow">
              кормление грудью{' '}
              <Opt on={blocks.women.breastfeeding === 'no'}>нет</Opt>{' '}
              <Opt on={blocks.women.breastfeeding === 'yes'}>да</Opt>
            </p>
          </div>
        </div>

        {/* 6 и 7 (сердце, сосуды): лекарства и кардиология. */}
        <div className="sp12-col">
          <p className="sp12-p">
            <span className="sp12-h">
              6. Принимаете лекарства постоянно или курсами?
            </span>
          </p>
          <p className="sp12-p">
            <Opt on={blocks.medications.takes === 'no'}>нет</Opt>{' '}
            <Opt on={blocks.medications.takes === 'yes'}>да:</Opt>{' '}
            <Blank width="36mm" />
          </p>
          <ItemLines
            items={blocks.medications.items.slice(0, 2).map(plainChars)}
          />
          <p className="sp12-p">
            препарат, доза, последний приём:{' '}
            <Filled text={blocks.medications.dose} width="32mm" />
          </p>
          <ItemLines
            items={[
              ...blocks.medications.items.slice(2).map(plainChars),
              ...blocks.medications.other,
            ]}
          />

          <div className="sp12-sec">
            <p className="sp12-p sp12-h">7. Заболевания (есть или были)</p>
            <p className="sp12-p sp12-h">Сердце, сосуды:</p>
            <p className="sp12-p sp12-flow">
              {spaced(blocks.heart.items)}
            </p>
          </div>
        </div>

        {/* 7 (кровь, дыхание, другое). */}
        <div className="sp12-col">
          <p className="sp12-p sp12-h">Кровь, обмен веществ:</p>
          <ItemLines items={blocks.blood.items} />
          <p className="sp12-p sp12-flow">
            <span className="sp12-h">Дыхание:</span>{' '}
            {spaced(blocks.other.breathing)}
          </p>
          <p className="sp12-p sp12-h">Другое:</p>
          <p className="sp12-p sp12-flow">
            {spaced(blocks.other.diseases.map(plainChars))}
          </p>
          <p className="sp12-p">
            другое: <Filled text={blocks.other.other_text} width="52mm" />
          </p>
        </div>
      </div>

      <p className="sp12-consent">{blocks.consent.text}</p>
      <div className="sp12-sign">
        <span>
          Дата{' '}
          <Filled text={formatPaperDate(blocks.consent.date)} width="32mm" />
        </span>
        <span>
          Подпись пациента (законного представителя) <Blank width="35mm" /> /{' '}
          <Blank width="45mm" />
        </span>
      </div>
    </section>
  );
};

/** Строка таблицы рисков: название, основание, чекбоксы мер. */
const RISKS: { risk: string; basis: string; measures: string }[] = [
  {
    risk: 'Аллергический',
    basis:
      'аллергия на препарат (в т.ч. пенициллины), анестетик, латекс, антисептик; тип реакции',
    measures:
      '☐ исключить аллерген ☐ другой анестетик ☐ антибиотик другой группы ☐ отметка на титульном листе карты',
  },
  {
    risk: 'Кровотечение',
    basis:
      'антикоагулянт / антиагрегант (препарат, последний приём); нарушение свёртываемости; кровотечение после удаления',
    measures:
      '☐ препарат не отменять ☐ МНО (варфарин) ☐ щадящий объём, местный гемостаз ☐ консультация терапевта / гематолога',
  },
  {
    risk: 'Артериальное давление',
    basis: 'АД 180/110 мм рт. ст. и выше',
    measures:
      '☐ повторить АД после 5–10 мин отдыха ☐ сохраняется — плановое отложить, к терапевту ☐ жалобы — неотложная помощь',
  },
  {
    risk: 'Сердце, сосуды',
    basis:
      'стенокардия; недавние инфаркт, инсульт; сердечная недостаточность; аритмия; бета-блокаторы, антидепрессанты',
    measures:
      '☐ минимум вазоконстриктора ☐ контроль АД, ЧСС ☐ нестабильно — плановое отложить, к терапевту (кардиологу)',
  },
  {
    risk: 'Кардиостимулятор, дефибриллятор',
    basis: 'имплантированное устройство',
    measures:
      '☐ ЭОД, апекслокатор, электрокоагуляция, ультразвук — по инструкциям к устройству и прибору',
  },
  {
    risk: 'Эндокардит',
    basis:
      'искусственный клапан, пластика клапана протезным материалом, эндокардит в прошлом, врождённый порок (уточнить)',
    measures:
      'Профилактика при вмешательстве на десне или периапикально: ☐ не показана ☐ показана (высокий риск) ☐ уточнить. Препарат / доза: ________________',
  },
  {
    risk: 'Остеонекроз челюсти',
    basis:
      'антирезорбтивная / антиангиогенная терапия (сейчас или раньше); лучевая терапия головы и шеи',
    measures:
      '☐ уточнить препарат и срок ☐ удаление, хирургия — щадяще ☐ консультация хирурга / онколога',
  },
  {
    risk: 'Обменный',
    basis: 'сахарный диабет, щитовидная железа',
    measures:
      '☐ оценить компенсацию ☐ глюкоза ☐ время приёма, питание и препараты — индивидуально',
  },
  {
    risk: 'Иммунитет, инфекции',
    basis:
      'химиотерапия, длительный приём гормонов, иммуносупрессоры, ВИЧ, туберкулёз',
    measures:
      '☐ согласовать с лечащим врачом ☐ активный туберкулёз: плановое — после фтизиатра; неотложное — изоляция, респиратор, дезинфекция',
  },
  {
    risk: 'Беременность, лактация',
    basis: 'беременность, кормление грудью',
    measures:
      '☐ сроки и объём лечения ☐ выбор препаратов ☐ рентген — только по показаниям',
  },
  {
    risk: 'Неврологический',
    basis: 'эпилепсия, судороги, обмороки',
    measures:
      '☐ положение лёжа, наблюдение ☐ готовность к неотложной помощи',
  },
];

/** Порядок рисков в таблице — совпадает с backend `risk_page.risks`. */
const RISK_IDS = [
  'allergic',
  'bleeding',
  'pressure',
  'heart',
  'pacemaker',
  'endocarditis',
  'osteonecrosis',
  'metabolic',
  'immunity',
  'pregnancy',
  'neuro',
] as const;

/**
 * Страница 2 — «Оценка рисков». Из анкеты предзаполняются основание, доза
 * анестетика и флаг «есть» у противопоказаний; АД, ЧСС, глюкозу, МНО,
 * оценки, меры и заключение врач дописывает после печати.
 */
const Sp12PageRisks = ({ form }: { form: Sp12PaperForm }) => {
  const risk = form.blocks.risk_page;
  const anesthetic = risk?.anesthetic;
  const contraindications = risk?.contraindications;
  const basisById = new Map(
    (risk?.risks ?? []).map((row) => [row.id, row] as const),
  );
  const hintParts = contraindications
    ? [
        contraindications.definite.join('; '),
        contraindications.unknown.length
          ? `уточнить: ${contraindications.unknown.slice(0, 4).join('; ')}`
          : '',
      ].filter(Boolean)
    : [];
  const hint = hintParts.join('; ');
  const hintShort =
    hint.length > 175 ? `${hint.slice(0, 172).replace(/[ ;,]+$/, '')}…` : hint;
  return (
    <section className="sp12-page">
    <p className="sp12-p2-title">
      ОЦЕНКА РИСКОВ (заполняет врач при первичном обращении и 1 раз в год)
    </p>
    <p className="sp12-p2-p">
      АД <Blank width="10mm" /> / <Blank width="10mm" /> мм рт. ст. ЧСС{' '}
      <Blank width="12mm" /> При диабете — глюкоза <Blank width="12mm" />{' '}
      ммоль/л На варфарине — МНО <Blank width="12mm" /> от{' '}
      <Blank width="18mm" />
    </p>
    <p className="sp12-p2-p sp12-p2-just">
      Анестетик: вес{' '}
      <Filled text={anesthetic?.weight ?? ''} width="10mm" /> кг ×{' '}
      <Filled text={anesthetic?.mg_per_kg ?? ''} width="10mm" /> мг/кг = не
      более <Filled text={anesthetic?.max_mg ?? ''} width="12mm" /> мг ={' '}
      <Filled text={anesthetic?.cartridges ?? ''} width="10mm" /> карпул
      (артикаин 4 % 1,7 мл = 68 мг; взрослые 7 мг/кг, ≤ 500 мг; дети с 4 лет
      5 мг/кг; учитывать суммарно все введённые анестетики). ☐ с
      вазоконстриктором 1:200 000 ☐ 1:100 000 ☐ без вазоконстриктора
    </p>
    <p className="sp12-p2-p sp12-p2-just">
      <b>Противопоказания к артикаину с эпинефрином¹:</b> аллергия на амидные
      анестетики, сульфиты; возраст до 4 лет; тяжёлые нарушения проводимости,
      декомпенсированная СН; тяжёлая гипотензия; пароксизмальная тахикардия,
      тахиаритмия; инфаркт до 6 мес., АКШ до 3 мес.; тяжёлая АГ;
      закрытоугольная глаукома; гипертиреоз; феохромоцитома; неселективные
      бета-блокаторы; трициклические антидепрессанты, ИМАО (и 14 дней после
      отмены)²; В12-дефицитная анемия, метгемоглобинемия, гипоксия².{' '}
      <Opt on={contraindications?.status === 'no'}>нет</Opt>{' '}
      <Opt on={contraindications?.status === 'yes'}>есть</Opt>
    </p>
    {hintShort ? (
      <p className="sp12-p2-hint">Из анкеты: {hintShort}</p>
    ) : null}
    <p className="sp12-p2-arrow">
      → ☐ без вазоконстриктора (если противопоказан только эпинефрин) ☐
      анестетик другой группы ☐ отложить, консультация
    </p>

    <table className="sp12-risk">
      <colgroup>
        <col style={{ width: '15%' }} />
        <col style={{ width: '28%' }} />
        <col style={{ width: '11%' }} />
        <col style={{ width: '46%' }} />
      </colgroup>
      <thead>
        <tr>
          <th>Риск</th>
          <th>Основание (анкета)</th>
          <th>Оценка</th>
          <th>Меры (отметить применимое)</th>
        </tr>
      </thead>
      <tbody>
        {RISK_IDS.map((id, index) => {
          const row = RISKS[index];
          const basis = basisById.get(id);
          return (
            <tr key={id}>
              <td>{row.risk}</td>
              <td>
                {basis === undefined
                  ? row.basis
                  : basis.basis || '—'}
              </td>
              <td className="sp12-risk__nowrap">
                <Opt on={basis?.assessment === 'no'}>нет</Opt>{' '}
                <Opt on={basis?.assessment === 'yes'}>есть</Opt>
              </td>
              <td>{row.measures}</td>
            </tr>
          );
        })}
      </tbody>
    </table>

    <p className="sp12-footnote">
      ¹ По инструкциям применяемых препаратов (Артикаин ИНИБСА;
      Артикаин-Бинергия с адреналином форте). При смене препарата — сверить с
      его инструкцией. ² Противопоказание по инструкции Артикаин-Бинергия; для
      Артикаин ИНИБСА — с осторожностью.
    </p>
    <p className="sp12-p2-foot">
      <b>Заключение:</b> ☐ значимых рисков не выявлено (все строки — «нет») —
      лечение в обычном порядке ☐ лечение с мерами, отмеченными выше ☐ отложить
      до консультации: <Blank width="60mm" />
    </p>
    <p className="sp12-p2-foot">
      Врач <Blank width="50mm" /> / <Blank width="40mm" /> Дата{' '}
      <Blank width="40mm" />
    </p>
    <p className="sp12-p2-foot">
      <b>Обновление:</b> при каждом визите — уточнить изменения и отразить в
      записи приёма («анамнез без изменений» или что изменилось); анкета заново
      — 1 раз в год; в день хирургического вмешательства — хирургический
      чек-лист. Анкета не заменяет осмотр и КДС.
    </p>
  </section>
  );
};

/** Лист продолжения: длинные вписанные ответы целиком. */
const Sp12PageContinuation = ({ sheet }: { sheet: Sp12Sheet }) => {
  const { form } = sheet;
  return (
    <section className="sp12-page sp12-page--flow sp12-cont">
      <h2>{form.header.title} — продолжение</h2>
      <p>
        Пациент: <b>{sp12PatientName(form) || 'не указан'}</b>. Дата рождения:{' '}
        {formatPaperDate(form.patient.birth_date) || 'не указана'}.
      </p>
      <p>Полные ответы к отмеченным на основном листе пунктам:</p>
      {sheet.continuation.map((entry, index) => (
        <Fragment key={`${index}-${entry.label}`}>
          <h3>{entry.label}</h3>
          <p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
            {entry.text}
          </p>
        </Fragment>
      ))}
      <p>
        Сведения на листе продолжения проверены. Подпись пациента{' '}
        <Blank width="55mm" />
      </p>
    </section>
  );
};

/** Обе страницы листа (без портала) — для проверки вёрстки и тестов. */
export const Sp12SheetPages = ({ sheet }: { sheet: Sp12Sheet }) => (
  <>
    <Sp12PagePatient form={sheet.form} />
    <Sp12PageRisks form={sheet.form} />
    {sheet.continuation.length > 0 ? (
      <Sp12PageContinuation sheet={sheet} />
    ) : null}
  </>
);

/**
 * Печать вкладыша 043/у: портал в `body`, чтобы при печати с
 * `data-print-mode="anketa"` на лист ушёл только он (globals.css).
 */
export const Sp12PrintSheet = ({ sheet }: { sheet: Sp12Sheet }) =>
  createPortal(
    <div data-print-anketa-sheet data-print-sp12-sheet aria-hidden="true">
      <style>{SP12_SHEET_CSS}</style>
      <Sp12SheetPages sheet={sheet} />
    </div>,
    document.body,
  );
