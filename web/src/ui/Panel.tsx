import { type ReactNode, useLayoutEffect, useRef, useState } from 'react';
import { t } from '../lang';
import { classes } from './classes';
import { useCover } from './covers';
import { isNarrow } from './narrow';
import styles from './Panel.module.css';

/**
 * The panel along the left side: a list, or something out of it. `place` names what is open, and is empty for the
 * list. That comes back as far down as it was left. On a narrow window it takes the lower half, or all of it.
 */
export function SidePanel({ label, place = '', children }: { label: string; place?: string; children: ReactNode }) {
  const panel = useRef<HTMLElement>(null);
  const [full, setFull] = useState(false);
  const cover = useCover(full && isNarrow() ? undefined : 'left', panel);
  const scrolled = useRef(0);
  useLayoutEffect(() => {
    panel.current!.scrollTop = place ? 0 : scrolled.current;
  }, [place]);
  return (
    <section
      ref={cover}
      className={classes(styles.panel, styles.side)}
      aria-label={label}
      data-size={full ? 'full' : 'half'}
      onScroll={() => {
        if (!place) scrolled.current = panel.current!.scrollTop;
      }}
    >
      <button type="button" className={styles.size} onClick={() => setFull(!full)}>
        {full ? t('Show it on the car') : t('Read on the whole screen')}
      </button>
      {children}
    </section>
  );
}

/** The way back from something to the list that it is in. */
export function Back({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className={styles.back} onClick={onClick}>
      ‹ {children}
    </button>
  );
}

/** A card on the right side, about one thing. `over` puts it over the side panel on a narrow window. */
export function Card({ label, over = false, className, onClose, children }: { label: string; over?: boolean; className?: string; onClose?: () => void; children: ReactNode }) {
  return (
    // On a narrow window it lies at the bottom, and what it is about has to show above it.
    <section ref={useCover(isNarrow() ? 'bottom' : undefined)} className={classes(styles.panel, styles.card, over && styles.over, className)} aria-label={label}>
      {onClose && (
        <button type="button" className={styles.close} aria-label={t('Close')} onClick={onClose}>
          ×
        </button>
      )}
      {children}
    </section>
  );
}
