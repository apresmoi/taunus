import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';
import { useCar } from '../../../cars/car';
import { useSold } from '../../../cars/shown';
import { askFor, type Family, fullName, lineOf, meaningOf, nameOf, type Sold, trimOf, trimsOf, type Version } from '../../../data/family';
import { addressOfOwn, keep, MINE, newOwn, useOwn } from '../../../data/own-taunus';
import { SideView } from '../../../features/family/SideView';
import { Swatches } from '../../../features/family/Swatches';
import { Trims } from '../../../features/family/Trims';
import { figure, t } from '../../../lang';
import { cars } from '../../../sim/cars';
import { useCover } from '../../../ui/covers';
import { useViewer } from '../viewer';
import { versusAddress } from '../versus/address';
import styles from './Showroom.module.css';

const plain = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const engine = (version: Version) => version.engine.split(',')[0];
const initial = { word: '', line: '', body: '', year: '', motor: '', timeline: false, details: false, expanded: false };

export function Showroom() {
  const { family } = useViewer();
  const car = useCar();
  const [address] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [view, setView] = useState<typeof initial>(location.state?.showroom ?? initial);
  const change = (patch: Partial<typeof initial>) => setView({ ...view, ...patch });
  const { lines, groups, versions } = family;
  const sold = useSold();
  const version = versions.find((one) => !one.car && one.id === address.get('catalogue')) ?? sold?.version ?? versions.find((one) => one.car === car.id)!;
  const title = fullName(family, version);
  useEffect(() => {
    document.title = `${t('Models')} · Ford ${title}, ${version.years}`;
    return () => { document.title = car.name; };
  }, [car, title, version]);
  const colour = sold?.colour ?? version.first!;
  const isSaid = !version.car || (address.get('as') === version.id && address.get('colour') === colour);
  const say = useEffectEvent(() => navigate(`/${car.id}/models?${new URLSearchParams(askFor(sold ?? { version, colour }))}`, { replace: true, state: location.state }));
  useEffect(() => {
    if (!isSaid) say();
  }, [isSaid]);
  const word = plain(view.word.trim());
  const visible = lines.flatMap((line) => {
    const shapes = groups.filter((group) => group.line === line.id);
    const range = shapes.flatMap((group) => versions.filter((one) => {
      if (one.group !== group.id) return false;
      if (view.timeline) return true;
      if (view.line && line.id !== view.line) return false;
      if (view.body && group.body !== view.body) return false;
      if (view.year && (one.start > Number(view.year) || one.end < Number(view.year))) return false;
      if (view.motor && engine(one) !== view.motor) return false;
      return plain([line.name, group.title, one.name, one.market, one.engine, one.years].join(' ')).includes(word);
    }));
    return view.timeline ? range.sort((earlier, later) => earlier.start - later.start) : range;
  });
  const choose = (one: Version, finish?: Sold) => {
    const query = one.car ? askFor(finish ?? { version: one, colour: one.first! }) : { catalogue: one.id };
    navigate(`/${one.car ?? car.id}/models?${new URLSearchParams(query)}`, { state: { stay: true, showroom: view }, replace: Boolean(finish) });
  };
  const step = (direction: number) => {
    const index = visible.indexOf(version);
    if (!visible.length) return;
    const start = index < 0 && direction < 0 ? 0 : index;
    const next = visible[(start + direction + visible.length) % visible.length];
    if (next !== version) choose(next);
  };
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.altKey || event.ctrlKey || event.metaKey || (event.target as HTMLElement).closest('input,select,textarea,[role=menu],dialog')) return;
      if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
        event.preventDefault();
        step(event.key === 'ArrowRight' ? 1 : -1);
      }
    };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  });
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    list.current?.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' });
  }, [version, view.timeline, view.details]);
  const touch = useRef<React.Touch | null>(null);
  const left = useCover('left');
  const bottom = useCover('bottom');
  const top = useCover('top');
  const years = Array.from(new Set(versions.flatMap((one) => Array.from({ length: one.end - one.start + 1 }, (_, i) => one.start + i)))).sort();
  const bodies = new Map(groups.map((group) => [group.body, group.title.split(',')[0]]));
  const motors = [...new Set(versions.map(engine))];
  const filter = (key: 'line' | 'body' | 'year' | 'motor', label: string, options: Map<string, string>) => options.size > 1 && (
    <select aria-label={label} value={view[key]} onChange={(event) => change({ [key]: event.target.value })}>
      <option value="">{label}</option>
      {[...options].map(([id, name]) => <option key={id} value={id}>{name}</option>)}
    </select>
  );
  const first = years[0];
  const last = years[years.length - 1];
  const span = last - first + 1;
  return (
    <div className={styles.room} data-timeline={view.timeline} data-expanded={view.expanded} data-details={view.details}
      onTouchStart={(event) => { touch.current = event.touches[0]; }}
      onTouchEnd={(event) => {
        if (!touch.current) return;
        const x = event.changedTouches[0].clientX - touch.current.clientX;
        const y = event.changedTouches[0].clientY - touch.current.clientY;
        if (Math.abs(x) > 55 && Math.abs(x) > 2 * Math.abs(y)) step(x < 0 ? 1 : -1);
      }}>
      {!version.car && <div className={styles.absent}>{t('Not modelled yet')}</div>}
      <div className={styles.heading} ref={top}>
        <button aria-label={t('Previous model')} disabled={!visible.length} onClick={() => step(-1)}>‹</button>
        <h1><span>{title} <small>{[version.market, version.years].filter(Boolean).join(' · ')}</small></span></h1>
        <button aria-label={t('Next model')} disabled={!visible.length} onClick={() => step(1)}>›</button>
      </div>
      <aside className={styles.range} ref={left}>
        <button className={styles.handle} aria-label={t('Expand or lower')} aria-expanded={view.expanded}
          onClick={() => change({ expanded: !view.expanded })}
          onTouchEnd={(event) => {
            const distance = event.changedTouches[0].clientY - touch.current!.clientY;
            if (Math.abs(distance) > 20) change({ expanded: distance < 0 });
          }} />
        <nav>
          <button aria-pressed={!view.timeline && !view.details} onClick={() => change({ timeline: false, details: false })}>{t('Models')}</button>
          <button aria-pressed={view.timeline && !view.details} onClick={() => change({ timeline: true, details: false })}>{t('Timeline')}</button>
          <button className={styles.mobile} aria-pressed={view.details} onClick={() => change({ details: true })}>{t('Details')}</button>
        </nav>
        <div className={styles.list} ref={list}>
          {!view.timeline && versions.length > 6 && <div className={styles.filters}>
            <input type="search" placeholder={t('Find a model')} aria-label={t('Find a model')} value={view.word} onChange={(event) => change({ word: event.target.value })} />
            {filter('line', t('Model line'), new Map(lines.map((line) => [line.id, line.name])))}
            {filter('body', t('Body'), bodies)}
            {filter('year', t('Year'), new Map(years.map((year) => [String(year), String(year)])))}
            {filter('motor', t('Engine'), new Map(motors.map((motor) => [motor, motor])))}
          </div>}
          {!visible.length && <button onClick={() => change(initial)}>{t('No matches. Show all')}</button>}
          {view.timeline && <div className={styles.scale}><span>{first}</span><span>{Math.floor((first + last) / 2)}</span><span>{last}</span></div>}
          {lines.map((line) => {
            const matches = visible.filter((one) => lineOf(family, one) === line);
            if (!matches.length) return null;
            const row = (one: Version) => (
              <button key={one.id} className={view.timeline ? styles.period : styles.row} aria-current={version === one || undefined} data-available={Boolean(one.car)}
                onClick={() => { if (one !== version) choose(one); }} title={[one.name, one.market, one.years, !one.car && t('Not modelled yet')].filter(Boolean).join(', ')}>
                {!view.timeline && one.car && <SideView family={family} version={one} colour={one === version ? colour : one.first!} />}
                <span>{one.name}{!one.car && !view.timeline && <small>{t('Not modelled yet')}</small>}</span>
                {view.timeline && <i><b style={{ left: `${100 * (one.start - first) / span}%`, width: `${100 * (one.end - one.start + 1) / span}%` }} /></i>}
                <small>{one.years}</small>
              </button>
            );
            return <section key={line.id}>
              <h2 title={line.text}>{line.name} <small>{line.years}</small></h2>
              {view.timeline ? matches.map(row) : groups.map((group) => {
                const members = matches.filter((one) => one.group === group.id);
                return members.length > 0 && <div key={group.id}><h3 title={group.text}>{group.title}</h3>{members.map(row)}</div>;
              })}
            </section>;
          })}
        </div>
      </aside>
      <div className={styles.details} ref={bottom}>
        <Facts version={version} />
        {!version.car && version.colours.length > 0 && <PaintSamples key={version.id} family={family} version={version} />}
        {version.car && sold && <Finish family={family} sold={sold} choose={(next) => choose(version, next)} />}
      </div>
    </div>
  );
}

