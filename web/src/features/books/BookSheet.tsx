import { t } from '../../lang';
import { createContext, lazy, type ReactNode, Suspense, useEffect, useRef, useState } from 'react';
import styles from './BookSheet.module.css';
import { type BookName, BOOKS, type Place } from './places';

const BookView = lazy(() => import('./BookView'));

/** Opens a page of a book over the page that one is on. */
export const BookSheetContext = createContext<((book: BookName, place: Place) => void) | null>(null);

/** Shows the books on a sheet over its children, so that a place in the diagnosis is kept while one reads. */
export function BookSheet({ children }: { children: ReactNode }) {
  const [shown, setShown] = useState<{ book: BookName; place: Place | null } | null>(null);
  const sheet = useRef<HTMLDialogElement>(null);
  const open = shown !== null;
  useEffect(() => {
    if (open) sheet.current!.showModal();
  }, [open]);
  return (
    <BookSheetContext value={(book, place) => setShown({ book, place })}>
      {children}
      {shown && (
        <dialog
          ref={sheet}
          className={styles.sheet}
          aria-label={BOOKS[shown.book].name}
          onClose={() => setShown(null)}
          onClick={(event) => {
            if (event.target === sheet.current) sheet.current!.close(); // beside the book
          }}
        >
          <Suspense fallback={<p className={styles.loading}>{t('Loading the book…')}</p>}>
            <BookView key={shown.book} book={shown.book} place={shown.place} onMove={(place) => setShown({ ...shown, place })} />
          </Suspense>
          <button type="button" className={styles.close} aria-label={t('Close the book')} onClick={() => sheet.current!.close()}>
            ×
          </button>
        </dialog>
      )}
    </BookSheetContext>
  );
}
