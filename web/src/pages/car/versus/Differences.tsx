import { type Family, fullName, type Version } from '../../../data/family';
import { figure, t } from '../../../lang';
import { cars } from '../../../sim/cars';
import { useCover } from '../../../ui/covers';
import { PERFORMANCE } from './performance';
import styles from './Versus.module.css';

interface Fact {
  name: string;
  /** What it is for a version, as words. Nothing where that isn't known. */
  say: (version: Version) => string | undefined;
  /** And as a number of which more is better, if there is one. */
  rate?: (version: Version) => number | undefined;
}

const FACTS: Fact[] = [
  { name: t('Engine'), say: ({ engine }) => engine.split(', ')[0] },
  { name: t('Horsepower'), say: ({ engine }) => engine.split(', ')[1], rate: ({ engine }) => parseFloat(engine.split(', ')[1]) },
  { name: t('Gearbox'), say: ({ gears }) => gears?.map(gearbox).join(' / ') },
  { name: t('Weight'), say: ({ id }) => ifKnown(massOf(id), (mass) => t('{n} kg', { n: figure(mass) })) },
  { name: t('0 to 100 km/h'), say: ({ id }) => ifKnown(PERFORMANCE[id]?.hundred, (seconds) => t('{n} s', { n: figure(seconds, 1) })), rate: ({ id }) => ifKnown(PERFORMANCE[id]?.hundred, (seconds) => -seconds) },
  { name: t('Top speed'), say: ({ id }) => ifKnown(PERFORMANCE[id]?.top, (speed) => `${figure(speed)} km/h`), rate: ({ id }) => PERFORMANCE[id]?.top },
  { name: t('Stops from 100 km/h in'), say: ({ id }) => ifKnown(PERFORMANCE[id]?.stop, (metres) => t('{n} m', { n: figure(metres) })), rate: ({ id }) => ifKnown(PERFORMANCE[id]?.stop, (metres) => -metres) },
  { name: t('Cars built'), say: ({ built }) => ifKnown(built, (many) => figure(many)) },
];

/** What tells two cars apart, in figures. */
export function Differences({ family, both }: { family: Family; both: [Version, Version] }) {
  const facts = FACTS.filter(({ say }) => both.some(say));
  // Each column is as wide as for any other two.
  const all = family.versions.filter(({ car }) => car);
  const widest = (say: Fact['say']) => all.map(say).join('\n');
  return (
    <div className={styles.differences} ref={useCover('bottom')} title={t('Horsepower as Ford gave it at the time. Speeds come from the simulation of this website, which agrees with the road tests of those years.')}>
      <table>
        <thead>
          <tr>
            <th scope="col" aria-label={t('Model')} data-widest={widest((version) => fullName(family, version))} />
            {facts.map(({ name, say }) => <th key={name} scope="col" data-widest={widest(say)}>{name}</th>)}
          </tr>
        </thead>
        <tbody>
          {both.map((version, i) => (
            <tr key={i}>
              <th scope="row">{fullName(family, version)}</th>
              {facts.map(({ name, say, rate }) => {
                const [own, other] = [version, both[1 - i]].map((one) => rate?.(one) ?? NaN);
                return <td key={name} data-better={own > other || undefined} data-same={say(both[0]) === say(both[1]) || undefined}>{say(version) ?? '–'}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function gearbox(box: string): string {
  const count = box.slice(0, -1);
  return box.endsWith('A') ? t('{count}-speed automatic', { count }) : t('{count}-speed manual', { count });
}

const massOf = (id: string) => cars.find((spec) => spec.id === id)?.mass;

function ifKnown<Result>(value: number | undefined, say: (value: number) => Result): Result | undefined {
  return value === undefined ? undefined : say(value);
}
