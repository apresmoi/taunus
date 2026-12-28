import { useEffect } from 'react';
import { useStore } from 'zustand';
import { figure, t } from '../../../lang';
import type { Gear, Ratios } from '../../../viewer/car/drive';
import { Note } from '../Dock';
import { useCarState, useViewer } from '../viewer';
import styles from './Gears.module.css';

/** The gears to choose from, and what the chosen one does. The car drives along in it as long as one looks at the gearbox. */
export function Gears() {
  const { running, scene } = useViewer();
  const { wishes, controls: { key } } = useStore(running.state);
  useCarState(({ sold }) => sold); // another version can have another gearbox
  useEffect(() => () => running.showGear('N'), [running]);
  const choose = (gear: Gear) => {
    running.showGear(gear);
    if (key === 'off') running.startUp();
  };
  const gear = wishes.gear ?? 'N';
  return (
    <>
      <Note className={styles.meaning}>
        <p>{meaningOf(scene.ratiosIn(gear))}</p>
      </Note>
      <Note className={styles.gears}>
        <span>{t('Gear')}</span>
        {scene.gears.map((one) => (
          <button key={one} type="button" aria-pressed={one === gear} onClick={() => choose(one)}>
            {one}
          </button>
        ))}
      </Note>
    </>
  );
}

/** What a gear does, in words. */
function meaningOf(ratios: Ratios | null): string {
  if (!ratios) return t('In neutral these gears turn, but nothing reaches the wheels. A noise that stops when you press the clutch comes from here.');
  return t('Lit up: what carries the power. The engine turns {shaft} times for one turn of the shaft, and {wheels} times for one of the wheels.', { shaft: figure(ratios.shaft, 2), wheels: figure(ratios.wheels, 1) });
}
