import { type ReactNode, useLayoutEffect, useRef } from 'react';
import { classes } from './classes';
import { useCover } from './covers';
import styles from './Panel.module.css';

/**
 * The panel along the left side: a list, or something out of it. `place` names what is open, and is empty for the
 * list. That comes back as far down as it was left.
 */
export function SidePanel({ label, place = '', children }: { label: string; place?: string; children: ReactNode }) {
  const panel = useRef<HTMLElement>(null);
  const cover = useCover('left', panel);
  const scrolled = useRef(0);
  useLayoutEffect(() => {
    panel.current!.scrollTop = place ? 0 : scrolled.current;
  }, [place]);
  return (
    <section
      ref={cover}
      className={classes(styles.panel, styles.side)}
      aria-label={label}
      onScroll={() => {
        if (!place) scrolled.current = panel.current!.scrollTop;
      }}
    >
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
export function Card({ label, over = false, onClose, children }: { label: string; over?: boolean; onClose?: () => void; children: ReactNode }) {
  return (
    <section ref={useCover()} className={classes(styles.panel, styles.card, over && styles.over)} aria-label={label}>
      {onClose && (
        <button type="button" className={styles.close} aria-label="Close" onClick={onClose}>
          ×
        </button>
      )}
      {children}
    </section>
  );
}
