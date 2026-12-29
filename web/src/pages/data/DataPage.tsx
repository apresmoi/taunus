import { Fragment, use, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { setShown, useShown } from '../../cars/shown';
import { type Answer, type AnswerLine, loadAnswers } from '../../data/answers';
import { loadFamily, soldAs, type Version } from '../../data/family';
import { Sources } from '../../features/books/Sources';
import { beside, t } from '../../lang';
import { CopyButton } from '../../ui/CopyButton';
import { SearchField } from '../../ui/SearchField';
import { forCar, score, search, valueOf, words } from './figures';
import styles from './DataPage.module.css';

const OFTEN = ['spark-plugs', 'firing-order', 'timing', 'oil-capacity', 'coolant', 'pressures', 'nuts', 'head-bolts', 'points', 'valve-clearance'];

export function DataPage() {
  const car = useCar();
  const shown = useShown((all) => all[car.id]);
  const { search } = useLocation();
  const version = new URLSearchParams(search).get('as') ?? shown?.version.id;
  return car.has.answers ? <Quick key={version ?? car.id} initial={version} /> : <Lost />;
}

function label(version: Version) {
  return [version.engine.split(',')[0], version.name, version.years].join(' · ');
}

function Quick({ initial }: { initial?: string }) {
  const car = useCar();
  const { about, groups, specs: original } = use(loadAnswers(true));
  const family = use(loadFamily());
  const versions = family.versions.filter(({ id }) => id.startsWith('ar-'));
  const [version, setVersion] = useState(versions.find(({ id }) => id === initial) ?? versions.find((one) => one.car === car.id) ?? versions[0]);
  // Ford prints both displacements in one cell, 2.0 first.
  const specs = useMemo(() => original.map((entry) => entry.id !== 'antifreeze' ? entry : {
    ...entry, say: undefined, lines: entry.lines.map((line) => ({
      ...line, value: line.value.replace(/^([\d.,]+) \/ ([\d.,]+) L$/, version.engine.startsWith('2.0') ? '$1 L' : '$2 L'),
    })),
  }), [original, version]);
  const [automatic, setAutomatic] = useState(false);
  const gearbox = automatic ? 'automatic' : version.id.includes('sp5') ? 'five' : 'four';
  const gearName = automatic ? t('Automatic') : gearbox === 'five' ? t('5-speed') : t('4-speed');
  const fits = useMemo(() => forCar(version, gearbox), [version, gearbox]);
  const { answer } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  // A change in the top bar travels in the address. Comparisons below stay on this page.
  useLayoutEffect(() => {
    const asked = new URLSearchParams(location.search);
    if (asked.has('as')) setShown(car.id, soldAs(family, car, asked));
  }, [car, family, location.search]);
  const field = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const [current, setCurrent] = useState('often');
  const [inline, setInline] = useState(() => matchMedia('(max-width: 960px)').matches);
  useTitle(t('Data'));
  const matches = useMemo(() => query.trim() ? search(specs, query, fits) : null, [specs, query, fits]);
  const found = answer && !matches?.results.some((hit) => hit.answer.id === answer) ? null : matches;
  const searching = !!found;
  const sections = useMemo(() => [
    { id: 'often', name: t('Needed most'), entries: OFTEN.map((id) => specs.find((one) => one.id === id)!) },
    ...groups.map(({ id, name }) => ({ id, name, entries: specs.filter((one) => one.group === id) })),
  ], [groups, specs]);
  const shown = found ? [{ id: 'results', name: t('Results'), entries: found.results.map((item) => item.answer) }] : sections;
  const chosen = specs.find((one) => one.id === answer);
  const address = (id?: string) => '/' + car.id + '/data' + (id ? '/' + id : '') + location.search;
  const select = (id?: string) => navigate(address(id === answer ? undefined : id));
  const change = (text: string) => {
    setQuery(text);
    setIndex(0);
    setCurrent('often');
    if (answer) navigate(address(), { replace: true });
    list.current!.scrollTop = 0;
  };

  useEffect(() => {
    const screen = matchMedia('(max-width: 960px)');
    const resize = () => setInline(screen.matches);
    screen.addEventListener('change', resize);
    if (matchMedia('(pointer: fine) and (min-width: 701px)').matches) field.current!.focus();
    const focus = (event: KeyboardEvent) => {
      if (event.key !== '/' || (event.target as HTMLElement).closest('input, textarea, dialog, [contenteditable]')) return;
      event.preventDefault();
      event.stopPropagation();
      field.current!.focus();
    };
    document.addEventListener('keydown', focus, true);
    return () => {
      screen.removeEventListener('change', resize);
      document.removeEventListener('keydown', focus, true);
    };
  }, []);

  useEffect(() => {
    const row = list.current?.querySelector('[aria-expanded="true"]');
    if (row) {
      const bounds = row.getBoundingClientRect();
      const area = list.current!.getBoundingClientRect();
      if (inline || bounds.top < area.top || bounds.bottom > area.bottom) row.scrollIntoView({ block: 'start' });
      setCurrent(row.closest('section')!.id.slice(6));
    }
  }, [answer, inline, searching]);

  useEffect(() => {
    if (searching) list.current?.querySelector('[data-active]')?.scrollIntoView({ block: 'nearest' });
  }, [index, searching]);

  useEffect(() => {
    document.querySelector('.' + styles.groups + ' [aria-current=true]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }, [current]);

  const paper = useMemo(() => (
    <div className={styles.paper}>
      <h1>Taunus {label(version)} · {gearName}</h1>
      {sections.map(({ id, name, entries }) => <section key={id}>
        <h2>{name}</h2>
        {entries.filter((entry) => entry.lines.some(fits)).map((entry) => <article key={entry.id}>
          <h3>{entry.name}</h3>
          {entry.say}
          {entry.lines.filter(fits).map((line, i) => <p key={i}>{line.what} {line.for} <b>{valueOf(line)}</b> {line.detail} · <Sources of={[line.source]} /></p>)}
          {entry.order && <Order {...entry.order} />}
          {entry.doubt}
        </article>)}
      </section>)}
    </div>
  ), [version, gearName, sections, fits]);
  const detail = chosen && <Detail key={chosen.id + version.id + gearbox} entry={chosen} fits={fits} close={() => select()} version={version} />;
  return (
    <>
      <TopBar />
      <main className={styles.page} data-open={!!chosen}>
        <div className={styles.tools}>
          <SearchField ref={field} className={styles.search} label={t('Search data')} placeholder={t('Search data: plugs, oil, 13 mm…')}
            autoComplete="off" value={query} onChange={(event) => change(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === '/' && !query) event.preventDefault();
              if (event.key === 'Escape') {
                event.preventDefault();
                if (answer) select();
                else change('');
              }
              if (!found?.results.length) return;
              if (event.key === 'Enter') {
                select(found.results[index]?.answer.id);
                if (inline) field.current!.blur();
              }
              if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                event.preventDefault();
                setIndex(Math.max(0, Math.min(found.results.length - 1, index + (event.key === 'ArrowDown' ? 1 : -1))));
              }
            }} />
          <select aria-label={t('Engine and years')} value={version.id} onChange={(event) => {
            setVersion(versions.find((one) => one.id === event.target.value)!);
            setAutomatic(false);
          }}>
            {versions.map((one) => <option key={one.id} value={one.id}>{label(one)}</option>)}
          </select>
          <select aria-label={t('Gearbox')} value={gearbox} onChange={(event) => setAutomatic(event.target.value === 'automatic')}>
            {gearbox === 'five' ? <option value="five">{t('5-speed')}</option> : <option value="four">{t('4-speed')}</option>}
            {version.engine.startsWith('2.3,') && <option value="automatic">{t('Automatic')}</option>}
          </select>
          <button onClick={() => window.print()}>{t('Print')}</button>
        </div>
        {!found && <nav className={styles.groups} aria-label={t('Groups')}>
          {sections.map(({ id, name, entries }) => (
            <button key={id} aria-current={current === id} onClick={() => document.getElementById('group-' + id)?.scrollIntoView()}>
              {name}<small>{entries.length}</small>
            </button>
          ))}
        </nav>}
        <div className={styles.list} ref={list} onScroll={({ currentTarget }) => {
          if (found) return;
          const top = currentTarget.getBoundingClientRect().top;
          const visible = [...currentTarget.children].filter((section) => section.id && section.getBoundingClientRect().top <= top + 40);
          const chosenRow = currentTarget.querySelector('[aria-expanded=true]');
          const bounds = chosenRow?.getBoundingClientRect();
          const inView = bounds && bounds.top >= top && bounds.bottom <= top + currentTarget.clientHeight + 1;
          const atEnd = currentTarget.scrollHeight - currentTarget.scrollTop <= currentTarget.clientHeight + 1;
          setCurrent(inView ? chosenRow!.closest('section')!.id.slice(6) : atEnd ? sections.at(-1)!.id : visible.at(-1)?.id.slice(6) ?? 'often');
        }}>
          {shown.map(({ id, name, entries }) => (
            <section key={id} id={'group-' + id}>
              <h2>{name} {found && <small aria-live="polite">{entries.length}</small>}</h2>
              {entries.map((entry, position) => {
                const open = entry === chosen && (searching || (id === 'often') === !!location.state?.often);
                const hit = found?.results[position];
                return (
                  <Fragment key={entry.id}>
                    <button className={styles.row} aria-expanded={!!open} data-active={!!found && position === index || undefined}
                      onClick={() => navigate(address(open ? undefined : entry.id), { state: { often: id === 'often' } })}>
                      <Summary entry={entry} lines={entry.lines.filter(fits)} terms={found?.terms ?? []} hit={hit?.line} />
                    </button>
                    {inline && open && detail}
                  </Fragment>
                );
              })}
            </section>
          ))}
          {found?.suggestion && <div className={styles.empty}>
            <p>{t('No matching figures.')}</p>
            <button onClick={() => change(found.suggestion!.name)}>{t('Try {name}', { name: found.suggestion.name })}</button>
            <button onClick={() => document.querySelector<HTMLInputElement>('header input[type="search"]')?.focus()}>{t('Search the whole site')}</button>
          </div>}
          {!found && <p className={styles.about}>{about}</p>}
        </div>
        {!inline && detail}
      </main>
      {paper}
    </>
  );
}

function Summary({ entry, lines, terms, hit }: { entry: Answer; lines: AnswerLine[]; terms: string[]; hit?: AnswerLine }) {
  const mark = (text: string) => !terms.length ? text : text.split(/(\d+(?:[.,]\d+)?|\p{L}+)/u).map((word, i) =>
    i % 2 && terms.some((term) => score(words(word)[0] ?? '', term)) ? <mark key={i}>{word}</mark> : word);
  const line = hit ?? (entry.id === 'spark-plugs' ? lines.at(-1) : lines[0]);
  const passes = entry.id === 'head-bolts';
  const alias = [entry.other, ...entry.also ?? []].find((label) => terms.length && terms.every((term) => words(label).some((word) => score(word, term))));
  const showAlias = alias && !words(entry.name).some((word) => terms.some((term) => score(word, term)));
  const simple = ['spark-plugs', 'firing-order', 'valve-clearance'].includes(entry.id) && !terms.length;
  const qualified = lines.length > 1 || ['oil-capacity', 'propshaft', 'coil-drop', 'pump', 'oil-pressure', 'timing', 'compression', 'vacuum', 'head-bulbs', 'starter'].includes(entry.id);
  const condition = line && !simple && !passes && qualified && (!terms.length || hit) ? [line.what, line.for].filter(Boolean).join(' · ') : '';
  return (
    <>
      <span>{mark(entry.name)}{showAlias && <small>{mark(alias)}</small>}{condition && <small>{mark(condition)}</small>}</span>
      <strong>{!line || (terms.length && !hit) ? <small>{t('Other versions')}</small> : passes ?
        lines.map((pass) => mark(valueOf(pass).split(' (')[0])).map((value, i) => <Fragment key={i}>{i > 0 && ' → '}{value}</Fragment>) :
        mark(terms.length ? valueOf(line) : valueOf(line).replace(/ \([^()]+\)$/, ''))}</strong>
    </>
  );
}

function Detail({ entry, fits, close, version }: { entry: Answer; fits: (line: AnswerLine) => boolean; close: () => void; version: Version }) {
  const { id, name, other, lines, say, doubt, part, order } = entry;
  const others = lines.filter((line) => !fits(line));
  const show = (line: AnswerLine) => <Reading key={lines.indexOf(line)} line={line} />;
  return (
    <article className={styles.detail} id={id}>
      <button className={styles.close} aria-label={t('Close')} onClick={close}>×</button>
      <h2>{name}</h2>
      {beside(other) && <small>{beside(other)}</small>}
      {say && <p>{say}</p>}
      {lines.filter(fits).map(show)}
      {order && <Order {...order} />}
      {doubt && <p><b>{t('Careful.')} </b>{doubt}</p>}
      {!!others.length && <details key={version.id} open={others.length === lines.length}>
        <summary>{t('Other versions')}</summary>
        {others.map(show)}
      </details>}
      {part && <Link to={'/' + version.car + '?as=' + version.id + '&part=' + part}>{t('Show in 3D')}</Link>}
    </article>
  );
}

function Reading({ line }: { line: AnswerLine }) {
  const value = valueOf(line);
  return (
    <div className={styles.reading}>
      <span>{[line.what, line.for].filter(Boolean).join(' · ')}</span>
      <CopyButton text={value} />
      <strong>{value.split(/(\([^()]+\)$)/).map((piece, i) => i === 1 ? <span key={i}>{piece}</span> : piece)}</strong>
      {line.detail && <p>{line.detail}</p>}
      <small><Sources of={[line.source]} /></small>
    </div>
  );
}

const [APART, EDGE] = [44, 26]; // between two bolts, and around them all

/** The bolts as they lie, seen from above, with the number of their turn. */
function Order({ rows, front, caption }: NonNullable<Answer['order']>) {
  const longest = Math.max(...rows.map(({ length }) => length));
  const [width, height] = [(longest - 1) * APART + 2 * EDGE, (rows.length - 1) * APART + 2 * EDGE];
  return (
    <figure className={styles.order}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${caption}: ${rows.map((row) => row.join(', ')).join('; ')}`}>
        <rect x="4" y="4" width={width - 8} height={height - 8} rx="10" />
        {rows.map((row, y) =>
          row.map((number, x) => (
            <g key={number} transform={`translate(${EDGE + x * APART + ((longest - row.length) * APART) / 2} ${EDGE + y * APART})`}>
              <circle r="18" />
              <text textAnchor="middle" dominantBaseline="central">
                {number}
              </text>
            </g>
          )),
        )}
      </svg>
      <figcaption>
        {front === 'left' ? t('← front of the car.') : t('Front of the car →.')}{' '}
        {caption}
      </figcaption>
    </figure>
  );
}
