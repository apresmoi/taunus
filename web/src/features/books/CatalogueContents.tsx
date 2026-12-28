import { beside, figure, t } from '../../lang';
import { useMemo } from 'react';
import type { Ware } from '../../data/shop';
import { classes } from '../../ui/classes';
import { type Book, firstPage, fitOf, type Part, type Section } from './book';
import { Contents } from './Contents';
import { PartsSearch } from './partsSearch';
import type { Place } from './places';
import styles from './Catalogue.module.css';
import reader from './Reader.module.css';

interface CatalogueContentsProps {
  book: Book;
  shop: Ware[];
  section?: Section;
  chosen: Part[];
  onMove: (place: Place) => void;
}

export function CatalogueContents({ book, shop, section, chosen, onMove }: CatalogueContentsProps) {
  const search = useMemo(() => new PartsSearch(book, shop), [book, shop]);
  const row = (group: Section, lone = false) => {
    const other = group.parts.length > 0 && group.parts.every((part) => fitOf(part) === 'no');
    return (
      <button
        key={book.sections.indexOf(group)}
        type="button"
        data-section
        className={classes(reader.group, lone && reader.lone, other && reader.other)}
        title={other ? t('Not for this car') : undefined}
        aria-current={group === section || undefined}
        onClick={() => onMove({ page: firstPage(group) })}
      >
        <small>{group.code === 'TAUNUS' ? '' : group.code}</small>
        <span>{group.name}</span>
      </button>
    );
  };
  const groups = book.chapters.map(({ name, sections }) => ({
    name,
    lone: sections.length === 1,
    rows: sections.map((group) => row(group, sections.length === 1)),
  }));
  const current = section && book.chapters.find(({ sections }) => sections.includes(section))?.name;
  return (
    <Contents
      label={t('Search the parts by name or number')}
      placeholder={t('Thermostat, termostato, 8575…')}
      groups={groups}
      current={current}
      section={section}
      listClass={styles.list}
      results={(query) => {
        const { sections, parts } = search.find(query, section);
        if (!sections.length && !parts.length) return <p className="quiet">{t('Nothing found. Try one word of the name, in English or Spanish, or a piece of the part number.')}</p>;
        return (
          <>
            {sections.slice(0, 5).map((group) => row(group))}
            {parts.slice(0, 60).map((part, index) => {
              const fits = fitOf(part);
              const number = part.lines.find((line) => line.fits === fits && line.number)?.number;
              return (
                <button
                  type="button"
                  key={index}
                  data-result
                  className={classes(styles.found, styles[fits])}
                  aria-current={chosen.includes(part) || undefined}
                  onClick={() => onMove({ page: book.drawingOf(part) ?? firstPage(part.section), figure: part.figure || undefined })}
                >
                  <b>{part.name}</b>
                  <span className={classes(styles.number, styles[fits])}>{fits === 'no' ? t('not for this car') : number}</span>
                  <small>{[beside(part.other), [part.section.name, part.figure.replace('-', '–')].filter(Boolean).join(', ')].filter(Boolean).join(' · ')}</small>
                </button>
              );
            })}
            {parts.length > 60 && <p className="quiet">{t('And {n} more. Another word narrows it down.', { n: figure(parts.length - 60) })}</p>}
          </>
        );
      }}
    />
  );
}
