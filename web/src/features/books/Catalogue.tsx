import { useMemo, useState } from 'react';
import type { Ware } from '../../data/shop';
import { type Book, firstPage, type Part } from './book';
import type { BookViewProps } from './BookView';
import { CatalogueContents } from './CatalogueContents';
import { PageLink } from './PageLink';
import { PartsList } from './PartsList';
import type { Place } from './places';
import { Reader } from './Reader';
import styles from './Catalogue.module.css';
import reader from './Reader.module.css';

interface CatalogueProps extends Pick<BookViewProps, 'place' | 'onMove'> {
  book: Book;
  shop: Ware[];
}

export function Catalogue({ book, shop, place, onMove }: CatalogueProps) {
  const open = place && book.hasPage(place.page) ? place : null;
  const section = open ? book.sectionOf(open.page) : undefined;
  const figure = open?.figure;
  // A clicked row may have no figure, or share one with another part.
  const [picked, setPicked] = useState<{ place: Place; parts: Part[] }>();
  const clicked = picked?.place.page === open?.page && picked?.place.figure === figure ? picked : undefined;
  const parts = useMemo(() => clicked?.parts ?? (section && figure ? book.partsAt(section, figure) : []), [book, clicked, section, figure]);
  const drawing = parts[0] && book.drawingOf(parts[0], open?.page);
  const page = clicked?.place.page ?? drawing ?? (parts.length && section ? firstPage(section) : open?.page ?? 1);
  const numbers = useMemo(() => {
    const labels = parts.flatMap((part) => part.numbers);
    return figure && (!parts.length || labels.includes(figure)) ? [figure] : labels;
  }, [parts, figure]);
  const move = (next: Place | null) => {
    setPicked(undefined);
    onMove(next);
  };
  const pick = (next: Place, chosen: Part[]) => {
    setPicked({ place: next, parts: chosen });
    onMove(next);
  };

  const { drawings = [], lists = [] } = section ?? {};
  const buttons = drawings.map((number, index) => ({ number, label: drawings.length > 1 ? `Drawing ${index + 1}` : 'Drawing' }));
  if (lists.includes(page)) {
    if (section?.parts.length) buttons.push({ number: page, label: `List, page ${page}` });
    else buttons.push(...lists.map((number) => ({ number, label: `Page ${number}` })));
  }

  const heading = open ? section?.name ?? `Page ${page}` : 'Ford’s parts catalogue';
  let subheading = 'For the Taunus made in Argentina, 1974 to 1983';
  if (open) subheading = !section ? 'The numbers on this page have not been read.' : section.parts.length ? `${section.code} · ${section.spanish}` : '';
  return (
    <Reader
      className={styles.catalogue}
      contents={<CatalogueContents book={book} shop={shop} section={section} chosen={parts} onMove={move} />}
      open={Boolean(open)}
      back="Groups"
      onBack={() => move(null)}
      heading={heading}
      subheading={subheading}
      picture={book.picture(page)}
      description={`Page ${page} of the catalogue${section ? `: ${section.name}` : ''}`}
      callouts={book.calloutsOn(page)}
      numbers={numbers}
      note={figure && !parts.length && section?.parts.length ? `The printed list has no number ${figure}.` : undefined}
      onChoose={({ label, leadsTo }) => {
        if (leadsTo) move({ page: leadsTo });
        else if (section) move({ page, figure: label });
      }}
      buttons={buttons.length > 1 && buttons.map(({ number, label }) => (
        <button type="button" key={number} aria-pressed={number === page} onClick={() => pick({ page: number, figure }, parts)}>{label}</button>
      ))}
    >
      {section?.parts.length ? (
        <PartsList
          key={firstPage(section)}
          book={book}
          shop={shop}
          section={section}
          chosen={parts}
          follow={!clicked}
          onMove={move}
          onChoose={(part) => pick({ page: (part && book.drawingOf(part, page)) ?? page, figure: part?.figure || undefined }, part ? [part] : [])}
        />
      ) : <About book={book} onMove={move} />}
    </Reader>
  );
}

const month = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' });

function About({ book: { car }, onMove }: { book: Book; onMove: (place: Place) => void }) {
  const link = (page: number) => <PageLink book="parts" place={{ page }} onMove={onMove}>{`See page ${page}`}</PageLink>;
  return (
    <div className={reader.about}>
      <p>
        {`Every number in it has been compared with this car: a ${car.name} with the 2.3 SP engine, five speeds, power steering and air conditioning, black inside. The plate in the engine bay says that it was built in ${month.format(new Date(car.year, car.month - 1))}. Many parts changed in April of that year. `}{link(15)}
      </p>
      <ul className={reader.key}>
        <li className={reader.yes}><b>Fits. </b>The catalogue lists this number for a car like this one.</li>
        <li className={reader.depends}><b>Depends. </b>Something has to be looked up on the car first. The reason is beside the number.</li>
        <li><b>Other versions </b>are for other cars and years. They are folded away.</li>
      </ul>
      <h3>On the printed pages</h3>
      <p>
        74/80 is from 1974 to 1980, 82/ from 1982 on, and 81/3-83 from 1981 to March 1983. Model 2 is the four-door saloon, 4 the coupé.
        C/M is a manual gearbox, C/A an automatic one, D/P power steering and A/A air conditioning. {link(3)}
      </p>
    </div>
  );
}
