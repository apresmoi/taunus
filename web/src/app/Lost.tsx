import { Link, Navigate, useLocation } from 'react-router';
import { cars } from 'virtual:cars';
import type { Car } from '../cars/types';
import { t } from '../lang';
import styles from './Message.module.css';
import { MOVED } from './pages';

/** For an address that leads nowhere, unless it is one of the earlier website's. */
export function Lost() {
  const { pathname, hash } = useLocation();
  const [first] = cars;
  const now = movedTo(first, pathname.split('/').at(-1)!, decodeURIComponent(hash.slice(1)));
  if (now !== null) return <Navigate to={`/${first.id}/${now}`} replace />;
  return (
    <main className={styles.message}>
      <h1>{t('There is nothing here')}</h1>
      <Link to="/">{t('Go to the car')}</Link>
    </main>
  );
}

/** Where a page of the earlier website is now. `place` stood after its #. */
function movedTo({ has }: Car, file: string, place: string): string | null {
  const wanted = new URLSearchParams(place);
  if (file === 'index.html' && has.scan) return 'engine';
  if (file === 'car.html' || file === 'index.html') {
    if (wanted.has('problem')) return `diagnose/${wanted.get('problem')}`;
    if (wanted.has('plan')) return `plans/${wanted.get('plan')}`;
    return wanted.has('part') ? `?part=${wanted.get('part')}` : '';
  }
  return file in MOVED ? `${MOVED[file]}/${place}` : null;
}
