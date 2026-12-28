import { useEffect, useRef } from 'react';
import type { Sight } from '../../../sim/sight';
import { useViewer } from '../viewer';
import styles from './Dial.module.css';

const [FIRST, LAST] = [-130, 130]; // degrees from straight up, where the scale begins and ends
const INERTIA = 0.35; // of the way that a needle makes from one picture to the next

interface DialProps {
  name: string;
  unit: string;
  from: number;
  to: number;
  /** Between two figures of the scale, and what they are divided by. */
  every: number;
  divide?: number;
  /** Where a sound engine idles. */
  green?: [number, number];
  of: (sight: Sight) => number;
}

/** A round gauge, whose needle trembles as one that is really connected does. */
export function Dial({ name, unit, from, to, every, divide = 1, green, of }: DialProps) {
  const { running } = useViewer();
  const needle = useRef<SVGGElement>(null);
  const angleOf = (value: number) => FIRST + ((LAST - FIRST) * (Math.max(from, Math.min(to, value)) - from)) / (to - from);
  useEffect(() => {
    let now = from;
    return running.watch((sight) => {
      now += (of(sight) - now) * INERTIA;
      needle.current!.style.transform = `rotate(${angleOf(now).toFixed(1)}deg)`;
    });
  });
  const marks = Array.from({ length: (to - from) / every + 1 }, (_, i) => from + i * every);
  const spot = (angle: number, radius: number) => `${(50 + radius * Math.sin((angle * Math.PI) / 180)).toFixed(2)},${(50 - radius * Math.cos((angle * Math.PI) / 180)).toFixed(2)}`;
  return (
    <figure className={styles.dial}>
      <svg viewBox="0 0 100 88" role="img" aria-label={name}>
        <path className={styles.scale} d={`M${spot(FIRST, 44)} A44,44 0 1 1 ${spot(LAST, 44)}`} />
        {green && <path className={styles.green} d={`M${spot(angleOf(green[0]), 44)} A44,44 0 0 1 ${spot(angleOf(green[1]), 44)}`} />}
        {marks.map((mark) => (
          <g key={mark}>
            <line x1={spot(angleOf(mark), 44).split(',')[0]} y1={spot(angleOf(mark), 44).split(',')[1]} x2={spot(angleOf(mark), 39).split(',')[0]} y2={spot(angleOf(mark), 39).split(',')[1]} />
            <text x={spot(angleOf(mark), 31).split(',')[0]} y={spot(angleOf(mark), 31).split(',')[1]}>
              {mark / divide}
            </text>
          </g>
        ))}
        <text className={styles.unit} x="50" y="76">
          {divide > 1 ? `${unit} × ${divide}` : unit}
        </text>
        <g ref={needle} className={styles.needle}>
          <path d="M48.6,56 L49.5,12 L50.5,12 L51.4,56 z" />
          <circle cx="50" cy="50" r="4.5" />
        </g>
      </svg>
      <figcaption>{name}</figcaption>
    </figure>
  );
}
