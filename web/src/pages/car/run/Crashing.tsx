import { type PointerEvent, useState } from 'react';
import { useStore } from 'zustand';
import { figure, t } from '../../../lang';
import { arrivesAt, BRAKES, BY_NIGHT, REACTS, type Target, TARGETS, type Trial } from '../../../sim/trial';
import type { Crash } from '../../../sim/wreck';
import { Menu, useCloseMenu } from '../../../ui/Menu';
import { OutLink } from '../../../ui/OutLink';
import { Card } from '../../../ui/Panel';
import { Segments } from '../../../ui/Segments';
import type { Angle } from '../../../viewer/car/ride';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import styles from './Crashing.module.css';

const NAMES: Record<Target, string> = { cow: t('Cow'), tree: t('Tree'), pole: t('Power pole'), fence: t('Wire fence'), car: t('Parked car'), wall: t('Wall') };
const [SLOWEST, FASTEST, STEP] = [20, 130, 5]; // km/h
const FIRST: Trial = { into: 'cow', speed: 100 / 3.6, aside: 0, sees: null };
const LOOKS: { value: Angle | 'wheel'; name: string }[] = [
  { value: 'side', name: t('From the side') },
  { value: 'front', name: t('From the front') },
  { value: 'above', name: t('From above') },
  { value: 'wheel', name: t('At the wheel') },
];

const toKmh = (speed: number) => Math.round(speed * 3.6);

/** Has the car run into something, to see what that does. */
export function CrashTest() {
  const { running } = useViewer();
  const { trial } = useStore(running.state);
  const [wanted, setWanted] = useState(FIRST);
  return (
    <Menu name={t('Crash test')} lit={trial !== null}>
      <Choosing wanted={wanted} onChange={(changed) => setWanted({ ...wanted, ...changed })} />
    </Menu>
  );
}

function Choosing({ wanted, onChange }: { wanted: Trial; onChange: (changed: Partial<Trial>) => void }) {
  const { running } = useViewer();
  const close = useCloseMenu();
  const { into, speed, sees } = wanted;
  const shown = t('{n} km/h', { n: toKmh(speed) });
  return (
    <div className={styles.choosing}>
      <div className={styles.targets} role="group" aria-label={t('What it hits')}>
        {TARGETS.map((target) => (
          <button key={target} type="button" aria-pressed={target === into} onClick={() => onChange({ into: target })}>
            {NAMES[target]}
          </button>
        ))}
      </div>
      <label className={styles.speed}>
        <span>{t('How fast')}</span>
        <output>{shown}</output>
        <input type="range" aria-valuetext={shown} min={SLOWEST} max={FASTEST} step={STEP} value={toKmh(speed)} onChange={({ target }) => onChange({ speed: Number(target.value) / 3.6 })} />
      </label>
      <Segments label={t('The driver')} options={[{ value: 0, name: t('Doesn’t brake') }, { value: BY_NIGHT, name: t('Sees it at {n} m, as at night', { n: BY_NIGHT }) }]} value={sees ?? 0} onChange={(metres) => onChange({ sees: metres || null })} />
      <button
        type="button"
        className={styles.go}
        onClick={() => {
          close();
          running.try(wanted);
        }}
      >
        {t('Let it go')}
      </button>
    </div>
  );
}

/** From where one sees the blow, and what there is to do after it. */
export function BlowSeen() {
  const { running } = useViewer();
  const { trial, seat, angle } = useStore(running.state);
  if (!trial) return null;
  return (
    <Note className={styles.seen}>
      <Segments label={t('Where you look from')} options={LOOKS} value={seat === 'wheel' ? 'wheel' : angle} onChange={(from) => (from === 'wheel' ? running.sit('wheel') : running.watchBlow(from))} />
      <button type="button" onClick={() => running.try(trial.trial)}>
        {t('Once more')}
      </button>
      <button type="button" onClick={() => running.putBack()}>
        {t('Back to driving')}
      </button>
    </Note>
  );
}

/** What came of it. */
export function Outcome() {
  const { running } = useViewer();
  const { trial } = useStore(running.state);
  const [closed, setClosed] = useState<object | null>(null);
  if (!trial?.end || closed === trial.end) return null;
  const { trial: { into, speed }, end } = trial;
  const title = t('{what} at {n} km/h', { what: NAMES[into], n: toKmh(speed) });
  return (
    <Card label={title} className={styles.outcome} onClose={() => setClosed(trial.end)}>
      <h2>{title}</h2>
      {'left' in end ? <p className={styles.stopped}>{t('It stopped {n} m before.', { n: figure(end.left, 1) })}</p> : <Figures crash={end} />}
      {into === 'cow' ? <Cow hit={!('left' in end)} speed={speed} /> : 'left' in end || <Fall crash={end} />}
    </Card>
  );
}

function Figures({ crash: { speed, lost, lasted, peak, crush } }: { crash: Crash }) {
  const figures: [value: number, name: string][] = [
    [toKmh(speed), t('km/h at the blow')],
    [toKmh(lost), t('km/h lost in {n} ms', { n: Math.round(1000 * lasted) })],
    [Math.round(peak), t('g at its peak')],
    [Math.round(100 * crush), t('cm crushed')],
  ];
  return (
    <dl className={styles.figures}>
      {figures.map(([value, name]) => (
        <div key={name}>
          <dd>{figure(value)}</dd>
          <dt>{name}</dt>
        </div>
      ))}
    </dl>
  );
}

