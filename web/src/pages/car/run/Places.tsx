import { useState } from 'react';
import { LANG, t } from '../../../lang';
import { Segments } from '../../../ui/Segments';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import styles from './Run.module.css';
import type { SYSTEMS } from './systems';

export function Places({ system }: { system: typeof SYSTEMS[number] }) {
  const viewer = useViewer();
  const [selected, select] = useState('');
  const options = system.places.map(({ id, name, es }) => ({ value: id, name: LANG === 'es' ? es : name }));
  return (
    <Note className={styles.views}>
      <Segments label={t('Along the flow')} options={[{ value: '', name: t('Whole system') }, ...options]} value={selected}
        onChange={(id) => {
          select(id);
          system.show(viewer, system.places.find((place) => place.id === id));
        }} />
    </Note>
  );
}
