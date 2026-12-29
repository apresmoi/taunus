import { useEffect, useRef, useState } from 'react';
import { useStore } from 'zustand';
import { figure, t } from '../../../lang';
import type { Gear } from '../../../viewer/car/drive';
import { Menu, Switch } from '../../../ui/Menu';
import { classes } from '../../../ui/classes';
import { useCarState, useViewer } from '../viewer';
import { gearIn, type Hands } from './hands';
import styles from './Instruments.module.css';

const OFTEN = 5; // pictures from one figure to the next, or nobody can read it
const [FIRST, LAST, TOP] = [-132, 132, 7000]; // degrees from straight up, and the revs there
const INERTIA = 0.4; // of the way that the needle makes from one picture to the next
const BETWEEN = 0.5; // seconds without a gear that belong to changing it
/** From so many revs on Ford's rev counter is yellow, and red: owner's manual, page 24. For the 2.0 it says nothing, which gets those of the other 2.3. */
const ZONES = { sp: [5750, 6000], others: [5500, 5750] };

const angleOf = (rpm: number) => FIRST + ((LAST - FIRST) * Math.max(0, Math.min(TOP, rpm))) / TOP;
function spot(rpm: number, radius: number): [number, number] {
  const angle = (angleOf(rpm) * Math.PI) / 180;
  return [100 + radius * Math.sin(angle), 100 - radius * Math.cos(angle)];
}
const arc = (from: number, to: number) => `M${spot(from, 88)} A88,88 0 ${angleOf(to) - angleOf(from) > 180 ? 1 : 0} 1 ${spot(to, 88)}`;
const THOUSANDS = Array.from({ length: TOP / 1000 + 1 }, (_, i) => i * 1000);

/** What one has to see while driving, whatever else is on the window: how fast it goes, the gear that is in, and the revs. `hands` can change the gear. There can be a card `beside` them. */
export function Instruments({ hands, beside }: { hands?: Hands; beside: boolean }) {
  const { running } = useViewer();
  const speed = useRef<HTMLElement>(null);
  const needle = useRef<SVGPathElement>(null);
  const [gear, setGear] = useState<Gear>('N');
  const [yellow, red] = useCarState(({ sold }) => (!sold || sold.version.market || sold.version.engine.includes('SP') ? ZONES.sp : ZONES.others));
  useEffect(() => {
    let [count, revs, since, place] = [0, 0, 0, 0];
    return running.watch((sight) => {
      revs += (sight.get('speed') - revs) * INERTIA;
      needle.current!.style.transform = `rotate(${angleOf(revs).toFixed(1)}deg)`;
      if (count++ % OFTEN === 0) speed.current!.textContent = figure(Math.round(Math.abs(sight.get('roadSpeed')) * 3.6));
      const now = gearIn(sight);
      const [time, placed] = [sight.get('time'), sight.get('placed')];
      if (now !== 'N') since = time;
      if (now !== 'N' || Math.abs(time - since) > BETWEEN || placed !== place) setGear(now);
      place = placed;
    });
  }, [running]);
  return (
    <div className={classes(styles.instruments, beside && styles.beside)} role="group" aria-label={t('Speed, gear and revs')}>
      <svg viewBox="0 0 200 200" aria-hidden="true">
        <circle className={styles.face} cx="100" cy="100" r="99" />
        <path className={styles.scale} d={arc(0, yellow)} />
        <path className={styles.yellow} d={arc(yellow, red)} />
        <path className={styles.red} d={arc(red, TOP)} />
        {THOUSANDS.map((rpm) => {
          const [[x1, y1], [x2, y2], [x, y]] = [spot(rpm, 90), spot(rpm, 80), spot(rpm, 68)];
          return (
            <g key={rpm} className={rpm >= red ? styles.hot : undefined}>
              <line {...{ x1, y1, x2, y2 }} />
              <text x={x} y={y}>
                {rpm / 1000}
              </text>
            </g>
          );
        })}
        <path ref={needle} className={styles.needle} d="M96.6,42 L98.8,9 L101.2,9 L103.4,42 Q100,46 96.6,42 z" />
      </svg>
      <span className={styles.speed}>
        <strong ref={speed}>0</strong> km/h
      </span>
      {hands ? <Lever hands={hands} gear={gear} /> : <span className={styles.gear}>{gear}</span>}
    </div>
  );
}

/** The gear that is in, and all of them to choose from. The driver works the clutch in any case. */
function Lever({ hands, gear }: { hands: Hands; gear: Gear }) {
  const { running, scene } = useViewer();
  const { wishes } = useStore(running.state);
  const byHand = hands.gear !== null && wishes.pace === null;
  return (
    <div className={classes(styles.lever, byHand && styles.byHand)}>
      <Menu name={<span className={styles.gear}>{gear}</span>} label={t('Gear')}>
        <Switch on={!byHand} onSwitch={() => hands.choose(null)} note={t('or Q and E')}>
          {t('They change by themselves')}
        </Switch>
        {scene.gears.map((one) => (
          <Switch key={one} on={byHand && hands.gear === one} onSwitch={() => hands.choose(one)}>
            {one}
          </Switch>
        ))}
      </Menu>
    </div>
  );
}
