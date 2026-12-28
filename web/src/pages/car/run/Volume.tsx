import { useStore } from 'zustand';
import { t } from '../../../lang';
import { useViewer } from '../viewer';
import styles from './Volume.module.css';

const USUAL = 0.8;

/** How loud it is, and a click for silence. */
export function Volume({ slim }: { slim: boolean }) {
  const { running } = useViewer();
  const { volume } = useStore(running.state);
  return (
    <span className={`${styles.volume} ${slim ? styles.slim : ''}`}>
      <button type="button" aria-label={volume ? t('Silence') : t('Sound on')} title={volume ? t('Silence') : t('Sound on')} onClick={() => running.setVolume(volume ? 0 : USUAL)}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path className={styles.body} d="M4 9.5v5h3.4l4.6 4v-13l-4.6 4z" />
          {volume ? <path d="M15 9a4.2 4.2 0 0 1 0 6M17.4 6.6a7.6 7.6 0 0 1 0 10.8" /> : <path d="M15.5 9.5l5 5M20.5 9.5l-5 5" />}
        </svg>
      </button>
      <input type="range" aria-label={t('Volume')} min={0} max={1} step={0.05} value={volume} onChange={(event) => running.setVolume(Number(event.target.value))} />
    </span>
  );
}