/** What stops one is the same as at the foot of a cliff. */
function Fall({ crash: { lost } }: { crash: Crash }) {
  if (lost < 3) return <p>{t('It gives way, and the car goes on almost as fast.')}</p>;
  return (
    <>
      <p>{t('That is like falling from {n} m.', { n: figure((lost * lost) / 2 / 9.81, lost < 8 ? 1 : 0) })}</p>
      <p>{t('Between that and you there are your belt and the sheet metal that has given way.')}</p>
    </>
  );
}

const STUDY = 'https://argentina.gob.ar/sites/default/files/2021/05/ansv_ov_investigacion_aplicada_atropello_animales.pdf';
const ADVICE = 'https://www.argentina.gob.ar/node/448163';
const HEADLAMPS = 'https://www.diariodecuyo.com.ar/noticias/como-manejar-de-noche-973404.html';

/** What the road safety agency of Argentina says about this, and what one can do. */
function Cow({ hit, speed }: { hit: boolean; speed: number }) {
  return (
    <>
      {hit && <p>{t('The bumper sweeps her legs away, and half a ton lands on the hood and the windscreen, right in front of your face. It does so at low speed, too.')}</p>}
      <p>{t('On national roads there were {n} crashes with animals from 2015 to 2019, and {m} people died. Two out of three happened by night.', { n: figure(3640), m: 82 })}</p>
      <h4>{t('By night you see her at {n} m. You hit her at:', { n: BY_NIGHT })}</h4>
      <TooLate speed={speed} />
      <h4>{t('What to do')}</h4>
      <ul>
        <li>{t('Slow down by night, and watch both verges: they come in groups.')}</li>
        <li>{t('Brake, but don’t swerve.')}</li>
        <li>{t('Call 911 if you see one loose.')}</li>
      </ul>
      <p className={styles.sources}>
        <OutLink to={STUDY}>{t('Study')}</OutLink> · <OutLink to={ADVICE}>{t('Advice')}</OutLink> {t('of the road safety agency')} · <OutLink to={HEADLAMPS}>{t('Headlamps')}</OutLink> {t('by CESVI')}
      </p>
    </>
  );
}

// The chart: how fast one goes along the foot, and how fast one still is at the cow up the side
const [WIDE, HIGH, LEFT, FOOT] = [268, 116, 28, 18];
const [FROM, TO, TOP] = [40, 130, 130]; // km/h
const xOf = (kmh: number) => LEFT + ((kmh - FROM) / (TO - FROM)) * (WIDE - LEFT - 6);
const yOf = (kmh: number) => HIGH - FOOT - (kmh / TOP) * (HIGH - FOOT - 8);
const hitAt = (kmh: number) => 3.6 * arrivesAt(kmh / 3.6);
const LINE = Array.from({ length: TO - FROM + 1 }, (_, i) => FROM + i).map((kmh, i) => `${i ? 'L' : 'M'}${xOf(kmh).toFixed(1)},${yOf(hitAt(kmh)).toFixed(1)}`).join('');
/** The speed from which one can still stop: the way to react and the way to brake make up what one sees. */
const SAFE = 3.6 * BRAKES * (Math.sqrt(REACTS ** 2 + (2 * BY_NIGHT) / BRAKES) - REACTS);

function TooLate({ speed }: { speed: number }) {
  const [pointed, setPointed] = useState<number | null>(null);
  const now = Math.max(FROM, Math.min(TO, pointed ?? toKmh(speed)));
  const hit = Math.round(hitAt(now));
  const point = ({ currentTarget, clientX }: PointerEvent<SVGSVGElement>) => {
    const { left, width } = currentTarget.getBoundingClientRect();
    const x = ((clientX - left) / width) * WIDE;
    setPointed(Math.round(FROM + ((x - LEFT) / (WIDE - LEFT - 6)) * (TO - FROM)));
  };
  const said = hit ? t('{n} km/h, if you go {m}', { n: hit, m: now }) : t('you stop in time at {m}', { m: now });
  return (
    <figure className={styles.chart}>
      <figcaption>{said}</figcaption>
      <svg viewBox={`0 0 ${WIDE} ${HIGH}`} role="img" aria-label={t('Up to {n} km/h you can stop in time.', { n: Math.floor(SAFE) })} onPointerMove={point} onPointerDown={point} onPointerLeave={() => setPointed(null)}>
        {[0, 50, 100].map((kmh) => (
          <g key={kmh}>
            <line className={styles.grid} x1={LEFT} x2={WIDE - 6} y1={yOf(kmh)} y2={yOf(kmh)} />
            <text x={LEFT - 6} y={yOf(kmh)} textAnchor="end" dominantBaseline="central">
              {kmh}
            </text>
          </g>
        ))}
        {[60, 80, 100, 120].map((kmh) => (
          <text key={kmh} x={xOf(kmh)} y={HIGH - 3} textAnchor="middle">
            {kmh}
          </text>
        ))}
        <path className={styles.line} d={LINE} />
        <line className={styles.now} x1={xOf(now)} x2={xOf(now)} y1={yOf(0)} y2={yOf(hit)} />
        <circle className={styles.point} cx={xOf(now)} cy={yOf(hit)} r="4.5" />
      </svg>
      <small>{t('km/h that you go. Up to {n} you can stop in time.', { n: Math.floor(SAFE) })}</small>
    </figure>
  );
}
