import type { CSSProperties } from 'react';
import { GEARS } from '../../viewer/car/drive';
import { STROKES } from '../../viewer/car/markers';
import { Note } from './Dock';
import styles from './Running.module.css';
import { useCarState, useViewer } from './viewer';

const IN_ORDER = ['Intake', 'Compression', 'Power', 'Exhaust'];

/** While the engine runs: the gears, and what the colours mean. */
export function Running() {
  const { engine } = useViewer();
  const gear = useCarState((state) => state.gear);
  const bare = useCarState((state) => state.bare);
  return (
    <div className={styles.running}>
      <Note className={styles.gears}>
        <span>Gear</span>
        {GEARS.map((one) => (
          <button key={one} type="button" aria-pressed={one === gear} onClick={() => engine.change(one)}>
            {one}
          </button>
        ))}
        <button type="button" aria-pressed={bare} onClick={() => engine.setBare(!bare)}>
          Without the car
        </button>
        <button type="button" onClick={() => engine.run(false)}>
          Stop
        </button>
      </Note>
      {gear ? (
        <Note className={styles.power}>
          <p>{meaningOf(engine.ratios)}</p>
        </Note>
      ) : (
        <Note className={styles.strokes}>
          {IN_ORDER.map((name) => (
            <span key={name} style={{ '--sign': `#${STROKES.find((stroke) => stroke.name === name)!.color.toString(16)}` } as CSSProperties}>
              {name}
            </span>
          ))}
        </Note>
      )}
    </div>
  );
}

/** What a gear does, in words. */
function meaningOf(ratios: { shaft: number; wheels: number } | null): string {
  if (!ratios) return 'In neutral these gears turn, but nothing reaches the wheels. A noise that stops when you press the clutch comes from here.';
  return `Lit up: what carries the power. The engine turns ${ratios.shaft.toFixed(2)} times for one turn of the shaft, and ${ratios.wheels.toFixed(1)} times for one of the wheels.`;
}
