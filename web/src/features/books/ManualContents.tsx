import { figure, t } from '../../lang';
import { type ReactNode, useMemo, useState } from 'react';
import { Contents } from './Contents';
import { type Fault, type Manual, nameOf, type Page, type Procedure, type Value } from './manual';
import { type Found, isEmpty, ManualSearch } from './manualSearch';
import { Amount, OtherValues, Remarks, ValuesHeading } from './Values';
import styles from './Manual.module.css';
import reader from './Reader.module.css';

export interface Choice {
  page: Page;
  item?: Value | Procedure | Fault;
  figure?: string;
}

interface ManualContentsProps {
  manual: Manual;
  page?: Page;
  chosen?: Choice;
  onChoose: (choice: Choice) => void;
}

export function ManualContents({ manual, page, chosen, onChoose }: ManualContentsProps) {
  const search = useMemo(() => new ManualSearch(manual), [manual]);
  const valueRows = (values: Value[]) => values.map((value, index) => {
    const { page, applies } = value;
    return (
      <button
        type="button"
        key={index}
        data-result
        className={styles.value}
        aria-current={chosen?.item === value || undefined}
        onClick={() => onChoose({ page, item: value })}
      >
        <span>{value.name}</span>
        <Amount value={value} />
        <small>{applies ? t('For the {applies} · page {page}', { applies, page: figure(page.number) }) : t('page {page}', { page: figure(page.number) })}</small>
        <Remarks value={value} repeated={value.note === values[index - 1]?.note} />
      </button>
    );
  });
  const chapters = manual.chapters.map(({ name, sections }) => ({
    name,
    rows: sections.map((section, index) => (
      <button
        key={index}
        type="button"
        className={reader.group}
        aria-current={page?.sections.includes(section) || undefined}
        onClick={() => onChoose({ page: manual.page(section.page)! })}
      >
        <small>{figure(section.page)}</small>
        <span>{section.name}</span>
      </button>
    )),
  }));
  const row = (index: number, choice: Choice, name: ReactNode, more = '') => {
    const { page, item, figure: illustration } = choice;
    const selected = chosen?.page === page && chosen.item === item && chosen.figure === illustration;
    return (
      <button key={index} type="button" data-result className={styles.found} aria-current={selected || undefined} onClick={() => onChoose(choice)}>
        {name}
        {more && <small>{more}</small>}
        <small>{item && 'steps' in item && item.after ? t('{first} to {last}', { first: nameOf(page), last: figure(manual.partsOf(item).at(-1)!.page.number) }) : nameOf(page)}</small>
      </button>
    );
  };
  return (
    <Contents
      label={t('Search the manual in English or Spanish')}
      placeholder={manual.book.search}
      groups={[{ name: t('Often needed'), rows: valueRows(manual.often) }, ...chapters]}
      current={page?.sections.at(-1)?.chapter}
      section={page}
      listClass={styles.list}
      results={(query) => {
        const found = search.find(query);
        const { values, elsewhere, procedures, faults, pages, illustrations, passages } = found;
        return (
          <>
            <Explanation found={found} />
            <Group heading={<ValuesHeading values={values} />} count={6}>{valueRows(values)}</Group>
            <OtherValues values={elsewhere}>{valueRows(elsewhere)}</OtherValues>
            <Group heading={t('Procedures')}>
              {procedures.map((item, index) => row(index, { page: item.page, item }, <b>{item.name}</b>))}
            </Group>
            <Group heading={t('What you may notice')}>
              {faults.map((item, index) => row(index, { page: item.page, item }, <b>{item.notice}</b>, item.cause))}
            </Group>
            <Group heading={t('Pages')}>
              {pages.map((page, index) => row(index, { page }, <b>{page.sections.map(({ name }) => name).join(', ')}</b>, page.summary))}
            </Group>
            <Group heading={t('Pictures')}>
              {illustrations.map(({ page, number, shows }, index) => row(index, { page, figure: number }, <b>{t('Fig. {number}', { number })}</b>, shows))}
            </Group>
            <Group heading={t('In the Spanish text')}>
              {passages.map(({ page, before, words, after }, index) => row(index, { page }, <span lang="es">{before}<mark>{words}</mark>{after}</span>))}
            </Group>
          </>
        );
      }}
    />
  );
}

function Group({ heading, count = 4, children }: { heading: ReactNode; count?: number; children: ReactNode[] }) {
  const [all, setAll] = useState(false);
  if (!children.length) return null;
  return (
    <>
      {typeof heading === 'string' ? <h3>{heading}</h3> : heading}
      {children.slice(0, all ? undefined : count)}
      {!all && children.length > count && (
        <button type="button" className={styles.more} onClick={() => setAll(true)}>{t('{n} more', { n: figure(children.length - count) })}</button>
      )}
    </>
  );
}

function Explanation({ found }: { found: Found }) {
  const none = isEmpty(found);
  if (!none && !found.partial) return null;
  const unknown = found.unknown.map((word) => `“${word}”`).join(` ${t('and')} `);
  return (
    <p className="quiet">
      {unknown ? t('The book has nothing about {unknown}.', { unknown }) : t('Nothing in the book has all of these words.')}{' '}
      {none ? t('Try another word, in English or Spanish.') : t('This comes closest:')}
    </p>
  );
}
