import type { ReactNode } from 'react';
import styles from './Row.module.css';

/** A line of a list that leads to more. `note` stands at its end, in red if it is `urgent`. */
export function Row({ onClick, note, urgent = false, disabled, children }: { onClick: () => void; note?: ReactNode; urgent?: boolean; disabled?: boolean; children: ReactNode }) {
  return (
    <button type="button" className={styles.row} onClick={onClick} disabled={disabled}>
      <span>{children}</span>
      {note && <small className={urgent ? styles.urgent : undefined}>{note}</small>}
    </button>
  );
}
