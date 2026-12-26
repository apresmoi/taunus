import { Link, Navigate } from 'react-router';
import { cars } from 'virtual:cars';
import styles from './Message.module.css';

/** The front door: the list of cars, or straight to the only one. */
export function Cars() {
  if (cars.length === 1) return <Navigate to={`/${cars[0].id}`} replace />;
  return (
    <main className={styles.message}>
      <h1>Which car?</h1>
      {cars.map(({ id, name, year }) => (
        <Link key={id} to={`/${id}`}>
          {name}, {year}
        </Link>
      ))}
    </main>
  );
}
