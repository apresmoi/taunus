import { use } from 'react';
import { Link, Navigate } from 'react-router';
import { cars } from 'virtual:cars';
import { addressOfOwn, loadOwn } from '../data/own-taunus';
import { t } from '../lang';
import styles from './Message.module.css';

/** The front door: straight to the visitor's own Taunus, or else to the car that greets people, or the list of cars. */
export function Cars() {
  const own = use(loadOwn());
  if (own && cars.some(({ id }) => own.car === id)) return <Navigate to={addressOfOwn(own)} replace />;
  if (cars.length === 1 || cars[0]?.first) return <Navigate to={`/${cars[0].id}`} replace />;
  return (
    <main className={styles.message}>
      <h1>{t('Which car?')}</h1>
      {cars.map(({ id, name, year }) => (
        <Link key={id} to={`/${id}`}>
          {name}, {year}
        </Link>
      ))}
    </main>
  );
}
