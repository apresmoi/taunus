import { type CSSProperties, type PointerEvent, useEffect, useRef } from 'react';
import { useStore } from 'zustand';
import { t } from '../../../lang';
import { useViewer } from '../viewer';
import styles from './Accelerator.module.css';

const FEEL = 1.7; // the first half of the pedal's way opens little

/** The pedal: as far to the right as one drags it, and back up when one lets go. */
export function Accelerator() {
  const { running } = useViewer();
  const { wishes: { throttle }, life } = useStore(running.state);
  const track = useRef<HTMLDivElement>(null);
  const press = (share: number) => running.drive({ throttle: Math.max(0, Math.min(1, share)) ** FEEL });
  const from = ({ clientX }: PointerEvent) => {
    const { left, width } = track.current!.getBoundingClientRect();
    press((clientX - left) / width);
  };
  useEffect(() => () => running.drive({ throttle: 0 }), [running]);
  return (
    <div
      ref={track}
      className={styles.pedal}
      role="slider"
      tabIndex={0}
      aria-label={t('Accelerator')}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(throttle * 100)}
      aria-disabled={life !== 'awake'}
      style={{ '--share': throttle ** (1 / FEEL) } as CSSProperties}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        running.hold(null);
        from(event);
      }}
      onPointerMove={(event) => event.buttons > 0 && from(event)}
      onPointerUp={() => press(0)}
      onPointerCancel={() => press(0)}
      onKeyDown={({ key }) => {
        const way = { ArrowRight: 0.05, ArrowUp: 0.05, ArrowLeft: -0.05, ArrowDown: -0.05 }[key];
        if (way) press(throttle ** (1 / FEEL) + way);
      }}
      onBlur={() => press(0)}
    >
      <span>{t('Accelerator')}</span>
    </div>
  );
}
