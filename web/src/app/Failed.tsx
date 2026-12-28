import { useEffect } from 'react';
import { useRouteError } from 'react-router';
import { Failing } from '../data/failing';
import { t } from '../lang';
import styles from './Message.module.css';

/** Takes the place of a page that broke, or whose files could not be loaded. */
export function Failed() {
  const error = useRouteError();
  useEffect(() => console.error(error), [error]);
  return <Failure>{error instanceof Failing ? error.message : t('This page could not be loaded.')}</Failure>;
}

export function Failure({ children }: { children: string }) {
  return (
    <main className={styles.message} role="alert">
      <p>{children}</p>
      <button type="button" onClick={() => location.reload()}>
        {t('Try again')}
      </button>
    </main>
  );
}
