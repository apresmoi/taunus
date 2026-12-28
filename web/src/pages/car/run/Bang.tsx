import { useStore } from 'zustand';
import { t } from '../../../lang';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import styles from './Bang.module.css';

/** Something went bang: whoever wants to can see it again, slowly. `onLook` goes to where one sees it. */
export function Bang({ onLook }: { onLook: (kind: 'backfire' | 'afterfire') => void }) {
  const { running } = useViewer();
  const { bang, pace } = useStore(running.state);
  if (!bang || bang === 'asked') return null;
  return (
    <Note className={styles.bang}>
      <p>
        <strong>{bang === 'backfire' ? t('Bang, back through the carburettor!') : t('Bang in the exhaust!')}</strong>
      </p>
      <button
        type="button"
        disabled={pace === 'again'}
        onClick={() => {
          onLook(bang);
          running.setPace('again');
        }}
      >
        {t('See it again, slowly')}
      </button>
      <button type="button" className={styles.close} aria-label={t('Close')} onClick={() => running.forget()}>
        ×
      </button>
    </Note>
  );
}
