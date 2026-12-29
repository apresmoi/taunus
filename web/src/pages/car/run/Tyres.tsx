import { type CSSProperties, useEffect, useState } from 'react';
import { useStore } from 'zustand';
import { figure, t } from '../../../lang';
import { pressures } from '../../../sim/cars';
import { Menu } from '../../../ui/Menu';
import { useCover } from '../../../ui/covers';
import { AS_FORD_SAYS, type Tyres as Pressures } from '../../../viewer/car/running';
import { useViewer } from '../viewer';
import styles from './Tyres.module.css';

const PSI = 6894.76; // pascals
const MOST = 50; // psi
/** In the order of the simulation, and where they are on the plan. */
const WHEELS = [t('Front left tyre'), t('Front right tyre'), t('Rear left tyre'), t('Rear right tyre')];
const LOADED = pressures[2];
const PRESETS: { name: string; tyres: Pressures }[] = [
  { name: t('As Ford says'), tyres: AS_FORD_SAYS },
  { name: t('With five aboard'), tyres: [LOADED[0], LOADED[0], LOADED[1], LOADED[1]] },
  { name: t('Soft'), tyres: allOf(12) },
  { name: t('Hard'), tyres: allOf(42) },
];

/** How far the tyres are inflated, and what that does to them. */
export function Tyres() {
  const { running } = useViewer();
  const { tyres } = useStore(running.state);
  return (
    <Menu name={t('Tyres')} lit={tyres.some((pressure, i) => pressure !== AS_FORD_SAYS[i])}>
      <Inflating />
    </Menu>
  );
}

function Inflating() {
  const { running } = useViewer();
  const { tyres } = useStore(running.state);
  const [chosen, setChosen] = useState([0, 1, 2, 3]);
  const [isClose, setIsClose] = useState(() => running.state.getState().seat === 'tyre');
  const sunk = useSunk();
  const shown = toPsi(tyres[chosen[0]]);
  const which = chosen.length > 1 ? t('All four') : WHEELS[chosen[0]];
  const pressure = t('{psi} psi, {bar} bar', { psi: shown, bar: figure((shown * PSI) / 1e5, 1) });
  const look = (wheel?: number) => {
    setIsClose(true);
    running.lookAtWheel(wheel);
  };
  const choose = (wheel: number) => {
    const isOnly = chosen.length === 1 && chosen[0] === wheel;
    setChosen(isOnly ? [0, 1, 2, 3] : [wheel]);
    if (isClose && !isOnly) look(wheel);
  };
  return (
    // Whoever looks at a wheel from close by has to see it above this.
    <div className={styles.tyres} ref={useCover(isClose ? 'bottom' : undefined)}>
      <div className={styles.plan}>
        <svg viewBox="0 0 60 130" aria-hidden="true">
          <path d="M12 14q0-9 9-10q9-1.5 18 0q9 1 9 10v100q0 10-9 11q-9 1.2-18 0q-9-1-9-11z" />
          <path d="M16 47q14-6 28 0l-3 10q-11-3-22 0zM18 98q12 4 24 0l3 9q-15 5-30 0z" />
        </svg>
        {WHEELS.map((name, i) => (
          <button key={name} type="button" aria-label={name} aria-pressed={chosen.includes(i)} title={t('Only this one')} onClick={() => choose(i)}>
            <strong>{toPsi(tyres[i])}</strong>
            <small>{sunk ? t('sinks {n} mm', { n: figure(sunk[i]) }) : t('psi')}</small>
          </button>
        ))}
      </div>
      <div className={styles.gauge} style={{ '--ford': toPsi(AS_FORD_SAYS[0]) / MOST } as CSSProperties}>
        <span>{which}</span>
        <output>{pressure}</output>
        <input type="range" aria-label={which} aria-valuetext={pressure} min={0} max={MOST} step={1} value={shown} onChange={({ target }) => running.inflate(tyres.map((before, i) => (chosen.includes(i) ? Number(target.value) * PSI : before)) as Pressures)} />
      </div>
      <div className={styles.presets}>
        {PRESETS.map(({ name, tyres: these }) => (
          <button key={name} type="button" data-on={these.every((pressure, i) => pressure === tyres[i]) || undefined} onClick={() => running.inflate(these)}>
            {name}
          </button>
        ))}
      </div>
      <p>{whatItDoes(tyres.map(toPsi))}</p>
      <button type="button" className={styles.look} onClick={() => look(chosen.length === 1 ? chosen[0] : undefined)}>
        {t('Look at it from close by')}
      </button>
    </div>
  );
}

/** By how many millimetres the weight of the car presses each of them flat now. Null until it runs. */
function useSunk(): number[] | null {
  const { running } = useViewer();
  const [sunk, setSunk] = useState<number[] | null>(null);
  useEffect(() => {
    let last = 0;
    return running.watch((sight) => {
      if (performance.now() - last < 250) return; // or nobody could read it
      last = performance.now();
      setSunk(WHEELS.map((_, i) => Math.round(sight.get('tyreDeflection', i) * 1000)));
    });
  }, [running]);
  return sunk;
}

/** What somebody notices who drives like that. */
function whatItDoes([frontLeft, frontRight, rearLeft, rearRight]: number[]): string {
  const all = [frontLeft, frontRight, rearLeft, rearRight];
  if (all.some((one) => one < 6)) return t('A flat one rolls on its sidewalls, drags to its side, and comes off the rim in a fast bend.');
  if (Math.abs(frontLeft - frontRight) > 4 || Math.abs(rearLeft - rearRight) > 4) return t('With one softer than the other side the car pulls to the soft one.');
  if (all.some((one) => one < 18)) return t('Soft: they sink onto their shoulders, get hot, drag, and float in bends.');
  if (all.some((one) => one > 34)) return t('Hard: they stand on the middle of the tread, jump over every hole, and grip less.');
  return t('They stand on their whole width, as they should.');
}

const toPsi = (pressure: number) => Math.round(pressure / PSI);
function allOf(psi: number): Pressures {
  return [psi * PSI, psi * PSI, psi * PSI, psi * PSI];
}
