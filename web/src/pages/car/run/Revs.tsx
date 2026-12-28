import { useEffect, useRef } from 'react';
import { figure } from '../../../lang';
import { useViewer } from '../viewer';
import styles from './Revs.module.css';

const OFTEN = 9; // pictures from one figure to the next, or nobody can read it

/** Revolutions a minute, as a figure. */
export function Revs() {
  const { running } = useViewer();
  const value = useRef<HTMLElement>(null);
  useEffect(() => {
    let count = 0;
    return running.watch((sight) => {
      if (count++ % OFTEN === 0) value.current!.textContent = figure(Math.round(sight.get('speed') / 10) * 10);
    });
  }, [running]);
  return (
    <span className={styles.revs}>
      <strong ref={value}>0</strong> rpm
    </span>
  );
}
