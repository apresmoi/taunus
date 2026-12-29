import { type ReactNode, useEffect, useState } from 'react';
import { useStore } from 'zustand';
import { t } from '../../../lang';
import { useViewer } from '../viewer';
import styles from './Prompt.module.css';

/** What there is to do before one can drive, or drive on: large, in the middle of the road, and done with one key. */
export function Prompt() {
  const { running } = useViewer();
  const { loading, life, place, trouble, controls: { key } } = useStore(running.state);
  if (loading !== null) return <Laying share={loading} />;
  if (place !== 'road') return null;
  if (trouble === 'stuck') {
    return (
      <div className={styles.prompt} role="status">
        <strong>{t('You crashed!')}</strong>
        <Action onAct={() => running.putBack()} keys={['R']}>
          {t('Go on')}
        </Action>
        <p className={styles.fine}>{t('or step on the gas')}</p>
      </div>
    );
  }
  if (trouble) {
    return (
      <div className={styles.aside} role="status">
        <Action onAct={() => running.putBack()} keys={['R']}>
          {trouble === 'bent' ? t('Mend it and go on') : t('Back on the road')}
        </Action>
      </div>
    );
  }
  if (life !== null && (life === 'waking' || key !== 'off')) return null;
  return (
    <div className={styles.prompt}>
      <Action onAct={() => running.startUp()} keys={['↑']}>
        {t('Start and drive')}
      </Action>
    </div>
  );
}

function Action({ onAct, keys, children }: { onAct: () => void; keys: string[]; children: ReactNode }) {
  return (
    <button
      type="button"
      onClick={(event) => {
        // Or the handbrake, which is the space bar, would press it again.
        event.currentTarget.blur();
        onAct();
      }}
    >
      {children}
      {keys.map((one) => (
        <kbd key={one}>{one}</kbd>
      ))}
    </button>
  );
}

const SOON = 250; // milliseconds in which it could be ready without a word

/** The road is made anew on each computer, which takes a moment. */
function Laying({ share }: { share: number }) {
  const [isLong, setIsLong] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setIsLong(true), SOON);
    return () => clearTimeout(timer);
  }, []);
  if (!isLong) return null;
  return (
    <div className={styles.laying} role="status">
      <p>{t('The road is being laid… {share}%', { share: Math.round(share * 100) })}</p>
      <div style={{ scale: `${share.toFixed(3)} 1` }} />
    </div>
  );
}
