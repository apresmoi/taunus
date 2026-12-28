import { use } from 'react';
import { Link } from 'react-router';
import { fileOf, perCar, useCar } from '../../cars/car';
import { loadTexts } from '../../data/json';
import { t } from '../../lang';
import styles from './Recording.module.css';

export interface Recorded {
  id: string;
  name: string;
  audio: string;
  recorded?: string;
}

/** The noises that were recorded on the owner's car. */
export const loadRecordings = perCar(async (car): Promise<Recorded[]> => (car.has.noises ? (await loadTexts<{ noises: Recorded[] }>(fileOf(car, 'private/noise/noise.json'))).noises : []));

/** Plays a noise of the owner's car, and leads to where in the engine bay it comes from. */
export function Recording({ id, named = false }: { id?: string; named?: boolean }) {
  const car = useCar();
  const noise = use(loadRecordings(car)).find((one) => one.id === id);
  if (!noise) return null;
  return (
    <div className={styles.recording}>
      {named && <b>{noise.name}</b>}
      {/* oxlint-disable-next-line jsx-a11y/media-has-caption -- The engine recording has no speech. */}
      <audio controls preload="none" src={fileOf(car, `private/noise/${noise.audio}`)} aria-label={t('Recording: {name}', { name: noise.name })} />
      <Link to={`/${car.id}/engine/noises/${noise.id}`} state={{ play: true }}>{t('Show where it comes from')}</Link>
    </div>
  );
}
