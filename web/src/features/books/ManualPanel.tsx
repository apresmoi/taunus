import { figure, t } from '../../lang';
import { Fragment, useLayoutEffect, useRef } from 'react';
import { CatalogueLink } from './CatalogueLink';
import type { Area } from './drawing';
import type { Fault, Manual, Page, Procedure, Value } from './manual';
import { PageLink } from './PageLink';
import type { Place } from './places';
import { Amount, Converted, OtherValues, Remarks, ValuesHeading } from './Values';
import styles from './Manual.module.css';
import reader from './Reader.module.css';

interface ManualPanelProps {
  manual: Manual;
  page: Page;
  chosen?: Value | Procedure | Fault;
  onMove: (place: Place) => void;
  onMark: (places: Area[]) => void;
}

export function ManualPanel({ manual, page, chosen, onMove, onMark }: ManualPanelProps) {
  const panel = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const side = panel.current!;
    const found = side.querySelector(`.${styles.chosen}`);
    if (!found) return;
    const bounds = side.getBoundingClientRect();
    const row = found.getBoundingClientRect();
    side.scrollTop += row.top - bounds.top - Math.max(Math.min((bounds.height - row.height) / 2, 90), 12);
  }, [chosen]);

  const ours = page.values.filter(({ elsewhere }) => !elsewhere);
  const others = page.values.filter(({ elsewhere }) => elsewhere);
  const said = new Set(page.notes);
  const table = (values: Value[]) => (
    <table>
      <tbody>
        {values.map((value, index) => {
          const { applies, name, places, note } = value;
          const repeated = Boolean(note && said.has(note));
          if (note) said.add(note);
          return (
            <tr key={index} className={chosen === value ? styles.chosen : undefined}>
              <th scope="row">
                {name}
                {applies && !/ (and|y) /.test(applies) && <small>{t('For the {applies}', { applies })}</small>}
                <Remarks value={value} repeated={repeated} />
              </th>
              <td>
                {places.length ? (
                  <button type="button" className={styles.show} title={t('Show it on the page')} onClick={() => onMark([...places])}>
                    <Amount value={value} />
                  </button>
                ) : <Amount value={value} />}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
  const link = (page: number, text: string) => (
    <p className={styles.continues}><PageLink book={manual.name} place={{ page }} onMove={onMove}>{text}</PageLink></p>
  );
  return (
    <div className={styles.panel} ref={panel}>
      {page.notes.map(({ text, catalogue }) => (
        <p key={text} className={styles.own}>
          <b>{t('On this car.')} </b>{text}. {catalogue && <CatalogueLink address={catalogue} />}
        </p>
      ))}
      {page.summary && <p className={styles.summary}>{page.summary}</p>}
      {ours.length > 0 && <><ValuesHeading values={page.values} />{table(ours)}</>}
      <OtherValues values={others} open={chosen && 'elsewhere' in chosen && chosen.elsewhere}>{table(others)}</OtherValues>
      {page.procedures.map((procedure, index) => (
        <section key={index} className={chosen === procedure ? styles.chosen : undefined}>
          <h3>{procedure.name}</h3>
          {procedure.before && link(procedure.before, t('‹ Begins on page {page}', { page: figure(procedure.before) }))}
          <ol>
            {procedure.steps.map((step, index) => <li key={index}><Step text={step} manual={manual} page={page} onMove={onMove} /></li>)}
          </ol>
          {procedure.after && link(procedure.after, t('Continues on page {page} ›', { page: figure(procedure.after) }))}
        </section>
      ))}
      {page.faults.length > 0 && (
        <>
          <h3>{t('What you may notice')}</h3>
          <ul className={styles.faults}>
            {page.faults.map((fault, index) => (
              <li key={index} className={chosen === fault ? styles.chosen : undefined}>
                <b>{fault.notice}</b>
                <p>{t('{label} {cause}', { label: <span className="quiet">{t('Cause:')}</span>, cause: fault.cause })}</p>
                {fault.remedy && <p>{t('{label} {remedy}', { label: <span className="quiet">{t('Remedy:')}</span>, remedy: fault.remedy })}</p>}
              </li>
            ))}
          </ul>
        </>
      )}
      {page.illustrations.length > 0 && <h3>{t('Pictures')}</h3>}
      {page.illustrations.map(({ number, shows }, index) => (
        <button key={index} type="button" className={styles.illustration} onClick={() => onMove({ page: page.number, figure: number })}>
          <b>{number ? t('Fig. {number}', { number }) : t('Picture')}</b>
          <span>{shows}</span>
        </button>
      ))}
      {page.doubts.length > 0 && <h3>{t('Not certain')}</h3>}
      {page.doubts.map((doubt, index) => <p className={reader.doubt} key={index}>{doubt}.</p>)}
    </div>
  );
}

/** The braces mark conversions. Figure numbers lead to the nearest drawing with that number. */
function Step({ text, manual, page, onMove }: Pick<ManualPanelProps, 'manual' | 'page' | 'onMove'> & { text: string }) {
  return text.split(/(\{[^}]*\}|\bFigs?\. \d+(?:(?:, | and |, and |–)\d+)*)/).map((piece, index) => {
    if (!(index % 2)) return piece;
    if (piece.startsWith('{')) return <Converted key={index} text={piece.slice(1, -1)} />;
    return (
      <Fragment key={index}>
        {piece.split(/(\d+)/).map((part, position) => {
          const picture = position % 2 && manual.illustration(part, page.number);
          if (!picture) return part;
          return <PageLink key={position} book={manual.name} place={{ page: picture.page.number, figure: part }} onMove={onMove}>{part}</PageLink>;
        })}
      </Fragment>
    );
  });
}
