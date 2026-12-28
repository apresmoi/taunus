import { useEffect, useRef } from 'react';
import { t } from '../../../lang';
import { type Field, Film, Sight, WIDTH } from '../../../sim/sight';
import { useViewer } from '../viewer';
import styles from './Scope.module.css';

const ORDER = [0, 2, 3, 1]; // cylinders by the order in which they fire, from 0
const COLOURS = ['#ff7f45', '#5aa9e6', '#7fd99a', '#f3c64f'];
const HIGH = 118; // pixels
const EDGE = 14; // at the foot, for the scale

export type TraceKind = 'cylinders' | 'coil' | 'pipes';

interface Line {
  field: Field;
  i?: number;
  color: string;
  name: string;
  scale: (value: number) => number;
}

interface Trace {
  id: TraceKind;
  name: string;
  /** What the lines are, and from where to where the picture goes. */
  lines: Line[];
  from: number;
  to: number;
  unit: string;
}

const bar = (value: number) => value / 1e5;
export const TRACES: Trace[] = [
  { id: 'cylinders', name: t('Cylinders'), unit: 'bar', from: 0, to: 60, lines: ORDER.map((i) => ({ field: 'pressure', i, color: COLOURS[i], name: String(i + 1), scale: bar })) },
  {
    id: 'coil', name: t('Coil'), unit: 'kV', from: -24, to: 24,
    lines: [
      { field: 'secondaryVoltage', color: COLOURS[0], name: t('plugs, kV'), scale: (value) => value / 1000 },
      { field: 'primaryCurrent', color: COLOURS[1], name: t('coil, A'), scale: (value) => value },
    ],
  },
  {
    id: 'pipes', name: t('Pipes'), unit: 'bar', from: 0, to: 2,
    lines: [
      { field: 'manifoldPressure', color: COLOURS[1], name: t('intake'), scale: bar },
      { field: 'collectorPressure', color: COLOURS[0], name: t('exhaust'), scale: bar },
    ],
  },
];

/** The last four strokes of the engine as lines over the turns of the crankshaft, anew a few times a second. */
export function Scope({ trace }: { trace: TraceKind }) {
  const { running } = useViewer();
  const canvas = useRef<HTMLCanvasElement>(null);
  const { lines, from, to, unit } = TRACES.find(({ id }) => id === trace)!;
  useEffect(() => {
    const paint = (rows: Float32Array | null) => draw(canvas.current!, rows, { lines, from, to, unit });
    paint(null);
    return running.watchFilm(paint);
  }, [running, lines, from, to, unit]);
  return (
    <figure className={styles.scope}>
      <canvas ref={canvas} />
      <figcaption>
        {lines.map(({ name, color }) => (
          <span key={name} style={{ color }}>
            {name}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}

function draw(canvas: HTMLCanvasElement, rows: Float32Array | null, { lines, from, to, unit }: Pick<Trace, 'lines' | 'from' | 'to' | 'unit'>) {
  const ratio = Math.min(window.devicePixelRatio, 2);
  const wide = canvas.clientWidth;
  if (canvas.width !== Math.round(wide * ratio)) [canvas.width, canvas.height] = [Math.round(wide * ratio), HIGH * ratio];
  const pen = canvas.getContext('2d')!;
  pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  pen.clearRect(0, 0, wide, HIGH);
  const count = rows ? Math.floor(rows.length / WIDTH) : 0;
  // The loudest cycle decides how high the picture goes, by whole steps.
  let most = to;
  const values = lines.map(({ field, i = 0, scale }) => Array.from({ length: count }, (_, k) => scale(new Sight(rows!, k * WIDTH).get(field, i))));
  const peak = Math.max(...values.flat(), 0);
  while (most / 2 > peak && most > 4) most /= 2;
  while (most < peak) most *= 1.5;
  const least = from < 0 ? -most : from;
  const high = HIGH - EDGE;
  const y = (value: number) => 4 + ((most - value) / (most - least)) * (high - 8);
  pen.font = '9px system-ui, sans-serif';
  pen.lineWidth = 1;
  // It begins where the first cylinder stands at the top and fires.
  for (let degrees = 0; degrees <= 720; degrees += 180) {
    const x = Math.round((degrees / 720) * (wide - 1)) + 0.5;
    pen.strokeStyle = '#ffffff1f';
    pen.beginPath();
    pen.moveTo(x, 0);
    pen.lineTo(x, high);
    pen.stroke();
    pen.fillStyle = '#b1b4b8';
    pen.textAlign = degrees === 0 ? 'left' : degrees === 720 ? 'right' : 'center';
    pen.fillText(`${degrees}°`, x, HIGH - 3);
  }
  pen.textAlign = 'right';
  pen.fillText(`${Math.round(most)} ${unit}`, wide - 3, 11);
  if (!count) return;
  const first = Array.from({ length: count }, (_, k) => new Sight(rows!, k * WIDTH).get('crank'));
  const start = first.findIndex((crank, k) => k > 0 && crank < first[k - 1]);
  pen.lineWidth = 1.4;
  pen.lineJoin = 'round';
  lines.forEach(({ color }, n) => {
    pen.strokeStyle = color;
    pen.beginPath();
    for (let k = 0; k < Film.CYCLE; k++) {
      const x = (k / Film.CYCLE) * wide;
      const value = y(values[n][(Math.max(start, 0) + k) % count]);
      if (k) pen.lineTo(x, value);
      else pen.moveTo(x, value);
    }
    pen.stroke();
  });
}
