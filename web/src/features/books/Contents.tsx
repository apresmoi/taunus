import { Fragment, type ReactNode, useLayoutEffect, useRef, useState } from 'react';
import { classes } from '../../ui/classes';
import styles from './Reader.module.css';

interface Group {
  name: string;
  lone?: boolean;
  rows: ReactNode;
}

interface ContentsProps {
  label: string;
  placeholder: string;
  groups: Group[];
  current?: string;
  section?: object;
  listClass: string;
  results: (query: string) => ReactNode;
}

export function Contents({ label, placeholder, groups, current, section, listClass, results }: ContentsProps) {
  const [query, setQuery] = useState('');
  const [fold, setFold] = useState({ section, expanded: current });
  const { expanded } = fold;
  const list = useRef<HTMLDivElement>(null);
  const searching = Boolean(query.trim());
  if (section !== fold.section) setFold({ section, expanded: current ?? expanded });
  useLayoutEffect(() => {
    if (searching) return;
    const rows = list.current!;
    rows.querySelector('[aria-expanded="true"]')?.scrollIntoView({ block: 'nearest' });
    if (expanded === current) Array.from(rows.querySelectorAll('[aria-current]')).at(-1)?.scrollIntoView({ block: 'nearest' });
  }, [expanded, section, current, searching]);
  return (
    <div className={styles.contents}>
      <input
        type="search"
        aria-label={label}
        placeholder={placeholder}
        enterKeyHint="search"
        autoComplete="off"
        spellCheck={false}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          list.current!.scrollTop = 0;
        }}
        onKeyDown={(event) => {
          if (event.key !== 'Enter') return;
          event.currentTarget.blur();
          const rows = list.current!;
          const first = rows.querySelector<HTMLButtonElement>(':scope > [data-result]') ?? rows.querySelector<HTMLButtonElement>(':scope > [data-section]');
          if (searching) first?.click();
        }}
      />
      <div className={classes(styles.list, listClass)} ref={list}>
        {searching ? <Fragment key={query}>{results(query)}</Fragment> : groups.map(({ name, lone, rows }, index) => (
          <Fragment key={index}>
            {lone ? rows : (
              <>
                <button type="button" className={styles.title} aria-expanded={expanded === name} onClick={() => setFold({ section, expanded: expanded === name ? undefined : name })}>
                  {name}
                </button>
                {expanded === name && <div>{rows}</div>}
              </>
            )}
          </Fragment>
        ))}
      </div>
    </div>
  );
}
