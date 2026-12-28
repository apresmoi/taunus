import { beside, figure, t } from '../../lang';
import { Fragment, useLayoutEffect, useRef } from 'react';
import { type Ware, waresFor } from '../../data/shop';
import { classes } from '../../ui/classes';
import { CopyButton } from '../../ui/CopyButton';
import { WareView } from '../parts/WareView';
import { type Book, fitOf, type Line, type Part, placesOf, type Section } from './book';
import { PageLink } from './PageLink';
import type { Place } from './places';
import styles from './Catalogue.module.css';
import reader from './Reader.module.css';

interface PartsListProps {
  book: Book;
  shop: Ware[];
  section: Section;
  chosen: Part[];
  follow: boolean;
  onChoose: (part: Part | null) => void;
  onMove: (place: Place) => void;
}

export function PartsList({ book, shop, section, chosen, follow, onChoose, onMove }: PartsListProps) {
  const list = useRef<HTMLDivElement>(null);
  const held = useRef<number | null>(null);
  useLayoutEffect(() => {
    const panel = list.current!;
    const row = panel.querySelector<HTMLButtonElement>('[aria-expanded="true"]');
    if (!row) return;
    if (follow) panel.scrollTo({ top: row.getBoundingClientRect().top - panel.firstElementChild!.getBoundingClientRect().top, behavior: 'smooth' });
    // Folding a long entry above the clicked one should leave it under the pointer.
    else if (held.current !== null) panel.scrollTop += row.getBoundingClientRect().top - held.current;
    held.current = null;
  }, [chosen, follow]);
  return (
    <div ref={list} className={styles.parts}>
      <ol>
        {section.parts.map((part, index) => {
          const fits = fitOf(part);
          const open = chosen.includes(part);
          const numbers = [...new Set(part.lines.filter((line) => line.fits === fits && line.number).map(({ number }) => number))];
          const best = fits === 'no' ? t('not for this car') : numbers.length > 1 ? `${numbers[0]} +${figure(numbers.length - 1)}` : numbers[0];
          return (
            <li key={index} className={styles[fits]}>
              <button
                type="button"
                className={styles.title}
                aria-expanded={open}
                onClick={(event) => {
                  held.current = open ? null : event.currentTarget.getBoundingClientRect().top;
                  onChoose(open ? null : part);
                }}
              >
                <span className={styles.figure}>{part.figure.replace('-', '–')}</span>
                <span className={styles.name}>{part.name}</span>
                <span className={classes(styles.number, styles[fits])}>{best}</span>
              </button>
              {open && <Details part={part} book={book} shop={shop} onMove={onMove} />}
            </li>
          );
        })}
      </ol>
      {section.lists.length > 0 && (
        <p className={classes('quiet', styles.printed)}>
          {t('The printed list: {pages}', { pages: section.lists.map((page, index) => (
            <Fragment key={page}>
              {index > 0 && ', '}
              <PageLink book="parts" place={{ page }} onMove={onMove}>{t('page {page}', { page: figure(page) })}</PageLink>
            </Fragment>
          )) })}
        </p>
      )}
    </div>
  );
}

function Details({ part, book, shop, onMove }: Pick<PartsListProps, 'book' | 'shop' | 'onMove'> & { part: Part }) {
  const fitting = part.lines.filter(({ fits }) => fits !== 'no');
  const others = part.lines.filter(({ fits }) => fits === 'no');
  const lines = (entries: Line[]) => <ul className={styles.lines}>{entries.map((line, index) => <Version key={index} line={line} onMove={onMove} />)}</ul>;
  return (
    <div className={styles.details}>
      {beside(part.other) && <p className={styles.other}>{beside(part.other)}</p>}
      {part.figure && !book.drawingOf(part) && part.section.drawings.length > 0 && <p className="quiet">{t('Not shown on the drawing.')}</p>}
      {fitting.length ? (
        <>
          {lines(fitting)}
          {waresFor(shop, { catalogue: placesOf(part) }).map((ware) => <WareView key={`${ware.shop}/${ware.code}`} ware={ware} />)}
        </>
      ) : <p className="quiet">{others.length === 1 ? t('Not for this car.') : t('None of its {n} versions is for this car.', { n: figure(others.length) })}</p>}
      {others.length > 0 && (
        <details open={!fitting.length}>
          <summary className={reader.summary}>{others.length === 1 ? t('1 other version') : t('{n} other versions', { n: figure(others.length) })}</summary>
          {lines(others)}
        </details>
      )}
    </div>
  );
}

function Version({ line, onMove }: { line: Line; onMove: (place: Place) => void }) {
  const supply = { '': '', 'not supplied': t('Ford did not sell it separately'), 'firm order': t('only on firm order') }[line.supply];
  const quantity = /^\d+(?:–\d+)?$/.test(line.quantity) ? t('{quantity} per car', { quantity: line.quantity }) : line.quantity;
  return (
    <li className={styles[line.fits]}>
      {line.detail && <p>{line.detail}</p>}
      {line.number && <span className={styles.number}>{line.number}</span>}
      {line.number && !line.number.includes('?') && <CopyButton text={line.number} />}
      <p className={styles.facts}>{line.fits === 'yes' && <b>{t('Fits.')} </b>}{[line.years, quantity, supply].filter(Boolean).join(' · ')}</p>
      {line.reason && <p className={styles.reason}>{line.fits === 'depends' && <b>{t('Depends.')} </b>}{line.reason}</p>}
      {line.doubt && (
        <p className={reader.doubt}>
          <b>{t('Not certain.')} </b>{line.doubt}. <PageLink book="parts" place={{ page: line.page }} onMove={onMove}>{t('See page {page}', { page: figure(line.page) })}</PageLink>
        </p>
      )}
    </li>
  );
}
