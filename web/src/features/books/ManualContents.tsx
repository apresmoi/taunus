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
        <small>{applies && `For the ${applies} · `}page {page.number}</small>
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
        <small>{section.page}</small>
        <span>{section.name}</span>
      </button>
    )),
  }));
  const row = (index: number, choice: Choice, name: ReactNode, more = '') => {
    const { page, item, figure } = choice;
    const selected = chosen?.page === page && chosen.item === item && chosen.figure === figure;
    return (
      <button key={index} type="button" data-result className={styles.found} aria-current={selected || undefined} onClick={() => onChoose(choice)}>
        {name}
        {more && <small>{more}</small>}
        <small>{nameOf(page)}{item && 'steps' in item && item.after ? ` to ${manual.partsOf(item).at(-1)!.page.number}` : ''}</small>
      </button>
    );
  };
  return (
    <Contents
      label="Search the manual in English or Spanish"
      placeholder={manual.book.search}
      groups={[{ name: 'Often needed', rows: valueRows(manual.often) }, ...chapters]}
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
            <Group heading="Procedures">
              {procedures.map((item, index) => row(index, { page: item.page, item }, <b>{item.name}</b>))}
            </Group>
            <Group heading="What you may notice">
              {faults.map((item, index) => row(index, { page: item.page, item }, <b>{item.notice}</b>, item.cause))}
            </Group>
            <Group heading="Pages">
              {pages.map((page, index) => row(index, { page }, <b>{page.sections.map(({ name }) => name).join(', ')}</b>, page.summary))}
            </Group>
            <Group heading="Pictures">
              {illustrations.map(({ page, number, shows }, index) => row(index, { page, figure: number }, <b>Fig. {number}</b>, shows))}
            </Group>
            <Group heading="In the Spanish text">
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
        <button type="button" className={styles.more} onClick={() => setAll(true)}>{children.length - count} more</button>
      )}
    </>
  );
}

function Explanation({ found }: { found: Found }) {
  const none = isEmpty(found);
  if (!none && !found.partial) return null;
  const unknown = found.unknown.map((word) => `“${word}”`).join(' and ');
  return (
    <p className="quiet">
      {unknown ? `The book has nothing about ${unknown}.` : 'Nothing in the book has all of these words.'}
      {none ? ' Try another word, in English or Spanish.' : ' This comes closest:'}
    </p>
  );
}
