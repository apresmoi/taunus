import { Suspense, useLayoutEffect } from 'react';
import { Outlet, useLocation, useParams } from 'react-router';
import { cars } from 'virtual:cars';
import { CarContext } from '../cars/car';
import { BookSheet } from '../features/books/BookSheet';
import { Loading } from './Loading';
import { Lost } from './Lost';
import { isInStudio } from './pages';

/** Everything under the address of a car. */
export function AboutCar() {
  const { car: id } = useParams();
  const car = cars.find((one) => one.id === id);
  const page = useLocation().pathname.split('/')[2] ?? '';
  useLayoutEffect(() => {
    document.documentElement.toggleAttribute('data-studio', isInStudio(page));
  }, [page]);
  if (!car) return <Lost />;
  return (
    <CarContext value={car}>
      <Suspense fallback={<Loading />}>
        <BookSheet>
          <Outlet />
        </BookSheet>
      </Suspense>
    </CarContext>
  );
}
