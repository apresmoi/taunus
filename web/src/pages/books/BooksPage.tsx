import { t } from '../../lang';
import { Suspense } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router';
import { Loading } from '../../app/Loading';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { BookSheetContext } from '../../features/books/BookSheet';
import BookView from '../../features/books/BookView';
import { addressOf, BOOKS, type BookName, placeIn } from '../../features/books/places';
import styles from './BooksPage.module.css';

export function BooksPage() {
  const car = useCar();
  const navigate = useNavigate();
  const params = useParams();
  const available = (Object.keys(BOOKS) as BookName[]).filter((name) => car.has[BOOKS[name].needs]);
  const book = available.find((name) => name === params.book);
  const place = placeIn(params);

  useTitle(book && BOOKS[book].name);

  if (!available.length) return <Lost />;
  if (!book) return <Navigate to={addressOf(car, available[0], null)} replace />;
  return (
    <>
      <TopBar />
      <main className={styles.page}>
        <Suspense fallback={<Loading>{t('Loading the {book}…', { book: BOOKS[book].name.toLowerCase() })}</Loading>}>
          <BookSheetContext value={null}>
            <BookView
              key={book}
              book={book}
              place={place}
              onMove={(next) => navigate(addressOf(car, book, next), { replace: next?.page === place?.page })}
            />
          </BookSheetContext>
        </Suspense>
      </main>
    </>
  );
}
