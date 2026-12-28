import { useEffect, useRef, useState } from 'react';
import { figure, t } from '../../../lang';
import type { Field, Sight } from '../../../sim/sight';
import { Card } from '../../../ui/Panel';
import { Segments } from '../../../ui/Segments';
import { useViewer } from '../viewer';
import { Dial } from './Dial';
import styles from './Readings.module.css';
import { Scope, TRACES, type TraceKind } from './Scope';

const OFTEN = 12; // pictures from one figure to the next, or nobody can read them
const SLOWLY = 0.12; // of the way to a new value goes a figure each time
const KELVIN = 273.15;
const INCH = 3386.4; // pascals in an inch of mercury, as on the gauges that are sold here
const AIR = 101325;

/** What one can measure on it. `slow` is averaged, as a gauge does. */
const FIGURES: { name: string; unit: string; decimals: number; of: (sight: Sight) => number; slow?: true; good?: (value: number) => boolean }[] = [
  { name: t('Spark advance'), unit: '°', decimals: 0, of: (sight) => sight.get('advance') },
  { name: t('Mixture'), unit: ': 1', decimals: 1, slow: true, of: mixture },
  { name: t('Oil pressure'), unit: 'bar', decimals: 1, of: (sight) => sight.get('oilPressure') / 1e5 },
  { name: t('Water'), unit: '°C', decimals: 0, of: (sight) => sight.get('water') - KELVIN },
  { name: t('Battery'), unit: 'V', decimals: 1, slow: true, of: (sight) => sight.get('voltage') },
  { name: t('Into the battery'), unit: 'A', decimals: 0, slow: true, of: (sight) => -sight.get('batteryCurrent') },
];

/** Kilograms of air for one of petrol, over all barrels. */
function mixture(sight: Sight): number {
  const air = sum(sight, 'barrelAir');
  const petrol = sum(sight, 'barrelPetrol');
  return petrol > 1e-7 && air > 0 ? Math.min(air / petrol, 30) : 0;
}

function sum(sight: Sight, field: Field): number {
  return sight.get(field, 0) + sight.get(field, 1);
}

/** Gauges, figures and an oscilloscope. */
export function Readings({ onClose }: { onClose: () => void }) {
  const [trace, setTrace] = useState<TraceKind>('cylinders');
  return (
    <Card label={t('Measuring')} onClose={onClose}>
      <h2>{t('Measuring')}</h2>
      <div className={styles.dials}>
        <Dial name={t('Revs')} unit="rpm" to={7000} every={1000} divide={1000} of={(sight) => sight.get('speed')} from={0} />
        <Dial name={t('Vacuum')} unit="inHg" to={30} every={5} from={0} green={[15, 22]} of={(sight) => (AIR - sight.get('manifoldPressure')) / INCH} />
      </div>
      <Figures />
      <Segments className={styles.traces} label={t('Oscilloscope')} options={TRACES.map(({ id, name }) => ({ value: id, name }))} value={trace} onChange={setTrace} />
      <Scope trace={trace} />
    </Card>
  );
}

function Figures() {
  const { running } = useViewer();
  const list = useRef<HTMLDListElement>(null);
  useEffect(() => {
    const cells = [...list.current!.querySelectorAll('dd')];
    const values = FIGURES.map(() => NaN);
    let count = 0;
    return running.watch((sight) => {
      FIGURES.forEach(({ of, slow }, i) => {
        const value = of(sight);
        values[i] = slow && !Number.isNaN(values[i]) ? values[i] + (value - values[i]) * SLOWLY : value;
      });
      if (count++ % OFTEN) return;
      FIGURES.forEach(({ unit, decimals }, i) => (cells[i].textContent = `${figure(values[i], decimals).replace(/^-(0([.,]0+)?)$/, '$1')}${unit === '°' ? '' : ' '}${unit}`));
    });
  }, [running]);
  return (
    <dl ref={list} className={styles.figures}>
      {FIGURES.map(({ name }) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>–</dd>
        </div>
      ))}
    </dl>
  );
}