function Facts({ version }: { version: Version }) {
  const spec = cars.find((one) => one.id === version.id);
  const boxes = version.gears?.map((box) => {
    const count = box.slice(0, -1);
    return box.endsWith('A') ? t('{count}-speed automatic', { count }) : t('{count}-speed manual', { count });
  });
  return <div className={styles.facts}>
    <div>
      <strong>{version.engine.split(', ').slice(0, 2).join(', ')}</strong>
      <p>{[boxes?.join(' / '), spec && t('{mass} kg, estimated', { mass: figure(spec.mass) })].filter(Boolean).join(' · ')}</p>
      <p>{version.signs}</p>
      {version.built && <p>{t('{count} built, including derivatives', { count: figure(version.built) })}</p>}
      {version.like && <p>{t('Shown with the Argentine body. Lamps, badges and trim differ a little.')}</p>}
    </div>
    <div>
      {version.reference && <a href={version.reference} target="_blank" rel="noreferrer">{t('Sources')}</a>}
      {version.sources?.map((source, i) => <a key={source} href={source} target="_blank" rel="noreferrer">{[t('Technical sheet'), t('History'), t('Production'), t('Colours')][i]}</a>)}
    </div>
  </div>;
}

function Finish({ family, sold, choose }: { family: Family; sold: Sold; choose: (next: Sold) => void }) {
  const { version, colour } = sold;
  const { factory } = useCar();
  const own = useOwn((state) => state.own);
  const mine = own?.version === version.id;
  const paint = family.colours[colour];
  const query = new URLSearchParams(askFor(sold));
  return <>
    <div className={styles.paint}>
      <Swatches family={family} version={version} chosen={colour} onChoose={(next) => {
        if (mine) keep({ ...own, paint: next.colour });
        choose({ ...next, trim: sold.trim });
      }} />
      <p>{nameOf(paint)} <span className="quiet">{meaningOf(paint)}</span></p>
      <Trims trims={trimsOf(family.trims, version)} chosen={trimOf(family, sold)} onChoose={(trim) => choose({ ...sold, trim })} />
    </div>
    <div className={styles.actions}>
      <Link to={`/${version.car}?${query}`}>{t('Look at it')}</Link>
      <Link to={`/${version.car}/run?${query}`}>{t('Drive it')}</Link>
      <Link to={versusAddress(sold)}>{t('Compare')}</Link>
      {!factory && <button aria-pressed={mine} onClick={() => keep(mine ? null : { ...(own ?? newOwn('', '', '')), car: version.car!, version: version.id, paint: colour === MINE ? version.first! : colour })}>{mine ? t('Not mine after all') : t('This is mine')}</button>}
      {mine && <Link to={addressOfOwn(own, 'yours')}>{t('Yours, as it is')}</Link>}
    </div>
  </>;
}

function PaintSamples({ family, version }: { family: Family; version: Version }) {
  const [colour, setColour] = useState(version.first!);
  return <div className={styles.paint}>
    <Swatches family={family} version={version} chosen={colour} onChoose={(next) => setColour(next.colour)} />
    <p>{nameOf(family.colours[colour])} <span className="quiet">{meaningOf(family.colours[colour])}</span></p>
  </div>;
}
