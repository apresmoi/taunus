import { useEffect, useState } from 'react';
import { fullName } from '../../../data/family';
import { useCarState, useViewer } from '../viewer';
import styles from './NowIn.module.css';

const SHOWN = 2600; // milliseconds

/** Says which car somebody drives on in, after it has changed under them. The bars with its name are out of sight then. */
export function NowIn() {
  const { car, family } = useViewer();
  const version = useCarState(({ sold }) => sold?.version);
  const id = version?.id ?? car.id;
  const [last, setLast] = useState(id);
  const [isNew, setIsNew] = useState(false);
  if (id !== last) {
    setLast(id);
    setIsNew(true);
  }
  useEffect(() => {
    if (!isNew) return;
    const timer = setTimeout(() => setIsNew(false), SHOWN);
    return () => clearTimeout(timer);
  }, [isNew, id]);
  return (
    <p role="status" className={styles.now}>
      {isNew && (
        <span key={id}>
          <strong>{version ? fullName(family, version) : car.name.replace(/^Ford /, '')}</strong> {version?.years ?? car.year}
        </span>
      )}
    </p>
  );
}
