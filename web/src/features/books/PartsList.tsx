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
          const best = fits === 'no' ? 'not for this car' : numbers.length > 1 ? `${numbers[0]} +${numbers.length - 1}` : numbers[0];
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
          The printed list: {section.lists.map((page, index) => (
            <Fragment key={page}>
              {index > 0 && ', '}
              <PageLink book="parts" place={{ page }} onMove={onMove}>page {page}</PageLink>
            </Fragment>
          ))}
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
      <p className={styles.spanish}>{part.spanish}</p>
      {part.figure && !book.drawingOf(part) && part.section.drawings.length > 0 && <p className="quiet">Not shown on the drawing.</p>}
      {fitting.length ? (
        <>
          {lines(fitting)}
          {waresFor(shop, { catalogue: placesOf(part) }).map((ware) => <WareView key={`${ware.shop}/${ware.code}`} ware={ware} />)}
        </>
      ) : <p className="quiet">{others.length === 1 ? 'Not for this car.' : `None of its ${others.length} versions is for this car.`}</p>}
      {others.length > 0 && (
        <details open={!fitting.length}>
          <summary className={reader.summary}>{others.length === 1 ? '1 other version' : `${others.length} other versions`}</summary>
          {lines(others)}
        </details>
      )}
    </div>
  );
}

function Version({ line, onMove }: { line: Line; onMove: (place: Place) => void }) {
  const supply = { '': '', 'not supplied': 'Ford did not sell it separately', 'firm order': 'only on firm order' }[line.supply];
  const quantity = /^\d+(?:–\d+)?$/.test(line.quantity) ? `${line.quantity} per car` : line.quantity;
  return (
    <li className={styles[line.fits]}>
      {line.detail && <p>{line.detail}</p>}
      {line.number && <span className={styles.number}>{line.number}</span>}
      {line.number && !line.number.includes('?') && <CopyButton text={line.number} />}
      <p className={styles.facts}>{line.fits === 'yes' && <b>Fits. </b>}{[line.years, quantity, supply].filter(Boolean).join(' · ')}</p>
      {line.reason && <p className={styles.reason}>{line.fits === 'depends' && <b>Depends. </b>}{line.reason}</p>}
      {line.doubt && (
        <p className={reader.doubt}>
          <b>Not certain. </b>{line.doubt}. <PageLink book="parts" place={{ page: line.page }} onMove={onMove}>See page {line.page}</PageLink>
        </p>
      )}
    </li>
  );
}
