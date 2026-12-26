import { type ReactNode, useState } from 'react';
import styles from './Fold.module.css';

/** A title that unfolds the lines that belong to it. */
export function Fold({ title, count, open, onToggle, children }: { title: string; count: number; open: boolean; onToggle: () => void; children: ReactNode }) {
  return (
    <section>
      <button type="button" className={styles.title} aria-expanded={open} onClick={onToggle}>
        <span>{title}</span>
        <small>{count}</small>
      </button>
      {open && <div className={styles.lines}>{children}</div>}
    </section>
  );
}

/** Which titles are unfolded: at first these, and then as the user leaves them. */
export function useFolds(...first: string[]): { isOpen: (title: string) => boolean; toggle: (title: string) => void } {
  const [unfolded, setUnfolded] = useState(first);
  return {
    isOpen: (title) => unfolded.includes(title),
    toggle: (title) => setUnfolded(unfolded.includes(title) ? unfolded.filter((other) => other !== title) : [...unfolded, title]),
  };
}
