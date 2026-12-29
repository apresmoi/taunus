import { type ReactNode, useEffect, useState } from 'react';
import { t } from '../../lang';
import { classes } from '../../ui/classes';
import { useCover } from '../../ui/covers';
import styles from './Dock.module.css';

/**
 * The bar under the car. What stands `above` it doesn't make the car move out of the way. `beside` leaves room
 * for a panel on the left.
 */
export function Dock({ above, beside = false, children }: { above?: ReactNode; beside?: boolean; children?: ReactNode }) {
  return (
    <div ref={useCover('bottom')} className={styles.dock} data-tools={children ? '' : undefined}>
      {above && <div className={classes(styles.above, beside && styles.beside)}>{above}</div>}
      {children && <div className={styles.bar}>{children}</div>}
    </div>
  );
}

/** Something to know, or to do, in a box of its own above the bar. */
export function Note({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div ref={useCover()} className={classes(styles.note, className)}>
      {children}
    </div>
  );
}

/** Shows the whole car again, as it was at first, or does what else `label` says. */
export function Reset({ label = t('Reset view'), onReset }: { label?: string; onReset: () => void }) {
  return (
    <button type="button" className={styles.reset} aria-label={label} title={label} onClick={onReset}>
      ↺
    </button>
  );
}

/** Whether somebody takes hold of the car itself, and not of something that lies over it. */
export const isStage = (target: EventTarget | null) => target instanceof HTMLElement && 'stage' in target.dataset;

/** Whether somebody has taken hold of the car since then. */
export function useHeld(): boolean {
  const [isHeld, setIsHeld] = useState(false);
  useEffect(() => {
    if (isHeld) return;
    const stop = new AbortController();
    const hold = (event: Event) => isStage(event.target) && setIsHeld(true);
    for (const kind of ['pointerdown', 'wheel']) document.addEventListener(kind, hold, { passive: true, signal: stop.signal });
    return () => stop.abort();
  }, [isHeld]);
  return isHeld;
}

/** What to do with something, with a mouse and with fingers, until one does. */
export function Hint({ about, mouse, touch }: { about: string; mouse: string; touch: string }) {
  if (useHeld()) return null;
  return (
    <Note className={styles.hint}>
      <p>
        <strong className={styles.about}>{about}</strong>
        <span className={styles.mouse}>{mouse}</span>
        <span className={styles.touch}>{touch}</span>
      </p>
    </Note>
  );
}
