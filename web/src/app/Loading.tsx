import { t } from '../lang';
import styles from './Message.module.css';

/** Fills the window while something loads. `progress` goes from 0 to 1, if it is known. */
export function Loading({ children = t('Loading…'), progress }: { children?: string; progress?: number }) {
  return (
    <div className={styles.message} role="status">
      <p>{children}</p>
      {progress !== undefined && (
        <div className={styles.bar}>
          <div style={{ width: `${Math.round(progress * 100)}%` }} />
        </div>
      )}
    </div>
  );
}
