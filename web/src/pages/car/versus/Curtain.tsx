import { type PointerEvent, useEffect, useState } from 'react';
import { t } from '../../../lang';
import styles from './Versus.module.css';

const STEP = 0.02; // of the width, for an arrow key

/** The edge between two cars that lie over each other. One pulls it across. */
export function Curtain({ onDraw }: { onDraw: (share: number) => void }) {
  const [share, setShare] = useState(0.5);
  useEffect(() => onDraw(share), [onDraw, share]);
  const move = (event: PointerEvent) => event.buttons && setShare(within(event.clientX / window.innerWidth));
  return (
    <div
      className={styles.curtain}
      style={{ left: `${share * 100}%` }}
      role="slider"
      tabIndex={0}
      aria-label={t('How much of each car to show')}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(share * 100)}
      onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
      onPointerMove={move}
      onKeyDown={({ key }) => {
        if (key === 'ArrowLeft') setShare(within(share - STEP));
        if (key === 'ArrowRight') setShare(within(share + STEP));
      }}
    >
      <span aria-hidden="true">‹ ›</span>
    </div>
  );
}

const within = (share: number) => Math.min(1, Math.max(0, share));
