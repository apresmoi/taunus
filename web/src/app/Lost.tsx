import { Link, Navigate, useLocation } from 'react-router';
import { cars } from 'virtual:cars';
import type { Car } from '../cars/types';
import styles from './Message.module.css';

/** For an address that leads nowhere, unless it is one of the earlier website's. */
export function Lost() {
  const { pathname, hash } = useLocation();
  const [first] = cars;
  const now = movedTo(first, pathname.split('/').at(-1)!, decodeURIComponent(hash.slice(1)));
  if (now !== null) return <Navigate to={`/${first.id}/${now}`} replace />;
  return (
    <main className={styles.message}>
      <h1>There is nothing here</h1>
      <Link to="/">Go to the car</Link>
    </main>
  );
}

/** Where a page of the earlier website is now, which had one file for each. `place` stood after its #. */
function movedTo({ has }: Car, file: string, place: string): string | null {
  const wanted = new URLSearchParams(place);
  if (file === 'index.html' && has.scan) return 'engine';
  if (file === 'car.html' || file === 'index.html') {
    if (wanted.has('problem')) return `diagnose/${wanted.get('problem')}`;
    if (wanted.has('plan')) return `plans/${wanted.get('plan')}`;
    return wanted.has('part') ? `?part=${wanted.get('part')}` : '';
  }
  const moved: Record<string, string> = { 'inside.html': 'inside', 'book.html': 'books/parts', 'manual.html': 'books/workshop', 'owner.html': 'books/owner', 'tune.html': 'tune' };
  return file in moved ? `${moved[file]}/${place}` : null;
}
