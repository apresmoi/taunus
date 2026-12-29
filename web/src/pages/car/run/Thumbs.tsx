import { type PointerEvent, useRef } from 'react';
import { t } from '../../../lang';
import type { Hands } from './hands';
import styles from './Thumbs.module.css';

const WAY = 70; // pixels to the side that turn the wheel as far as it goes

/** On a touch screen: the left thumb steers, the right one has the pedals. */
export function Thumbs({ hands }: { hands: Hands }) {
  const wheel = useRef<HTMLDivElement>(null);
  const from = useRef(0);
  const pedal = (which: 'gas' | 'brake') => ({
    onPointerDown: (event: PointerEvent<HTMLButtonElement>) => {
      event.currentTarget.setPointerCapture(event.pointerId);
      hands.press(which, 1);
    },
    onPointerUp: () => hands.press(which, 0),
    onPointerCancel: () => hands.press(which, 0),
  });
  const turn = (way: number) => {
    const steering = Math.max(-1, Math.min(1, way));
    hands.press('steering', steering);
    wheel.current!.style.setProperty('--turn', `${steering * 90}deg`);
  };
  return (
    <div className={styles.thumbs}>
      <div
        ref={wheel}
        className={styles.wheel}
        role="slider"
        aria-label={t('Steering wheel')}
        aria-valuenow={0}
        tabIndex={-1}
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          from.current = event.clientX;
        }}
        onPointerMove={(event) => event.buttons > 0 && turn((event.clientX - from.current) / WAY)}
        onPointerUp={() => turn(0)}
        onPointerCancel={() => turn(0)}
      >
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle cx="50" cy="50" r="44" />
          <circle cx="50" cy="52" r="12" />
          <path d="M7 44c14 1 24 4 32 7M93 44c-14 1-24 4-32 7M50 64v30" />
        </svg>
      </div>
      <div className={styles.pedals}>
        <button type="button" className={styles.brake} {...pedal('brake')}>
          {t('Brake')}
        </button>
        <button type="button" className={styles.gas} {...pedal('gas')}>
          {t('Gas')}
        </button>
      </div>
    </div>
  );
}
