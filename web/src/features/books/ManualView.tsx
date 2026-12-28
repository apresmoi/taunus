import { figure, t } from '../../lang';
import { useState } from 'react';
import type { BookViewProps } from './BookView';
import type { Area } from './drawing';
import { type Manual, nameOf } from './manual';
import { type Choice, ManualContents } from './ManualContents';
import { ManualPanel } from './ManualPanel';
import type { Place } from './places';
import { Reader } from './Reader';
import { CatalogueLink } from './CatalogueLink';
import { Converted } from './Values';
import styles from './Manual.module.css';
import reader from './Reader.module.css';

interface ManualViewProps extends Pick<BookViewProps, 'place' | 'onMove'> {
  manual: Manual;
}

export function ManualView({ manual, place, onMove }: ManualViewProps) {
  const [choice, setChoice] = useState<Choice>();
  const [marked, setMarked] = useState<{ page: number; areas: Area[] }>();
  const open = place && manual.page(place.page);
  const page = open || manual.cover;
  const chosen = choice?.page === open ? choice : undefined;
  const previous = manual.beside(page, -1);
  const next = manual.beside(page, 1);
  const illustration = place?.figure && page.illustrations.find(({ number }) => number === place.figure);
  const move = (target: Place | null) => {
    setChoice(undefined);
    setMarked(undefined);
    onMove(target);
  };
  const step = (direction: -1 | 1) => {
    const to = direction === 1 ? next : previous;
    if (to) move({ page: to.number });
  };
  const choose = (result: Choice) => {
    setChoice(result);
    setMarked({ page: result.page.number, areas: result.item && 'places' in result.item ? result.item.places : [] });
    onMove({ page: result.page.number, figure: result.figure });
  };
  return (
    <Reader
      className={styles.manual}
      contents={<ManualContents manual={manual} page={open || undefined} chosen={chosen} onChoose={choose} />}
      open={Boolean(open)}
      back={t('Contents')}
      onBack={() => move(null)}
      heading={open ? page.sections.map(({ name }) => name).join(', ') : manual.book.title}
      subheading={open ? t('{chapter} · page {page}', { chapter: page.sections.at(-1)!.chapter, page: figure(page.number) }) : manual.book.subtitle}
      picture={manual.picture(page)}
      description={`${manual.book.title}, ${nameOf(page)}`}
      illustration={illustration ? illustration.area : undefined}
      outline={marked?.page === page.number ? marked.areas : undefined}
      onStep={step}
      buttons={
        <>
          <button type="button" aria-label={t('Previous page')} disabled={!previous} onClick={() => step(-1)}>‹</button>
          <span>{nameOf(page)}</span>
          <button type="button" aria-label={t('Next page')} disabled={!next} onClick={() => step(1)}>›</button>
        </>
      }
    >
      {open ? <ManualPanel key={page.number} manual={manual} page={page} chosen={chosen?.item} onMove={move} onMark={(areas) => setMarked({ page: page.number, areas })} /> : <About manual={manual} />}
    </Reader>
  );
}

function About({ manual: { book } }: { manual: Manual }) {
  const [printed, converted] = book.example;
  return (
    <div className={reader.about}>
      <p>{book.about}</p>
      <p>{t('The scan is what counts. Choose a value, and a frame shows where the page prints it.')}</p>
      <ul className={reader.key}>
        <li>{t('{value} is what the book prints.', { value: <b>{printed}</b> })}</li>
        <li>{t('{value} is converted.', { value: <Converted text={converted} /> })}</li>
        <li className={reader.doubtful}><b>{t('Not certain.')} </b>{t('Something can’t be read, or the book prints it wrongly.')}</li>
        <li className={reader.depends}><b>{t('On this car.')} </b>{t('Something is different from what the book describes.')}</li>
      </ul>
      <h3>{t('What this car has and the book doesn’t know')}</h3>
      <ul className={styles.unknown}>
        {book.missing.map(([text, catalogue]) => <li key={text}>{text}{catalogue && <> <CatalogueLink address={catalogue} /></>}</li>)}
      </ul>
    </div>
  );
}
