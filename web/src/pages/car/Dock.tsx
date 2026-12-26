import { type ReactNode, useEffect, useState } from 'react';
import { classes } from '../../ui/classes';
import { useCover } from '../../ui/covers';
import styles from './Dock.module.css';

/**
 * The bar under the car. What stands `above` it doesn't make the car move out of the way. `beside` leaves room
 * for a panel on the left.
 */
export function Dock({ above, beside = false, children }: { above?: ReactNode; beside?: boolean; children?: ReactNode }) {
  return (
    <div ref={useCover('bottom')} className={styles.dock}>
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

/** How to move about with a mouse and with fingers, until one does. */
export function Hint({ mouse, touch }: { mouse: string; touch: string }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (done) return;
    const stop = new AbortController();
    const finish = (event: Event) => event.target instanceof HTMLCanvasElement && setDone(true);
    for (const kind of ['pointerdown', 'wheel']) document.addEventListener(kind, finish, { passive: true, signal: stop.signal });
    return () => stop.abort();
  }, [done]);
  if (done) return null;
  return (
    <Note className={styles.hint}>
      <span className={styles.mouse}>{mouse}</span>
      <span className={styles.touch}>{touch}</span>
    </Note>
  );
}
